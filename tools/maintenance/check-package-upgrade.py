"""Exercise two explicitly trusted Catalog 1 / Engine 2 bundles in a fresh fixture."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".github/scripts"))
from release_common import document, require, safe_name, sha, verify_bundle

SKILL = "test-designer"
ENTRY = f".ai/core/skills/{SKILL}/SKILL.md"
SELECTION = ".ai/project/installation.json"
LOCK = ".ai/framework.lock"


def unpack(bundle, digest, destination):
    # A self-consistent ZIP alone is insufficient authority to run its Python.
    raw = (bundle / "release-manifest.json").read_bytes()
    require(sha(raw) == digest.lower(), "untrusted release manifest")
    manifest = verify_bundle(bundle)
    require(manifest == document(raw), "manifest changed during verification")
    archive = manifest["archive"]
    data = (bundle / archive["name"]).read_bytes()
    require(sha(data) == archive["sha256"], "archive changed during verification")
    with zipfile.ZipFile(BytesIO(data)) as package:
        for row in manifest["entries"]:
            name = safe_name(row["path"])
            if name.startswith(("engine/", "catalog/")) or name == "engine-pin.json":
                path = destination / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(package.read(name))
                path.chmod(row["mode"])
    return {"version": manifest["version"], "source": manifest["source"],
            "manifest_sha256": sha(raw), "archive_sha256": archive["sha256"],
            "catalog": manifest["catalog_identity"]}


def engine(package):
    return {"engine_root": str(package / "engine"),
            "engine": document((package / "engine-pin.json").read_bytes())}


def invoke(request, expected, tool="maintain_framework.py"):
    script = Path(request["engine_root"]) / "src/tools" / tool
    proc = subprocess.run([sys.executable, "-I", "-B", script], timeout=120,
                          input=json.dumps(request).encode(), stdout=subprocess.PIPE)
    reply = document(proc.stdout)
    require(proc.returncode == (1 if expected == "conflict" else 0)
            and reply["outcome"] == expected,
            f"{request['operation']} expected {expected}, got {reply.get('outcome')}: "
            f"{reply.get('diagnostics')}")
    return reply


def fixture(project, baseline):
    policy = invoke(dict(engine(baseline), operation="defaults"), "proposed",
                    "manage-sub-agents.py")["policy"]
    policy["extensions"]["fixture"] = "retain"
    custom = {"AGENTS.md": b"# Local rules\r\n", "CLAUDE.md": b"@AGENTS.md\n",
              ".codex/config.toml": b"# local settings\n",
              ".ai/project/sub-agent-policy.json": json.dumps(policy).encode(),
              ".ai/project/team.md": b"Hand-written project guidance\n"}
    for name, data in custom.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return custom


def prepare(package, identity, project, custom):
    catalog = package / "catalog"
    staging = package / "staging"
    output = package / "subsets"
    for directory in (staging / "objects", output, package / "scratch", package / "recovery"):
        directory.mkdir(parents=True)
    pins = {"identity": identity["catalog"],
            "catalog_sha256": sha((catalog / "metadata/catalog.json").read_bytes()),
            "files_sha256": sha((catalog / "metadata/catalog-files.json").read_bytes())}
    selection = {"selection_version": 2, "skill_naming": "original", "catalog": pins,
                 "skills": [SKILL], "adapters": ["claude", "codex"], "knowledge": [], "bindings": []}
    data = (json.dumps(selection, indent=2) + "\n").encode()
    ref = "objects/" + sha(data)
    (staging / ref).write_bytes(data)
    with (package / "derive.log").open("xb") as log:
        subprocess.run([sys.executable, "-I", "-B", package / "engine/src/tools/derive-subset.py",
                        "--catalog-root", catalog, "--catalog-identity", identity["catalog"],
                        "--engine-pin", package / "engine-pin.json", "--selection", staging / ref,
                        "--output-root", output, "--scratch-root", package / "scratch"],
                       stdout=log, check=True, timeout=120)
    candidate, = output.glob("subset-*")
    base = dict(engine(package), api_version=2, project_root=str(project), candidate_root=str(candidate))
    inspect = dict(base, operation="inspect")
    lock = project / LOCK
    saved = project / SELECTION
    edit = {"path": SELECTION, "before_sha256": sha(saved.read_bytes()) if saved.exists() else None,
            "after_sha256": sha(data), "after_content_ref": ref}
    build = document((candidate / "metadata/build.json").read_bytes())
    plan = dict(base, operation="plan", candidate_identity=build["identity"],
                expected_lock_sha256=sha(lock.read_bytes()) if lock.exists() else None,
                mode_policy="windows-inventory-only" if os.name == "nt" else "posix-permissions",
                scratch_root=str(package / "scratch"), staging_root=str(staging),
                recovery_root=str(package / "recovery"), project_data_action="none",
                durability=dict(declared_by="target-owner", declaration_reference="private fixture",
                                failure_domain="process-termination"),
                protected_inputs=[dict(path=p, sha256=sha(custom[p])) for p in ("AGENTS.md", "CLAUDE.md")],
                project_edits=[edit])
    return inspect, plan, selection


def install(package, identity, project, custom, previous_id=None):
    inspect, plan, selection = prepare(package, identity, project, custom)
    expected = "managed-bytes-consistent" if previous_id else "uninstalled"
    require(invoke(inspect, "inspected")["details"]["managed_state"] == expected, "unexpected baseline")
    preview = invoke(plan, "planned")
    scope = preview["plan"]["maintenance_scope"]
    require(scope == [SKILL] and not preview["plan"]["noop"], "unexpected skill scope or no upgrade")
    saved = dict(path=SELECTION, sha256=plan["project_edits"][0]["after_sha256"])
    pins = sorted([*plan["protected_inputs"], saved], key=lambda row: row["path"])
    require(preview["plan"]["project_inputs"] == pins, "project input mismatch")
    apply = dict(plan, operation="apply", expected_plan_sha256=preview["plan_sha256"],
                 maintenance=dict(declared_by="target-owner", declaration_reference="private fixture",
                                  affected_capabilities=scope, sessions_stopped=True,
                                  tools_stopped=True, external_writers_stopped=True))
    result = invoke(apply, "applied")
    after = invoke(inspect, "inspected")["details"]
    raw = (project / LOCK).read_bytes()
    lock = document(raw)
    require(after["managed_state"] == "managed-bytes-consistent"
            and result["details"]["lock_sha256"] == sha(raw)
            and lock["candidate_identity"] == plan["candidate_identity"]
            and lock["engine"] == plan["engine"] and lock["project_inputs"] == pins
            and lock["selection"]["source"]["commit"] == identity["source"]["commit"]
            and lock["selection"]["desired"] == selection
            and sha((project / SELECTION).read_bytes()) == saved["sha256"],
            "installed identity, pins or selection changed")
    require(lock["installation_id"], "missing installation ID")
    if previous_id:
        require(lock["installation_id"] == previous_id, "installation ID changed")
    require(all((project / p).read_bytes() == data for p, data in custom.items()), "custom file changed")
    require(after["owned"] == lock["inventory"]["files"], "inventory mismatch")
    owned = {row["destination"]: row["sha256"] for row in after["owned"]}
    require({ENTRY, f".agents/skills/{SKILL}/SKILL.md", f".claude/skills/{SKILL}/SKILL.md"} <= owned.keys(),
            "missing skill or adapter")
    for name, digest in owned.items():
        require(sha((project / safe_name(name)).read_bytes()) == digest, "installed drift: " + name)
    identity.update(owned=len(owned), lock_sha256=sha(raw), installation_id=lock["installation_id"])
    return inspect, plan


def check_drift(project, inspect, plan):
    # Only damage a disposable copy. Leave the successfully upgraded target intact.
    copy = shutil.copytree(project, project.with_name("drift"))
    with (copy / ENTRY).open("ab") as changed:
        changed.write(b"\nlocal change\n")

    def snapshot():
        return {p.relative_to(copy): sha(p.read_bytes()) for p in copy.rglob("*") if p.is_file()}

    before = snapshot()
    observed = invoke(dict(inspect, project_root=str(copy)), "inspected")["details"]
    require(observed["managed_state"] == "drift" and observed["drift"] == [
        {"path": ENTRY, "reason": "member-drift"}], "drift was not identified")
    refusal = invoke(dict(plan, project_root=str(copy)), "conflict")
    require(not refusal["changed"] and any(row["code"] == "owned-drift" and row["path"] == ENTRY
                                          for row in refusal["diagnostics"]), "wrong refusal")
    require(snapshot() == before, "inspection or refused plan mutated the drift fixture")


def fresh_root(requested, bundles):
    require(requested.is_absolute() and ".." not in requested.parts, "use a direct absolute work root")
    # Some Windows RAM disks support lstat but not GetFinalPathNameByHandle.
    # Reject links and junctions on the entire existing path before creating the leaf.
    for parent in requested.parents:
        info = parent.lstat()
        linked = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        require(stat.S_ISDIR(info.st_mode) and not linked, "work parent must be a direct directory")
    for source in (ROOT, *bundles):
        require(not requested.is_relative_to(Path(os.path.abspath(source))),
                "keep the fixture outside the repository and bundles")
        require(not any(parent.samefile(source) for parent in requested.parents),
                "work parent aliases the repository or a bundle")
    requested.mkdir()
    return requested


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", nargs=2, metavar=("BUNDLE", "MANIFEST_SHA256"), required=True)
    parser.add_argument("--target", nargs=2, metavar=("BUNDLE", "MANIFEST_SHA256"), required=True)
    parser.add_argument("--target-origin", choices=("candidate", "draft", "public"), required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    args = parser.parse_args()
    started = time.monotonic()
    root = fresh_root(args.work_root, [Path(args.baseline[0]), Path(args.target[0])])
    tmp = root / "tmp"
    tmp.mkdir()
    os.environ.update(TMP=str(tmp), TEMP=str(tmp), TMPDIR=str(tmp))
    require(Path(tempfile.gettempdir()).samefile(tmp), "temporary directory unavailable")
    old = unpack(Path(args.baseline[0]), args.baseline[1], root / "old")
    new = unpack(Path(args.target[0]), args.target[1], root / "new")
    require(old["source"]["tag"] and old["catalog"] != new["catalog"], "expected a distinct tagged baseline")
    if args.target_origin != "candidate":
        require(new["source"]["tag"], "a snapshot cannot be a draft or public release")

    project = root / "project"
    custom = fixture(project, root / "old")
    install(root / "old", old, project, custom)
    inspect, plan = install(root / "new", new, project, custom, old["installation_id"])
    repeat = dict(plan, expected_lock_sha256=new["lock_sha256"], project_edits=[],
                  protected_inputs=document((project / LOCK).read_bytes())["project_inputs"])
    require(invoke(repeat, "planned")["plan"]["noop"], "repeat plan proposes changes")
    check_drift(project, inspect, repeat)
    print(json.dumps(dict(baseline=old, target=new, declared_origin=args.target_origin,
                          custom_files=len(custom), repeat="noop", drift="refused",
                          platform=sys.platform, python=sys.version.split()[0],
                          seconds=round(time.monotonic() - started, 3)), indent=2))


if __name__ == "__main__":
    main()
