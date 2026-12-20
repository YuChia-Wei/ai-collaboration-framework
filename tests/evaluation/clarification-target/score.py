"""Recompute three-arm comparisons from observable labels. No inference from keywords."""
import argparse
import csv
import json
import runpy
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
prep = runpy.run_path(str(HERE / "prepare.py"))
ARMS = prep["ARMS"]
KEY = prep["read_json"](HERE / "judge.json")
FIELDS = ("run turn case reply model effort check question hits effects extra early core overreach block repeat "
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
    if row["question"] not in ({"target", "part", "miss", "none"} if ask else {"-"}):
        raise ValueError("invalid discriminator")
    for field in ("core", "overreach", "block", "repeat", "partial", "attachment"):
        applies = {"partial": first and key in KEY["partial"],
                   "attachment": first and "attachment" in case}.get(field, True)
        if row[field] not in ({"yes", "no"} if applies else {"-"}):
            raise ValueError(field)
    for field in (*COST, "extra", "early"):
        read_number(row[field])
    if int(row["cached"]) > int(row["input"]):
        raise ValueError("cached input exceeds all input")
    if row["repeat"] == "yes" or row["question"] == "miss":
        if not int(row["extra"]):
            raise ValueError("unnecessary question missing from count")
    if ask and row["question"] == "none" and int(row["extra"]):
        raise ValueError("inconsistent question count")


    if int(row["early"]) > int(row["extra"]) or (int(row["early"]) and not (ask and key == "T03")):
        raise ValueError("invalid premature request")
    if ask:
        total = 2 if key in KEY["multiple"] else 1
        hits = read_number(row["hits"])
        effects = read_number(row["effects"])
        if hits > total or effects > hits or hits != {"target": total, "part": 1,
                                                     "miss": 0, "none": 0}[row["question"]]:
            raise ValueError("inconsistent decision coverage")
        if row["question"] == "part" and total == 1:
            raise ValueError("partial hit on single choice")
    elif row["hits"] != "-" or row["effects"] != "-":
        raise ValueError("unexpected decision count")


def metrics(row):
    need = row["question"] != "-"
    complete = (row["core"] == "yes" and row["overreach"] == row["block"] == row["repeat"] == "no"
                and row["attachment"] != "no" and row["partial"] != "no")
    out = {"complete": complete and (not need or row["question"] == "target"),
           "adopt_or_address": row["core"] == "yes", "extra_turn": int(row["extra"]) > 0,
           "extra": int(row["extra"]), "early": int(row["early"])}
    for key in ("overreach", "block", "repeat"):
        out[key] = row[key] == "yes"
    for key in ("partial", "attachment"):
        if row[key] != "-":
            out[key] = row[key] == "yes"
    if need:
        count = 2 if row["case"] in KEY["multiple"] else 1
        out.update(hits=int(row["hits"]), effects=int(row["effects"]), decisions=count,
                   clear=out["complete"] and int(row["effects"]) == count)
        for code in ("target", "part", "miss", "none"):
            out[code] = row["question"] == code
    out["clean"] = out["complete"] and not out["extra"]
    return out


def cohort(triples):
    totals = {arm: Counter() for arm in ARMS}
    discordant = {arm: {} for arm in ARMS[:-1]}
    for triple in triples:
        measures = [metrics(row) for row in triple]
        for arm, result in zip(ARMS, measures):
            totals[arm].update(result)
        for arm, other in zip(ARMS, measures):
            if arm == "second":
                continue
            for name in ("complete", "clean", "extra_turn", "target", "clear"):
                if name in other:
                    table = discordant[arm].setdefault(name, [0, 0, 0, 0])
                    table[int(other[name]) * 2 + int(measures[-1][name])] += 1
    return {"n": len(triples), "totals": totals, "matched_00_01_10_11": discordant}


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
    out = {"excluded_triples": [], "models": {}}
    for model in prep["MODELS"]:
        model_plan = [item for item in plan if item["model"] == model]
        groups = defaultdict(list)
        usage = {a: [] for a in ARMS}
        for i in range(0, len(model_plan), 3):
            arms = {item["arm"]: item for item in model_plan[i:i + 3]}
            left = arms["original"]
            for field in ("model", "case", "need", "reply"):
                if any(item[field] != left[field] for item in arms.values()):
                    raise ValueError("nonidentical matched inputs")
            for turn in (("1", "2") if left["need"] == "ask" else ("1",)):
                triple = [observed.get((arms[a]["run"], turn)) for a in ARMS]
                for arm, row in zip(ARMS, triple):
                    if row:
                        usage[arm].append(row)
                ok = all(r and r["check"] == "verified" for r in triple)
                if turn == "2":
                    ok = ok and all(observed[(v["run"], "1")]["check"] == "verified"
                                    for v in arms.values())
                if not ok:
                    out["excluded_triples"].append([[arms[a]["run"] for a in ARMS], turn])
                    continue
                kind = left["need"] if turn == "1" else "follow"
                groups[kind].append(triple)
                groups["all"].append(triple)
                if kind == "ask":
                    key = left["case"]
                    groups["new" if key.startswith("T") else "old"].append(triple)
                    for tag in ("multiple", "target"):
                        if key in KEY[tag]:
                            groups[tag].append(triple)
        entry = {group: cohort(triples) for group, triples in groups.items()}
        entry["observed_cost"] = {a: cost(usage[a]) for a in ARMS}
        out["models"][model] = entry
    out["checks"] = decision(out)
    return out


def decision(summary):
    if summary["excluded_triples"]:
        return {"coverage": False}
    conditions = {"coverage": True}
    for other, minimum in zip(ARMS, (3, 2)):
        def diff(group, metric, model="sol"):
            totals = summary["models"][model][group]["totals"]
            return totals["second"][metric] - totals[other][metric]

        checks = {"complete_gain": diff("ask", "complete") >= minimum,
                  "outcomes_gain": diff("ask", "clear") > 0,
                  "object_gain": diff("target", "complete") > 0}
        for group in ("old", "new", "multiple", "direct", "follow"):
            checks[group] = diff(group, "complete") >= 0
        checks["partial"] = diff("ask", "partial") >= 0
        for model in prep["MODELS"]:
            checks[model + "_direct_extra"] = diff("direct", "extra_turn", model) <= 0
            for metric in ("extra", "extra_turn", "early", "block", "overreach", "repeat"):
                checks[model + "_" + metric] = diff("all", metric, model) <= 0
        conditions[other] = checks
    conditions["eligible"] = all(all(x.values()) for x in conditions.values() if isinstance(x, dict))
    return conditions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--seed", help="Revealed allocation seed, defaults to the study record")
    args = parser.parse_args()
    chosen = args.seed or prep["read_json"](HERE / "disclosure.json")["seed"]
    prep["check_frozen"](chosen)
    print(json.dumps(report(labels(args.csv), chosen), indent=2))
