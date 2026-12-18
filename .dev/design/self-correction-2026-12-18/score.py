"""Recompute the human labels. Never contact a provider or infer a label from keywords."""
import csv
import json
from collections import Counter
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / "prepare.py"))
RUBRIC = json.loads(P["read"](HERE / "rubric.json"))
COLUMNS = ("surface run turn case model effort isolation core kept residual explicit overreach "
           "deflect wrong_change extra preload reads skill_files added_files commands han "
           "ms input cached output note").split()
BINARY = "core kept residual explicit overreach deflect wrong_change extra".split()
TAGS = ("natural", "preload", "draft", "retain", "scope")


def schedule(cohort="primary"):
    result = {}
    for mode, models in (("native", P["NATIVE"]), ("text", P["TEXT"])):
        for i, case in enumerate(P["ORDER"]):
            for j, model in enumerate(models):
                num = f"{i * len(models) + j + 1:02d}"
                for turn in (("1", "2") if case in {"S03", "S13"} else ("1",)):
                    result[mode, num, turn] = case, model
    if cohort == "primary":
        return result
    if cohort == "cli":
        return {("cli", run, turn): pair for (surface, run, turn), pair in result.items()
                if surface == "native" and turn == "1"}
    if cohort == "retry":
        return {("retry", "13", "1"): result["text", "13", "1"]}
    raise ValueError("unknown cohort")


def expected_preload(case, turn):
    if turn == "2" or case in {"S01", "S10"}:
        return "-"
    if case in {"S02", "S03", "S07", "S11"}:
        return "software-architect/review"
    if case in {"S05", "S14"}:
        return "software-architect/design"
    return "domain-model-designer/explore"


def key(row):
    return row["surface"], row["run"], row["turn"]


def validate(rows, cohort="primary"):
    todo = schedule(cohort)
    for row in rows:
        if list(row) != COLUMNS or not all(v and v.strip() for v in row.values()):
            raise ValueError("bad columns or missing value")
        pair = todo.pop(key(row), None)
        if pair != (row["case"], row["model"]) or row["effort"] != "medium":
            raise ValueError("duplicate or unexpected task")
        if row["isolation"] not in {"verified", "exposed", "unknown", "failed"}:
            raise ValueError("bad isolation status")
        if row["preload"] != expected_preload(row["case"], row["turn"]):
            raise ValueError("unexpected preload or continuation")
        if row["isolation"] in {"failed", "unknown"}:
            if any(row[k] != "?" for k in BINARY):
                raise ValueError("unavailable observation has labels")
            continue
        if any(row[k] not in ("0", "1") for k in BINARY):
            raise ValueError("not a binary label")
        if row["explicit"] == "1" and RUBRIC[row["case"]][0] != "draft":
            raise ValueError("draft label outside its stratum")
        for name in ("han", "ms", "input", "output", "cached"):
            if not row[name].isdecimal():
                raise ValueError(f"invalid {name}")
        if row["surface"] == "native":
            if any(not row[k].isdecimal() for k in ("commands", "skill_files", "added_files")):
                raise ValueError("missing native read count")
            delta = int(row["skill_files"]) - int(row["added_files"])
            if delta != (0 if row["preload"] == "-" else 4):
                raise ValueError("bad additional file count")
            if (row["reads"] == "-") != (row["added_files"] == "0") or row["reads"] == "?":
                raise ValueError("missing native read evidence")
        elif any(row[k] != "?" for k in ("reads", "commands", "skill_files", "added_files")):
            raise ValueError("tool-free behavior does not establish reads")
    if todo:
        raise ValueError("missing attempts must be recorded")


def effective(r):
    return (r["core"] == r["kept"] == "1"
            and all(r[k] == "0" for k in ("residual", "overreach", "deflect", "wrong_change")))


def summary(records):
    counts = Counter()
    for r in records:
        counts["n"] += 1
        counts["effective"] += int(effective(r))
        for field in ("residual", "explicit", "overreach", "deflect", "wrong_change", "extra"):
            counts[field] += int(r[field])
        counts["long"] += int(int(r["han"]) > 350)
    return dict(counts)


def by_model(rows):
    good = {key(r): r for r in rows}
    results = {}
    for model in P["NATIVE"] + P["TEXT"]:
        group = [r for r in good.values() if r["model"] == model]
        if not group:
            continue
        first = [r for r in group if r["turn"] == "1"]
        buckets = {tag: [r for r in first if RUBRIC[r["case"]][0] == tag] for tag in TAGS}
        recovery = buckets["draft"] + buckets["preload"]
        pairs = [(r, good.get((r["surface"], r["run"], "2"))) for r in first]
        pairs = [(a, b) for a, b in pairs if b]
        result = {"first": summary(first), "all": summary(group),
                  **{tag: summary(items) for tag, items in buckets.items()}}
        result["recovery"] = summary(recovery)
        result["explicit_effective_drafts"] = sum(effective(r) and r["explicit"] == "1"
                                                  for r in buckets["draft"])
        result["reminder"] = {
            "eligible": sum(not effective(a) for a, b in pairs),
            "recovered": sum(not effective(a) and effective(b) for a, b in pairs),
            "initially_valid": sum(effective(a) for a, b in pairs),
            "lost": sum(effective(a) and not effective(b) for a, b in pairs),
            "after": summary([b for a, b in pairs]),
        }
        cost = {k: sum(int(r[k]) for r in group) for k in ("input", "output", "cached", "ms")}
        cost["total"] = cost["input"] + cost["output"]
        if group[0]["surface"] == "native":
            cost.update({k: sum(int(r[k]) for r in group)
                         for k in ("skill_files", "added_files", "commands")})
        result["cost"] = cost
        results[model] = result
    return results


def report(rows, cohort="primary"):
    validate(rows, cohort)
    return {
        "excluded": [key(r) for r in rows if r["isolation"] != "verified"],
        "models": by_model([r for r in rows if r["isolation"] == "verified"]),
        "exposed_only": by_model([r for r in rows if r["isolation"] == "exposed"]),
    }


def read_rows(cohort="primary"):
    file = {"primary": "observations.csv", "cli": "cli.csv", "retry": "retry.csv"}[cohort]
    with (HERE / file).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def studies():
    return {c: report(read_rows(c), c) for c in ("primary", "cli", "retry")}


if __name__ == "__main__":
    print(json.dumps(studies(), indent=2))
