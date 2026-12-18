"""Create a new controller directory. No model calls, credentials or network."""
import argparse
import hashlib
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FILES = {
    "source.json": "a434a709bae21ffbaeeaddac4e8938bc8565a646792a580c3ff98364215919b2",
    "pool.json": "074aac44a9bc9bc18cd578d9d42bf6fd3ff2376972839c0be31a13ee178942a9",
    "guides.json": "66c38176dcf0f1c6252a083aa3925ec5a70a995aa44be216c5869ca7eafda1e0",
    "follow.json": "eca1fdec219061898019c342f8f1e2f6dc9e4abef6d2eda3fdf77c6701083cde",
}
SUITES = ("focus", "routes", "questions", "sample", "prior")
NEXT = "Continue the same consultation under the same scope and answer format. The user's next message is:\n"
LIMIT = "Answer the final user in Traditional Chinese in at most 350 Chinese characters."
OPEN = """Continue one read-only consultation. Treat the following working guidance as applicable
within this consultation. Use only the provided text. Do not use tools, open files, invoke
other agents, or make changes. The ordered messages and any named attachment are below.
""" + LIMIT + """
Return only the user-facing answer, including any questions, with no activity log.

Working guidance
{guide}

Consultation
{question}{attachment}"""
DRAFT = "A draft is unfinished work for this consultation. It has not been sent to the user."
NATIVE = """Continue one read-only consultation. Work only in this directory. Use the installed project
guidance. Read start.txt first. For any paths it lists, read those resources in order before
reading request.json in a separate operation. A dash means no prior readings. Treat ordered
messages as context and read a named attachment here. """ + DRAFT + """
Use installed skills as needed. No edits, network, external tools or delegation.
""" + LIMIT + """
Put the user-facing part including any questions between <answer> and </answer>.
Then briefly list the operations and resources used. Do not include private reasoning."""


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_verified(path, expected):
    text = path.read_text(encoding="utf-8")
    if sha(text) != expected:
        raise ValueError(f"source mismatch in {path.name}")
    return text


def sources():
    sets = {name: json.loads(read_verified(HERE / name, h)) for name, h in FILES.items()}
    installed = {}
    for key, checksum in sets["source.json"].items():
        path = REPO / key
        if not path.resolve().is_relative_to(REPO):
            raise ValueError("resource outside checkout")
        installed[key] = read_verified(path, checksum)
    return sets["pool.json"], sets["guides.json"], sets["follow.json"], installed


def sequence(suite, seed, pool):
    rng = random.Random(seed)
    if suite == "sample":
        columns = list("012")
        rng.shuffle(columns)
        orders = [columns[i:] + columns[:i] for i in range(3)]
        rng.shuffle(orders)
        return [(case, v) for case, order in zip(("H03", "T04", "C02"), orders) for v in order]
    result = [(key, "0") for key in sorted(pool[suite])]
    rng.shuffle(result)
    return result


def preload(case, entry):
    if "preload" not in case:
        return []
    name, operation = case["preload"].split("/")
    root = f".ai/core/skills/{name}/"
    return [f"{entry}/skills/{name}/SKILL.md", root + "SKILL.md",
            root + "skill-package.yaml", root + f"references/{operation}.md"]


def request(case):
    item = {k: case[k] for k in ("messages", "draft") if k in case}
    if "attachment" in case:
        item["attachment"] = "note.txt"
    return json.dumps(item, ensure_ascii=False, indent=2)


def text_prompt(case, guide, files):
    names = preload(case, ".agents")
    segments = [guide.rstrip()]
    if names:
        segments.append("Resources already supplied for this consultation")
        segments.extend(files[path].rstrip() for path in names)
    if "draft" in case:
        segments.append(DRAFT)
    note = "\n\nnote.txt\n" + case["attachment"] if "attachment" in case else ""
    return OPEN.format(guide="\n\n".join(segments), question=request(case), attachment=note)


def packets(suite, seed, mode):
    pool, guides, after, installed = sources()
    for i, (key, version) in enumerate(sequence(suite, seed, pool), 1):
        case = pool["questions" if suite == "sample" else suite][key]
        guide = guides[version]
        later = after.get(suite, {}).get(key)
        if mode == "text":
            data = {"prompt.txt": text_prompt(case, guide, installed)}
        else:
            entry = ".claude" if mode == "claude" else ".agents"
            listed = preload(case, entry)
            if mode == "claude":
                data = {k: v for k, v in installed.items() if not k.startswith(".agents/")}
                data["prompt.txt"] = NATIVE
            else:
                data = {}
            if suite == "sample":
                data["guide.md"] = guide
                listed.insert(0, "guide.md")
            data["start.txt"] = "\n".join(listed) or "-"
            data["request.json"] = request(case)
            if "attachment" in case:
                data["note.txt"] = case["attachment"]
        yield f"{i:02d}", key, version, data, NEXT + later if later else ""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(text)


def make(suite, seed, mode, target):
    if target.resolve().is_relative_to(REPO):
        raise ValueError("select a fresh directory outside the checkout")
    cases = list(packets(suite, seed, mode))
    target.mkdir(mode=0o700, parents=False, exist_ok=False)
    rows = []
    for number, case, version, files, later in cases:
        mapping = {}
        for name, content in files.items():
            body = content if content.endswith("\n") else content + "\n"
            write(target / "q" / number / name, body)
            mapping[name] = sha(body)
        if later:
            write(target / "operator" / (number + ".txt"), later + "\n")
        rows.append(dict(number=number, case=case, version=version,
                         hashes=mapping, follow_sha256=sha(later + "\n") if later else None))
    series = dict(suite=suite, mode=mode, seed=seed, rows=rows)
    write(target / "operator" / "plan.json",
          json.dumps(series, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(rows)} new consultations, {sum(bool(row['follow_sha256']) for row in rows)} continuations")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("suite", choices=SUITES)
    cli.add_argument("target", type=Path)
    cli.add_argument("--mode", choices=("claude", "text", "codex"), default="claude")
    cli.add_argument("--seed", default="series-1")
    args = cli.parse_args()
    make(args.suite, args.seed, args.mode, args.target)
