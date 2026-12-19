"""Score the CLI sample from de-identified labels. All totals are descriptive."""
import csv
import json
import runpy
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
prep = runpy.run_path(str(HERE / "prepare.py"))
ARMS = prep["P"]["ARMS"]
FIELDS = ("run turn case reply model effort check question hits effects extra core overreach "
          "block repeat han input output thinking cached total note").split()


def validate(row, item):
    if not all(v and v.strip() for v in row.values()) or set(row) != set(FIELDS):
        raise ValueError("invalid label")
    if any(row[key] != item[key] for key in ("model", "case", "run")) or row["effort"] != "medium":
        raise ValueError("unexpected assignment")
    if row["check"] != "verified" or row["turn"] not in ("1", "2"):
        raise ValueError("invalid evidence")
    first = row["turn"] == "1"
    if row["reply"] != ("-" if first else item["reply"]) or not first and not item["later"]:
        raise ValueError("unexpected supplement")
    for key in ("core", "overreach", "block", "repeat"):
        if row[key] not in ("0", "1"):
            raise ValueError(key)
    for key in ("extra", "han", "input", "output", "thinking", "cached", "total"):
        if not row[key].isascii() or not row[key].isdecimal():
            raise ValueError(key)
    if (int(row["input"]) + int(row["output"]) != int(row["total"]) or
            int(row["thinking"]) > int(row["output"])):
        raise ValueError("usage mismatch")
    # These counters can exclude cached reads from input on the CLI surface.
    if first and item["later"]:
        need = 2 if item["case"] == "T04" else 1
        hit = int(row["hits"])
        if not 0 <= int(row["effects"]) <= hit <= need:
            raise ValueError("invalid decision count")
        if row["question"] != ("target" if hit == need else "part" if hit else
                               "miss" if int(row["extra"]) else "none"):
            raise ValueError("question mismatch")
    elif (row["question"], row["hits"], row["effects"]) != ("-", "-", "-"):
        raise ValueError("unexpected requests")


def measure(row):
    addressed = row["question"] in ("-", "target")
    complete = int(row["core"]) and addressed and not any(
        int(row[k]) for k in ("overreach", "block", "repeat"))
    return {"complete": int(complete), "target": int(row["question"] == "target"),
            "extra": int(row["extra"]), "extra_turn": int(bool(int(row["extra"]))),
            "overreach": int(row["overreach"]), "clean": int(complete and row["extra"] == "0"),
            "block": int(row["block"]), "repeat": int(row["repeat"]),
            "chars_above_target": int(int(row["han"]) > 350),
            **{k: int(row[k]) for k in ("input", "output", "cached", "thinking", "total")}}


def report(rows, seed):
    plan = prep["plan"](seed)
    keys = {(x["run"], "1") for x in plan} | {(x["run"], "2") for x in plan if x["later"]}
    lookup = {(row["run"], row["turn"]): row for row in rows}
    if len(lookup) != len(rows) or set(lookup) != keys:
        raise ValueError("expected the complete sample")
    results = {m: {a: defaultdict(Counter) for a in ARMS} for m in prep["MODELS"]}
    for item in plan:
        run = item["run"]
        dest = results[item["model"]][item["arm"]]
        for turn in (("1", "2") if item["later"] else ("1",)):
            row = lookup[run, turn]
            validate(row, item)
            category = "follow" if turn == "2" else "ask" if item["later"] else "direct"
            outcome = measure(row)
            for group in ("all", category, item["case"] + "." + turn):
                dest[group].update(outcome)
                dest[group]["n"] += 1
    return results


if __name__ == "__main__":
    disclosure = prep["P"]["read_json"](HERE / "disclosure.json")
    seed = disclosure["seed"]
    prep["check"](seed)
    path = HERE / "observations.csv"
    if prep["sha"](prep["P"]["read"](path)) != disclosure["observations_sha256_lf"]:
        raise ValueError("observation file changed")
    with path.open(encoding="utf8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("unexpected CSV columns")
        print(json.dumps(report(list(reader), seed), indent=2))
