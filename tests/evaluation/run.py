"""Manual offline replay of the published AICF studies. No model or SDK calls."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
# Frozen scripts check one another, including source and protocol digests.
# Keep their original names and relative layout only inside a temporary directory.
STUDIES = {
    "skill-routing": "skill-routing-2026-12-17",
    "intent-recovery": "intent-recovery-2026-12-18",
    "intent-clarification": "intent-clarification-2026-12-18",
    "clarification-target": "clarification-target-2026-12-18",
    "portable-consultations": "portable-consultations",
    "self-correction": "self-correction-2026-12-18",
    "correction-scope": "correction-scope-2026-12-18",
}
PRIOR = {
    "intent-clarification": "intent-recovery",
    "clarification-target": "intent-clarification",
    "self-correction": "portable-consultations",
    "correction-scope": "self-correction",
}
SCORES = {
    "skill-routing": (
        "benchmark.py --score historical.csv",
        "benchmark.py --score observed.csv",
        "benchmark.py --score retest.csv",
    ),
    "intent-recovery": (
        "score.py --verify-source exposed.csv",
        "score.py --verify-source verified.csv",
    ),
    "intent-clarification": (
        "score.py observations.csv",
        "secondary.py",
    ),
    "clarification-target": (
        "score.py observations.csv",
        "secondary.py",
        "agy/score.py",
        "recount.py",
    ),
    "self-correction": (
        "score.py",
        "pairs.py",
        "claude.py",
        "sensitivity.py",
    ),
    "correction-scope": (
        "score.py",
        "sensitivity.py",
    ),
}
SUITES = (*STUDIES, "engineering-feedback", "web-ui")
PYTHON = (sys.executable, "-I", "-B")


def stage(study, base):
    """Reconstruct the study's local files without changing the originals."""
    dest = base / ".dev/design" / STUDIES[study]
    if dest.exists():
        return dest
    if study in PRIOR:
        stage(PRIOR[study], base)
    for path in (ROOT / study).rglob("*"):
        if not path.is_file() or path.suffix not in (".py", ".txt", ".json", ".csv"):
            continue
        rel = path.relative_to(ROOT / study)
        if rel.name == "protocol.txt" or (rel.name == "candidate.txt" and study != "correction-scope"):
            rel = rel.with_suffix(".md")
        elif rel.name == "instructions.txt":
            rel = rel.with_name("README.md")
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out)
    return dest


def stage_context(base, selected, full):
    # Archived instructions are inert inputs. Only materialize known fixture paths.
    expected = set()
    if "portable-consultations" in selected or (full and {"self-correction", "correction-scope"} & selected):
        expected.update(json.loads((ROOT / "portable-consultations/source.json").read_text("utf8")))
    if "intent-recovery" in selected:
        expected.update(json.loads((ROOT / "intent-recovery/snapshot.json").read_text("utf8"))["git_blobs"])
    if {"intent-clarification", "clarification-target"} & selected:
        expected.add("src/skills/ai-context-init/templates/public-root/AGENTS.md")
    if not expected:
        return
    with (ROOT / "fixtures/context.jsonl").open(encoding="utf8") as stream:
        for line in stream:
            row = json.loads(line)
            key = row["path"]
            if key not in expected:
                continue
            path = PurePosixPath(key)
            if (path.is_absolute() or ".." in path.parts
                    or "\\" in key or ":" in key or path.as_posix() != key):
                raise ValueError(f"unexpected context path: {key}")
            expected.remove(key)
            out = base / path
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("x", encoding="utf8", newline="\n") as f:
                f.write(row["text"])
    if expected:
        raise ValueError(f"missing context files: {sorted(expected)}")


def run(suite, action, base, details):
    def invoke(label, cwd, *args):
        print(f"[{suite}] {label}", flush=True)
        proc = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE)
        if proc.returncode or details or args[0] == "node" or label in ("prepare", "history", "archive"):
            sys.stdout.buffer.write(proc.stdout)
            sys.stdout.buffer.flush()
        proc.check_returncode()
        if suite == "correction-scope" and label == "score.py":
            for arm, row in json.loads(proc.stdout)["arms"].items():
                final = row["final"]
                print(f"  {arm}: pass {final['pass']}/{final['n']}, "
                      f"pass without extra {final['pass_without_extra']}/{final['n']}")

    if suite == "web-ui":
        invoke("club-registration", ROOT / "web-ui/club-registration", "node", "replay.cjs")
    elif suite == "engineering-feedback":
        folder = ROOT / suite
        if action == "verify":
            invoke("archive", folder, *PYTHON, "verify_history.py")
        invoke("history", folder, *PYTHON, "history.py")
        for cohort in ("sol", "astra"):
            invoke(cohort, folder, "node", "replay.cjs", "baselines/725", cohort)
    else:
        folder = stage(suite, base)
        if action == "verify" or suite == "portable-consultations":
            invoke("check", folder, *PYTHON, "check.py")
        if action == "verify" and suite == "self-correction":
            invoke("prepare", folder, *PYTHON, "prepare.py", base, base.parent / "plan")
        if action == "verify" and suite == "correction-scope":
            invoke("prepare", folder, *PYTHON, "prepare.py", base)
        for cmd in SCORES.get(suite, ()):
            invoke(cmd, folder, *PYTHON, *cmd.split())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "verify", "replay"))
    parser.add_argument("--suite", choices=SUITES, help="limit to one study")
    parser.add_argument("--details", action="store_true", help="print the original scorer output")
    args = parser.parse_args()
    selected = (args.suite,) if args.suite else SUITES
    if args.action == "list":
        print(*selected, sep="\n")
        return
    with tempfile.TemporaryDirectory(prefix="evaluation-") as folder:
        base = Path(folder).resolve() / "study"
        stage_context(base, set(selected), args.action == "verify")
        for suite in selected:
            run(suite, args.action, base, args.details)
    print(f"Completed offline: {', '.join(selected)}.")


if __name__ == "__main__":
    main()
