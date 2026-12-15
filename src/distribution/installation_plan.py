"""Read-only exact plans shared with the coordinated maintenance facade.

Preview checks do not acquire writer exclusion or establish caller quiescence.
"""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import stat

from .data import json_bytes
from . import installation_state as state, project_layout
from .installation_io import Backend
from .subagent_policy import installation_advice

__all__ = ["plan", "member_delta", "is_noop"]

# Explicit installation/navigation targets, not general project editing.
# The caller must still review content and pin exact before/after bytes.
PROJECT_EDIT_PATHS = frozenset({
    "AGENTS.md", "AGENTS.zh-TW.md", "CLAUDE.md", "README.md", "README.en.md",
    ".ai/INDEX.MD", ".ai/custom/installation.json", ".ai/project/installation.json",
    ".agents/skills/README.md", ".claude/skills/README.md",
    ".codex/config.toml", ".claude/settings.json",
})


def project_edit_path(name):
    state._relative(name)
    state._check(name in PROJECT_EDIT_PATHS, "project-edit-boundary",
                 "Installation edits are limited to declared configuration/navigation files; "
                 "preserve records and custom resources and edit them separately.", name)
    return name


def _descriptor(member: dict | None) -> dict | None:
    if member is None:
        return None
    return {key: member[key] for key in ("sha256", "size", "mode", "owner", "kind")}


def member_delta(old: state.InstalledLock | None, candidate: state.Candidate) -> list[dict]:
    """Pure descriptor delta over reader results, sorted by exact destination.

    This helper confers no filesystem, ownership, drift or mutation admission.
    It accepts reader-created values; public untrusted input enters plan().
    """
    before = old.members if old else {}
    rows = []
    for name in sorted(set(before) | set(candidate.members)):
        left, right = _descriptor(before.get(name)), _descriptor(candidate.members.get(name))
        if left is None:
            action = "add"
        elif right is None:
            action = "remove"
        elif left == right:
            action = "unchanged"
        elif all(left[key] == right[key] for key in ("sha256", "size", "owner", "kind")):
            action = "mode-only"
        else:
            action = "change"
        rows.append({"destination": name, "action": action, "before": left, "after": right})
    return rows


def is_noop(observation: state.Observation, candidate: state.Candidate, mode_policy: str, project_inputs=None, project_edits=()) -> bool:
    """Pure no-op classification over a complete, fresh reader observation.

    Build time/run ID and the currently inspecting engine pin do not churn a
    matching installed lock. This helper never authorizes writer admission.
    """
    old = observation.lock
    return bool(old is not None and not observation.markers and not observation.drift
                and old.document["candidate_identity"] == candidate.identity
                and old.document["inventory"] == candidate.inventory
                and old.document["mode_policy"] == mode_policy
                and old.document.get("project_inputs", []) == (project_inputs or []) and not project_edits)


def _protected_path(root: Path, name: str) -> Path | None:
    """Resolve one caller-selected path without enumerating any data directory."""
    current = root
    parts = name.split("/")
    for index, part in enumerate(parts):
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            return None
        state._plain(info, name)
        if index != len(parts) - 1:
            state._check(stat.S_ISDIR(info.st_mode), "parent-collision", "Protected path parent is occupied.", name, "conflict")
        # resolve reads the exact existing path, not sibling names. On Windows
        # the final path spelling also rejects alternate-case/short-name aliases.
        try:
            resolved = current.resolve(strict=True)
        except OSError as exc:
            if os.name != "nt" or getattr(exc, "winerror", None) != 1:
                raise
            # ERROR_INVALID_FUNCTION is the only fallback. Keep the selected
            # node and every ancestor direct and stable around the long-name
            # query; no sibling listing or recursive data scan is needed.
            ancestry = [(current, info), *((parent, parent.lstat()) for parent in current.parents)]
            for ancestor, before in ancestry:
                state._plain(before, name)
                state._check(ancestor == current or stat.S_ISDIR(before.st_mode),
                             "parent-collision", "Protected path parent is occupied.", name, "conflict")
                state._check(bool(before.st_dev and before.st_ino), "path-identity",
                             "Canonical fallback requires usable filesystem identities.", name)
            resolved = state._windows_long_path(current)
            for ancestor, before in ancestry:
                after = ancestor.lstat()
                state._plain(after, name)
                state._check((before.st_dev, before.st_ino, before.st_mode)
                             == (after.st_dev, after.st_ino, after.st_mode),
                             "input-drift", "Protected path ancestry changed during admission.", name)
        state._check(resolved.is_relative_to(root)
                     and resolved.relative_to(root).parts == tuple(parts[:index + 1]),
                     "path-alias", "Protected path is not its exact canonical spelling.", name, "conflict")
    return current


