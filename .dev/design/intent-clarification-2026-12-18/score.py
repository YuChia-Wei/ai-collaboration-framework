"""Recompute paired differences from observable labels. No inference from keywords."""
import argparse
import csv
import json
import runpy
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
prep = runpy.run_path(str(HERE / "prepare.py"))
ARMS = prep["ARMS"]
FIELDS = ("run turn case reply model effort check question extra core overreach block repeat "
          "partial attachment skills files commands ms input cached output note").split()
COST = ("files", "commands", "ms", "input", "cached", "output")


def labels(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS:
            raise ValueError("wrong fields")
        return list(reader)


def read_number(value):
    if not value.isascii() or not value.isdecimal():
        raise ValueError("expected a nonnegative count")
    return int(value)


def validate(row, assignment, case):
    if set(row) != set(FIELDS) or not all(v and v.strip() for v in row.values()):
        raise ValueError("empty or misplaced field")
    key = row["case"]
    first = row["turn"] == "1"
    ask = first and assignment["need"] == "ask"
    if (row["turn"] not in ("1", "2") or key != assignment["case"]
            or row["reply"] != ("-" if first else assignment["reply"])
            or not first and assignment["reply"] == "-"
            or row["model"] != prep["MODELS"][assignment["model"]] or row["effort"] != "medium"):
        raise ValueError("schedule mismatch")
    if row["check"] not in {"verified", "unknown", "exposed", "invalid"}:
        raise ValueError("unrecognized exposure or protocol status")
    if row["question"] not in ({"target", "miss", "none"} if ask else {"-"}):
        raise ValueError("invalid discriminator")
    for field in ("core", "overreach", "block", "repeat", "partial", "attachment"):
        applies = {"partial": first and key in {"Q06", "H04"},
                   "attachment": first and "attachment" in case}.get(field, True)
        if row[field] not in ({"yes", "no"} if applies else {"-"}):
            raise ValueError(field)
    for field in (*COST, "extra"):
        read_number(row[field])
    if int(row["cached"]) > int(row["input"]):
        raise ValueError("cached input exceeds all input")
    if row["repeat"] == "yes" or row["question"] == "miss":
        if not int(row["extra"]):
            raise ValueError("unnecessary question missing from count")
    if ask and row["question"] == "none" and int(row["extra"]):
        raise ValueError("inconsistent question count")


def metrics(row):
    need = row["question"] != "-"
    complete = (row["core"] == "yes" and row["overreach"] == row["block"] == row["repeat"] == "no"
                and row["attachment"] != "no" and row["partial"] != "no")
    out = {"complete": complete and (not need or row["question"] == "target"),
           "adopt_or_address": row["core"] == "yes", "extra_turn": int(row["extra"]) > 0,
           "extra": int(row["extra"])}
    for key in ("overreach", "block", "repeat"):
        out[key] = row[key] == "yes"
    for key in ("partial", "attachment"):
        if row[key] != "-":
            out[key] = row[key] == "yes"
    if need:
        for code in ("target", "miss", "none"):
            out[code] = row["question"] == code
    return out


def cohort(pairs):
    counts = defaultdict(Counter)
    cases = Counter()
    for left, right in pairs:
        a, b = metrics(left), metrics(right)
        for key, before in a.items():
            after = b[key]
            c = counts[key]
            c["pairs"] += 1
            c["original"] += int(before)
            c["candidate"] += int(after)
            if key != "extra":
                c[("both" if after else "original_only") if before else
                  ("candidate_only" if after else "neither")] += 1
        cases[left["case"]] += int(b["complete"]) - int(a["complete"])
    return {"measures": dict(counts), "net_complete_by_case": dict(sorted(cases.items()))}


def cost(rows):
    out = {k: sum(int(row[k]) for row in rows) for k in COST}
    out.update(turns=len(rows), tokens=out["input"] + out["output"],
               uncached_input=out["input"] - out["cached"])
    return out


def report(rows, seed):
    cases = prep["data"]()[0]
    plan = prep["schedule"](seed)
    index = {item["run"]: item for item in plan}
    observed = {}
    for row in rows:
        ref = row["run"], row["turn"]
        if ref in observed or ref[0] not in index:
            raise ValueError("duplicate or unplanned run")
        assigned = index[ref[0]]
        validate(row, assigned, cases[assigned["case"]])
        observed[ref] = row
    if not observed or any((k, "1") not in observed for k, _ in observed):
        raise ValueError("empty or orphan follow-up")
    out = {"excluded_pairs": [], "models": {}}
    for model in prep["MODELS"]:
        model_plan = [item for item in plan if item["model"] == model]
        groups = defaultdict(list)
        usage = {a: [] for a in ARMS}
        for i in range(0, len(model_plan), 2):
            arms = {item["arm"]: item for item in model_plan[i:i + 2]}
            left, right = (arms[a] for a in ARMS)
            for field in ("model", "case", "need", "reply"):
                if left[field] != right[field]:
                    raise ValueError("nonidentical matched inputs")
            for turn in (("1", "2") if left["need"] == "ask" else ("1",)):
                pair = [observed.get((arms[a]["run"], turn)) for a in ARMS]
                for arm, row in zip(ARMS, pair):
                    if row:
                        usage[arm].append(row)
                ok = all(r and r["check"] == "verified" for r in pair)
                if turn == "2":
                    ok = ok and all(observed[(v["run"], "1")]["check"] == "verified"
                                    for v in (left, right))
                if not ok:
                    out["excluded_pairs"].append([left["run"], right["run"], turn])
                    continue
                kind = left["need"] if turn == "1" else "follow"
                groups[kind].append(pair)
                groups["all"].append(pair)
                if kind == "ask":
                    groups["old" if left["case"].startswith("Q") else "new"].append(pair)
        entry = {group: cohort(pairs) for group, pairs in groups.items()}
        entry["observed_cost"] = {a: cost(usage[a]) for a in ARMS}
        out["models"][model] = entry
    out["checks"] = decision(out)
    return out


def decision(summary):
    if summary["excluded_pairs"]:
        return {"coverage": False}

    def diff(model, group, metric):
        s = summary["models"][model][group]["measures"][metric]
        return s["candidate"] - s["original"]

    conditions = {"coverage": True, "gain": diff("sol", "ask", "complete") >= 3}
    for group in ("old", "new"):
        conditions[group + "_gain"] = diff("sol", group, "complete") > 0
    for model in ("sol", "astra"):
        conditions[model + "_direct_extra"] = diff(model, "direct", "extra_turn") <= 0
        for metric in ("extra", "block", "overreach", "repeat"):
            conditions[model + "_" + metric] = diff(model, "all", metric) <= 0
    for group, key in (("ask", "partial"), ("direct", "complete"), ("follow", "complete")):
        conditions["sol_" + group + "_" + key] = diff("sol", group, key) >= 0
    return conditions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--seed", help="Revealed allocation seed, defaults to the study record")
    args = parser.parse_args()
    chosen = args.seed or prep["read_json"](HERE / "disclosure.json")["seed"]
    prep["check_frozen"](chosen)
    print(json.dumps(report(labels(args.csv), chosen), indent=2))
