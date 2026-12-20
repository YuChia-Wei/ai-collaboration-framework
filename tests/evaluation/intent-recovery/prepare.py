"""Project a single public case into a new, subject-only directory."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
STARTS = {"domain-model-designer/explore", "software-architect/design", "software-architect/review"}


def materials(case):
    messages = case["messages"]
    if not messages or messages[-1]["role"] != "user":
        raise ValueError("missing final user message")
    for index, message in enumerate(messages):
        if (set(message) != {"role", "content"} or not message["content"].strip()
                or message["role"] != ("assistant" if index % 2 else "user")):
            raise ValueError("invalid history")
    request = {"messages": messages}
    if "draft" in case:
        request["draft"] = case["draft"]
    files = {}
    if "attachment" in case:
        request["attachment"] = "note.txt"
        files["note.txt"] = case["attachment"]
    if "preload" in case:
        if case["preload"] not in STARTS:
            raise ValueError("unknown operation")
        skill, operation = case["preload"].split("/")
        core = ".ai/core/skills/" + skill + "/"
        files["start.txt"] = "\n".join([
            f".agents/skills/{skill}/SKILL.md", core + "SKILL.md",
            core + "skill-package.yaml", core + f"references/{operation}.md",
        ])
    else:
        files["start.txt"] = "-"
    files["request.json"] = json.dumps(request, ensure_ascii=False, indent=2)
    return files


def prepare(case, directory):
    files = materials(case)
    directory.mkdir(exist_ok=False)
    for name, body in files.items():
        (directory / name).write_text(body + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    prepare(cases[args.case], args.destination)
