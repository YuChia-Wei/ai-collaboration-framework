"""Prepare matched three-arm inputs. Run on the evaluator side only."""
import argparse
import hashlib
import itertools
import json
import random
import runpy
import secrets
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "intent-clarification-2026-12-18"
BASE = runpy.run_path(str(PRIOR / "prepare.py"))
MODELS = {"sol": "gpt-6.2-sol", "astra": "gpt-6.3-astra"}
ARMS = ("original", "candidate", "second")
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
    BASE["check_frozen"](read_json(PRIOR / "disclosure.json")["seed"])
    old, oracle, replies, _ = BASE["data"]()
    new = read_json(HERE / "cases.json")
    judge = read_json(HERE / "judge.json")
    if set(new) & set(old) or set(new) != set(judge["oracle"]) or set(replies) & set(judge["replies"]):
        raise ValueError("case identity mismatch")
    return old | new, oracle | judge["oracle"], replies | judge["replies"], judge["blocks"]


def guides():
    base = BASE["guides"]()
    addition = read(HERE / "candidate.md").strip()
    previous = read(PRIOR / "candidate.md").strip()
    if base["candidate"].count(previous) != 1 or not addition.startswith("- ") or previous in addition:
        raise ValueError("expected one replacement")
    return base | {"second": base["candidate"].replace(previous, addition)}


def schedule(seed):
    """Balance all six orders within each Sol stratum. Use a Latin square for Astra."""
    rng = random.Random(seed)
    cases, oracle, replies, blocks = data()
    triples = []
    for model, groups in blocks.items():
        if model == "astra":
            start = list(ARMS)
            rng.shuffle(start)
            orders = [start[i:] + start[:i] for i in range(3)]
            rng.shuffle(orders)
        for need, specs in groups.items():
            if model == "sol":
                orders = list(itertools.permutations(ARMS)) * 2
                rng.shuffle(orders)
            if len(specs) != len(set(specs)):
                raise ValueError("duplicate triple")
            for spec in sorted(specs):
                case, _, reply = spec.partition(".")
                if case not in cases or not oracle[case] or bool(reply) != (need == "ask"):
                    raise ValueError(spec)
                if reply and reply not in replies:
                    raise ValueError(reply)
                triples.append((model, need, case, reply, orders.pop()))
            if model == "sol" and orders:
                raise ValueError("unbalanced Sol stratum")
        if orders:
            raise ValueError("unbalanced model")
    rng.shuffle(triples)
    out = []
    for model, need, case, reply, order in triples:
        for arm in order:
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
        "prior_snapshot": digest(read(PRIOR / "frozen.json")),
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
