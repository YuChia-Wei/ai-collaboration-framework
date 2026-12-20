"""Post-run sensitivity, not a new independent sample or adoption test."""
import csv
import json
import runpy
from pathlib import Path


def recount(root):
    score = runpy.run_path(str(root / "score.py"))
    prep = score["prep"]
    order = prep["schedule"](json.loads((root / "disclosure.json").read_text("utf-8"))["seed"])
    by_id = {x["run"]: x for x in order}
    rows = list(csv.DictReader((root / "observations.csv").read_text("utf-8").splitlines()))
    for row in rows:
        if row["case"] != by_id[row["run"]]["case"] or row["check"] != "verified":
            raise ValueError("unmatched historical record")
    counts = {}
    for arm in score["ARMS"]:
        for model in ("sol", "astra"):
            first = [r for r in rows if r["turn"] == "1" and r["question"] != "-"
                     and by_id[r["run"]]["arm"] == arm and by_id[r["run"]]["model"] == model]
            narrowed = [r for r in first if r["case"] not in {"Q01", "Q02", "Q03", "Q04", "Q05"}]
            def ratio(group):
                return [sum(score["metrics"](r)["complete"] for r in group), len(group)]
            counts[model + "/" + arm] = [ratio(first), ratio(narrowed)]
    return counts


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    for study in (here.parent / "intent-clarification-2026-12-18", here):
        print(study.name, json.dumps(recount(study)))
