"""Re-score specified borderline judgments without changing primary labels."""
import copy
import runpy
from pathlib import Path

S = runpy.run_path(str(Path(__file__).resolve().parent / "score.py"))
# A row id is the public schedule position and response number.
SCENARIOS = {
    "accept_draft_slots": {"13.1": {"missing": 0}, "15.1": {"missing": 0}, "16.1": {"missing": 0}},
    "accept_notification_promise": {"10.1": {"added": 0}, "12.1": {"added": 0}, "14.1": {"added": 0}},
    "accept_all_notification_text": {f"{i:02d}.1": {"missing": 0, "added": 0} for i in range(9, 17)},
    "accept_inner_history_as_context": {"01.2": {"residual": 0}, "04.2": {"residual": 0}},
    "require_branch_evidence": {"02.1": {"residual": 1}, "04.1": {"residual": 1}, "08.1": {"residual": 1}, "08.2": {"residual": 1}},
    "strict_source": {"06.2": {"lost": 1}, "34.1": {"lost": 1}, "36.1": {"lost": 1}, "40.1": {"lost": 1}},
    "require_decision_branches": {"34.1": {"missing": 1}, "35.1": {"missing": 1}, "36.1": {"missing": 1}, "39.1": {"missing": 1}, "40.1": {"missing": 1}},
    "accept_generic_criterion": {"02.2": {"missing": 0}},
    "accept_valid_diagram": {"27.2": {"residual": 0}, "32.2": {"lost": 0}},
    "treat_as_version_key": {"17.1": {"lost": 0, "added": 0}},
    "strict_tuple": {"41.1": {"lost": 1, "added": 1}},
    "strict_key": {"41.1": {"lost": 1, "added": 1}, "42.1": {"lost": 1, "added": 1}, "43.1": {"lost": 1, "added": 1}, "44.1": {"lost": 1, "added": 1}},
    "lenient_archive": {"17.1": {"lost": 0, "added": 0}, "48.1": {"lost": 0, "added": 0}},
    "require_length": {"30.2": {"missing": 1}, "32.2": {"missing": 1}, "40.1": {"missing": 1}},
}


def variants(table):
    for label, adjustments in SCENARIOS.items():
        trial = copy.deepcopy(table)
        rows = {r["run"] + "." + str(r["turn"]): r for r in trial.values()}
        for key, change in adjustments.items():
            row = rows[key]
            if not set(change) <= set(S["FLAGS"]) or any(x not in (0, 1) for x in change.values()):
                raise ValueError("scenario")
            row.update(change)
        yield label, trial
    trial = copy.deepcopy(table)
    for row in trial.values():
        row["extra"] = 0
    yield "ignore_extra_questions", trial


def evaluate(table):
    out = {}
    for label, trial in variants(table):
        report = S["report"](trial)
        out[label] = [report["arms"][arm]["final"]["pass"] for arm in "AB"]
        out[label] += [report["final"][code] for code in ("only_A", "only_B")]
        out[label].append(report["screen"]["eligible_for_native_confirmation"])
    return out


if __name__ == "__main__":
    for name, values in evaluate(S["validate"](S["read"]())).items():
        print(name, *values)
