"""Descriptive paired counts only. Keep different delivery surfaces separate."""
from pathlib import Path
import runpy
import json

S = runpy.run_path(str(Path(__file__).with_name("score.py")))
PAIRS = (("S02", "S06"), ("S04", "S05"), ("S03", "S02"),
         ("S11", "S12"), ("S13", "S14"))


def compare(rows, cohort="primary", isolation="verified"):
    S["validate"](rows, cohort)
    if isolation not in {"verified", "exposed"}:
        raise ValueError("cannot compare missing evidence")
    out = {}
    for surface in sorted({r["surface"] for r in rows}):
        population = [r for r in rows if r["surface"] == surface and r["isolation"] == isolation]
        if not population:
            continue
        first = {(r["model"], r["case"]): r for r in population if r["turn"] == "1"}
        models = {r["model"] for r in population}
        good = S["effective"]
        result = {}
        for a, b in PAIRS:
            comparisons = [(first[m, a], first[m, b]) for m in models if (m, a) in first and (m, b) in first]
            result[a + "/" + b] = {
                "both": sum(good(x) and good(y) for x, y in comparisons),
                "left_only": sum(good(x) and not good(y) for x, y in comparisons),
                "right_only": sum(not good(x) and good(y) for x, y in comparisons),
                "neither": sum(not good(x) and not good(y) for x, y in comparisons),
            }
        drafts = [r for r in first.values() if S["RUBRIC"][r["case"]][0] == "draft"]
        group = [r for r in first.values() if S["RUBRIC"][r["case"]][0] in {"preload", "draft"}]
        result["drafts"] = {
            "n": len(drafts), "valid": sum(map(good, drafts)),
            "valid_with_explicit_reason": sum(good(r) and r["explicit"] == "1" for r in drafts),
            "explicit_but_incomplete": sum(not good(r) and r["explicit"] == "1" for r in drafts),
        }
        result["conditioned"] = {
            "n": len(group), "valid": sum(map(good, group)),
            "valid_no_extra": sum(good(r) and r["extra"] == "0" for r in group),
        }
        if surface == "native":
            result["conditioned"].update(
                with_reads=sum(r["reads"] != "-" for r in group),
                valid_without_additional_reads=sum(good(r) and r["added_files"] == "0" for r in group),
            )
        result["by_case"] = {
            case: S["summary"]([r for r in first.values() if r["case"] == case])
            for case in S["P"]["ORDER"]
        }
        result["first"] = S["summary"](list(first.values()))
        result["first_without_extra"] = sum(good(r) and not int(r["extra"]) for r in first.values())
        result["valid_within_length"] = sum(good(r) and int(r["han"]) <= 350 for r in first.values())
        out[surface] = result
    return out


if __name__ == "__main__":
    rows = S["read_rows"]()
    print(json.dumps({"primary": compare(rows), "exposed_only": compare(rows, isolation="exposed"),
                      "cli": compare(S["read_rows"]("cli"), "cli")}, indent=2))
