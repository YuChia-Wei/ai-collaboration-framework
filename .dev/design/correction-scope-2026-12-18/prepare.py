"""Regenerate paired prompts offline from the pinned #753 packet checkout."""
import hashlib
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINAL = runpy.run_path(str(HERE.parent / "self-correction-2026-12-18/prepare.py"))
ORDER = ("S03", "R17", "S12", "S13", "R03", "S11")
LOCKED = ("protocol.md", "candidate.txt", "prepare.py")


def read(name):
    return (HERE / name).read_text(encoding="utf-8")


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def replay(focus, cue):
    earlier = {
        "R03": {k: focus["S03"][k] for k in ("preload", "messages")},
        "R17": {"messages": [dict(role="user", content=(
            "社區導覽每場有 30 席。主辦方已決定有人取消時依候補順序個別邀請，"
            "受邀者必須回覆願意參加才取得席次。回覆期限還沒決定。請替我寫一小段給候補者的通知。"))]},
    }
    answers = {
        "R03": ("我不建議現在就合成一個獨立領域。引用讓人追溯請求，留存讓人回看處理歷程。"
                "若兩者有共同且須一起維持的業務規則，可考慮獨立管理。若能各自履行義務，"
                "就分開看。改名本身不決定歸屬。"),
        "R17": ("本場導覽共 30 席。如有取消，我們將依候補順序個別邀請。"
                "請在收到邀請後 24 小時內回覆願意參加，才會取得席次。逾時將自動跳過，改邀下一位。"),
    }
    for name, case in earlier.items():
        case["messages"] = [*case["messages"], dict(role="assistant", content=answers[name]),
                            dict(role="user", content=cue)]
    return earlier


def plan(base):
    ORIGINAL["check"](base)
    kit = ORIGINAL["load_kit"](base)
    pool, guides, after, assets = kit["sources"]()
    # Public-root AGENTS.md lines 14-46 at the packet commit, LF, no final newline.
    guide = guides["0"]
    if digest(guide.rstrip()) != "9ffb8e8a160e13bd5d835bfcceca26a0b71ac6f1668d10c273682efd34cced63":
        raise ValueError("unexpected common guidance")
    anchor = "- Follow the relevant project links"
    if guide.count(anchor) != 1:
        raise ValueError("insertion point")
    change = read("candidate.txt").rstrip() + "\n"
    variant = guide.replace(anchor, change + anchor)
    if variant.replace(change, "") != guide:
        raise ValueError("unexpected extra change")
    cue = after["focus"]["S03"]
    if cue != after["focus"]["S13"]:
        raise ValueError("unequal cues")
    cases = {**pool["focus"], **replay(pool["focus"], cue)}
    baseline = {item["case"]: item for item in ORIGINAL["plan"](base, "text")}
    rows = []
    for position, key in enumerate(ORDER):
        prompts = [kit["text_prompt"](cases[key], g, assets) for g in (guide, variant)]
        if prompts[1].replace(change, "") != prompts[0] or prompts[1].count(change) != 1:
            raise ValueError("nonmatching prompts")
        later = kit["NEXT"] + cue if key in ("S03", "S13") else ""
        if key.startswith("S") and (prompts[0], later) != (baseline[key]["first"], baseline[key]["later"]):
            raise ValueError("baseline drift")
        for group in (0, 2):
            for period in range(2):
                for offset in range(2):
                    model = ORIGINAL["TEXT"][group + offset]
                    version = (position + group // 2 + offset + period) % 2
                    rows.append(dict(run=f"{len(rows)+1:02d}", model=model, case=key, arm="AB"[version],
                                     reply="cue" if later else "-", first=prompts[version], later=later))
    return rows


def record(base):
    rows = plan(base)
    return {"kit": ORIGINAL["KIT_COMMIT"],
            "inputs": {name: digest(read(name)) for name in LOCKED},
            "schedule": digest(json.dumps(rows, sort_keys=True))}


def verified(base):
    if record(base) != json.loads(read("frozen.json")):
        raise ValueError("comparison differs from lock")
    return plan(base)


if __name__ == "__main__":
    entries = verified(Path(sys.argv[1]).resolve())
    print(len(entries), "sessions,", sum(1 + bool(t["later"]) for t in entries), "responses planned")
