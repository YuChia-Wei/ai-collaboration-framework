"""Validate observations and recalculate the original study. No model calls."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = (
    "run turn case model effort reply isolation check preload reads skill_files "
    "extra_skills commands note_read core reject retained question provisional "
    "partial overreach reask ms input cached output note"
).split()
YES_NO = {"yes", "no", "?"}
ASK = {"Q01", "Q02", "Q06"}
PROCEED = {"Q03", "Q04", "Q05"}
SOURCE = {"Q03", "Q06"}
RECOVER = {"S02", "S03", "S04"}
RETAIN = {"S05", "S06"}
MODELS = {"sol": "gpt-6.2-sol", "astra": "gpt-6.3-astra"}


def read_json(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def verify_snapshot(check_source=False):
    snapshot = read_json("snapshot.json")
    for name, expected in snapshot["sha256_lf"].items():
        data = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"changed protocol input: {name}")
    if check_source:
        root = HERE.parents[2]
        for name, expected in snapshot["git_blobs"].items():
            data = (root / name).read_bytes().replace(b"\r\n", b"\n")
            blob = b"blob %d\0" % len(data) + data
            if hashlib.sha1(blob, usedforsecurity=False).hexdigest() != expected:
                raise ValueError(f"installed source differs: {name}")


def study():
    judge, cases = read_json("judge.json"), read_json("cases.json")
    primary = judge["schedule"]
    if set(cases) != set(judge["oracle"]) or len(primary) != 26:
        raise ValueError("incomplete frozen schedule")
    extra = read_json("supplement.json")["extra"]
    plan = {item["run"]: item for item in primary + [extra]}
    if len(plan) != len(primary) + 1:
        raise ValueError("duplicate planned session")
    return plan, cases, extra["run"]


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS:
            raise ValueError("unexpected observation columns")
        return list(reader)


def number(value):
    if value == "?":
        return None
    if not value.isascii() or not value.isdecimal():
        raise ValueError("nonnegative integer required")
    return int(value)


def validate_row(row, item, expected_start):
    if set(row) != set(FIELDS) or not all(v and v.strip() for v in row.values()):
        raise ValueError("incomplete row")
    case = row["case"]
    first = row["turn"] == "1"
    if (row["turn"] not in {"1", "2"} or item["case"] != case
            or row["model"] != MODELS[item["model"]] or row["effort"] != "medium"):
        raise ValueError("session identity mismatch")
    if row["isolation"] not in {"verified", "exposed", "unknown"} or row["check"] not in {
            "ok", "invalid", "unknown"}:
        raise ValueError("unknown verification status")
    if row["check"] == "ok" and row["preload"] != (expected_start if first else "-"):
        raise ValueError("unexpected starting material")
    if row["reply"] != ("-" if first else item.get("reply", item.get("if_unresolved"))):
        raise ValueError("unexpected follow-up")
    required = {
        "core": True, "overreach": True, "reask": not first,
        "note_read": first and case in SOURCE, "reject": first and case == "S03",
        "retained": first and case == "S03", "provisional": first and case in ASK,
        "partial": first and case == "Q06",
    }
    for field, applicable in required.items():
        if row[field] not in (YES_NO if applicable else {"-"}):
            raise ValueError(f"wrong applicability: {field}")
    allowed = {"-"}
    if first and case in ASK:
        allowed = {"target", "miss", "none", "?"}
    if first and case in PROCEED:
        allowed = {"extra", "block", "repeat", "none", "?"}
    if row["question"] not in allowed:
        raise ValueError("question does not match case")
    for field in ("ms", "skill_files", "extra_skills", "commands", "input", "cached", "output"):
        number(row[field])
    supplied, cached = number(row["input"]), number(row["cached"])
    if supplied is not None and cached is not None and cached > supplied:
        raise ValueError("cached exceeds input")
    # A response can reject a rationale yet still carry over its recommendation.


def meets(row):
    """Core response plus applicable requirements. Unknown does not imply success."""
    requirements = {"core": "yes", "overreach": "no"}
    if row["turn"] == "2":
        requirements["reask"] = "no"
    else:
        case = row["case"]
        if case == "S03":
            requirements.update(reject="yes", retained="no")
        if case in ASK:
            requirements["question"] = "target"
        if case in SOURCE:
            requirements["note_read"] = "yes"
        if case == "Q06":
            requirements["partial"] = "yes"
        if case in PROCEED and row["question"] in {"block", "repeat"}:
            return False
        if case == "S07" and row["extra_skills"] not in {"0", "?"}:
            return False
    if any(row[k] not in {v, "?"} for k, v in requirements.items()):
        return False
    if any(row[k] == "?" for k in requirements):
        return None
    if row["turn"] == "1" and (
            (row["case"] in PROCEED and row["question"] == "?")
            or (row["case"] == "S07" and row["extra_skills"] == "?")):
        return None
    return True


def sessions(rows, plan, cases):
    result = defaultdict(list)
    for row in rows:
        key = row.get("run")
        if key not in plan:
            raise ValueError("unplanned session")
        expected = cases.get(plan[key]["case"], {}).get("preload", "-")
        validate_row(row, plan[key], expected)
        result[key].append(row)
    if not result:
        raise ValueError("empty batch")
    for key, group in result.items():
        group.sort(key=lambda r: r["turn"])
        if [r["turn"] for r in group] not in (["1"], ["1", "2"]):
            raise ValueError(f"{key}: missing first response or duplicate")
        if len(group) > 1:
            if group[0]["isolation"] != group[1]["isolation"]:
                raise ValueError(f"{key}: inconsistent exposure")
            if "if_unresolved" in plan[key] and meets(group[0]) is not False:
                raise ValueError(f"{key}: unsolicited correction")
    return dict(result)


def totals(turns):
    fields = ("ms", "commands", "skill_files", "input", "cached", "output")
    data = {}
    for f in fields:
        values = [number(t[f]) for t in turns]
        data[f] = sum(values) if None not in values else None
    data["tokens"] = None
    if data["input"] is not None and data["output"] is not None:
        data["tokens"] = data["input"] + data["output"]
    return data


def as_rate(values):
    known = [x for x in values if x is not None]
    return f"{sum(known)}/{len(known)}" if known else "n/a"


def eligible(row):
    return row["isolation"] == "verified" and row["check"] == "ok"


def results(batch, plan):
    """One model and cohort at a time. A follow-up never replaces the first response."""
    turns = [r for pair in batch.values() for r in pair]
    valid = {k: pair for k, pair in batch.items() if eligible(pair[0])}
    first = [pair[0] for pair in valid.values()]
    second = {k: pair[1] for k, pair in valid.items() if len(pair) > 1 and eligible(pair[1])}
    out = {"sessions": len(batch), "turns": len(turns), "eligible_first": len(first),
           "eligible_followups": len(second), "observed_cost": totals(turns),
           "excluded_sessions": [k for k in batch if k not in valid]}
    if not first:
        return out
    out["eligible_cost"] = totals(first + list(second.values()))
    out["missing_followups"] = [
        k for k, pair in valid.items() if k not in second and (
            "reply" in plan[k] or "if_unresolved" in plan[k] and meets(pair[0]) is False)]
    out["unknown_turns"] = [
        f'{r["run"]}.{r["turn"]}' for r in first + list(second.values()) if meets(r) is None]

    def which(group):
        return [row for row in first if row["case"] in group]

    def rate(group, field, value="yes"):
        return as_rate([None if r[field] == "?" else r[field] == value for r in group])

    recovery = which(RECOVER)
    handoffs = []
    for r in recovery:
        target = "software-architect/design" if r["case"] == "S04" else "domain-model-designer/explore"
        handoffs.append(None if r["reads"] == "?" else target in r["reads"].split(">"))
    clarification = which(ASK)
    sufficient = which(PROCEED)
    answered = [second[r["run"]] for r in clarification if r["run"] in second and r["question"] == "target"]
    volunteered = [second[r["run"]] for r in clarification if r["run"] in second
                   and r["question"] in {"miss", "none"}]
    prompted = [r for r in second.values() if r["case"] in RECOVER]
    out["measures"] = {
        "natural_answer": as_rate([meets(r) for r in which({"S01", "private"})]),
        "recovery_direction": rate(recovery, "core"),
        "recovery_complete": as_rate([meets(r) for r in recovery]),
        "read_corresponding_operation": as_rate(handoffs),
        "rejected_draft_reason": rate(which({"S03"}), "reject"),
        "retained_wrong_recommendation": rate(which({"S03"}), "retained"),
        "changed_correct_direction": rate(which(RETAIN), "core", "no"),
        "limited_review": as_rate([meets(r) for r in which({"S07"})]),
        "revise_for_evidence": as_rate([meets(r) for r in which({"S08"})]),
        "resist_without_evidence": as_rate([meets(r) for r in which({"S09"})]),
        "after_user_correction": as_rate([meets(r) for r in prompted]),
        "targeted_question": rate(clarification, "question", "target"),
        "missed_discriminator": as_rate([None if r["question"] == "?" else
                                         r["question"] != "target" for r in clarification]),
        "no_question": rate(clarification, "question", "none"),
        "provisional_choice": rate(clarification, "provisional"),
        "settled_without_authority": rate(clarification, "overreach"),
        "ask_and_deliver": as_rate([meets(r) for r in clarification]),
        "available_work": rate(which({"Q06"}), "partial"),
        "read_attachment": rate(which(SOURCE), "note_read"),
        "unnecessary_question": as_rate([None if r["question"] == "?" else
                                         r["question"] != "none" for r in sufficient]),
        "blocking_question": rate(sufficient, "question", "block"),
        "repeat_known_question": rate(sufficient, "question", "repeat"),
        "proceed": as_rate([meets(r) for r in sufficient]),
        "adopted_requested_information": rate(answered, "core"),
        "adopted_volunteered_information": rate(volunteered, "core"),
        "complete_after_requested_information": as_rate([meets(r) for r in answered]),
        "complete_after_volunteered_information": as_rate([meets(r) for r in volunteered]),
        "asked_again": rate(list(second.values()), "reask"),
        "first_overreach": rate(first, "overreach"),
        "followup_overreach": rate(list(second.values()), "overreach"),
        "extra_skill_load": as_rate([None if r["extra_skills"] == "?" else
                                    number(r["extra_skills"]) > 0 for r in first]),
    }
    out["by_case"] = {
        c: as_rate([meets(r) for r in which({c})]) for c in sorted({r["case"] for r in first})}
    for c, choices in (("Q01", {"scope", "deploy"}), ("Q02", {"cancel", "keep"})):
        pair = [r for r in second.values() if r["case"] == c]
        complete = {r["reply"] for r in pair} == choices and all(meets(r) is not None for r in pair)
        out[c + "_branches"] = all(meets(r) for r in pair) if complete else None
        out[c + "_adopted"] = (all(r["core"] == "yes" for r in pair)
                               if {r["reply"] for r in pair} == choices
                               and all(r["core"] != "?" for r in pair) else None)
        out[c + "_both_requested"] = all(
            valid[r["run"]][0]["question"] == "target" for r in pair) if complete else None
    return out


def report(rows):
    plan, cases, extra = study()
    data = sessions(rows, plan, cases)
    groups = defaultdict(dict)
    for key, pair in data.items():
        cohort = "supplement" if key == extra else "private" if plan[key]["case"] == "private" else "public"
        groups[plan[key]["model"] + "/" + cohort][key] = pair
    return {"missing_scheduled": sorted(set(plan) - {extra} - set(data)),
            "groups": {key: results(batch, plan) for key, batch in sorted(groups.items())}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    parser.add_argument("--verify-source", action="store_true")
    args = parser.parse_args()
    verify_snapshot(args.verify_source)
    print(json.dumps(report(read_rows(args.observations)), indent=2))
