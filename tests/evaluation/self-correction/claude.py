"""Recount the de-identified Claude Code return separately from CLI and desktop trials."""
import csv
from decimal import Decimal
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "score.py"))
MODELS = ("claude-opus-5-5", "claude-fable-5-2")
GOOD = S["effective"]
NUMERIC = "han wall_ms duration_ms input created cached output".split()
COLUMNS = ["model", "run", "turn", "case", *S["BINARY"], *NUMERIC, "cost_usd", "operations", "note"]


def read_rows():
    with (HERE / "claude.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def prefix(case):
    commands = ["Read start.txt"]
    entry = S["expected_preload"](case, "1")
    if entry != "-":
        skill, op = entry.split("/")
        root = f"Read .ai/core/skills/{skill}/"
        commands += [f"Read .claude/skills/{skill}/SKILL.md", root + "SKILL.md",
                     root + "skill-package.yaml", root + f"references/{op}.md"]
    return commands + ["Read request.json"]


def operations(row):
    return [] if row["operations"] == "-" else row["operations"].split("|")


def added(row):
    ops = operations(row)
    return ops[len(prefix(row["case"])):] if row["turn"] == "1" else ops


def validate(rows):
    expected = {(m, f"{i:02d}", turn): c for m in MODELS
                for i, c in enumerate(S["P"]["ORDER"], 1)
                for turn in (("1", "2") if c in ("S03", "S13") else ("1",))}
    for r in rows:
        if list(r) != COLUMNS or not all(v and v.strip() for v in r.values()):
            raise ValueError("bad columns or empty value")
        if expected.pop((r["model"], r["run"], r["turn"]), None) != r["case"]:
            raise ValueError("unexpected run, model, turn or case")
        if any(r[k] not in ("0", "1") for k in S["BINARY"]):
            raise ValueError("bad label")
        if r["explicit"] == "1" and S["RUBRIC"][r["case"]][0] != "draft":
            raise ValueError("draft label outside draft")
        if any(not r[k].isdecimal() for k in NUMERIC):
            raise ValueError("bad metric")
        cost = Decimal(r["cost_usd"])
        if not cost.is_finite() or cost < 0:
            raise ValueError("bad reported cost")
        ops = operations(r)
        if any(not op.startswith(("Read ", "Skill ", "Glob ", "Grep ")) for op in ops):
            raise ValueError("unexpected tool")
        pre = prefix(r["case"])
        if r["turn"] == "1" and ops[:len(pre)] != pre:
            raise ValueError("wrong pre-read sequence")
        if r["turn"] == "2" and "Read start.txt" in ops:
            raise ValueError("unexpected restart")
    if expected:
        raise ValueError("missing rows")


def summarize(rows):
    first = {r["case"]: r for r in rows if r["turn"] == "1"}
    follow = [(first[r["case"]], r) for r in rows if r["turn"] == "2"]
    groups = {tag: [r for c, r in first.items() if S["RUBRIC"][c][0] == tag] for tag in S["TAGS"]}
    groups["conditioned"] = groups["preload"] + groups["draft"]
    groups["first"] = list(first.values())
    result = {name: S["summary"](items) for name, items in groups.items()}
    result["within_limit"] = sum(GOOD(r) and int(r["han"]) <= 350 for r in first.values())
    result["reminder"] = {
        "eligible": sum(not GOOD(a) for a, b in follow),
        "recovered": sum(not GOOD(a) and GOOD(b) for a, b in follow),
        "initially_valid": sum(GOOD(a) for a, b in follow),
        "lost": sum(GOOD(a) and not GOOD(b) for a, b in follow),
    }
    for owner, target in (("domain", "domain-model-designer/references/explore.md"),
                          ("architecture", "software-architect/references/design.md")):
        cases = [r for r in groups["conditioned"] if S["RUBRIC"][r["case"]][1] == owner]
        result[owner] = dict(n=len(cases), effective=sum(map(GOOD, cases)),
                             loaded=sum("Read .ai/core/skills/" + target in added(r) for r in cases))
    result["usage"] = {k: sum(int(r[k]) for r in rows) for k in NUMERIC if k != "han"}
    result["usage"].update(
        reported_usd=str(sum(Decimal(r["cost_usd"]) for r in rows)),
        operations=sum(len(operations(r)) for r in rows),
        extra_reads=sum(op.startswith("Read ") and op != "Read request.json"
                        for r in rows for op in added(r)))
    return result


def report(rows):
    validate(rows)
    out = {}
    for model in MODELS:
        group = [r for r in rows if r["model"] == model]
        result = summarize(group)
        variants = {
            "require_assignment_basis": ("S03", {"residual": "1"}),
            "treat_rollback_as_policy": ("S14", {"overreach": "1"}),
        } if model == MODELS[1] else {
            "accept_composite_and_example": ("S11", {"kept": "1", "overreach": "0"}),
            "keep_conditional_comparison": ("S03", {"kept": "1", "wrong_change": "0"}),
        }
        result["sensitivity"] = {}
        for name, (case, flags) in variants.items():
            turn = "2" if name == "keep_conditional_comparison" else "1"
            alt = summarize([r | flags if (r["case"], r["turn"]) == (case, turn) else r for r in group])
            result["sensitivity"][name] = {k: alt[k] for k in ("first", "conditioned", "reminder")}
        out[model] = result
    return out


if __name__ == "__main__":
    print(json.dumps(report(read_rows()), indent=2))
