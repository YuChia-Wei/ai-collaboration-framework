"""Descriptive checks on already labelled answers. No model calls or reclassification."""
import hashlib
import json
import runpy
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
score = runpy.run_path(str(HERE / "score.py"))
prep = score["prep"]
metrics = score["metrics"]


def describe(rows, seed):
    report = score["report"](rows, seed)
    if report["excluded_triples"]:
        raise ValueError("descriptive checks require complete triples")
    index = {(row["run"], row["turn"]): row for row in rows}
    matrix = defaultdict(dict)
    for item in prep["schedule"](seed):
        group = (item["model"], item["arm"])
        key = (item["case"], item["reply"])
        first = index[item["run"], "1"]
        later = index.get((item["run"], "2"))
        matrix[group][key] = (item["run"], metrics(first), metrics(later) if later else None)
    result = {}
    for (model, arm), records in sorted(matrix.items()):
        questions = [(case, pair) for (case, reply), pair in records.items() if reply != "-"]
        grouped = defaultdict(list)
        for case, (_, first, _) in questions:
            grouped[case].append(first["complete"])
        equal = sum(Fraction(sum(v), len(v)) for v in grouped.values()) / len(grouped)
        new_pairs = []
        if model == "sol":
            for j in range(1, 7):
                needed = grouped[f"T{j:02d}"][0]
                direct = records[f"C{j:02d}", "-"][1]
                new_pairs.append(int(needed and direct["clean"]))
        prompt_success = sum(1 for _, (_, first, later) in questions
                             if first["clean"] and later["clean"])
        later_only = sum(1 for _, (_, first, later) in questions
                         if not first["complete"] and later["complete"])
        without_one = {key: sum(sum(v) for name, v in grouped.items() if name != key)
                       for key in grouped}
        detail = {"equal_weight_per_question": str(equal), "ask_and_follow_clean": prompt_success,
                  "completed_only_after_supplement": later_only, "fresh_pairs_both_correct": new_pairs,
                  "ask_n": len(questions), "omit_one_question": without_one}
        detail["ask_runs"] = {case + "." + reply: [run, int(first["complete"]), first["extra"],
                                                     int(later["complete"]), later["extra"]]
                              for (case, reply), (run, first, later) in sorted(records.items()) if later}
        result[model + "/" + arm] = detail
    return result


def sensitivity(rows, seed):
    """Alternative readings, independent of the locked decision. Never update the CSV."""
    def at(key, **changes):
        return {k: changes for k in key.split()}

    scenarios = {
        "header": at("11.1 11.2 12.1 12.2", extra="0") | at("14.2 19.1", overreach="no"),
        "owner": at("61.1 62.1", question="none", hits="0", effects="0"),
        "switch": at("55.1 56.1 57.1", core="no"),
        "passive": at("04.1 05.1 06.1", question="target", hits="1", effects="1"),
        "unavailable": at("72.1 81.1", check="unknown"),
    }
    summary = {}
    for name, changes in scenarios.items():
        modified = [r | changes.get(r["run"] + "." + r["turn"], {}) for r in rows]
        result = score["report"](modified, seed)
        entry = {"eligible": result["checks"].get("eligible"),
                 "excluded": len(result["excluded_triples"])}
        for model, groups in result["models"].items():
            entry[model] = {
                group + "_" + key: [int(groups[group]["totals"][arm][key]) for arm in score["ARMS"]]
                for group, key in (("ask", "complete"), ("all", "extra"), ("direct", "complete"),
                                   ("follow", "complete"), ("all", "overreach"))
            }
        summary[name] = entry
    return summary


if __name__ == "__main__":
    disclosure = prep["read_json"](HERE / "disclosure.json")
    seed = disclosure["seed"]
    prep["check_frozen"](seed)
    path = HERE / "observations.csv"
    if hashlib.sha256(prep["read"](path).encode()).hexdigest() != disclosure["observations_sha256_lf"]:
        raise ValueError("changed observation file")
    labels = score["labels"](path)
    print(json.dumps({"descriptive": describe(labels, seed),
                      "sensitivity": sensitivity(labels, seed)}, indent=2))