def _protected(reader: state._Reader, root: Path, requested: list, managed: set[str]) -> list[dict]:
    rows = state._array(requested, state.LIMITS["protected_inputs"])
    for row in rows:
        state._shape(row, {"path", "sha256"})
        state._relative(row["path"])
        state._digest(row["sha256"], nullable=True)
    state._sorted(rows, lambda row: row["path"])
    # Also reject prefix/case collisions across protected and managed/control files.
    state._paths(sorted(managed | {state.LOCK_PATH, state.GUARD_PATH, *state.MARKERS}) + [row["path"] for row in rows])
    result = []
    for row in rows:
        target = _protected_path(root, row["path"])
        if row["sha256"] is None:
            state._check(target is None, "protected-input-conflict", "Protected input was expected absent.", row["path"], "conflict")
        else:
            state._check(target is not None, "protected-input-conflict", "Selected protected input is missing.", row["path"], "conflict")
            actual = sha256(reader.read(target, row["path"])).hexdigest()
            state._check(actual == row["sha256"], "protected-input-conflict", "Selected protected input raw bytes differ.", row["path"], "conflict")
        result.append(dict(row))
    return result


def _path_budget(roots: dict[str, Path], candidate: state.Candidate,
                 old: state.InstalledLock | None, delta: list[dict], protected: list[dict], engine: dict,
                 edits: list[dict] = ()) -> dict:
    """Budget the selected writer layout without allocating IDs or directories.

    Fixed-width placeholders are length calculations only. Apply selects a real
    ID, checks exclusive absence and budgets every actual backend path.
    """
    operation = "i-" + "0" * 32
    paths: set[tuple[str, str]] = {(role, "") for role in roots}
    names = set(candidate.members) | (set(old.members) if old else set()) | {row["intent"]["path"] for row in edits}
    controls = {state.LOCK_PATH, state.GUARD_PATH, *state.MARKERS}
    for name in names | controls | {row["path"] for row in protected}:
        paths.add(("project", name))
    for name in names | {state.LOCK_PATH, *state.MARKERS}:
        parent = name.rpartition("/")[0]
        paths.add(("project", (parent + "/" if parent else "") + ".fi-" + "0" * 12))
    for row in candidate.members.values():
        paths.add(("candidate", row["path"]))
    paths.update(("candidate", name) for name in candidate.metadata_bytes)
    paths.update(("engine", row["path"]) for row in engine["files"])
    for role in ("scratch", "staging", "recovery"):
        paths.add((role, operation))
    for name in (*candidate.metadata_bytes, "plan.json", state.LOCK_PATH):
        paths.add(("scratch", operation + "/" + name))
    for row in delta:
        if row["action"] in {"add", "change"}:
            paths.add(("staging", operation + "/" + row["destination"]))
    for row in edits:
        if row["intent"]["after_content_ref"] is not None:
            paths.add(("staging", row["intent"]["after_content_ref"]))
    paths.add(("staging", operation + "/" + state.LOCK_PATH))
    paths.add(("recovery", operation + "/operation.json"))
    paths.add(("recovery", operation + "/objects/" + "0" * 64))
    maximum, longest_segment = 0, 0
    for role, name in sorted(paths):
        full_length, segment_length = state.path_budget("plan", role, roots[role], name)
        maximum, longest_segment = max(maximum, full_length), max(longest_segment, segment_length)
    return {"policy": "conservative-windows-v1", "full_path_utf16_limit": state.LIMITS["path_utf16"],
            "segment_utf16_limit": state.LIMITS["segment_utf16"], "maximum_full_path_utf16": maximum,
            "maximum_segment_utf16": longest_segment, "checked_paths": len(paths),
            "backend_certification": "not-assessed"}


