#!/usr/bin/env python3
"""Offline release transport fixtures using synthetic bundles and provider replies."""
import copy
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import yaml

SCRIPTS = Path(__file__).absolute().parents[2] / ".github/scripts"
sys.path.insert(0, str(SCRIPTS))
import release_common as common
import native_tools
from release_tool_assets import refactor_notices, tool_asset_sources


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


draft = load("draft_release", "draft-release.py")
builder = load("build_release", "build-release.py")
SOURCE = {"tag": "v0.19.0-rc.3", "tag_object": "a" * 40, "commit": "b" * 40}
README_TEMPLATE = "# ${label}\nSource: ${source_commit}\nCatalog: ${catalog_identity}\nVersion: ${release_version}\n"
GENERATED_TEMPLATE = README_TEMPLATE + "\n${package_classification}\n\n${adapter_rows}\n"
ADAPTERS = [{"id": name, "version": "0.1.0", "members": ["entry.md.template"], "template": "entry.md.template"}
            for name in ("claude", "codex")]
ROOT = SCRIPTS.parents[1]
CURRENT_ENGINE = common.engine_files(lambda name: (ROOT / name).read_bytes())
ENGINE_BYTES = {name: (ROOT / name).read_bytes() for name in CURRENT_ENGINE}
PE_HEADER = b'MZ' + bytes(58) + (64).to_bytes(4, 'little') + b'PE\0\0'
ARM64_MACHO = b'\xcf\xfa\xed\xfe\x0c\x00\x00\x01'


def readme_source(template=README_TEMPLATE):
    raw = template.encode("utf-8")
    return {"path": common.README_SOURCE_PATH, "commit": SOURCE["commit"],
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
            "sha256": common.sha(raw), "size": len(raw), "template_utf8": template}


