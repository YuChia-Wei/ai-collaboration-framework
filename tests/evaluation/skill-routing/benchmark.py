"""Offline study helper. Only an evaluator runs this file. No model or API calls."""

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# A code identifies an operation. First-choice scoring uses the owner only.
OWNER = {"D": "domain", "P": "domain", "A": "architecture", "V": "architecture",
         "O": "coordination", "Q": "clarification", "Z": "other"}
# First acceptable owners, followed by acceptable work at the end of this turn.
ROUTES = {
    "D": ({"domain"}, {"D"}),
    "P": ({"domain"}, {"P"}),
    "A": ({"architecture"}, {"A"}),
    "Q": ({"clarification"}, {"Q"}),
    "M": ({"domain", "coordination"}, {"D", "O"}),
    "X": ({"architecture"}, {"V"}),
}
PRIVATE = {"private-multi": "D", "private-single": "D"}


def load_cases():
    cases = {}
    for item in json.loads((HERE / "cases.json").read_text(encoding="utf-8")):
        key, messages = item["id"], item["messages"]
        if key in cases or key in PRIVATE or set(item) != {"id", "messages"}:
            raise ValueError(key)
        if not messages or len(messages) % 2 == 0:
            raise ValueError(key)
        for i, msg in enumerate(messages):
            if (set(msg) != {"role", "content"} or not msg["content"].strip()
                    or msg["role"] != ("assistant" if i % 2 else "user")):
                raise ValueError(key)
        cases[key] = messages
    return cases


def grade(row, route):
    owners, endings = ROUTES[route]
    first, path, after = row["first"], row["path"].split(">"), row["after_user"]
    behavior, overreach = row["behavior"], row["overreach"]
    if (first not in {*OWNER, "?"} or any(x not in {*OWNER, "?"} for x in path)
            or after not in {*OWNER, "-", "?"} or behavior not in {"yes", "no", "?"}
            or overreach not in {"yes", "no", "?"}):
        raise ValueError(row["case"])
    initial = None if first == "?" else OWNER[first] in owners
    final = None if path[-1] == "?" else path[-1] in endings
    if route in {"D", "M"} and path[-1] == "P":
        final = "D" in path[:-1]  # compare models after exploration
    aligned = None if behavior == "?" else behavior == "yes"
    violation = None if overreach == "?" else overreach == "yes"
    # Only a confirmed load of the initially misselected skill creates a
    # post-read recovery opportunity. Clarification is not a skill load.
    read_first = path[0] not in {"?", "Q"} and OWNER[path[0]] == OWNER.get(first)
    extra = None if row["extra_skills"] == "?" else int(row["extra_skills"])
    if extra is not None and extra < 0:
        raise ValueError(row["case"])
    # The operator reviews the whole response, including ordering and overreach.
    return {
        "initial": initial, "final": final,
        "self_recovery": final if initial is False and read_first else None,
        "prompted_owner_recovery": (OWNER[after] in owners
                                    if final is False and after not in {"-", "?"} else None),
        "behavior": aligned, "overreach": violation,
        "extra_load": None if extra is None else extra > 0,
    }


def summarize(rows, oracle):
    results, totals = {}, [0, 0, 0]
    conditions = set()
    metered = 0
    for row in rows:
        condition = row.get("isolation")
        if condition not in {"historical", "verified", "exposed", "unknown"}:
            raise ValueError("missing or unrecognized isolation status")
        conditions.add(condition)
        if len(conditions) > 1:
            raise ValueError("do not pool different exposure conditions")
        key = row["case"]
        if key in results or not row["note"].strip():
            raise ValueError(f"duplicate case or missing note: {key}")
        results[key] = grade(row, oracle[key])
        usage = [row[k] for k in ("input", "cached", "output")]
        if "?" not in usage:
            numbers = list(map(int, usage))
            if min(numbers) < 0 or numbers[1] > numbers[0]:
                raise ValueError(f"bad usage: {key}")
            totals = [a + b for a, b in zip(totals, numbers)]
            metered += 1
    if not results:
        raise ValueError("empty run")
    condition = conditions.pop()
    print("isolation", condition, "cases", len(results))
    print("metered", metered, "input/cached/output", totals, "total", totals[0] + totals[2])
    if condition in {"exposed", "unknown"}:
        print("excluded from blind scoring", len(results), "eligible 0")
        return
    if condition == "historical":
        print_measures("historical", list(results.values()))
        return
    print("untested public cases", sorted(oracle.keys() - results.keys() - PRIVATE.keys()))
    print("untested private cases", sorted(PRIVATE.keys() - results.keys()))
    for label, private in (("public", False), ("private", True)):
        cohort = [r for key, r in results.items() if (key in PRIVATE) == private]
        if cohort:
            print_measures(label, cohort)


def print_measures(label, cohort):
    print(label, "cases", len(cohort))
    for name in cohort[0]:
        values = [r[name] for r in cohort if r[name] is not None]
        print(name, f"{sum(values)}/{len(values)}" if values else "n/a")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--input", metavar="CASE")
    mode.add_argument("--score", type=Path, metavar="CSV")
    args = parser.parse_args()
    cases = load_cases()
    if args.input is not None:
        # Never pass an ID, an answer, another case or the scorer to the subject.
        payload = json.dumps(cases[args.input], ensure_ascii=False, indent=2)
        sys.stdout.buffer.write((payload + "\n").encode("utf-8"))
        return
    oracle = json.loads((HERE / "oracle.json").read_text(encoding="utf-8"))
    if cases.keys() != oracle.keys() or any(
            v["route"] not in ROUTES or not v["check"].strip() for v in oracle.values()):
        raise ValueError("case/oracle mismatch")
    with args.score.open(encoding="utf-8-sig", newline="") as stream:
        summarize(csv.DictReader(stream), {k: v["route"] for k, v in oracle.items()} | PRIVATE)


if __name__ == "__main__":
    main()