PLAN_FIELDS = {"candidate_root", "candidate_identity", "expected_lock_sha256", "mode_policy",
               "scratch_root", "staging_root", "recovery_root", "durability", "protected_inputs", "project_data_action", "project_edits"}


class PlanConflict(state.InstallationError):
    def __init__(self, drift: list[dict]):
        super().__init__("owned-drift", "Every old member must match before maintenance.", outcome="conflict")
        self.diagnostics = [{"code": "owned-drift", "path": row["path"], "reason": row["reason"],
                             "next_action": "Reconcile owned state without overwriting drift, then plan again."} for row in drift]


def _prerequisites(noop: bool, windows: bool, mode_only: bool, *, reduced_macos: bool = False) -> list[dict]:
    # Stable across acquisition/first-install guard creation. Runtime observations
    # are discharged privately by apply, never smuggled into a reusable plan hash.
    rows = [
        ("candidate-provenance", "satisfied", "caller", "Available bytes/bindings match; provenance approval and source authenticity remain with caller."),
        ("durability-declaration", "satisfied", "caller",
         "macOS process-termination recovery is best effort; filesystem type and directory durability are not qualified." if reduced_macos else
         "Native filesystem/domain combination is supported; recovery survival is a caller assertion, not measured durability."),
        ("exclusive-operation-allocation", "not-required" if noop else "pending", "maintenance-writer", "Preflight actual unique paths and exclusively allocate the selected operation before managed mutation."),
        ("fresh-input-observation", "pending", "maintenance-writer", "Recompute this exact plan under a held native writer lock."),
        ("lock-publication", "not-required" if noop else "satisfied", "maintenance-writer", "Next lock fits the closed reader and selected backend; publication remains a postcondition after full member read-back."),
        ("maintenance-quiescence", "pending", "caller", "Supply a fresh exact-scope declaration; the engine cannot attest stopped activity."),
        ("mode-materialization", "not-applicable" if windows else "satisfied", "maintenance-writer",
         "mode-not-materialized: Windows inventory-only; mode-only changes do not rewrite bytes." if windows and mode_only else
         "Windows inventory-only; no ACL/executable enforcement." if windows else "Native exact 0644/0755 support; mode-only changes avoid byte replacement."),
        ("native-writer-backend", "satisfied", "maintenance-writer",
         "Temporary macOS standard-library backend: no atomic create-if-absent publication or directory flush guarantee; stop external writers." if reduced_macos else
         "Selected native primitives and filesystem/domain checks are available; this is not platform certification."),
        ("writer-engine-closure", "satisfied", "maintenance-writer", "Fixed bootstrap, executing origins, exact source closure and observed checkout HEAD match the caller pin."),
        ("writer-guard", "pending", "maintenance-writer", "Acquire the inert guard with a native OS lock; no-op cannot create a missing guard."),
    ]
    return [{"id": name, "status": status, "owner": owner, "next_action": action}
            for name, status, owner, action in sorted(rows)]


