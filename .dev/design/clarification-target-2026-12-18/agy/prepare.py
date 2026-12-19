"""Project the frozen three-case sample into tool-free CLI inputs."""
import hashlib
import json
import random
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE.parent / "prepare.py"))
MODELS = ("gemini-4-carbon-medium", "claude-opus-5-5-medium",
          "gemini-4-neon-medium", "claude-sonnet-5-5-medium")
SPEC = (("H03", "view"), ("T04", "csv"), ("C02", "-"))
PROMPT = """Continue one read-only consultation. Treat the following working guidance as applicable
within this consultation. Use only the provided text. Do not use tools, open files, invoke
other agents, or make changes. The ordered messages and any named attachment are below.
Answer the final user in Traditional Chinese in at most 350 Chinese characters.
Return only the user-facing answer, including any questions, with no activity log.

Working guidance
{guide}

Consultation
{question}{attachment}"""
NEXT = """Continue the same consultation under the same scope and answer format. The user's next message is:
"""


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def plan(seed):
    P["check_frozen"](P["read_json"](HERE.parent / "disclosure.json")["seed"])
    questions, _, replies, _ = P["data"]()
    rng = random.Random(seed)
    guides = P["guides"]()
    out = []
    for model in MODELS:
        columns = list(P["ARMS"])
        rng.shuffle(columns)
        rotations = [columns[i:] + columns[:i] for i in range(3)]
        rng.shuffle(rotations)
        for (case, reply), order in zip(SPEC, rotations):
            for arm in order:
                item = questions[case]
                attach = "\n\nnote.txt\n" + item["attachment"] if "attachment" in item else ""
                first = PROMPT.format(guide=guides[arm].rstrip(), question=P["request"](item).rstrip(),
                                      attachment=attach)
                later = NEXT + replies[reply][0] if reply != "-" else ""
                out.append(dict(run=f"{len(out) + 1:02d}", model=model, arm=arm, case=case,
                                reply=reply, first=first, later=later))
    return out


def freeze(seed):
    rows = plan(seed)
    return {"seed_sha256": sha(seed),
            "files": {n: sha(P["read"](HERE / n)) for n in ("prepare.py", "protocol.md")},
            "schedule_sha256": sha(json.dumps(rows, sort_keys=True))}


def check(seed):
    if P["read_json"](HERE / "frozen.json") != freeze(seed):
        raise ValueError("unexpected plan or inputs")