def fixture(directory, *, schema=common.SCHEMA, readme_override=None, catalog_source=None,
            engine_members=None, engine_bytes=None, adapters=None, missing_adapter_member=False,
            missing_generation_member=None, extra_generation_member=None, linux_mode=0o755,
            formatting='script', macos_mode=0o755,
            generation_mode="framework-dependent-coreclr-single-file", macos_binary=ARM64_MACHO + b'fixture'):
    engine_names = list(CURRENT_ENGINE if engine_members is None else engine_members)
    engine_bytes = ENGINE_BYTES if engine_bytes is None else engine_bytes
    macos = schema in (common.MACOS_SCHEMA, common.REFACTOR_SCHEMA)
    standalone = schema == common.STANDALONE_SCHEMA or macos
    with_generation = schema == common.SCHEMA or standalone
    members = {n: engine_bytes.get(n, b"engine") for n in engine_names}
    pin = {"id": "framework-managed-installation", "version": "2.0.0", "source_commit": SOURCE["commit"],
           "files": [{"path": n, "sha256": common.sha(members[n])} for n in engine_names]}
    pin_raw = common.encoded(pin)
    payload = {"engine/" + n: (members[n], 0o644) for n in engine_names}
    payload["engine/engine.json"] = (common.encoded({"engine": pin, "engine_package_version": 1}), 0o644)
    payload["engine-pin.json"] = (pin_raw, 0o644)
    catalog = {"source": {"commit": SOURCE["commit"]}, "release_version": "0.19.0-rc.3"}
    if schema == common.ADAPTER_SCHEMA or with_generation:
        catalog["adapters"] = copy.deepcopy(ADAPTERS if adapters is None else adapters)
    payload["catalog/metadata/catalog.json"] = (common.encoded(catalog), 0o644)
    catalog_files = []
    if schema == common.ADAPTER_SCHEMA or with_generation:
        for adapter in catalog["adapters"]:
            for member in adapter.get("members", []):
                if missing_adapter_member:
                    continue
                name, raw = f"adapters/{adapter['id']}/{member}", b"Runtime entry template\n"
                payload["catalog/" + name] = (raw, 0o644)
                catalog_files.append({"path": name, "source": {"path": "src/" + name, "size": len(raw), "sha256": common.sha(raw)}})
    if catalog_source is not None:
        name, raw = "packages/skill/reviewer/README.md", b"Selected resource\n"
        payload["catalog/" + name] = (raw, 0o644)
        catalog_files.append({"path": name, "source": {"path": catalog_source, "size": len(raw), "sha256": common.sha(raw)}})
    payload["catalog/metadata/catalog-files.json"] = (common.encoded({"files": catalog_files}), 0o644)
    inputs = {n: common.sha(payload["catalog/" + n][0]) for n in ("metadata/catalog.json", "metadata/catalog-files.json")}
    identity_raw = (json.dumps(inputs, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    ident = f"catalog:1:0.19.0-rc.3:{SOURCE['commit']}:{common.sha(identity_raw)}"
    payload["catalog/metadata/build.json"] = (common.encoded({"identity": ident, "identity_inputs": inputs, "artifact_kind": "catalog"}), 0o644)
    template = GENERATED_TEMPLATE if schema == common.ADAPTER_SCHEMA or with_generation else README_TEMPLATE
    readme = (common.render_readme(template, SOURCE, ident, "0.19.0-rc.3", catalog.get("adapters"))
              if schema != common.LEGACY_SCHEMA else b"Generic legacy package\n")
    payload["README.md"] = (readme if readme_override is None else readme_override, 0o644)
    if with_generation:
        generated = {
            "install-generation.py": b"installer", "README.md": b"usage", "snippets/README.md": b"usage",
            "snippets/win-x64/SnippetTool.exe": b"MZ windows",
            "snippets/linux-x64/SnippetTool": b"\x7fELF linux",
            "templates/AICF.Dotnet.Templates.0.19.0-rc.3.nupkg": b"template-package",
        }
        snip_rids = ['win-x64', 'linux-x64']
        if macos:
            snip_rids.append('osx-arm64')
            generated['snippets/osx-arm64/SnippetTool'] = macos_binary
        for rid in snip_rids:
            prefix = 'snippets/' + rid + '/'
            generated[prefix + 'README.md'] = b'usage'
            generated[prefix + 'snippets/example.snippet'] = b'Example'
            generated[prefix + 'snippets/catalog.json'] = common.encoded({
                'snippets': [{'bodyFile': 'example.snippet'}]})
        generation = {"schema": "aicf-generation/1", "source_commit": SOURCE["commit"],
                      "version": "0.19.0-rc.3", "runtimes": snip_rids,
                      "mode": generation_mode, "files": []}
        if formatting == 'script':
            generation['formatting'] = {"kind": "dotnet-format-script"}
            generated.update({"formatting/Format-Dotnet.ps1": b"script",
                              "formatting/README.md": b"format usage"})
        if formatting in ('windows', 'native'):
            generation['formatting'] = {"runtimes": ["win-x64"], "sdk_version": "10.0.403"}
            generated.update({"formatting/win-x64/FormatTool.exe": b"formatter",
                              "formatting/win-x64/README.md": b"format usage"})
        if formatting == 'native':
            generation['formatting'] = {"runtimes": ["win-x64", "osx-arm64"],
                                        "sdk_versions": {"win-x64": "10.0.403", "osx-arm64": "10.0.400"}}
            generated.update({"formatting/osx-arm64/FormatTool": b"mac formatter",
                              "formatting/osx-arm64/README.md": b"format usage"})
        if missing_generation_member:
            del generated[missing_generation_member]
        if extra_generation_member:
            generated[extra_generation_member] = b'extra file'
        for name, data in sorted(generated.items()):
            mode = (linux_mode if name == 'snippets/linux-x64/SnippetTool' else
                    macos_mode if name in ('snippets/osx-arm64/SnippetTool', 'formatting/osx-arm64/FormatTool') else 0o644)
            generation["files"].append(common.entry(name, data, mode))
            payload["generation/" + name] = (data, mode)
        payload["generation/generation.json"] = (common.encoded(generation), 0o644)
    payload["content-hashes.json"] = (common.encoded([common.entry(n, b, m) for n, (b, m) in sorted(payload.items())]), 0o644)
    archive = directory / "framework.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        for name, (raw, mode) in sorted(payload.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | mode) << 16
            zipped.writestr(info, raw)
    raw = archive.read_bytes()
    manifest = {"schema": schema, "source": copy.deepcopy(SOURCE), "version": "0.19.0-rc.3",
        "catalog_identity": ident, "engine_pin_sha256": common.sha(pin_raw),
        "archive": {"name": archive.name, "size": len(raw), "sha256": common.sha(raw)},
        "entries": [common.entry(n, b, m) for n, (b, m) in sorted(payload.items())],
        "provenance": {"repository": "owner/repo", "workflow": common.WORKFLOW,
            "tooling_commit": "c" * 40, "workflow_commit": "c" * 40, "run_id": "123", "run_attempt": "1"}}
    if schema != common.LEGACY_SCHEMA:
        manifest["provenance"]["readme_source"] = readme_source(template)
    if standalone:
        manifest["standalone_tools"] = []
        refactor_rids = common.REFACTOR_RIDS if schema == common.REFACTOR_SCHEMA else common.LEGACY_REFACTOR_RIDS
        for name, source_path in tool_asset_sources(manifest["version"], macos=macos, refactor_rids=refactor_rids).items():
            if source_path.endswith("/notices.zip"):
                asset = refactor_notices({"README.md": b"help", "THIRD-PARTY-NOTICES.txt": b"notices",
                                          "licenses/package/LICENSE.txt": b"license"})
            elif source_path.startswith("refactoring/"):
                windows = PE_HEADER + b"\x64\x86" if schema == common.REFACTOR_SCHEMA else b"MZ refactor"
                asset = {"win-x64": windows, "osx-arm64": ARM64_MACHO + b"refactor",
                         "linux-x64": b"\x7fELF\x02\x01" + bytes(12) + b"\x3e\x00"}[source_path.split("/")[1]]
            else:
                asset = payload[source_path][0]
            digest = common.sha(asset)
            (directory / name).write_bytes(asset)
            (directory / (name + ".sha256")).write_bytes(f"{digest}  {name}\n".encode())
            manifest["standalone_tools"].append({"name": name, "size": len(asset), "sha256": digest})
    (directory / "release-manifest.json").write_bytes(common.encoded(manifest))
    (directory / "framework.zip.sha256").write_text(f"{common.sha(raw)}  framework.zip\n", encoding="utf-8", newline="\n")
    return manifest


class FakeGitHub:
    repository = "owner/repo"

    def __init__(self, manifest, raw, existing=True):
        self.source = copy.deepcopy(SOURCE)
        self.release = {"id": 1, "draft": True, "tag_name": SOURCE["tag"],
                        "body": draft.marker(manifest, raw) + "\nHuman edited notes", "name": "Human title",
                        "html_url": "https://example.invalid/draft"} if existing else None
        self.assets = {}
        self.data = {}
        self.writes = []
        self.fail_upload = False
        self.publish_before_write = False

    def pages(self, path):
        return ([copy.deepcopy(self.release)] if self.release else []) if path == "/releases" else list(self.assets.values())

    def request(self, method, path, data=None, binary=False):
        if method == "POST":
            self.writes.append((method, path, data))
            if path == "/releases":
                self.release = dict(data, id=1, html_url="https://example.invalid/draft")
                return copy.deepcopy(self.release)
            if self.fail_upload:
                raise ValueError("HTTP 502; simulated partial upload")
            name = draft.urllib.parse.parse_qs(draft.urllib.parse.urlsplit(path).query)["name"][0]
            index = len(self.assets) + 1
            asset = {"name": name, "id": index, "size": len(data), "state": "uploaded"}
            self.assets[name] = asset
            self.data[index] = data
            return asset
        if path.startswith("/git/ref/tags/"):
            return {"ref": "refs/tags/" + SOURCE["tag"], "object": {"type": "tag", "sha": self.source["tag_object"]}}
        if path.startswith("/git/tags/"):
            return {"sha": self.source["tag_object"], "tag": SOURCE["tag"],
                    "object": {"type": "commit", "sha": self.source["commit"]}}
        if path == "/releases/1":
            if self.publish_before_write:
                self.release["draft"] = False
            return copy.deepcopy(self.release)
        if path.startswith("/releases/assets/"):
            return self.data[int(path.rsplit("/", 1)[1])]
        raise AssertionError(path)


class ReleaseContracts(unittest.TestCase):
    def setUp(self):
        offline = patch.object(draft.urllib.request.OpenerDirector, "open",
                               side_effect=AssertionError("release-tool tests must stay offline"))
        offline.start()
        self.addCleanup(offline.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.manifest = fixture(self.directory)
        self.raw = (self.directory / "release-manifest.json").read_bytes()

    def tearDown(self):
        self.temp.cleanup()

    def api(self, existing=True):
        return FakeGitHub(self.manifest, self.raw, existing)

    def deliver(self, api):
        receipt = {}
        draft.deliver(api, self.directory, self.manifest, receipt)
        return receipt

    def test_actual_zip_raw_inventory(self):
        self.assertEqual(common.verify_bundle(self.directory, SOURCE), self.manifest)

    def test_native_and_host_runtime_bundles_remain_valid(self):
        for mode in ('native-aot', 'framework-dependent-coreclr-single-file'):
            with self.subTest(mode=mode):
                expected = fixture(self.directory, generation_mode=mode)
                self.assertEqual(common.verify_bundle(self.directory), expected)

    def test_standalone_assets_are_verified_and_delivered_with_the_draft(self):
        self.manifest = fixture(self.directory, schema=common.STANDALONE_SCHEMA, generation_mode="native-aot")
        self.raw = (self.directory / "release-manifest.json").read_bytes()
        self.assertEqual(common.verify_bundle(self.directory, SOURCE), self.manifest)
        api = self.api(existing=False)
        receipt = self.deliver(api)
        self.assertEqual(receipt["outcome"], "draft-ready")
        uploaded = {asset["name"] for asset in receipt["assets"]}
        for row in self.manifest["standalone_tools"]:
            self.assertIn(row["name"], uploaded)
            self.assertIn(row["name"] + ".sha256", uploaded)

    def test_standalone_snippet_must_match_the_verified_bundled_executable(self):
        manifest = fixture(self.directory, schema=common.STANDALONE_SCHEMA, generation_mode="native-aot")
        row = manifest["standalone_tools"][0]
        name = row["name"]
        raw = b"MZ another executable"
        row.update(size=len(raw), sha256=common.sha(raw))
        (self.directory / name).write_bytes(raw)
        (self.directory / (name + ".sha256")).write_bytes(f"{row['sha256']}  {name}\n".encode())
        (self.directory / "release-manifest.json").write_bytes(common.encoded(manifest))
        with self.assertRaisesRegex(ValueError, "differs from bundled bytes"):
            common.verify_bundle(self.directory)

    def test_macos_bundle_and_standalone_with_checksum_reach_the_draft(self):
        self.manifest = fixture(self.directory, schema=common.MACOS_SCHEMA, generation_mode='native-aot')
        self.raw = (self.directory / 'release-manifest.json').read_bytes()
        self.assertEqual(common.verify_bundle(self.directory, SOURCE), self.manifest)
        receipt = self.deliver(self.api(existing=False))
        name = 'SnippetTool-0.19.0-rc.3-osx-arm64'
        self.assertEqual(receipt['outcome'], 'draft-ready')
        self.assertTrue({name, name + '.sha256'} <= {asset['name'] for asset in receipt['assets']})
        # Even a self-consistent replacement asset still has to match the ZIP.
        row = next(row for row in self.manifest['standalone_tools'] if row['name'] == name)
        raw = ARM64_MACHO + b'different executable'
        row.update(size=len(raw), sha256=common.sha(raw))
        (self.directory / name).write_bytes(raw)
        (self.directory / (name + '.sha256')).write_bytes(f"{row['sha256']}  {name}\n".encode())
        (self.directory / 'release-manifest.json').write_bytes(common.encoded(self.manifest))
        with self.assertRaisesRegex(ValueError, 'differs from bundled bytes'):
            common.verify_bundle(self.directory)

    def test_refactor_downloads_include_per_host_notices_and_checksums(self):
        self.manifest = fixture(self.directory, schema=common.REFACTOR_SCHEMA, generation_mode='native-aot')
        self.raw = (self.directory / 'release-manifest.json').read_bytes()
        self.assertEqual(common.verify_bundle(self.directory, SOURCE), self.manifest)
        receipt = self.deliver(self.api(existing=False))
        expected = {f'RefactorTool-0.19.0-rc.3-{rid}{suffix}{checksum}'
                    for rid in ('win-x64', 'linux-x64', 'osx-arm64')
                    for suffix in ('.exe' if rid == 'win-x64' else '', '-notices.zip')
                    for checksum in ('', '.sha256')}
        self.assertEqual({item['name'] for item in receipt['assets'] if item['name'].startswith('RefactorTool-')}, expected)
        self.manifest['standalone_tools'] = [row for row in self.manifest['standalone_tools']
                                             if not row['name'].endswith('linux-x64-notices.zip')]
        (self.directory / 'release-manifest.json').write_bytes(common.encoded(self.manifest))
        with self.assertRaisesRegex(ValueError, 'standalone tool inventory'):
            common.verify_bundle(self.directory)

    def test_wrong_refactor_host_is_rejected_even_with_matching_checksum(self):
        for rid, raw in [('win-x64.exe', PE_HEADER + b'\x64\xaa'), ('win-x64.exe', b'MZ'),
                         ('osx-arm64', b'MZ refactor'), ('linux-x64', b'\x7fELF\x02\x01' + bytes(12) + b'\xb7\x00')]:
            with self.subTest(rid=rid):
                manifest = fixture(self.directory, schema=common.REFACTOR_SCHEMA, generation_mode='native-aot')
                name = f'RefactorTool-0.19.0-rc.3-{rid}'
                row = next(row for row in manifest['standalone_tools'] if row['name'] == name)
                row.update(size=len(raw), sha256=common.sha(raw))
                (self.directory / name).write_bytes(raw)
                (self.directory / (name + '.sha256')).write_bytes(f"{row['sha256']}  {name}\n".encode())
                (self.directory / 'release-manifest.json').write_bytes(common.encoded(manifest))
                with self.assertRaisesRegex(ValueError, 'standalone (executable format|Linux x64 architecture|Windows x64 architecture)'):
                    common.verify_bundle(self.directory)

    def test_macos_bundle_requires_executable_mode_and_complete_catalog(self):
        for changes, error in (({'macos_mode': 0o644}, 'osx-arm64 snippet executable mode'),
                               ({'missing_generation_member': 'snippets/osx-arm64/snippets/example.snippet'},
                                'single-file generation layout'),
                               ({'macos_binary': b'\xcf\xfa\xed\xfe\x07\x00\x00\x01'}, 'standalone executable format')):
            with self.subTest(changes=changes):
                fixture(self.directory, schema=common.MACOS_SCHEMA, generation_mode='native-aot', **changes)
                with self.assertRaisesRegex(ValueError, error):
                    common.verify_bundle(self.directory)

    def test_incomplete_snippet_layout_rejected_even_with_consistent_inventory(self):
        for name in ('SnippetTool', 'README.md', 'snippets/catalog.json', 'snippets/example.snippet'):
            with self.subTest(name=name):
                fixture(self.directory, missing_generation_member='snippets/linux-x64/' + name)
                with self.assertRaises(ValueError):
                    common.verify_bundle(self.directory)

    def test_loose_runtime_file_rejected_even_with_consistent_inventory(self):
        for name in ('snippets/linux-x64/libcoreclr.so', 'formatting/win-x64/System.Runtime.dll'):
            with self.subTest(name=name):
                fixture(self.directory, extra_generation_member=name)
                with self.assertRaisesRegex(ValueError, 'single-file generation layout'):
                    common.verify_bundle(self.directory)

    def test_missing_formatting_script_or_manual_rejected_even_with_consistent_inventory(self):
        for name in ('Format-Dotnet.ps1', 'README.md'):
            with self.subTest(name=name):
                fixture(self.directory, missing_generation_member='formatting/' + name)
                with self.assertRaisesRegex(ValueError, 'single-file generation layout'):
                    common.verify_bundle(self.directory)

    def test_prior_generation_bundle_without_formatting_remains_valid(self):
        expected = fixture(self.directory, formatting=None,
                           generation_mode="self-contained-coreclr-single-file")
        self.assertEqual(common.verify_bundle(self.directory), expected)

    def test_prior_windows_only_formatting_remains_valid(self):
        expected = fixture(self.directory, formatting='windows',
                           generation_mode="self-contained-coreclr-single-file")
        self.assertEqual(common.verify_bundle(self.directory), expected)

    def test_prior_native_formatting_remains_valid_and_requires_executable_mode(self):
        expected = fixture(self.directory, formatting='native', generation_mode="native-aot")
        self.assertEqual(common.verify_bundle(self.directory), expected)
        fixture(self.directory, formatting='native', macos_mode=0o644)
        with self.assertRaisesRegex(ValueError, 'formatting executable mode'):
            common.verify_bundle(self.directory)

    def test_non_executable_linux_apphost_rejected(self):
        fixture(self.directory, linux_mode=0o644)
        with self.assertRaisesRegex(ValueError, 'executable mode'):
            common.verify_bundle(self.directory)

    def test_source_manifest_mismatch(self):
        with self.assertRaisesRegex(ValueError, "source/manifest"):
            common.verify_bundle(self.directory, dict(SOURCE, commit="d" * 40))

    def test_corrupted_archive(self):
        with (self.directory / "framework.zip").open("ab") as stream:
            stream.write(b"corruption")
        with self.assertRaisesRegex(ValueError, "size/hash"):
            common.verify_bundle(self.directory)

    def test_corrupted_catalog_identity(self):
        self.manifest["catalog_identity"] = "wrong"
        (self.directory / "release-manifest.json").write_bytes(common.encoded(self.manifest))
        with self.assertRaisesRegex(ValueError, "catalog identity"):
            common.verify_bundle(self.directory)

    def test_safe_archive_paths(self):
        for path in ("../escape", "/absolute", "engine\\escape", "a//b", "a/CON", "a/."):
            with self.subTest(path=path), self.assertRaises(ValueError):
                common.safe_name(path)

    def test_annotated_tag_exact_identity(self):
        outputs = [b"tag\n", (SOURCE["tag_object"] + "\n").encode(),
                   f"object {SOURCE['commit']}\ntype commit\ntag {SOURCE['tag']}\n\nannotation".encode()]
        with patch.object(common, "git", side_effect=outputs):
            self.assertEqual(common.identity(self.directory, tag=SOURCE["tag"]), SOURCE)

    def test_lightweight_tag_refused(self):
        with patch.object(common, "git", return_value=b"commit\n"), self.assertRaisesRegex(ValueError, "annotated"):
            common.identity(self.directory, tag=SOURCE["tag"])

    def test_tag_source_mismatch(self):
        outputs = [b"tag\n", (SOURCE["tag_object"] + "\n").encode(),
                   f"object {SOURCE['commit']}\ntype commit\ntag {SOURCE['tag']}\n\nannotation".encode()]
        with patch.object(common, "git", side_effect=outputs), self.assertRaisesRegex(ValueError, "source/tag"):
            common.identity(self.directory, source_commit="d" * 40, tag=SOURCE["tag"])

    def test_engine_declarations_must_agree(self):
        first = repr(tuple(sorted((*common.ENGINE_DECLARATIONS, "src/a.py")))).encode()
        second = repr(tuple(sorted((*common.ENGINE_DECLARATIONS, "src/b.py")))).encode()
        with patch.object(builder, "git", side_effect=[b"ENGINE_FILES = " + first, b"ENGINE_FILES = " + second]):
            with self.assertRaisesRegex(ValueError, "declarations disagree"):
                builder.engine_pin(self.directory, SOURCE["commit"])

    def test_engine_rejects_root_build_tools_before_reading_payload(self):
        members=tuple(sorted([f"src/a{i:02}.py" for i in range(22)]+['tools/build-catalog.py']))
        with patch.object(builder, 'git', return_value=('ENGINE_FILES = '+repr(members)).encode()) as git_read:
            with self.assertRaisesRegex(ValueError, 'product-only'):
                builder.engine_pin(self.directory,SOURCE['commit'])
            self.assertEqual(git_read.call_count,1)

    def test_current_engine_pin_uses_exact_selected_source_bytes(self):
        for name, raw in ENGINE_BYTES.items():
            target = self.directory / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        def selected_blob(repository, command, reference):
            self.assertEqual(command, "show")
            self.assertTrue(reference.startswith(SOURCE["commit"] + ":"))
            return ENGINE_BYTES[reference.split(":", 1)[1]]
        with patch.object(builder, "git", side_effect=selected_blob):
            pin = builder.engine_pin(self.directory, SOURCE["commit"])
            self.assertEqual([r["path"] for r in pin["files"]], list(CURRENT_ENGINE))
            self.assertEqual([r["sha256"] for r in pin["files"]],
                             [common.sha(ENGINE_BYTES[n]) for n in CURRENT_ENGINE])
            (self.directory / CURRENT_ENGINE[0]).write_bytes(b"working tree drift")
            with self.assertRaisesRegex(ValueError, "differs from selected Git blob"):
                builder.engine_pin(self.directory, SOURCE["commit"])

    def test_engine_declarations_fail_closed_before_reading_members(self):
        owners = tuple(sorted(common.ENGINE_DECLARATIONS))
        bad = ((), list(owners), owners[::-1], owners + owners[-1:],
               tuple(sorted((*owners, "src/../tools/escape.py"))),
               tuple(sorted((*owners, "src/CON.py"))),
               tuple(sorted((*owners, "src/Case.py", "src/case.py"))),
               tuple(sorted((*owners, "src/"))),
               (True,), ("src/only.py",))
        sources = ["ENGINE_FILES = " + repr(value) for value in bad]
        sources += ["ENGINE_FILES = tuple(['src/a.py'])", "ENGINE_FILES = ('src/a.py',)\nENGINE_FILES = ()",
                    "ENGINE_FILES = (untrusted(),)", "ENGINE_FILES = (", "untrusted()"]
        for source in sources:
            with self.subTest(source=source), patch.object(builder, "git", return_value=source.encode()) as read:
                with self.assertRaises(ValueError):
                    builder.engine_pin(self.directory, SOURCE["commit"])
                self.assertEqual(read.call_count, 1)

    def test_engine_pin_and_archive_cannot_change_declared_members(self):
        missing = tuple(n for n in CURRENT_ENGINE if n != "src/distribution/data.py")
        mutations = (missing, tuple(sorted((*CURRENT_ENGINE, "src/extra.py"))),
                     tuple(sorted((*missing, "src/substitute.py"))), CURRENT_ENGINE[::-1],
                     CURRENT_ENGINE + (CURRENT_ENGINE[-1],))
        for members in mutations:
            with self.subTest(members=members):
                fixture(self.directory, engine_members=members)
                with self.assertRaisesRegex(ValueError, "engine pin closure"):
                    common.verify_bundle(self.directory)

    def test_archive_declaration_disagreement_is_rejected_even_with_matching_hashes(self):
        changed = dict(ENGINE_BYTES)
        changed[common.ENGINE_DECLARATIONS[0]] = ("ENGINE_FILES = " + repr(tuple(
            n for n in CURRENT_ENGINE if n != "src/distribution/data.py"))).encode()
        fixture(self.directory, engine_bytes=changed)
        with self.assertRaisesRegex(ValueError, "declarations disagree"):
            common.verify_bundle(self.directory)

    def test_previous_23_member_declaration_contract_remains_readable(self):
        members = tuple(sorted((*common.ENGINE_DECLARATIONS, *(f"src/module{i:02}.py" for i in range(21)))))
        raw = ("ENGINE_FILES = " + repr(members)).encode()
        source_bytes = {n: raw for n in common.ENGINE_DECLARATIONS}
        expected = fixture(self.directory, engine_members=members, engine_bytes=source_bytes)
        self.assertEqual(common.verify_bundle(self.directory), expected)

    def test_current_engine_has_relocated_consumer_entries_and_no_build_cli(self):
        import ast
        root=SCRIPTS.parents[1]
        declarations=[]
        for name in ('src/tools/maintain_framework.py','src/distribution/installation_state.py'):
            tree=ast.parse((root/name).read_text(encoding='utf-8'))
            node=next(n for n in tree.body if isinstance(n,ast.Assign)
                      and any(isinstance(t,ast.Name) and t.id=='ENGINE_FILES' for t in n.targets))
            declarations.append(ast.literal_eval(node.value))
        self.assertEqual(declarations[0],declarations[1])
        self.assertTrue(all(n.startswith('src/') and not Path(n).name.startswith('build-') for n in declarations[0]))
        self.assertTrue({'src/tools/derive-subset.py','src/tools/reinstall-framework.py',
                         'src/tools/maintain_framework.py'}<=set(declarations[0]))

    def test_v2_requires_readme_source_and_rejects_unknown_envelope(self):
        for defect in ('missing', 'schema'):
            manifest = copy.deepcopy(self.manifest)
            if defect == 'missing':
                manifest['provenance'].pop('readme_source')
            else:
                manifest['schema'] = 'framework-release-assets/999'
            (self.directory / 'release-manifest.json').write_bytes(common.encoded(manifest))
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                common.verify_bundle(self.directory)

    def test_readme_source_identity_and_raw_bytes_are_verified(self):
        defects = {'path': 'tools/release-readme.md', 'commit': 'd' * 40,
                   'git_blob': 'e' * 40, 'sha256': 'f' * 64,
                   'size': True, 'template_utf8': README_TEMPLATE + 'changed'}
        for field, value in defects.items():
            manifest = copy.deepcopy(self.manifest)
            manifest['provenance']['readme_source'][field] = value
            (self.directory / 'release-manifest.json').write_bytes(common.encoded(manifest))
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'README source'):
                common.verify_bundle(self.directory)
        manifest = copy.deepcopy(self.manifest)
        manifest['provenance']['readme_source']['extra'] = 'not allowed'
        (self.directory / 'release-manifest.json').write_bytes(common.encoded(manifest))
        with self.assertRaisesRegex(ValueError, 'README source fields'):
            common.verify_bundle(self.directory)

    def test_self_consistent_archive_cannot_replace_rendered_readme(self):
        fixture(self.directory, readme_override=b'Changed README with matching ZIP and content hashes.\n')
        with self.assertRaisesRegex(ValueError, 'README rendered bytes'):
            common.verify_bundle(self.directory)

    def test_source_template_generates_stable_rc_and_snapshot_context(self):
        template = (ROOT / common.README_SOURCE_PATH).read_text(encoding='utf-8')
        for tag, release_version, expected in (
                ('v0.22.0', '0.22.0', 'stable'),
                ('v0.22.0-rc.1', '0.22.0-rc.1', 'release-candidate'),
                (None, '0.0.0-rc.123', 'snapshot')):
            with self.subTest(tag=tag):
                source = dict(SOURCE, tag=tag, tag_object=SOURCE['tag_object'] if tag else None)
                raw = common.render_readme(template, source, 'catalog-id', release_version, ADAPTERS).decode()
                self.assertIn('(' + expected + ')' , raw)
                self.assertIn('check GitHub for publication status', raw)
                self.assertIn('Select both `claude` and `codex`', raw)
                self.assertIn('| `claude` | `0.1.0` |', raw)
                self.assertIn('| `codex` | `0.1.0` |', raw)
                self.assertNotIn('${', raw)
                if tag:
                    self.assertNotIn('development snapshot', raw)
                    self.assertNotIn('Snapshot builds are development artifacts', raw)
                    self.assertNotIn('numeric rc.N', raw)

    def test_new_renderer_rejects_legacy_template_and_mismatched_identity(self):
        with self.assertRaisesRegex(ValueError, 'README template fields'):
            common.render_readme(README_TEMPLATE, SOURCE, 'catalog-id', '0.19.0-rc.3', ADAPTERS)
        with self.assertRaisesRegex(ValueError, 'version/tag mismatch'):
            common.render_readme(GENERATED_TEMPLATE, SOURCE, 'catalog-id', '0.22.0', ADAPTERS)

    def test_self_consistent_package_missing_adapter_is_rejected(self):
        for adapters, missing in (([], False), ([ADAPTERS[1]], False), (ADAPTERS, True)):
            with self.subTest(adapters=adapters, missing=missing):
                fixture(self.directory, adapters=adapters, missing_adapter_member=missing)
                with self.assertRaisesRegex(ValueError, 'release.*adapter'):
                    common.verify_bundle(self.directory)

    def test_v2_assets_remain_readable_without_new_assurance_claims(self):
        expected = fixture(self.directory, schema=common.SOURCE_README_SCHEMA)
        before = (self.directory / 'release-manifest.json').read_bytes()
        self.assertEqual(common.verify_bundle(self.directory), expected)
        self.assertEqual((self.directory / 'release-manifest.json').read_bytes(), before)

    def test_template_renderer_rejects_unknown_missing_and_invalid_fields(self):
        for template in (README_TEMPLATE.replace('${label}', '${unknown}'),
                         README_TEMPLATE.replace('${label}', 'missing'),
                         README_TEMPLATE + '$', README_TEMPLATE + '${source_commit.__class__}'):
            with self.subTest(template=template), self.assertRaisesRegex(ValueError, 'README template'):
                common.render_readme(template, SOURCE, 'catalog-id', '0.19.0-rc.3')
        snapshot = dict(SOURCE, tag=None, tag_object=None)
        rendered = common.render_readme(README_TEMPLATE, snapshot, 'catalog-id', '0.19.0-rc.3')
        self.assertEqual(rendered, ('# snapshot\nSource: ' + SOURCE['commit'] +
                                  '\nCatalog: catalog-id\nVersion: 0.19.0-rc.3\n').encode())

    def test_template_is_read_from_selected_commit_not_tooling_checkout(self):
        record = readme_source()
        listing = ('100644 blob ' + record['git_blob'] + '\t' + common.README_SOURCE_PATH + '\n').encode()
        with patch.object(builder, 'git', side_effect=[listing, README_TEMPLATE.encode()]) as git_read:
            self.assertEqual(builder.load_readme_source(self.directory, SOURCE['commit']), record)
        self.assertEqual(git_read.call_args_list, [
            unittest.mock.call(self.directory, 'ls-tree', SOURCE['commit'], '--', common.README_SOURCE_PATH),
            unittest.mock.call(self.directory, 'show', SOURCE['commit'] + ':' + common.README_SOURCE_PATH)])
        self.assertNotEqual(SOURCE['commit'], self.manifest['provenance']['tooling_commit'])

    def test_missing_selected_template_never_falls_back_to_working_tree(self):
        target = self.directory / common.README_SOURCE_PATH
        target.parent.mkdir(parents=True)
        target.write_text(README_TEMPLATE, encoding='utf-8')
        with patch.object(builder, 'git', return_value=b'') as git_read, \
                self.assertRaisesRegex(ValueError, 'regular src README template; no fallback'):
            builder.load_readme_source(self.directory, SOURCE['commit'])
        git_read.assert_called_once_with(self.directory, 'ls-tree', SOURCE['commit'], '--', common.README_SOURCE_PATH)

    def test_template_source_rejects_links_wrong_blob_and_invalid_utf8(self):
        record = readme_source()
        for mode in ('120000', '040000'):
            listing = (mode + ' blob ' + record['git_blob'] + '\t' + common.README_SOURCE_PATH + '\n').encode()
            with self.subTest(mode=mode), patch.object(builder, 'git', return_value=listing) as git_read, \
                    self.assertRaisesRegex(ValueError, 'regular src README template'):
                builder.load_readme_source(self.directory, SOURCE['commit'])
            self.assertEqual(git_read.call_count, 1)
        listing = ('100644 blob ' + record['git_blob'] + '\t' + common.README_SOURCE_PATH + '\n').encode()
        with patch.object(builder, 'git', side_effect=[listing, b'different']), self.assertRaisesRegex(ValueError, 'Git blob mismatch'):
            builder.load_readme_source(self.directory, SOURCE['commit'])
        raw = b'\xff'
        blob = hashlib.sha1(b'blob 1\0' + raw).hexdigest()
        listing = ('100644 blob ' + blob + '\t' + common.README_SOURCE_PATH + '\n').encode()
        with patch.object(builder, 'git', side_effect=[listing, raw]), self.assertRaises(UnicodeDecodeError):
            builder.load_readme_source(self.directory, SOURCE['commit'])

    def test_legacy_envelope_retains_absent_source_evidence_without_rewrite(self):
        legacy = fixture(self.directory, schema=common.LEGACY_SCHEMA)
        before = (self.directory / 'release-manifest.json').read_bytes()
        result = common.verify_bundle(self.directory, SOURCE)
        self.assertEqual(result, legacy)
        self.assertEqual(result['schema'], 'framework-release-assets/1')
        self.assertNotIn('readme_source', result['provenance'])
        self.assertEqual((self.directory / 'release-manifest.json').read_bytes(), before)

    def test_v2_catalog_product_sources_must_be_safe_src_paths(self):
        for name in ('tools/resource.md', '.dev/resource.md', 'src/../tools/resource.md',
                     'srcx/resource.md', 'src\\resource.md'):
            fixture(self.directory, catalog_source=name)
            with self.subTest(name=name), self.assertRaises(ValueError):
                common.verify_bundle(self.directory)
        good = fixture(self.directory, catalog_source='src/skills/reviewer/README.md')
        self.assertEqual(common.verify_bundle(self.directory), good)

    def test_current_product_template_has_exact_fixed_fields(self):
        template = (SCRIPTS.parents[1] / common.README_SOURCE_PATH).read_text(encoding='utf-8')
        rendered = common.render_readme(template, SOURCE, 'catalog-id', '0.19.0-rc.3', ADAPTERS)
        self.assertIn(('Source: `' + SOURCE['commit'] + '`').encode(), rendered)
        self.assertIn(b'Catalog: `catalog-id`', rendered)

    def test_published_release_refused_without_writes(self):
        api = self.api()
        api.release["draft"] = False
        with self.assertRaisesRegex(ValueError, "published"):
            self.deliver(api)
        self.assertFalse(api.writes)

    def test_create_is_draft_without_tag_creation_target(self):
        api = self.api(existing=False)
        result = self.deliver(api)
        create = api.writes[0][2]
        self.assertTrue(create["draft"])
        self.assertNotIn("target_commitish", create)
        self.assertEqual(result["outcome"], "draft-ready")
        self.assertEqual(len(result["assets"]), 3)

    def test_notes_title_preserved_and_idempotent_exact_bytes(self):
        api = self.api()
        initial = copy.deepcopy(api.release)
        self.deliver(api)
        api.writes.clear()
        result = self.deliver(api)
        self.assertEqual(api.release, initial)
        self.assertFalse(api.writes)
        self.assertTrue(result["existing_body_preserved"])

    def test_foreign_draft_refused(self):
        api = self.api()
        api.release["body"] = "unowned"
        with self.assertRaisesRegex(ValueError, "ownership"):
            self.deliver(api)
        self.assertFalse(api.writes)

    def test_mismatching_asset_refused_before_write(self):
        api = self.api()
        api.assets["framework.zip"] = {"id": 1, "name": "framework.zip", "state": "uploaded",
                                       "size": (self.directory / "framework.zip").stat().st_size}
        api.data[1] = b"different bytes"
        with self.assertRaisesRegex(ValueError, "mismatching"):
            self.deliver(api)
        self.assertFalse(api.writes)

    def test_starter_asset_refused(self):
        api = self.api()
        api.assets["framework.zip"] = {"id": 1, "name": "framework.zip", "state": "starter", "size": 0}
        with self.assertRaisesRegex(ValueError, "partial"):
            self.deliver(api)
        self.assertFalse(api.writes)

    def test_tag_drift_refused_without_writes(self):
        api = self.api()
        api.source["commit"] = "d" * 40
        with self.assertRaisesRegex(ValueError, "tag/source drift"):
            self.deliver(api)
        self.assertFalse(api.writes)

    def test_human_publication_race_stops_remaining_writes(self):
        api = self.api()
        api.publish_before_write = True
        with self.assertRaisesRegex(ValueError, "published"):
            self.deliver(api)
        self.assertFalse(api.writes)

    def test_partial_failure_retains_release_identity(self):
        api = self.api(existing=False)
        api.fail_upload = True
        receipt = {}
        with self.assertRaisesRegex(ValueError, "502"):
            draft.deliver(api, self.directory, self.manifest, receipt)
        self.assertEqual(receipt["release_id"], 1)
        self.assertTrue(api.release["draft"])

    def test_publication_during_final_downloads_refuses_ready(self):
        api = self.api(existing=False)
        original = api.request

        def request(method, path, data=None, binary=False):
            value = original(method, path, data, binary)
            if binary:
                api.release["draft"] = False
            return value

        with patch.object(api, "request", side_effect=request), self.assertRaisesRegex(ValueError, "published"):
            self.deliver(api)

    def test_tag_drift_during_final_downloads_refuses_ready(self):
        api = self.api(existing=False)
        original = api.request

        def request(method, path, data=None, binary=False):
            value = original(method, path, data, binary)
            if binary:
                api.source["tag_object"] = "d" * 40
            return value

        with patch.object(api, "request", side_effect=request), self.assertRaisesRegex(ValueError, "tag object drift"):
            self.deliver(api)

    def test_create_timeout_retains_pre_post_unknown_intent(self):
        api = self.api(existing=False)
        receipt, saved = {}, []
        original = api.request

        def request(method, path, data=None, binary=False):
            if method == "POST":
                self.assertEqual(saved[-1]["attempted_operations"][-1]["outcome"], "unknown")
                raise TimeoutError("create response lost")
            return original(method, path, data, binary)

        with patch.object(api, "request", side_effect=request), self.assertRaises(TimeoutError):
            draft.deliver(api, self.directory, self.manifest, receipt,
                          lambda: saved.append(copy.deepcopy(receipt)))
        row = receipt["attempted_operations"][0]
        self.assertEqual((row["operation"], row["outcome"]), ("create-draft", "unknown"))
        self.assertNotIn("provider_id", row)

    def test_upload_failure_journals_asset_intent_before_post(self):
        api = self.api()
        api.fail_upload = True
        receipt, saved = {}, []
        with self.assertRaisesRegex(ValueError, "502"):
            draft.deliver(api, self.directory, self.manifest, receipt,
                          lambda: saved.append(copy.deepcopy(receipt)))
        row = saved[-1]["attempted_operations"][-1]
        self.assertEqual((row["operation"], row["asset_name"], row["outcome"]),
                         ("upload-asset", "release-manifest.json", "unknown"))
        self.assertEqual(row["sha256"], common.sha(self.raw))

    def test_malformed_successful_create_keeps_unknown_outcome(self):
        api = self.api(existing=False)
        original = api.request
        receipt = {}

        def request(method, path, data=None, binary=False):
            value = original(method, path, data, binary)
            return {} if method == "POST" else value

        with patch.object(api, "request", side_effect=request), self.assertRaisesRegex(ValueError, "acknowledgement"):
            draft.deliver(api, self.directory, self.manifest, receipt)
        self.assertTrue(api.release["draft"])
        self.assertEqual(receipt["attempted_operations"][0]["outcome"], "unknown")

    def test_malformed_upload_ack_keeps_unknown_asset_outcome(self):
        api = self.api()
        original = api.request
        receipt = {}

        def request(method, path, data=None, binary=False):
            value = original(method, path, data, binary)
            return dict(value, name="wrong") if method == "POST" else value

        with patch.object(api, "request", side_effect=request), self.assertRaisesRegex(ValueError, "acknowledgement"):
            draft.deliver(api, self.directory, self.manifest, receipt)
        self.assertEqual(receipt["attempted_operations"][0]["outcome"], "unknown")

    def test_success_records_acknowledged_provider_ids(self):
        receipt = self.deliver(self.api(existing=False))
        self.assertEqual(len(receipt["attempted_operations"]), 4)
        self.assertTrue(all(row["outcome"] == "acknowledged" and type(row["provider_id"]) is int
                            for row in receipt["attempted_operations"]))

    def test_paginated_draft_discovery(self):
        api = draft.GitHub("owner/repo", "fixture-not-a-real-token")
        rows = [{"id": i} for i in range(100)]
        with patch.object(api, "request", side_effect=[rows, [{"id": 999}]]) as request:
            self.assertEqual(len(api.pages("/releases")), 101)
            self.assertIn("page=2", request.call_args_list[1].args[1])


class NativeAdmission(unittest.TestCase):
    def test_source_runtime_capability_is_closed_and_selected_from_commit(self):
        commit = SOURCE['commit']
        path = common.GENERATION_RUNTIMES_PATH
        listing = f"100644 blob {'a' * 40}\t{path}\n".encode()
        raw = (ROOT / path).read_bytes()
        with patch.object(common, 'git', side_effect=[listing, raw]) as git_read:
            self.assertEqual(common.source_snippet_rids(ROOT, commit), ('win-x64', 'linux-x64', 'osx-arm64'))
        self.assertEqual(git_read.call_args_list, [
            unittest.mock.call(ROOT, 'ls-tree', commit, '--', path),
            unittest.mock.call(ROOT, 'show', commit + ':' + path)])
        with patch.object(common, 'git', return_value=b''):
            self.assertEqual(common.source_snippet_rids(ROOT, commit), ('win-x64', 'linux-x64'))
        with patch.object(common, 'git', side_effect=[listing, raw.replace(b'osx-arm64', b'osx-x64')]), \
                self.assertRaisesRegex(ValueError, 'unknown native generation runtime contract'):
            common.source_snippet_rids(ROOT, commit)

    def test_refactor_contract_does_not_backfill_historical_sources(self):
        path = common.REFACTOR_RUNTIMES_PATH
        listing = f"100644 blob {'a' * 40}\t{path}\n".encode()
        raw = (ROOT / path).read_bytes()
        with patch.object(common, 'git', return_value=b''):
            self.assertEqual(common.source_refactor_rids(ROOT, SOURCE['commit']), ('win-x64',))
        with patch.object(common, 'git', side_effect=[listing, raw]):
            self.assertEqual(common.source_refactor_rids(ROOT, SOURCE['commit']), ('win-x64', 'linux-x64', 'osx-arm64'))
        with patch.object(common, 'git', side_effect=[listing, raw.replace(b'linux-x64', b'linux-arm64')]):
            with self.assertRaisesRegex(ValueError, 'unknown native refactor runtime contract'):
                common.source_refactor_rids(ROOT, SOURCE['commit'])

    def test_native_refactor_inventory_is_complete_and_isolated_by_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inputs = root / 'inputs'
            for rid in common.REFACTOR_RIDS:
                part = inputs / rid
                files = ['README.md', 'THIRD-PARTY-NOTICES.txt', 'licenses/package/LICENSE',
                         'RefactorTool.exe' if rid == 'win-x64' else 'RefactorTool']
                rows = []
                for name in files:
                    path = part / 'refactoring' / rid / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(rid.encode())
                    rows.append(dict(path=path.relative_to(part).as_posix(), size=path.stat().st_size,
                                     sha256=native_tools.digest(path)))
                (part / 'native-tools.json').write_text(json.dumps(dict(schema='aicf-native-tools/1',
                    source_commit=SOURCE['commit'], version='1.2.3', rid=rid, files=rows)), encoding='utf-8')

            def collect(name):
                native_tools.collect(inputs, root / 'snippets', '1.2.3', SOURCE['commit'], root / name,
                                     runtimes=common.MACOS_SNIPPET_RIDS, refactor_rids=common.REFACTOR_RIDS)

            collect('accepted')
            for rid in common.REFACTOR_RIDS:
                self.assertEqual((root / 'accepted' / rid / 'README.md').read_bytes(), rid.encode())
            part = inputs / 'linux-x64'
            index = part / 'native-tools.json'
            manifest = json.loads(index.read_text(encoding='utf-8'))
            (part / manifest['files'].pop()['path']).unlink()
            index.write_text(json.dumps(manifest), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Missing RefactorTool executable for linux-x64'):
                collect('incomplete')

    def test_root_alias_is_allowed_but_member_links_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            inputs = root / 'inputs'
            for rid in common.LEGACY_SNIPPET_RIDS:
                part = inputs / rid
                path = part / native_tools.RUNTIMES[rid][2][0] / rid / 'binary'
                path.parent.mkdir(parents=True)
                path.write_bytes(b'native fixture')
                (part / 'native-tools.json').write_text(json.dumps(dict(schema='aicf-native-tools/1',
                    source_commit=SOURCE['commit'], version='1.2.3', rid=rid,
                    files=[dict(path=path.relative_to(part).as_posix(), size=path.stat().st_size,
                                sha256=hashlib.sha256(path.read_bytes()).hexdigest())])))
            alias = root / 'alias'
            try:
                alias.symlink_to(root, target_is_directory=True)
            except OSError as error:
                self.skipTest(f'Directory symlink creation unavailable: {error}')
            native_tools.collect(alias / 'inputs', root / 'valid-alias', '1.2.3', SOURCE['commit'])
            self.assertEqual(len(list((root / 'valid-alias').rglob('binary'))), 2)
            manifest = part / 'native-tools.json'
            external_manifest = root / 'external-manifest.json'
            manifest.rename(external_manifest)
            manifest.symlink_to(external_manifest)
            with self.assertRaisesRegex(ValueError, 'linked path'):
                native_tools.collect(inputs, root / 'linked-manifest', '1.2.3', SOURCE['commit'])
            manifest.unlink()
            external_manifest.rename(manifest)
            external = root / 'external-binary'
            path.rename(external)
            path.symlink_to(external)
            with self.assertRaisesRegex(ValueError, 'linked path'):
                native_tools.collect(inputs, root / 'linked-member', '1.2.3', SOURCE['commit'])

    def test_manifest_must_be_regular_before_read(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs = root / 'inputs'
            manifest = inputs / 'win-x64/native-tools.json'
            manifest.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, 'manifest must be a regular file'):
                native_tools.collect(inputs, root / 'directory-manifest', '1.2.3', SOURCE['commit'])
            if hasattr(os, 'mkfifo'):
                manifest.rmdir()
                os.mkfifo(manifest)
                with self.assertRaisesRegex(ValueError, 'hash/type'):
                    native_tools.collect(inputs, root / 'fifo-manifest', '1.2.3', SOURCE['commit'])

    def test_platform_parts_require_complete_matching_source_version_and_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs = root / 'inputs'
            for rid in common.MACOS_SNIPPET_RIDS:
                part = inputs / rid
                part.mkdir(parents=True)
                rows = []
                for tool in native_tools.RUNTIMES[rid][2]:
                    path = part / tool / rid / 'binary'
                    path.parent.mkdir(parents=True)
                    path.write_bytes(b'native executable fixture')
                    rows.append(dict(path=path.relative_to(part).as_posix(), size=path.stat().st_size,
                                     sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
                (part / 'native-tools.json').write_text(json.dumps(dict(schema='aicf-native-tools/1',
                    source_commit=SOURCE['commit'], version='1.2.3', rid=rid, files=rows)))
            output = root / 'valid'
            with self.assertRaisesRegex(ValueError, 'source/version/runtime'):
                native_tools.collect(inputs, root / 'unexpected-mac', '1.2.3', SOURCE['commit'])
            macos = inputs / 'osx-arm64'
            macos.rename(root / 'osx-arm64')
            with self.assertRaisesRegex(ValueError, 'Missing native runtime'):
                native_tools.collect(inputs, root / 'missing-mac', '1.2.3', SOURCE['commit'],
                                     runtimes=common.MACOS_SNIPPET_RIDS)
            (root / 'osx-arm64').rename(macos)
            native_tools.collect(inputs, output, '1.2.3', SOURCE['commit'], runtimes=common.MACOS_SNIPPET_RIDS)
            self.assertEqual(len(list(output.rglob('binary'))), 3)
            with self.assertRaisesRegex(ValueError, 'source/version/runtime'):
                native_tools.collect(inputs, root / 'wrong-source', '1.2.3', 'f' * 40)
            with self.assertRaisesRegex(ValueError, 'source/version/runtime'):
                native_tools.collect(inputs, root / 'wrong-version', '2.0.0', SOURCE['commit'])
            binary = inputs / 'osx-arm64/snippets/osx-arm64/binary'
            binary.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'hash/type'):
                native_tools.collect(inputs, root / 'corrupt', '1.2.3', SOURCE['commit'],
                                     runtimes=common.MACOS_SNIPPET_RIDS)
            empty = root / 'empty'
            empty.mkdir()
            with self.assertRaisesRegex(ValueError, 'Missing native runtime'):
                native_tools.collect(empty, root / 'missing', '1.2.3', SOURCE['commit'])
            with self.assertRaisesRegex(ValueError, 'this run attempt; rerun all native jobs'):
                native_tools.collect(root / 'absent', root / 'missing-root', '1.2.3', SOURCE['commit'])


class BuildDiagnostics(unittest.TestCase):
    def test_both_workflows_capture_early_failure_and_preserve_exit_status(self):
        # Exercise the actual shell blocks without a product builder or provider call.
        bash = (Path(shutil.which("git")).parents[1] / "bin/bash.exe"
                if os.name == "nt" else Path(shutil.which("bash")))
        self.assertTrue(bash.is_file(), "Git Bash is required for workflow shell regression")
        for name in ("package-candidate.yml", "publish-release.yml"):
            workflow = yaml.safe_load((ROOT / ".github/workflows" / name).read_text(encoding="utf-8"))
            steps = workflow["jobs"]["build"]["steps"]
            build = next(step for step in steps if step.get("id") == "build")
            upload = next(step for step in steps if step["name"] == "Retain builder diagnostic output")
            self.assertEqual(upload["if"], "failure() && steps.build.outcome == 'failure'")
            self.assertEqual(upload["with"]["if-no-files-found"], "error")
            for status in (0, 7):
                with self.subTest(workflow=name, status=status), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    environment = dict(os.environ, RUNNER_TEMP=root.as_posix(), GITHUB_WORKSPACE=ROOT.as_posix(),
                                       SOURCE_COMMIT=SOURCE["commit"], TOOLING_COMMIT="c" * 40,
                                       RELEASE_TAG=SOURCE["tag"], GITHUB_REPOSITORY="owner/repo",
                                       GITHUB_RUN_ID="fixture", GITHUB_RUN_ATTEMPT="1",
                                       GITHUB_OUTPUT=(root / "github-output").as_posix())
                    fake = "python() { printf 'builder stdout\\n'; printf 'early failure diagnostic\\n' >&2; return " + str(status) + "; }\n"
                    result = subprocess.run([str(bash), "--noprofile", "--norc", "-e", "-o", "pipefail"],
                                            input=fake + build["run"], text=True, capture_output=True,
                                            env=environment, timeout=30)
                    self.assertEqual(result.returncode, status, result.stderr)
                    for stream, expected in (("stdout", "builder stdout\n"), ("stderr", "early failure diagnostic\n")):
                        diagnostic = "build-release." + stream
                        self.assertEqual((root / diagnostic).read_text(), expected)
                        self.assertEqual(getattr(result, stream), expected)
                        self.assertIn("${{ runner.temp }}/" + diagnostic, upload["with"]["path"].splitlines())
                    self.assertFalse((root / "rb").exists(), "fixture fails before product builder starts")


if __name__ == "__main__":
    unittest.main()