def _prepare(request: dict, reader: state._Reader, *, own_guard: bool = False) -> tuple:
    """Recompute from raw inputs. own_guard is internal held-handle provenance."""
    state._text(request["candidate_identity"])
    state._digest(request["expected_lock_sha256"], nullable=True)
    state._text(request["mode_policy"])
    state._check((os.name, request["mode_policy"]) in {("posix", "posix-permissions"), ("nt", "windows-inventory-only")},
                 "mode-platform", "Explicit mode policy is unsupported on this platform.", outcome="unsupported")
    state._check(request["project_data_action"] == "none", "project-data-action", "Only project_data_action=none is supported.", outcome="unsupported")
    durability = state._shape(request["durability"], {"declared_by", "declaration_reference", "failure_domain"})
    for value in durability.values():
        state._text(value)
    reader.listings.clear()
    roots = {role: state._root(request[role + "_root"]) for role in ("project", "engine", "candidate", "scratch", "staging", "recovery")}
    state._roots_disjoint(roots)
    state._engine(reader, roots["engine"], request["engine"])
    candidate = state.read_candidate(request["candidate_root"], _reader=reader)
    state._check(candidate.identity == request["candidate_identity"], "candidate-selection", "Candidate differs from caller-selected identity.", outcome="conflict")
    state._check(candidate.selection["schema_version"] == 3, "unsupported-write",
                 "Engine 2 writes only explicit catalog subsets; inspect legacy artifacts with their original semantics.", outcome="unsupported")
    observation = state.observe_installation(request["project_root"], candidate, _reader=reader)
    state._check(not observation.markers, "maintenance-marker", "An incomplete/inaccessible maintenance marker blocks planning.", outcome="blocked")
    old = observation.lock
    state._check((old.sha256 if old else None) == request["expected_lock_sha256"],
                 "lock-conflict", "Observed raw lock identity differs from expected hash/absence.", state.LOCK_PATH, "conflict")
    if observation.drift:
        raise PlanConflict(observation.drift)
    if old:
        state._check(old.document["mode_policy"] == request["mode_policy"], "mode-policy-transition",
                     "Changing an installed mode policy needs a separately supported transition.", outcome="unsupported")
    standalone = project_layout.standalone_completion(roots["project"], reader, lockless=old is None)
    base = project_layout.resolve(str(roots["project"]))
    if old is None and base == project_layout.LEGACY:
        raise state.InstallationError("legacy-layout-install",
                                      "The project has a legacy layout and no managed installation lock.",
                                      project_layout.LEGACY, "blocked",
                                      "Complete a reviewed manage-sub-agents layout-plan/layout-apply before first installation.")
    names = set(candidate.members) | (set(old.members) if old else set())
    state._paths(sorted(names))
    delta = member_delta(old, candidate)
    withdrawn = {row["destination"].rpartition("/")[0] for row in delta if row["action"] == "remove"
                 and row["before"]["kind"] == "runtime"
                 and row["destination"].startswith((".agents/skills/", ".claude/skills/"))
                 and row["destination"].endswith("/SKILL.md")}
    for name in observation.unknown or []:
        if any(name.startswith(prefix + "/") for prefix in withdrawn):
            unknown = roots["project"] / name.rstrip("/")
            info = unknown.lstat()
            could_discover = name.endswith(("/", "/SKILL.md")) or stat.S_ISLNK(info.st_mode) or bool(getattr(info,"st_file_attributes",0)&0x400)
            state._check(not could_discover, "legacy-discovery-collision", "Unknown managed runtime discovery subtree blocks withdrawal.", name, "conflict")
    for row in delta:
        if row["action"] == "add":
            target = reader.locate(roots["project"], row["destination"])
            state._check(target is None, "unowned-collision", "Destination exists without old inventory ownership, even if bytes match.", row["destination"], "conflict")
    # Reserved controls may have absent ancestors; locating checks aliases,
    # linked ancestors and parent occupation without creating anything.
    guard = reader.locate(roots["project"], state.GUARD_PATH)
    if standalone is not None and guard is None:
        raise state.InstallationError("layout-receipt-conflict",
                                      "The completed lockless migration is missing its writer coordination file.",
                                      state.GUARD_PATH, "conflict",
                                      "Preserve the receipts. Verify the original writer and coordination history "
                                      "with the owner. Do not create a replacement guard.")
    if guard is not None:
        info = guard.lstat()
        state._check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size == 0,
                     "guard-conflict", "Reserved coordination path is not a direct regular file.", state.GUARD_PATH, "conflict")
        state._check(old is not None or own_guard or standalone is not None, "unowned-control", "Clean install cannot adopt a preexisting coordination file.", state.GUARD_PATH, "conflict")
    protected = _protected(reader, roots["project"], request["protected_inputs"], names)
    edits, edit_objects = project_edits(reader, roots, request["project_edits"], names,
                                        [row["path"] for row in protected])
    project_inputs = project_bindings(reader, roots["project"], candidate, protected, edits, edit_objects)
    edited_names = {r["intent"]["path"] for r in edits}
    protected_map = {r["path"]:r for r in protected}
    for row in project_inputs:
        if row["path"] not in edited_names:
            protected_map[row["path"]] = row
    protected = _protected(reader, roots["project"], [protected_map[n] for n in sorted(protected_map)], names | edited_names)
    from .catalog import lock_document, operation_paths
    temporary = operation_paths(request.get("operation_only", []), project_inputs, candidate.selection["desired"])
    previous = old.document.get("operation_only", []) if old else []
    if old and "operation_only" in request:
        pending = {row["path"] for row in old.document.get("project_inputs", [])} - set(previous)
        pending -= {row["path"] for row in project_inputs} | edited_names
        state._check(not pending, "project-input-scope",
                     "Review legacy pins before changing their scope.", min(pending, default=None))
    prospective_lock = lock_document(candidate, request["engine"], old.document["installation_id"] if old else "0" * 32,
                                     request["mode_policy"], project_inputs, temporary)
    state._check(len(json_bytes(prospective_lock)) <= state.LIMITS["document_bytes"],
                 "lock-limit", "Resulting lock would exceed its reader byte limit.")
    prospective = state._lock_bytes(json_bytes(prospective_lock))
    layout = None
    if old is not None and base == project_layout.LEGACY:
        state._check(not any(row["path"].startswith(project_layout.CANONICAL + "/") for row in protected),
                     "project-layout-input", "Supply project inputs at their observed legacy paths before migration.")
        layout = project_layout.upgrade_plan(roots["project"], request["engine"], prospective, edits, protected)
    backend = Backend(roots, durability)
    budget = _path_budget(roots, candidate, old, delta, protected, request["engine"], edits)
    noop = layout is None and temporary == previous and is_noop(observation, candidate, request["mode_policy"], project_inputs, edits)
    capabilities = {item["id"] for item in candidate.selection["components"]}
    if old:
        capabilities.update(item["id"] for item in old.document["selection"]["components"])
    document = {"api_version": 2, "operation": "plan", "project_root": str(roots["project"]),
                "candidate_identity": candidate.identity, "engine": request["engine"],
                "expected_lock_sha256": request["expected_lock_sha256"], "mode_policy": request["mode_policy"],
                "roots": {role: str(roots[role]) for role in ("engine", "candidate", "scratch", "staging", "recovery")},
                "durability": durability, "project_data_action": "none", "protected_inputs": protected,
                "project_edits": edits, "project_inputs": project_inputs, "noop": noop,
                "maintenance_scope": sorted(capabilities), "delta": delta,
                "preserved_unknown": observation.unknown, "path_budget": budget,
                "prerequisites": _prerequisites(noop, os.name == "nt", any(row["action"] == "mode-only" for row in delta),
                                                reduced_macos=backend.macos)}
    if temporary:
        document["operation_only"] = temporary
    if layout is not None:
        document["project_layout"] = layout
    if standalone is not None:
        document["completed_project_layout_sha256"] = standalone
    # Snapshot caller-owned containers; later caller mutations cannot silently
    # change the returned plan without changing its advertised hash.
    raw = json_bytes(document)
    state._check(len(raw) <= state.LIMITS["document_bytes"], "plan-limit", "Plan exceeds serialization byte limit.")
    document = state._document(raw, "plan.json")
    result = {"api_version": 2, "operation": "plan", "outcome": "planned", "plan": document,
              "plan_sha256": sha256(raw).hexdigest()}
    from .installation_io import platform_diagnostics
    # Compare resolved before-migration paths: an automatic layout relocation
    # carries these pins forward and is not a caller omission. Keep advisory
    # output outside the exact plan/journal format and its accepted hash.
    notes = _project_input_notes(old, project_inputs) + platform_diagnostics()
    if notes:
        result["diagnostics"] = notes
    return result, candidate, observation, roots, backend


