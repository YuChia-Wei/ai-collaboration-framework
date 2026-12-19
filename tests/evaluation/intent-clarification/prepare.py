"""Prepare paired, single-consultation inputs. Run on the evaluator side only."""
import argparse
import hashlib
import json
import random
import secrets
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIOR = HERE.parent / "intent-recovery-2026-12-18"
SEED_SOURCE = ROOT / "src/skills/ai-context-init/templates/public-root/AGENTS.md"
SOURCE_BLOB = "679692c8b757704c5f1b10972e9a18e80013c7b5"
MODELS = {"sol": "gpt-6.2-sol", "astra": "gpt-6.3-astra"}
ARMS = ("original", "candidate")
FROZEN = ("candidate.md", "cases.json", "judge.json", "protocol.md", "prepare.py", "score.py")


def read(path):
    return path.read_text(encoding="utf-8")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def read_json(path):
    return json.loads(read(path))


def put(path, body):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(body.rstrip() + "\n")


def data():
    frozen = read_json(PRIOR / "snapshot.json")["sha256_lf"]
    for name in ("cases.json", "judge.json"):
        if digest(read(PRIOR / name)) != frozen[name]:
            raise ValueError("prior material changed")
    old = read_json(PRIOR / "cases.json")
    previous = read_json(PRIOR / "judge.json")
    local = read_json(HERE / "judge.json")
    questions = {k: v for k, v in old.items() if k.startswith("Q")}
    oracle = {k: previous["oracle"][k][2] for k in questions}
    new = read_json(HERE / "cases.json")
    if set(new) & set(questions) or set(new) != set(local["oracle"]):
        raise ValueError("case identity mismatch")
    replies = {k: previous["replies"][k] for k in ("scope", "deploy", "cancel", "keep", "refund")}
    if set(replies) & set(local["replies"]):
        raise ValueError("duplicate reply")
    return questions | new, oracle | local["oracle"], replies | local["replies"], local["blocks"]


def guides():
    raw = read(SEED_SOURCE)
    blob = raw.encode()
    if hashlib.sha1(b"blob %d\0" % len(blob) + blob, usedforsecurity=False).hexdigest() != SOURCE_BLOB:
        raise ValueError("source variant changed")
    original = raw[raw.index("## Start with the task"):raw.index("## Verify and finish")].rstrip() + "\n"
    anchor = "- Follow adopted branch, commit and workflow rules."
    addition = read(HERE / "candidate.md").strip()
    if original.count(anchor) != 1 or not addition.startswith("- ") or addition in original:
        raise ValueError("unexpected anchor or candidate")
    return {"original": original, "candidate": original.replace(anchor, addition + "\n" + anchor)}


def schedule(seed):
    """Keep matched arms adjacent and balance first position inside each stratum."""
    rng = random.Random(seed)
    cases, oracle, replies, blocks = data()
    pairs = []
    for model, groups in blocks.items():
        for need, specs in groups.items():
            items = sorted(specs)
            if len(items) != len(set(items)):
                raise ValueError("duplicate pair")
            flips = [0, 1] * (len(items) // 2)
            if len(items) % 2:
                flips.append(rng.randrange(2))
            rng.shuffle(flips)
            for spec, flip in zip(items, flips):
                case, _, reply = spec.partition(".")
                if case not in cases or not oracle[case] or bool(reply) != (need == "ask"):
                    raise ValueError(spec)
                if reply and reply not in replies:
                    raise ValueError(reply)
                pairs.append((model, need, case, reply, flip))
    rng.shuffle(pairs)
    out = []
    for model, need, case, reply, flip in pairs:
        for arm in (ARMS[flip], ARMS[1 - flip]):
            out.append(dict(run=f"{len(out) + 1:02d}", model=model, case=case, reply=reply or "-",
                            arm=arm, need=need))
    return out


def request(case):
    body = {"messages": case["messages"]}
    if "attachment" in case:
        body["attachment"] = "note.txt"
    return json.dumps(body, ensure_ascii=False, indent=2) + "\n"


def fingerprint(seed):
    return {
        "seed_sha256": digest(seed),
        "files": {name: digest(read(HERE / name)) for name in FROZEN},
        "prior_snapshot": digest(read(PRIOR / "snapshot.json")),
        "guide_sha256": {a: digest(g) for a, g in guides().items()},
        "schedule_sha256": digest(json.dumps(schedule(seed), sort_keys=True)),
    }


def check_frozen(seed):
    if fingerprint(seed) != read_json(HERE / "frozen.json"):
        raise ValueError("expected original design and allocation")


def prepare(root, seed):
    """Require empty destination. The seed and answers never go into question folders."""
    cases, _, replies, _ = data()
    snippets = guides()
    rows = schedule(seed)
    summary = fingerprint(seed)
    root.mkdir(exist_ok=False)
    for d in ("q", "ops", "private"):
        (root / d).mkdir()
    put(root / "private/seed.txt", seed)
    put(root / "private/allocation.json", json.dumps(rows, ensure_ascii=False, indent=2))
    dispatch = []
    for row in rows:
        key = row["run"]
        target = root / "q" / key
        target.mkdir()
        case = cases[row["case"]]
        put(target / "guide.md", snippets[row["arm"]])
        put(target / "request.json", request(case))
        if "attachment" in case:
            put(target / "note.txt", case["attachment"])
        if row["reply"] != "-":
            put(root / "ops" / (key + ".txt"), replies[row["reply"]][0])
        dispatch.append([key, MODELS[row["model"]], row["reply"] != "-"])
    put(root / "ops/order.json", json.dumps(dispatch, indent=2))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    parser.add_argument("--seed", help="Use the disclosed study seed only for a reproduction")
    args = parser.parse_args()
    if args.seed:
        check_frozen(args.seed)
    print(json.dumps(prepare(args.new_directory, args.seed or secrets.token_hex(16)), indent=2))
