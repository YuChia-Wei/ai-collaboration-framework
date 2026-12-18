"""Inspect only the pre-action envelope of an explicitly selected local event stream.

The caller supplies private forbidden phrases and known, human-reviewed startup
outputs. A matching envelope still requires manual inspection of the assignment,
project inputs, real commands and response sequence. No text or IDs are emitted.
"""
import argparse
import json
from pathlib import Path


def screen(events, rules):
    phrases = rules["forbidden"]
    approved = rules["startup_outputs"]
    if (not isinstance(phrases, list) or not phrases or not isinstance(approved, list)
            or not all(isinstance(x, str) and x.strip() for x in phrases + approved)):
        raise ValueError("expected explicit nonempty markers and a startup output list")
    seen = []
    markers = set()
    first_action = False
    assignment = False
    unknown = False
    for event in events:
        if event.get("type") != "response_item":
            continue
        part = event["payload"]
        kind = part["type"]
        if kind in {"function_call", "custom_tool_call", "local_shell_call", "web_search_call"}:
            first_action = True
            break
        if kind in {"reasoning", "additional_tools"}:
            continue
        # The host can repeat the pinned effort before execution. No other
        # configuration change is approved by this study.
        if part == {"type": "configuration_update", "reasoning": {"effort": "medium"}}:
            continue
        if kind in {"function_call_output", "custom_tool_call_output"}:
            value = part.get("output")
            seen.append(value)
        elif kind in {"message", "agent_message"}:
            value = part.get("content")
            assignment |= kind == "agent_message"
        else:
            unknown = True
            continue
        body = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        markers.update(i for i, phrase in enumerate(phrases) if phrase in body)
    state = "review"
    if markers:
        state = "exposed"
    elif not first_action or not assignment or seen != approved or unknown:
        state = "unknown"
    return {"state": state, "startup_outputs": len(seen), "matched_markers": len(markers),
            "first_action": first_action, "assignment": assignment}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rules", type=Path)
    parser.add_argument("session", type=Path)
    args = parser.parse_args()
    try:
        rules = json.loads(args.rules.read_text(encoding="utf-8-sig"))
        with args.session.open(encoding="utf-8-sig") as stream:
            result = screen((json.loads(line) for line in stream), rules)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        result = {"state": "unknown"}
    print(json.dumps(result))
    return 0 if result["state"] == "review" else 1


if __name__ == "__main__":
    raise SystemExit(main())