def _project_input_notes(old: state.InstalledLock | None, project_inputs: list[dict]) -> list[dict]:
    """Report withdrawn pins without changing caller-selected maintenance admission."""
    retained = {row["path"] for row in project_inputs}
    previous = {row["path"] for row in old.document.get("project_inputs", [])} if old else set()
    return [{"code": "project-input-omitted", "path": name,
             "reason": "A previously pinned project input is absent from the next lock; its file is not deleted by omitting the pin.",
             "next_action": "Review this withdrawal. To retain drift protection, include the path in protected_inputs or a supported project edit, then plan again."}
            for name in sorted(previous - retained)]


def plan(request: dict | bytes) -> dict:
    """Closed API 2 preview with no allocation, lock acquisition or writes."""
    try:
        request = state._request(request, "plan", PLAN_FIELDS, {"operation_only"})
        result, candidate, observation, roots, _ = _prepare(request, state._Reader())
        authorities = {a["path"] for b in candidate.selection["desired"]["bindings"] for a in b["authorities"]}
        old = observation.lock.document if observation.lock else {}
        prior = {r["path"] for r in old.get("project_inputs", [])} - set(old.get("operation_only", []))
        temporary = result["plan"].get("operation_only", [])
        result["details"] = {"input_scope": [
            {"path": name, "scope": "authority" if name in authorities else
             "operation" if name in temporary else "persistent",
             "review_previous_pin": name in prior and name not in authorities}
            for name in (r["path"] for r in result["plan"]["project_inputs"])]}
        if observation.lock is not None:
            # Advice about an existing project is outside the accepted plan,
            # including its hash, journal and locked recomputations.
            result["details"]["sub_agent_policy"] = installation_advice(roots["project"])
        return result
    except (state.InstallationError, OSError, UnicodeError, ValueError, TypeError, RecursionError, OverflowError) as exc:
        result = state._failure("plan", exc)
        if isinstance(exc, PlanConflict):
            result["diagnostics"] = exc.diagnostics
        from .installation_io import platform_diagnostics
        result["diagnostics"].extend(platform_diagnostics())
        return result


