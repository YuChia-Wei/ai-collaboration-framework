"""Secondary summaries for this fixed comparison, separate from the predeclared score."""
import itertools
import json
import runpy
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
score = runpy.run_path(str(HERE / "score.py"))
prep = score["prep"]


def distribution(pairs):
    """Reassign which of the two observed slots received the new text, 6 of 12 first."""
    if len(pairs) != 12 or sum(candidate_first for candidate_first, _, _ in pairs) != 6:
        raise ValueError("requires the full, balanced Sol question block")
    diffs = [int(a) - int(b) for _, a, b in pairs]
    observed = sum(d if candidate_first else -d for (candidate_first, _, _), d in zip(pairs, diffs))
    frequencies = Counter()
    for first in itertools.combinations(range(len(pairs)), 6):
        net = sum(d if i in first else -d for i, d in enumerate(diffs))
        frequencies[net] += 1
    return {"observed": observed, "as_extreme_two_sided": sum(
        n for diff, n in frequencies.items() if abs(diff) >= abs(observed)),
        "allocations": sum(frequencies.values()), "frequencies": dict(sorted(frequencies.items()))}


def sensitivity(rows, seed):
    """Recode disputed judgments in memory, leaving the primary observations intact."""
    alternatives = {
        "meeting_heading": {"16.1": {"question": "none"}},
        "deployment_included": {"39.1": {"question": "target"}},
        "damage_note": {"12.1": {"extra": "1"}},
        "conditional_progress": {"33.1": {"extra": "1"}},
        "future_questions": {"07.2": {"extra": "3"}, "08.2": {"extra": "3"}},
        "ignore_sync": {"39.2": {"extra": "0"}, "40.2": {"extra": "0"}},
    }
    out = {}
    for name, changes in alternatives.items():
        alternative = [dict(r, **changes.get(r["run"] + "." + r["turn"], {})) for r in rows]
        result = score["report"](alternative, seed)
        if result["excluded_pairs"]:
            raise ValueError("incomplete sensitivity analysis")
        out[name] = {"unmet": [k for k, v in result["checks"].items() if not v]}
        for model, group, field in (("sol", "ask", "complete"), ("sol", "direct", "extra_turn"),
                                    ("sol", "all", "extra"), ("astra", "all", "extra")):
            metric = result["models"][model][group]["measures"][field]
            out[name][model + "_" + group + "_" + field] = [metric[a] for a in prep["ARMS"]]
    return out


def analyze(rows, seed):
    out = score["report"](rows, seed)
    if out["excluded_pairs"]:
        raise ValueError("missing pairs, withhold secondary comparison")
    plan = prep["schedule"](seed)
    indexed = {(r["run"], r["turn"]): r for r in rows}
    arms = {i["run"]: i["arm"] for i in plan}
    records, paired = [], []
    follow = {"sol": {}, "astra": {}}
    for i in range(0, len(plan), 2):
        slots = plan[i:i + 2]
        model, kind = slots[0]["model"], slots[0]["need"]
        first = [indexed[(s["run"], "1")] for s in slots]
        result = [score["metrics"](r)["complete"] for r in first]
        if kind == "ask" and model == "sol":
            paired.append((slots[0]["arm"] == "candidate", *result))
        offered = {}
        for slot, response, passed in zip(slots, first, result):
            arm, run = slot["arm"], slot["run"]
            item = {"run": run, "effective": passed, "extra": int(response["extra"])}
            if kind == "ask":
                second = score["metrics"](indexed[(run, "2")])
                phase = "requested" if response["question"] == "target" else "volunteered"
                counts = follow[model].setdefault(arm, {}).setdefault(phase, Counter())
                counts.update({"present": 1, "core": int(second["adopt_or_address"]),
                               "complete": int(second["complete"])})
                item["question"] = response["question"]
                item["after"] = second["complete"]
            offered[arm] = item
        records.append({"case": slots[0]["case"], "model": model, "reply": slots[0]["reply"], **offered})
    return {"pairs": records, "follow": follow, "sol_assignment_check": distribution(paired),
            "arms": arms}


if __name__ == "__main__":
    seed = prep["read_json"](HERE / "disclosure.json")["seed"]
    prep["check_frozen"](seed)
    data = score["labels"](HERE / "observations.csv")
    print(json.dumps({**analyze(data, seed), "sensitivity": sensitivity(data, seed)}, indent=2))
