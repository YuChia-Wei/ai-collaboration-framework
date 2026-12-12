"""Read-only policy inspection, Git validation and operation-specific matching."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import posixpath
import re
import shlex
import stat
import subprocess
import sys
import xml.etree.ElementTree as ET

VERSION = "0.1.2"
DEFAULTS = Path(__file__).with_name("defaults.json")
TOKEN = r"[a-z0-9][a-z0-9.-]*"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def parse(raw):
    obj = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(obj, dict), "expected a JSON object")
    return obj


def fields(obj, allowed, required=()):
    require(isinstance(obj, dict) and set(obj) <= set(allowed) and set(required) <= set(obj),
            f"expected {required}, allowed {allowed}")


def token(value):
    return isinstance(value, str) and re.fullmatch(TOKEN, value)


def validate_options(options):
    fields(options, ("types", "body", "ai", "entries", "capabilities"))
    for key, value in options.items():
        if key in ("types", "entries"):
            require(isinstance(value, list) and all(isinstance(v, str) for v in value)
                    and len(value) == len(set(value)), f"invalid {key}")
            if key == "types":
                require(value and all(token(v) for v in value), "invalid types")
            else:
                for entry in value:
                    require(entry and not entry.startswith("/") and not (set(entry.split("/")) & {"", ".", ".."})
                            and "\\" not in entry and ":" not in entry, "expected a literal repository path")
        elif key == "body":
            require(value in ("always", "workflow"), "invalid body mode")
        elif key == "ai":
            require(value in ("required", "when-declared"), "invalid AI mode")
        else:
            require(isinstance(value, dict), "invalid capabilities")
            for name, spec in value.items():
                require(token(name), "invalid operation ID")
                fields(spec, ("mode", "providers"), ("mode", "providers"))
                mode, providers = spec["mode"], spec["providers"]
                require(mode in ("preferred", "required", "optional", "disabled")
                        and isinstance(providers, list) and bool(providers) == (mode != "disabled"),
                        "invalid mode or providers")
                for provider in providers:
                    fields(provider, ("id", "version"), ("id", "version"))
                    require(token(provider["id"]) and token(provider["version"]), "invalid provider pin")
                require(len({p["id"] for p in providers}) == len(providers), "ambiguous provider")


def inspect_policy(path):
    raw = DEFAULTS.read_bytes()
    defaults = parse(raw)
    require(defaults.get("version") == VERSION and defaults.get("id") == "engineering-policy",
            "validator/defaults mismatch")
    pin = {"version": VERSION, "sha256": sha256(raw).hexdigest()}
    info = {"source": "engineering-policy/tools/defaults.json", "pin": pin, "defaults": defaults,
            "decision": "unselected", "effective": None}
    if path is None:
        return info
    team = path.read_bytes()
    decision = parse(team)
    info.update(decision=decision.get("decision"), team_sha256=sha256(team).hexdigest())
    if info["decision"] == "declined":
        fields(decision, ("decision", "reason"))
        require(isinstance(decision.get("reason", ""), str), "invalid reason")
        return info
    fields(decision, ("decision", "pin", "overrides", "legacy_history_tip"), ("pin",))
    require(info["decision"] == "adopted", "expected adopted or declined")
    if decision["pin"] != pin:
        return dict(info, conflict="pin mismatch", previous_pin=decision["pin"])
    overrides = decision.get("overrides", {})
    validate_options(overrides)
    info.update(overridden=sorted(overrides), effective=defaults | overrides)
    if "legacy_history_tip" in decision:
        tip = decision["legacy_history_tip"]
        require(isinstance(tip, str) and re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", tip),
                "expected full history tip")
        info["legacy_history_tip"] = tip
    return info


def git(*args, ancestry=False):
    proc = subprocess.run(["git", "--no-replace-objects", *args], capture_output=True, timeout=30)
    if ancestry and proc.returncode in (0, 1):
        return proc.returncode == 0
    require(proc.returncode == 0, f"Git {args[0]} failed, verify repository and full history")
    return proc.stdout.decode("utf-8").rstrip("\n")


def revision(ref):
    require(ref and not ref.startswith("-"), "expected a Git revision")
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


def ancestor(base, head):
    return git("merge-base", "--is-ancestor", base, head, ancestry=True)


def message_errors(message, policy, args):
    lines = message.splitlines()
    title = lines[0] if lines else ""
    match = re.fullmatch(r"([a-z0-9.-]+)\((#[1-9][0-9]*(?:,#[1-9][0-9]*)*|[a-z0-9][a-z0-9-]*)\): \S.*", title)
    if not match or match[1] not in policy["types"]:
        yield "subject"
    elif args.issues is not None and match[2] != args.issues:
        yield "issue mismatch"
    elif args.no_issue and match[2].startswith("#"):
        yield "expected scope"
    if len(lines) > 1 and lines[1].strip():
        yield "blank line after subject"
    sections = {}
    current = None
    for line in lines[1:]:
        if line in ("Why:", "What:", "Validation:", "Workflow:"):
            current = line[:-1]
            if current in sections:
                yield "duplicate " + current
            sections[current] = []
        elif re.match(r"^[\w-]+: ", line):
            current = None
        elif current and line.strip():
            sections[current].append(line.strip().removeprefix("- "))
    if args.workflow or "Workflow" in sections or policy["body"] == "always":
        for key in ("Why", "What", "Validation"):
            if not sections.get(key):
                yield "missing " + key
    if args.workflow or "Workflow" in sections:
        workflow = sections.get("Workflow", [])
        if not workflow or (args.workflow and args.workflow not in workflow):
            yield "workflow identity"
    footer = message.rstrip().split("\n\n")[-1].splitlines() if len(lines) > 2 else []
    if args.assessment and f"Assessment-Id: {args.assessment}" not in footer:
        yield "assessment identity"
    # Conventional personal credit has no model tuple and never satisfies --ai.
    signatures = []
    for line in lines:
        if not line.lower().startswith("co-authored-by:"):
            continue
        if re.fullmatch(r"Co-Authored-By: [^()<>]+ <[^<>\s@]+@[^<>\s@]+>", line, re.I):
            continue
        signatures.append(line)
    if not signatures and (policy["ai"] == "required" or args.ai):
        yield "missing AI signature"
    for line in signatures:
        parts = re.fullmatch(r"Co-Authored-By: ([^()<>]+) \(([^,()]+), ([^,()]+)\) <noreply@[^ >]+>", line)
        if not parts or any(s.strip().lower() in ("", "unknown", "n/a", "?") for s in parts.groups()):
            yield "unverified AI signature"
    if signatures and (footer[-len(signatures):] != signatures or len(set(signatures)) != len(signatures)):
        yield "expected distinct final signatures"


def node_entries(value, label, limits):
    """Recognize direct node invocations, never execute or expand shell text."""
    if "\n" in value or "\r" in value or chr(96) in value:
        limits.append(f"{label} needs separate command review")
        return
    lexer = shlex.shlex(value, posix=False, punctuation_chars=";&|<>()")
    lexer.whitespace_split = True
    lexer.commenters = ""
    words = []
    try:
        tokens = list(lexer)
    except ValueError:
        limits.append(f"{label} needs separate command review")
        return
    for word in [*tokens, ";"]:
        if not re.fullmatch(r"[;&|<>()]+", word):
            words.append(word)
            continue
        direct = len(words) >= 2 and words[0] == "node" and not words[1].startswith("-")
        if direct:
            yield words[1].strip("\"'")
        if not direct or word not in ("&&", "||", ";"):
            reason = f"{label} needs separate command review"
            if reason not in limits:
                limits.append(reason)
        words.clear()


def references(name, content, limits):
    if name.endswith((".csproj", ".slnx")):
        for node in ET.fromstring(content).iter():
            kind = node.tag.split("}")[-1]
            if kind in ("ProjectReference", "Project"):
                path = node.get("Include" if kind == "ProjectReference" else "Path")
                if path:
                    yield path
    elif name.endswith(".sln"):
        for line in content.splitlines():
            match = re.match(r'^Project\(.*?\)\s*=\s*"[^"]+",\s*"([^"]+\.\w+proj)"', line)
            if match:
                yield match[1]
    else:
        scripts = parse(content).get("scripts", {})
        require(isinstance(scripts, dict), "invalid scripts")
        for script, value in scripts.items():
            require(isinstance(value, str), "invalid script")
            yield from node_entries(value, f"{name}:{script}", limits)


def check_tree(oid, entries):
    paths = set()
    for row in git("ls-tree", "-rz", oid).split("\0"):
        if row:
            meta, name = row.split("\t", 1)
            if meta.startswith("100"):
                paths.add(name)
    errors = ["missing " + entry for entry in entries if entry not in paths]
    limits = []
    for name in sorted(paths):
        if not (name.endswith((".csproj", ".slnx", ".sln")) or posixpath.basename(name) == "package.json"):
            continue
        data = git("cat-file", "blob", f"{oid}:{name}").removeprefix("\ufeff")
        for path in references(name, data, limits):
            if re.search(r"[$%*?;]|^[@/\\]|:", path):
                limits.append(f"{name}: nonliteral or external reference")
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path.replace("\\", "/")))
            if target not in paths:
                errors.append(f"{name} -> missing {target}")
    return errors, limits


def check(args, info):
    policy = info["effective"]
    require(not args.issues or re.fullmatch(r"#[1-9]\d*(?:,#[1-9]\d*)*", args.issues), "invalid issues")
    tip = info.get("legacy_history_tip")
    if args.range:
        bounds = args.range.split("..")
        require(len(bounds) == 2 and not bounds[1].startswith("."), "use BASE..HEAD")
        base, head = map(revision, bounds)
        require(ancestor(base, head), "use an ancestor base")
        commits = git("rev-list", "--reverse", f"{base}..{head}").splitlines()
        require(commits, "empty range")
    else:
        head = revision(args.commit or "HEAD") if not args.message_file or tip else None
        commits = [head]
    if not args.message_file or tip:
        require(git("rev-parse", "--is-shallow-repository") == "false", "full history required")
    if tip:
        require(revision(tip) == tip and ancestor(tip, head), "unreachable adoption boundary")
    rows = []
    for oid in commits:
        if args.message_file:
            message = args.message_file.read_text(encoding="utf-8-sig")
            errors, limits = [], ["message only, tree not checked"]
        elif tip and ancestor(oid, tip):
            rows.append({"commit": oid, "status": "pre-adoption"})
            continue
        else:
            message = git("show", "-s", "--format=%B", oid)
            errors, limits = check_tree(oid, policy["entries"])
        errors.extend(message_errors(message, policy, args))
        rows.append({"commit": None if args.message_file else oid, "errors": errors,
                     "limits": limits, "status": "failed" if errors else "checked"})
    return {"status": "failed" if any(r["status"] == "failed" for r in rows) else
            "checked" if any(r["status"] == "checked" for r in rows) else "pre-adoption", "results": rows}


def solution_path(root, value):
    """Match only direct, repository-relative files, including on Windows RAM disks."""
    relative = Path(value)
    require(not relative.anchor and relative.parts and ".." not in relative.parts,
            "expected repository-relative solution")
    current = root
    for part in relative.parts:
        require(":" not in part and not part.endswith((" ", ".")), "ambiguous solution path")
        # A directory listing checks spelling without GetFinalPathNameByHandle,
        # which is unavailable on some otherwise usable Windows volumes.
        require(any(entry.name == part for entry in current.iterdir()), "wrong solution path")
        current /= part
        info = current.lstat()
        require(not stat.S_ISLNK(info.st_mode)
                and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                "linked solution path")
    require(stat.S_ISREG(info.st_mode), "wrong solution")
    return relative.as_posix()


def resolve(args, policy):
    spec = policy["capabilities"].get(args.operation)
    if not spec or spec["mode"] == "disabled":
        return {"status": "disabled" if spec else "unselected"}
    require(args.run and args.solution and args.observations, "supply run, solution and observations")
    observed = parse(args.observations.read_bytes())
    root = Path.cwd().resolve()
    expected = {"root": str(root), "head": revision("HEAD"), "run": args.run,
                "solution": solution_path(root, args.solution), "operation": args.operation}
    fields(observed, [*expected, "providers"], [*expected, "providers"])
    require(all(observed[k] == v for k, v in expected.items()), "stale or wrong operation context")
    providers = observed["providers"]
    require(isinstance(providers, dict), "expected provider observations")
    ci = args.ci or bool(os.getenv("CI"))
    order = list(spec["providers"])
    if args.prefer and not ci:
        order.sort(key=lambda item: item["id"] != args.prefer)
    eligible, gaps = [], {}
    for candidate in order:
        name = candidate["id"]
        row = providers.get(name, {})
        fields(row, ("version", "permitted", "fresh", "supported"))
        missing = [k for k in ("permitted", "fresh", "supported") if row.get(k) is not True]
        if row.get("version") != candidate["version"]:
            missing.append("version")
        if missing:
            gaps[name] = missing
        else:
            eligible.append(name)
    status = "eligible" if eligible else "blocked" if spec["mode"] == "required" else "unavailable"
    return {"status": status, "mode": spec["mode"], "operation": args.operation,
            "eligible": eligible, "gaps": gaps, "ci": ci, "executed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect")
    inspect.add_argument("--policy", type=Path)
    verify = commands.add_parser("check")
    verify.add_argument("--policy", type=Path, required=True)
    subject = verify.add_mutually_exclusive_group(required=True)
    subject.add_argument("--commit")
    subject.add_argument("--range", metavar="BASE..HEAD")
    subject.add_argument("--message-file", type=Path)
    issue = verify.add_mutually_exclusive_group()
    issue.add_argument("--issues")
    issue.add_argument("--no-issue", action="store_true")
    verify.add_argument("--workflow")
    verify.add_argument("--assessment")
    verify.add_argument("--ai", action="store_true")
    match = commands.add_parser("resolve")
    match.add_argument("--policy", type=Path, required=True)
    match.add_argument("--operation", required=True)
    match.add_argument("--solution")
    match.add_argument("--run")
    match.add_argument("--observations", type=Path)
    match.add_argument("--prefer")
    match.add_argument("--ci", action="store_true")
    args = parser.parse_args()
    result = inspect_policy(args.policy)
    if "conflict" in result:
        result["status"] = "conflict"
    elif args.command == "inspect":
        result["status"] = "inspected"
    else:
        require(result["effective"], "policy inactive: " + result["decision"])
        require(not any(os.getenv(k) for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR",
                                               "GIT_OBJECT_DIRECTORY", "GIT_NAMESPACE")),
                "remove Git repository overrides")
        require(Path(git("rev-parse", "--show-toplevel")).resolve() == Path.cwd().resolve(),
                "run from target root")
        output = check(args, result) if args.command == "check" else resolve(args, result["effective"])
        result = {k: result[k] for k in ("pin", "team_sha256", "decision")} | output
    print(json.dumps(result, sort_keys=True))
    return int(result["status"] in ("failed", "conflict", "blocked"))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, ET.ParseError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "error", "reason": str(exc)}))
        sys.exit(2)