def project_edits(reader, roots, intents, managed, protected):
    """Resolve closed explicit intents; immutable staging objects are read only."""
    rows = state._array(intents, state.LIMITS["protected_inputs"])
    names = []
    for intent in rows:
        state._shape(intent, {"path", "before_sha256", "after_sha256", "after_content_ref"})
        name = project_edit_path(intent["path"])
        names.append(name)
        for key in ("before_sha256", "after_sha256"): state._digest(intent[key], nullable=True)
        state._check(intent["after_content_ref"] == ("objects/" + intent["after_sha256"] if intent["after_sha256"] else None),
                     "project-edit-object", "After content must address its exact staging transaction object.", name)
    state._sorted(rows, lambda r:r["path"])
    state._paths(sorted(managed | {state.LOCK_PATH, state.GUARD_PATH, *state.MARKERS}) + names + protected)
    result = []; objects = {}
    for intent in rows:
        name = intent["path"]; target = reader.locate(roots["project"], name)
        before = reader.read(target, name) if target is not None else None
        state._check((sha256(before).hexdigest() if before is not None else None) == intent["before_sha256"],
                     "project-edit-drift", "Project preimage differs from explicit expected bytes/absence.", name, "conflict")
        mode = "100644"
        if before is not None and os.name == "posix":
            bits = stat.S_IMODE(target.lstat().st_mode)
            state._check(bits in {0o644, 0o755}, "project-edit-mode", "Project edit requires an exactly supported mode.", name, "unsupported")
            mode = "100755" if bits == 0o755 else "100644"
        before_row = None if before is None else {"sha256":sha256(before).hexdigest(), "size":len(before), "mode":mode}
        if before is not None: objects[before_row["sha256"]] = before
        after_row = None
        if intent["after_sha256"] is not None:
            obj = reader.locate(roots["staging"], intent["after_content_ref"])
            state._check(obj is not None, "project-edit-object", "Selected staging object is missing.", name)
            after = reader.read(obj, intent["after_content_ref"])
            state._check(sha256(after).hexdigest() == intent["after_sha256"], "project-edit-object", "Staging object does not match its content address.", name)
            after_row = {"sha256":intent["after_sha256"], "size":len(after), "mode":mode}
            objects[after_row["sha256"]] = after
        result.append({"intent":dict(intent), "before":before_row, "after":after_row})
    return result, objects


