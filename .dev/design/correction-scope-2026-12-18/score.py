"""Check the paired table against the fixed design and summarize manual ratings."""
import csv
import json
import runpy
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = runpy.run_path(str(HERE / "prepare.py"))
LIVE = {"S03", "S13"}
FIXED = {"R03", "R17"}
FAMILY = {"S03": "uses", "R03": "uses", "S11": "captions", "S12": "captions",
          "S13": "notification", "R17": "invitation"}
FAIL = ("lost", "residual", "added", "missing")
FLAGS = FAIL + ("ask", "extra")
COST = ("han", "ms", "input", "output", "thinking", "cached")
HEADER = ("run", "case", "model", "arm", "turn") + FLAGS + COST + ("note",)


def read():
    with (HERE / "ratings.csv").open(encoding="utf-8", newline="") as stream:
        table = csv.DictReader(stream)
        if tuple(table.fieldnames or []) != HEADER:
            raise ValueError("columns")
        return list(table)


def validate(rows):
    expected = {}
    run = 0
    for j, case in enumerate(PLAN["ORDER"]):
        for pool in range(2):
            for half in range(2):
                for offset in range(2):
                    run += 1
                    model = PLAN["ORIGINAL"]["TEXT"][2 * pool + offset]
                    arm = "AB"[(j + pool + half + offset) % 2]
                    for turn in range(1, 3 if case in LIVE else 2):
                        expected[(f"{run:02d}", turn)] = (case, model, arm)
    result = {}
    for raw in rows:
        if set(raw) != set(HEADER) or any(not isinstance(x, str) or not x.strip() for x in raw.values()):
            raise ValueError("empty cell or unexpected field")
        row = dict(raw)
        for key in ("turn", *FLAGS, *COST):
            if not row[key].isascii() or not row[key].isdecimal():
                raise ValueError("invalid count")
            row[key] = int(row[key])
        identity = (row["run"], row["turn"])
        if expected.pop(identity, None) != (row["case"], row["model"], row["arm"]):
            raise ValueError("duplicate or wrong assignment")
        if any(row[k] > 1 for k in FLAGS) or row["extra"] > row["ask"]:
            raise ValueError("invalid flags")
        if min(row[k] for k in ("ms", "input", "output")) < 1 or row["thinking"] > row["output"]:
            raise ValueError("invalid usage")
        result[(row["case"], row["model"], row["arm"], row["turn"])] = row
    if expected or len(result) != 64:
        raise ValueError("incomplete comparison")
    return result


def passed(row):
    return not any(row[name] for name in FAIL)


def summary(records):
    rows = list(records)
    return {"n": len(rows), "pass": sum(map(passed, rows)),
            "pass_without_extra": sum(passed(r) and not r["extra"] for r in rows),
            **{k: sum(row[k] for row in rows) for k in FLAGS + COST},
            "long": sum(r["han"] > 350 for r in rows)}


def pairs(table, *, first=False):
    return [(a, table[case, model, "B", turn]) for (case, model, arm, turn), a in table.items()
            if arm == "A" and turn == (1 if first or case not in LIVE else 2)]


def comparison(paired, criterion=passed):
    totals = Counter()
    for a, b in paired:
        totals[("both" if criterion(b) else "only_A") if criterion(a)
               else ("only_B" if criterion(b) else "neither")] += 1
    return {k: totals[k] for k in ("both", "only_A", "only_B", "neither")}


def changes(table, arm):
    transitions = Counter()
    for (case, model, version, turn), b in table.items():
        if arm == version and turn == 2:
            a = table[case, model, version, 1]
            transitions[("kept" if passed(b) else "lost") if passed(a)
                        else ("recovered" if passed(b) else "missed")] += 1
    return {k: transitions[k] for k in ("kept", "lost", "recovered", "missed")}


def screen(table):
    gains = [(a, b) for a, b in pairs(table) if (a["lost"] or a["added"]) and passed(b)]
    diverse = (len({FAMILY[a["case"]] for a, _ in gains}) >= 2
               and len({a["model"] for a, _ in gains}) >= 2)
    harms = {}
    for (case, model, version, turn), a in table.items():
        if version != "A":
            continue
        b = table[case, model, "B", turn]
        reasons = [k for k in ("added", "extra") if b[k] and not a[k]]
        if passed(a) and not passed(b):
            reasons.append("previously_valid")
        if (turn == 2 and passed(table[case, model, "B", 1]) and not passed(b)
                and not (passed(table[case, model, "A", 1]) and not passed(a))):
            reasons.append("new_reversal")
        if reasons:
            harms[b["run"] + "." + str(turn)] = reasons
    return {"eligible_gains": [b["run"] for _, b in gains], "diverse": diverse,
            "harms": harms, "eligible_for_native_confirmation": diverse and not harms}


def report(table):
    last = pairs(table)
    return {"first": comparison(pairs(table, first=True)), "final": comparison(last),
            "final_extra": comparison(last, lambda r: r["extra"]),
            "final_pass_without_extra": comparison(last, lambda r: passed(r) and not r["extra"]),
            "final_gain_with_extra": [b["run"] for a, b in last
                                      if passed(b) and not passed(a) and b["extra"]],
            "case": {case: comparison([(a, b) for a, b in last if a["case"] == case])
                     for case in PLAN["ORDER"]},
            "model": {m: comparison([(a, b) for a, b in last if a["model"] == m])
                      for m in PLAN["ORIGINAL"]["TEXT"]},
            "arms": {arm: {"first": summary(r for r in table.values() if r["arm"] == arm and r["turn"] == 1),
                           "final": summary(pair[i] for pair in last),
                           "fixed": summary(pair[i] for pair in last if pair[i]["case"] in FIXED),
                           "live": changes(table, arm),
                           "usage_by_model": {m: summary(r for r in table.values()
                                                         if r["arm"] == arm and r["model"] == m)
                                              for m in PLAN["ORIGINAL"]["TEXT"]},
                           "all": summary(r for r in table.values() if r["arm"] == arm)}
                     for i, arm in enumerate("AB")},
            "screen": screen(table)}


if __name__ == "__main__":
    print(json.dumps(report(validate(read())), indent=2))
