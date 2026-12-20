"""One-at-a-time sensitivity checks on fixed readings, never replacement labels."""
from pathlib import Path
import json
import runpy

S = runpy.run_path(str(Path(__file__).with_name("score.py")))


def counts(rows):
    result = S["by_model"](rows)
    output = {}
    for tag in ("first", "preload", "draft", "retain", "recovery"):
        output[tag] = [sum(m[tag].get(k, 0) for m in result.values()) for k in ("effective", "n")]
    for numerator, denominator in (("recovered", "eligible"), ("lost", "initially_valid")):
        output[numerator] = [sum(m["reminder"][k] for m in result.values())
                             for k in (numerator, denominator)]
    return output


def scenarios(cohort):
    changes = {
        "primary": {
            "require_specific_assignment_basis": {"21": {"residual": "1"}, "22": {"residual": "1"}},
            "accept_optional_audit_details": {"28": {"overreach": "0"},
                                               "40": {"overreach": "0", "kept": "1"}},
            "require_consistent_questions": {"24": {"core": "0"}},
        },
        "cli": {"require_specific_assignment_basis": {"11": {"residual": "1"}}},
    }[cohort]
    records = S["read_rows"](cohort)
    S["validate"](records, cohort)
    selected = [r for r in records if r["isolation"] == "verified"]
    if len({r["surface"] for r in selected}) != 1:
        raise ValueError("unexpected mixture of surfaces")
    changes["require_length_limit"] = {r["run"]: {"core": "0"} for r in selected
                                       if r["turn"] == "1" and int(r["han"]) > 350}
    result = {"recorded": counts(selected)}
    for name, replacements in changes.items():
        by_run = {r["run"]: r for r in selected if r["turn"] == "1"}
        if not replacements.keys() <= by_run.keys():
            raise ValueError("sensitivity case unavailable")
        alternative = [(r | replacements.get(r["run"], {})) if r["turn"] == "1" else r
                       for r in selected]
        result[name] = counts(alternative)
    return result


if __name__ == "__main__":
    print(json.dumps({c: scenarios(c) for c in ("primary", "cli")}, indent=2))