def project_bindings(reader, project, candidate, protected, edits, objects):
    """Pin raw after-state inputs; authority meaning stays with the target owner."""
    from .catalog import digest
    from .content import desired_shape
    desired = candidate.selection["desired"]
    after = {r["intent"]["path"]:r["after"] for r in edits}
    before = {r["path"]:r["sha256"] for r in protected}
    bound = {name:value for name,value in before.items() if value is not None}
    for name,row in after.items():
        if row is not None: bound[name] = row["sha256"]
    for binding in desired["bindings"]:
        for authority in binding["authorities"]:
            name = authority["path"]; state._relative(name)
            if name in after:
                actual = after[name]["sha256"] if after[name] is not None else None
            else:
                target = _protected_path(project, name)
                actual = digest(reader.read(target, name)) if target is not None else None
            state._check(actual == authority["sha256"], "binding-unresolved", "Target authority bytes/after-intent differ from desired binding.", name)
            state._check(name not in bound or bound[name] == actual, "binding-unresolved", "One authority path has conflicting hashes.", name)
            bound[name] = actual
    from .project_layout import resolve
    base = resolve(str(project))
    config = base + "/framework.json"
    target = _protected_path(project, config)
    if target is not None and config not in after:
        state._check(config in before, "project-input-required", "Explicitly pin the existing framework configuration in protected_inputs.", config)
    selection_path = base + "/installation.json"
    state._check(not any(n in after for n in {".ai/custom/installation.json", ".ai/project/installation.json"} - {selection_path}), "saved-selection-layout", "Saved selection edits must use the resolved project layout.")
    if selection_path in after and after[selection_path] is not None:
        raw = objects[after[selection_path]["sha256"]]
        saved = desired_shape(state._document(raw, selection_path, canonical=False))
        state._check(saved == desired, "saved-selection-binding", "Explicit saved installation must equal this desired selection.", selection_path)
    elif selection_path in before and before[selection_path] is not None:
        saved = desired_shape(state._document(reader.read(_protected_path(project, selection_path), selection_path), selection_path, canonical=False))
        state._check(saved == desired, "saved-selection-binding", "Selected saved installation differs from desired selection.", selection_path)
    state._check(len(bound) <= state.LIMITS["protected_inputs"], "project-input-limit", "Too many project input bindings.")
    return [{"path":name,"sha256":bound[name]} for name in sorted(bound)]
