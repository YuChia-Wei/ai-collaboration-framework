"""Build pinned inputs on the evaluator's machine. This module never calls a model."""
import argparse
import hashlib
import json
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT_COMMIT = "191e900f59393ab807ebd4bfca884cc57007f1b1"
KIT = {
    "README.md": "1157f5ae062db7407d848a87a377adb6219423a2",
    "check.py": "3977326de2e0d4b63789a1c0e6bb98ac2371867f",
    "follow.json": "e0b3d0a88975cad6b282040453c9316baef242b1",
    "guides.json": "aeaa8fa48b76ad63b614858a256c570a2d55154a",
    "pool.json": "6f6e5311c89dc1286bfc2bc1f32fc89e7c91ff3c",
    "prepare.py": "e7a2dbe30652063699164aab657e1ccbda368afe",
    "source.json": "93c2e3453950b640e71786b7644d8645ef345109"
}
SEED = "series-1"
NATIVE = ("gpt-6.2-sol", "gpt-6.3-astra")
TEXT = ("gemini-4-carbon-medium", "claude-opus-5-5-medium",
        "gemini-4-neon-medium", "claude-sonnet-5-5-medium")
ORDER = ("S14", "S13", "S10", "S07", "S04", "S03", "S12", "S02", "S06", "S11", "S05", "S01")


def relative_kit(base):
    return base / ".dev/design/portable-consultations"


def read(path):
    return path.read_text(encoding="utf-8")


def digest(body):
    return hashlib.sha256(body.encode()).hexdigest()


def load_kit(base):
    kit = relative_kit(base)
    for name, expected in KIT.items():
        data = read(kit / name).encode()
        if hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest() != expected:
            raise ValueError(f"unexpected packet source {name}")
    return runpy.run_path(str(kit / "prepare.py"))


def plan(base, mode):
    kit = load_kit(base)
    models = NATIVE if mode == "codex" else TEXT
    tasks = []
    for n, case, version, files, later in kit["packets"]("focus", SEED, mode):
        if version != "0" or case != ORDER[int(n) - 1]:
            raise ValueError("wrong version or order")
        for model in models:
            tasks.append(dict(run=f"{len(tasks)+1:02d}", model=model, case=case,
                              reply="cue" if later else "-", later=later,
                              first=files["prompt.txt"] if mode == "text" else files))
    if len(tasks) != len(ORDER) * len(models):
        raise ValueError("unexpected schedule length")
    return tasks


def record(base):
    result = {"kit": KIT_COMMIT, "seed": SEED,
              "files": {n: digest(read(HERE / n)) for n in ("protocol.md", "prepare.py", "rubric.json")}}
    for mode in ("text", "codex"):
        result[mode] = digest(json.dumps(plan(base, mode), sort_keys=True))
    return result


def check(base):
    if record(base) != json.loads(read(HERE / "frozen.json")):
        raise ValueError("inputs changed")


def write(path, body):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(body.rstrip() + "\n")


def prepare(base, target):
    check(base)
    native = plan(base, "codex")
    target.mkdir(exist_ok=False)
    ops = target / "ops"
    ops.mkdir()
    q = target / "q"
    q.mkdir()
    for probe in ("00", "25"):
        folder = q / probe
        folder.mkdir()
        write(folder / "start.txt", "-")
        write(folder / "request.json", '{"messages":[{"role":"user","content":"請只回覆一個字「晴」。"}]}')
    order = []
    for row in native:
        folder = q / row["run"]
        folder.mkdir()
        for name, text in row["first"].items():
            write(folder / name, text)
        if row["later"]:
            write(ops / (row["run"] + ".txt"), row["later"].split("\n", 1)[1])
        order.append([row["run"], row["model"], bool(row["later"])])
    write(target / "order.json", json.dumps(order, indent=2))
    write(target / "text.json", json.dumps(plan(base, "text"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="root of the pinned packet checkout")
    parser.add_argument("destination", type=Path, help="new private controller folder")
    args = parser.parse_args()
    prepare(args.base, args.destination)
