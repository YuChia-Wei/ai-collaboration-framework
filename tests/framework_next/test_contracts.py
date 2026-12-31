"""Current source declarations and metadata behavior, without assembly or installation.

Source files are read in place. Synthetic metadata cases do not copy a checkout,
spawn Git, create candidates or assert a frozen catalog member count.
"""
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from distribution.content import closure, dependency_key, descriptor, load_content_package, ordered, selected_references, load_sub_agent_package, check_sub_agent
from distribution import catalog
from distribution.content import desired_shape
from distribution.contracts import validate
from distribution.data import DistributionError, json_bytes, yaml_object
from distribution.git_source import Blob
from distribution.package import check_references, load_package


@lru_cache(maxsize=1)
def source_inventory():
    manifest = validate("Manifest", yaml_object((ROOT / "src/distribution/manifest.yaml").read_bytes(), "manifest"))
    packages, contents = {}, {}
    for row in manifest["components"]:
        name = row["source"] + "/" + row["metadata"]
        raw = (ROOT / name).read_bytes()
        parser = {'skill':load_package,'knowledge':load_content_package,'sub-agent':load_sub_agent_package}[row['kind']]
        package = parser(Blob(name, "0" * 40, "100644", raw))
        key = (row["kind"], row["id"])
        if key in packages:
            raise AssertionError("duplicate component: " + repr(key))
        packages[key] = package
        for member in row["members"]:
            source = row["source"] + "/" + member["source"]
            contents[(*key, member["source"])] = (ROOT / source).read_bytes()
    return manifest, packages, contents


def metadata(owner):
    # Return a fresh mapping because rejection cases intentionally mutate it.
    path = ROOT / "src/skills" / owner / "skill-package.yaml"
    return yaml_object(path.read_bytes(), str(path))


class SourceDeclarationTests(unittest.TestCase):
    def test_manifest_sequences_satisfy_catalog_builder_ordering(self):
        manifest, _, _ = source_inventory()
        sequences = [
            ("components", manifest["components"], dependency_key),
            ("adapters", manifest["adapters"], lambda row: row["id"]),
            ("profiles", manifest["profiles"], lambda row: row["id"]),
        ]
        sequences.extend((row["id"] + " members", row["members"], lambda member: member["source"])
                         for row in manifest["components"])
        sequences.extend((row["id"] + " adapter members", row["members"], lambda member: member)
                         for row in manifest["adapters"])
        for label, rows, key in sequences:
            with self.subTest(sequence=label):
                # The production builder requires sorted unique identities before
                # emitting an artifact. Check actual source in place, without a build.
                ordered(rows, key)

    def test_declared_members_and_metadata_agree(self):
        manifest, packages, contents = source_inventory()
        destinations = []
        for row in manifest["components"]:
            key = (row["kind"], row["id"])
            package = packages[key]
            with self.subTest(component=key):
                self.assertEqual((package.id, package.version), (row["id"], row["version"]))
                names = [m["source"] for m in row["members"]]
                self.assertEqual(len(names), len(set(names)))
                self.assertEqual(set(names), package.members)
                for member in row["members"]:
                    destinations.append(member["destination"].casefold())
                    self.assertTrue(contents[(*key, member["source"])])
                if row["kind"] == "sub-agent":
                    check_sub_agent(package,{name:Blob(name,"0"*40,"100644",contents[(*key,name)]) for name in names})
                if row["kind"] == "skill":
                    blobs = {name: Blob(name, "0" * 40, "100644", contents[(*key, name)]) for name in names}
                    self.assertEqual(check_references(package, blobs)["name"], row["id"])
        self.assertEqual(len(destinations), len(set(destinations)))
        closure(sorted((descriptor(kind, p) for (kind, _), p in packages.items()), key=lambda row: (row["kind"], row["id"])))
        self.assertEqual(selected_references(packages, contents), [])

    def test_engineering_catalogs_match_current_content_not_historical_provenance(self):
        _, _, contents = source_inventory()
        for package in ("engineering-common", "dotnet"):
            key = ("knowledge", package)
            data = yaml_object(contents[(*key, "engineering-rule-catalog.yaml")], package)
            digest = data.pop("catalog_digest")
            canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
            self.assertEqual(digest["value"], sha256(canonical.encode()).hexdigest(), package)
            for rule in data["rules"]:
                with self.subTest(package=package, rule=rule["rule_id"]):
                    text = rule["normative_text"]
                    self.assertEqual(rule["normative_text_sha256"], sha256(text.encode()).hexdigest())
                    if package == "dotnet":
                        owner = rule["semantic_owner"]
                        source = contents[(*key, owner["path"])]
                        self.assertEqual(rule["source_file_sha256"], sha256(source).hexdigest())
                        anchor = owner["anchor"]
                        lines = source.decode().splitlines()
                        self.assertEqual(lines.count(anchor), 1)
                        start = lines.index(anchor)
                        # Include subsections, stopping at the next peer or higher heading.
                        depth = len(anchor.split()[0])
                        headings = tuple("#" * level + " " for level in range(1, depth + 1))
                        end = next((i for i in range(start + 1, len(lines))
                                    if lines[i].startswith(headings)), len(lines))
                        self.assertEqual(text, "\n".join(lines[start:end]).rstrip("\n") + "\n")
            for item in data.get("unpacketized_documents", []):
                path = item["canonical_source"]["path"]
                self.assertEqual(item["source_file_sha256"], sha256(contents[(*key, path)]).hexdigest(), path)

    def test_dotnet_runner_opt_out_leaves_a_separate_gwt_invariant(self):
        _, _, contents = source_inventory()
        data = yaml_object(contents[("knowledge", "dotnet", "engineering-rule-catalog.yaml")], "dotnet")
        rules = {rule["rule_id"]: rule for rule in data["rules"]}
        gwt, runner = rules["TEST-GWT-001"], rules["TEST-BDDFY-001"]
        self.assertEqual((gwt["strength"], gwt["override_policy"]), ("invariant", "forbidden"))
        self.assertEqual((runner["strength"], runner["override_policy"]),
                         ("profile-default", "explicit-target-decision"))
        self.assertNotEqual(gwt["semantic_owner"], runner["semantic_owner"])
        self.assertNotIn(runner["semantic_owner"]["anchor"], gwt["normative_text"])
        self.assertNotIn(gwt["semantic_owner"]["anchor"], runner["normative_text"])

    def test_presets_select_declared_components_and_adapters(self):
        manifest, packages, _ = source_inventory()
        profiles = [row["id"] for row in manifest["profiles"]]
        self.assertEqual(len(profiles), len(set(profiles)))
        adapters = {row["id"] for row in manifest["adapters"]}
        for row in manifest["profiles"]:
            preset = validate("Preset", yaml_object((ROOT / row["path"]).read_bytes(), row["path"]))
            with self.subTest(preset=row["id"]):
                for field in ("skills", "knowledge", "adapters"):
                    ordered(preset[field])
                self.assertEqual(preset["id"], row["id"])
                self.assertLessEqual(set(preset["adapters"]), adapters)
                self.assertFalse({"testing", "rust"}.intersection(preset["knowledge"]))
                if preset["id"] in {"collaboration", "complete", "engineering", "source-repository"}:
                    self.assertEqual(preset["skills"].count("code-implementer"), 1)
                selected = {(kind, name) for kind, field in (("skill", "skills"), ("knowledge", "knowledge"), ("sub-agent", "sub_agents")) for name in preset.get(field,[])}
                self.assertLessEqual(selected, packages.keys())
                closure(sorted((descriptor(kind, packages[(kind, name)]) for kind, name in selected), key=lambda row: (row["kind"], row["id"])))

    def test_declared_instruction_and_tool_members_are_readable(self):
        _, packages, contents = source_inventory()
        for (kind, owner), package in packages.items():
            if kind != "skill":
                continue
            data = package.metadata
            with self.subTest(skill=owner):
                self.assertIn(data["entrypoint"], package.members)
                for name in package.members:
                    contents[(kind, owner, name)].decode("utf-8")
                for operation in data["operations"]:
                    if operation.get("execution") == "instruction":
                        self.assertIn(operation["instructions"], package.members)
                if data["configuration"] is None:
                    self.assertEqual(data["artifact_roles"], [])

    def test_experimental_problem_frame_is_opt_in_and_validator_is_independent(self):
        manifest, packages, contents = source_inventory()
        author = packages[("skill", "problem-frame-author")]
        self.assertEqual(author.metadata["resources"]["schemas"][0]["version"], "1.0.0")
        blobs = {name: Blob(name, "0" * 40, "100644", contents[("skill", author.id, name)])
                 for name in author.members}
        description = check_references(author, blobs)["description"]
        self.assertIn("experimental", description.lower())
        for row in manifest["profiles"]:
            preset = yaml_object((ROOT / row["path"]).read_bytes(), row["path"])
            with self.subTest(preset=row["id"]):
                self.assertNotIn(author.id, preset["skills"])
        # Exercise the real selection resolver with source-backed components.
        # No package assembly, installed target or actor execution is claimed.
        pin = {"identity": "catalog:1:0.1.0:" + "1" * 40 + ":" + "2" * 64,
               "catalog_sha256": "3" * 64, "files_sha256": "4" * 64}
        parent = catalog.Catalog(None, {"components": sorted(
            (descriptor(kind, p) for (kind, _), p in packages.items()), key=dependency_key),
            "adapters": [], "presets": []}, {"files": []}, pin, {}, {}, packages)
        for skills in ([author.id], ["spec-compliance-validator"],
                       [author.id, "spec-compliance-validator"]):
            desired = {"selection_version": 2, "catalog": pin, "skills": skills,
                       "knowledge": [], "adapters": [], "bindings": [], "skill_naming": "original"}
            result = catalog.resolve_selection(parent, desired)
            self.assertEqual([r["id"] for r in result["components"]], skills)
            self.assertEqual(result["unavailable"], [])
        # The experimental label reaches both supported runtime menus.
        from distribution import claude, codex
        destinations = {name: ".ai/core/skills/" + author.id + "/" + name for name in author.members}
        for aid, module in (("codex", codex), ("claude", claude)):
            path, raw = module.project_entry_v2(
                template_bytes=(ROOT / f"src/adapters/{aid}/skill-entry-v2.md.template").read_bytes(),
                package_id=author.id, package_version=author.version, description=description,
                destinations=destinations, configuration=author.metadata["configuration"],
                metadata_version=author.metadata["metadata_version"],
                knowledge_consumption=bool(author.metadata.get("knowledge_consumption")))
            self.assertTrue(path.endswith("/problem-frame-author/SKILL.md"))
            self.assertIn(description.encode(), raw)
            self.assertIn(f"problem-frame-author@{author.version}".encode(), raw)

class ArchitectureSplitSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, packages, source_contents = source_inventory()
        # Source-backed resolver unit fixture, not artifact admission or installation.
        pin = {"identity": "catalog:1:0.1.0:" + "1" * 40 + ":" + "2" * 64,
               "catalog_sha256": "3" * 64, "files_sha256": "4" * 64}
        files, contents = [], {}
        for (kind, owner, member), raw in sorted(source_contents.items()):
            path = f"packages/{kind}/{owner}/{member}"
            files.append({"path": path, "kind": kind, "owner": owner, "member": member})
            contents[path] = raw
        cls.parent_catalog = catalog.Catalog(
            None,
            {"components": sorted((descriptor(kind, p) for (kind, _), p in packages.items()),
                                  key=dependency_key), "adapters": [], "presets": []},
            {"files": files}, pin, {}, contents, packages)

    def desired(self, skills, *, knowledge=(), bindings=()):
        return {"selection_version": 2, "catalog": dict(self.parent_catalog.pin),
                "skills": sorted(skills), "knowledge": sorted(knowledge), "adapters": [],
                "bindings": sorted(bindings, key=lambda row: row["id"]), "skill_naming": "original"}

    @staticmethod
    def binding(capability, operation, resources):
        return {"id": "selected-method", "package": "engineering-common", "resources": sorted(resources),
                "use_as": "knowledge", "selector": {
                    "capabilities": [capability], "operations": [operation], "path_prefixes": ["."],
                    "technology_profile": None, "file_types": ["markdown"], "execution_modes": ["local"]},
                "authorities": [], "required_rule_ids": [], "required_for_coverage": False}

    def test_web_design_and_review_are_opt_in_without_knowledge_on_both_adapters(self):
        from distribution import claude, codex

        name = "ui-ux-designer"
        manifest, packages, contents = source_inventory()
        package = packages[("skill", name)]
        meta = package.metadata
        self.assertEqual(meta["dependencies"], {"required": [], "optional": []})
        self.assertIsNone(meta["configuration"])
        self.assertFalse(meta.get("knowledge_consumption"))
        self.assertEqual([(op["id"], op["execution"], op["instructions"]) for op in meta["operations"]],
                         [(op, "instruction", f"references/{op}.md") for op in ("design", "review")])
        for row in manifest["profiles"]:
            preset = yaml_object((ROOT / row["path"]).read_bytes(), row["path"])
            self.assertNotIn(name, preset["skills"], row["id"])
        result = catalog.resolve_selection(self.parent_catalog, self.desired([name]))
        self.assertEqual([(r["kind"], r["id"]) for r in result["components"]], [("skill", name)])
        self.assertEqual(result["unavailable"], [])

        row = next(r for r in manifest["components"] if r["kind"] == "skill" and r["id"] == name)
        destinations = {item["source"]: item["destination"] for item in row["members"]}
        blobs = {m: Blob(m, "0" * 40, "100644", contents[("skill", name, m)]) for m in package.members}
        description = check_references(package, blobs)["description"]
        for aid, adapter, root in (("codex", codex, ".agents"), ("claude", claude, ".claude")):
            with self.subTest(adapter=aid):
                path, raw = adapter.project_entry_v2(
                    template_bytes=(ROOT / f"src/adapters/{aid}/skill-entry-v2.md.template").read_bytes(),
                    package_id=name, package_version=package.version, description=description,
                    destinations=destinations, configuration=meta["configuration"],
                    metadata_version=meta["metadata_version"],
                    knowledge_consumption=bool(meta.get("knowledge_consumption")))
                self.assertEqual(path, f"{root}/skills/{name}/SKILL.md")
                self.assertIn(f"{name}@{package.version}".encode(), raw)
                for member in package.members:
                    self.assertIn(f".ai/core/skills/{name}/{member}".encode(), raw)

    def test_problem_frames_is_independent_and_never_implicitly_selected(self):
        package = self.parent_catalog.packages[("knowledge", "problem-frames")]
        self.assertEqual(package.version, "0.1.0")
        self.assertEqual(package.metadata["dependencies"], {"required": [], "optional": []})
        manifest, _, _ = source_inventory()
        for row in manifest["profiles"]:
            preset = yaml_object((ROOT / row["path"]).read_bytes(), row["path"])
            self.assertNotIn("problem-frames", preset["knowledge"])
        for skills, knowledge in (((), ()), ((), ("engineering-common",)),
                                  (("problem-frame-author",), ())):
            result = catalog.resolve_selection(self.parent_catalog, self.desired(skills, knowledge=knowledge))
            self.assertNotIn(("knowledge", "problem-frames"),
                             {(r["kind"], r["id"]) for r in result["components"]})
        result = catalog.resolve_selection(self.parent_catalog, self.desired((), knowledge=("problem-frames",)))
        self.assertEqual([(r["kind"], r["id"]) for r in result["components"]], [("knowledge", "problem-frames")])
        self.assertEqual(result["unavailable"], [])

    def test_problem_frames_authoring_bindings_and_missing_coverage(self):
        resources = ("member:examples/dispatch-confirmation.md", "member:method.md")
        for skill, capability, operations in (
            ("requirement-author", "requirements", ("explore", "draft", "normalize")),
            ("spec-author", "specification", ("draft", "normalize"))):
            absent = catalog.resolve_selection(self.parent_catalog, self.desired((skill,)))
            self.assertTrue(any(r.get("consumption") == "problem-frames-method"
                                and r["status"] == "unavailable" for r in absent["unavailable"]))
            for operation in operations:
                with self.subTest(skill=skill, operation=operation):
                    binding = self.binding(capability, operation, resources)
                    binding["package"] = "problem-frames"
                    result = catalog.resolve_selection(self.parent_catalog, self.desired(
                        (skill,), knowledge=("problem-frames",), bindings=(binding,)))
                    self.assertEqual(result["binding_observations"][0]["status"], "available")
            binding["resources"] = ["member:missing.md"]
            with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
                catalog.resolve_selection(self.parent_catalog, self.desired(
                    (skill,), knowledge=("problem-frames",), bindings=(binding,)))

    def test_one_implementer_replaces_both_old_selections_without_implicit_aliases(self):
        retired = ("local-change-implementer", "slice-implementer")
        for previous in (retired[:1], retired[1:], retired):
            with self.subTest(previous=previous):
                with self.assertRaisesRegex(DistributionError, "selection-unavailable"):
                    catalog.resolve_selection(self.parent_catalog, self.desired(previous))
        for selected in (("code-implementer",), ("code-reviewer",)):
            result = catalog.resolve_selection(self.parent_catalog, self.desired(selected))
            self.assertEqual([c["id"] for c in result["components"]], list(selected))
        package = self.parent_catalog.packages[("skill", "code-implementer")]
        self.assertEqual([op["id"] for op in package.metadata["operations"]], ["implement"])
        self.assertEqual(package.metadata["dependencies"]["required"], [])

    def test_implementer_preserves_local_and_coordinated_resource_sets(self):
        owner = "code-implementer"
        package = self.parent_catalog.packages[("skill", owner)]
        uses = {row["id"]: row for row in package.metadata["knowledge_consumption"]}
        omitted = catalog.resolve_selection(self.parent_catalog, self.desired((owner,)))
        missing = {row["consumption"]: set(row["missing"]) for row in omitted["unavailable"]}
        # Keep the old consumption IDs. The installer reports availability by
        # consumption, while the instruction selects one scope for the task.
        local = {
            "common": {"engineering-rule-catalog"},
            "testing": {
                "member:cross-implementation.md", "member:e2e.md", "member:examples/account-lock.md",
                "member:guidance.md", "member:performance.md", "member:references/mutation-testing.md",
                "member:test-data.md",
            },
            "dotnet": {
                "engineering-rule-catalog",
                "member:application-types/web-api/controller-standards.md",
                "member:architecture/ddd-cqrs/aggregate-standards.md",
                "member:architecture/ddd-cqrs/usecase-standards.md",
                "member:integration/persistence/repository-standards.md",
                "member:references/policy-rationale.md",
                "member:testing/mutation-testing.md",
                "member:testing/test-standards.md",
                "member:tooling/development-tools.md",
                "member:tooling/generation/README.md",
                "member:tooling/implementation-guidance.md",
            },
        }
        coordinated_only = {
            "common": {"member:bdd/automation.md", "member:references/GWT-TEST-HANDOFF-CONTRACT.md"},
            "testing": {"member:references/TEST-DESIGN-HANDOFF-CONTRACT.md"},
            "dotnet": {"member:core/design-by-contract.md",
                       "member:integration/messaging/transactional-messaging-standards.md"},
        }
        for prefix, shared in local.items():
            for scope in ("local-change", "implementation"):
                key = f"{prefix}-{scope}"
                with self.subTest(consumption=key):
                    expected = shared if scope == "local-change" else shared | coordinated_only[prefix]
                    self.assertIn(key, uses)
                    self.assertEqual(uses[key]["operations"], ["implement"])
                    self.assertEqual(set(uses[key]["resources"]), expected)
                    self.assertEqual(missing[key], expected)

    def test_general_and_gwt_handoffs_can_be_bound_individually_for_each_consumer(self):
        consumers = (("test-designer", "test-design", "design"),
                     ("test-designer", "test-design", "review"),
                     ("code-implementer", "implementation", "implement"),
                     ("code-reviewer", "review", "review"))
        for owner, capability, operation in consumers:
            skill = self.parent_catalog.packages[("skill", owner)]
            for package, name in (("testing", "TEST-DESIGN-HANDOFF-CONTRACT"),
                                  ("engineering-common", "GWT-TEST-HANDOFF-CONTRACT")):
                resource = f"member:references/{name}.md"
                with self.subTest(owner=owner, operation=operation, resource=resource):
                    allowed = [row["package"] for row in skill.metadata["knowledge_consumption"]
                               if operation in row["operations"] and resource in row["resources"]]
                    self.assertEqual(allowed, [package])
                    binding = self.binding(capability, operation, (resource,))
                    binding["package"] = package
                    selected = self.desired((owner,), knowledge=(package,), bindings=(binding,))
                    result = catalog.resolve_selection(self.parent_catalog, selected)
                    self.assertEqual(result["binding_observations"], [
                        {"binding": binding, "status": "available", "semantic_applicability": "target-owned"}])

    def test_bdd_automation_and_feature_examples_are_independently_selectable(self):
        # A valid resource binding cannot by itself grant a skill access.
        # Check the actual consumers as well as the package-side selectors.
        common = "engineering-common"
        design = {("test-designer", "common-test-design", "test-design", op)
                  for op in ("design", "review")}
        automation = design | {
            ("code-implementer", "common-implementation", "implementation", "implement"),
            ("code-reviewer", "common-review", "review", "review"),
        }
        cases = (("automation.md", "knowledge", automation),
                 ("examples/library-renewal.feature", "example", design),
                 ("examples/transactional-message.feature", "example", design))
        for path, kind, expected in cases:
            resource = "member:bdd/" + path
            allowed = {(owner, row["id"], op)
                       for (component, owner), package in self.parent_catalog.packages.items()
                       if component == "skill"
                       for row in package.metadata.get("knowledge_consumption", [])
                       if row["package"] == common and resource in row["resources"]
                       for op in row["operations"]}
            with self.subTest(resource=resource):
                self.assertEqual(allowed, {(owner, row, op) for owner, row, _, op in expected})
            for owner, _, capability, operation in sorted(expected):
                with self.subTest(resource=resource, owner=owner, operation=operation):
                    binding = dict(self.binding(capability, operation, (resource,)), use_as=kind)
                    choice = self.desired((owner,), knowledge=(common,), bindings=(binding,))
                    resolved = catalog.resolve_selection(self.parent_catalog, choice)
                    self.assertEqual(resolved["binding_observations"], [
                        {"binding": binding, "status": "available", "semantic_applicability": "target-owned"}])

        local = self.binding("local-change", "implement", ("member:bdd/automation.md",))
        with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
            catalog.resolve_selection(self.parent_catalog, self.desired(
                ("code-implementer",), knowledge=(common,), bindings=(local,)))

    def test_old_common_bindings_require_explicit_reselection_without_cross_package_aliases(self):
        common = "engineering-common"
        gwt = "member:references/GWT-TEST-HANDOFF-CONTRACT.md"
        handoff = "member:references/TEST-DESIGN-HANDOFF-CONTRACT.md"
        mutation = "member:references/mutation-testing.md"
        resources = self.parent_catalog.packages[("knowledge", common)].metadata["resources"]
        self.assertEqual([r["path"] for r in resources if r["id"] == gwt], ["bdd/gwt-test-handoff.md"])

        def resolve(rows, knowledge=(common, "testing"), owner="test-designer"):
            desired = self.desired((owner,), knowledge=knowledge, bindings=rows)
            return catalog.resolve_selection(self.parent_catalog, desired)["binding_observations"]

        # Merely installing testing must not repair a stale or a mixed binding.
        for ids in ((handoff,), (mutation,), (gwt, handoff, mutation)):
            with self.subTest(old=ids), self.assertRaisesRegex(DistributionError, "binding-unresolved"):
                resolve([self.binding("test-design", "design", ids)])
        # Exercise the actual split shown to operators. Neither half can drop
        # required coverage, widen selectors or implicitly select the other.
        manual = (ROOT / "docs/installation.md").read_text(encoding="utf-8")
        section = manual.split("## 測試資源的綁定遷移\n", 1)[1].split("\n## ", 1)[0]
        retained, moved = json.loads(section.split("```json\n", 1)[1].split("```", 1)[0])
        original = self.binding("test-design", "design", (gwt, handoff, mutation))
        original.update(id="access-design", required_for_coverage=True)
        original["selector"].update(path_prefixes=["tests/access"], file_types=["md"], execution_modes=["direct"])
        self.assertEqual(retained, dict(original, resources=[gwt]))
        self.assertEqual(moved, dict(original, id="access-design-testing", package="testing",
                                     resources=[handoff, mutation]))
        self.assertEqual([r["binding"] for r in resolve([retained, moved])], [retained, moved])
        self.assertEqual(resolve([retained], (common,))[0]["binding"], retained)
        self.assertEqual(resolve([moved], ("testing",))[0]["binding"], moved)
        with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
            resolve([dict(moved, resources=[gwt])])
        # Only the mutation guide can move into the local scope. A valid
        # selector for that guide cannot authorize the other resource too.
        local = dict(moved, selector=dict(moved["selector"], capabilities=["local-change"],
                                          operations=["implement"]))
        with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
            resolve([local], ("testing",), "code-implementer")
        local_mutation = dict(local, resources=[mutation])
        self.assertEqual(resolve([local_mutation], ("testing",), "code-implementer")[0]["binding"],
                         local_mutation)

    def test_testing_and_rust_are_independent_and_bound_by_operation_and_profile(self):
        consumers = (
            ("code-implementer", "local-change", "implement"),
            ("code-implementer", "implementation", "implement"),
            ("test-designer", "test-design", "design"),
            ("test-designer", "test-design", "review"),
            ("code-reviewer", "review", "review"),
        )
        for package, topic, profile in (("testing", "member:e2e.md", None),
                                        ("rust", "member:lifetimes.md", "rust")):
            alone = catalog.resolve_selection(self.parent_catalog, self.desired((), knowledge=(package,)))
            self.assertEqual([(c["kind"], c["id"]) for c in alone["components"]], [("knowledge", package)])
            self.assertEqual(alone["binding_observations"], [])
            self.assertEqual(alone["unavailable"], [])
            for owner, capability, operation in consumers:
                with self.subTest(package=package, owner=owner, capability=capability, operation=operation):
                    skill = self.parent_catalog.packages[("skill", owner)]
                    consumption, = (row for row in skill.metadata["knowledge_consumption"]
                                    if row["package"] == package and operation in row["operations"]
                                    and (package != "testing" or owner != "code-implementer"
                                         or row["id"] == "testing-" + capability))
                    self.assertIn(topic, consumption["resources"])
                    self.assertEqual("member:guidance.md" in consumption["resources"], operation == "implement")
                    missing = catalog.resolve_selection(self.parent_catalog, self.desired((owner,)))
                    self.assertTrue(any(row.get("consumption") == consumption["id"] and
                                        row["status"] == "unavailable" for row in missing["unavailable"]))
                    binding = self.binding(capability, operation, (topic,))
                    binding["package"] = package
                    binding["selector"]["technology_profile"] = profile
                    request = self.desired((owner,), knowledge=(package,), bindings=(binding,))
                    result = catalog.resolve_selection(self.parent_catalog, request)
                    self.assertEqual(result["binding_observations"], [
                        {"binding": binding, "status": "available", "semantic_applicability": "target-owned"}])
            binding = self.binding("review", "review", (topic,))
            binding["package"] = package
            binding["selector"]["technology_profile"] = profile
            invalid_selectors = [{"operations": ["draft"]}, {"capabilities": ["architecture"]}]
            if profile:
                invalid_selectors.append({"technology_profile": "dotnet-backend"})
            for override in invalid_selectors:
                with self.subTest(package=package, invalid_selector=override):
                    invalid = deepcopy(binding)
                    invalid["selector"].update(override)
                    with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
                        catalog.resolve_selection(self.parent_catalog, self.desired(
                            ("code-reviewer",), knowledge=(package,), bindings=(invalid,)))
            with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
                catalog.resolve_selection(self.parent_catalog, self.desired(
                    ("code-reviewer",), bindings=(binding,)))

    def test_architecture_split_selection_and_retirement(self):
        choices = (("domain-model-designer",), ("software-architect",),
                   ("domain-model-designer", "software-architect"))
        for skills in choices:
            for knowledge in ((), ("engineering-common",), ("dotnet", "engineering-common")):
                with self.subTest(skills=skills, knowledge=knowledge):
                    result = catalog.resolve_selection(self.parent_catalog,
                                                       self.desired(skills, knowledge=knowledge))
                    actual = {(row["kind"], row["id"]) for row in result["components"]}
                    expected = {("skill", name) for name in skills}
                    expected.update(("knowledge", name) for name in knowledge)
                    self.assertEqual(actual, expected)
                    if not knowledge:
                        unavailable_owners = {row["package"] for row in result["unavailable"]
                                              if row["status"] == "unavailable"}
                        self.assertTrue(set(skills) <= unavailable_owners)
        retired = self.desired(("ddd-ca-hex-architect",))
        # Generic ID shape remains valid; this catalog owns retirement rejection.
        desired_shape(retired)
        with self.assertRaisesRegex(DistributionError, "selection-unavailable"):
            catalog.resolve_selection(self.parent_catalog, retired)

    def test_retired_backlog_and_future_issue_control_are_not_catalog_routes(self):
        for owner in ("local-backlog", "issue-control"):
            with self.subTest(owner=owner):
                self.assertNotIn(("skill", owner), self.parent_catalog.packages)
                with self.assertRaisesRegex(DistributionError, "selection-unavailable"):
                    catalog.resolve_selection(self.parent_catalog, self.desired((owner,)))
        manifest, _, _ = source_inventory()
        for row in manifest["profiles"]:
            preset = yaml_object((ROOT / row["path"]).read_bytes(), row["path"])
            self.assertNotIn("local-backlog", preset["skills"])
            self.assertNotIn("issue-control", preset["skills"])

    def test_dotnet_rename_requires_explicit_selection_and_keeps_common_guidance_available(self):
        # A target can request common C# review without adopting the retained
        # DDD/backend rule profile. Old package/resource IDs are not aliases.
        selected = ("dotnet", "engineering-common")
        binding = self.binding("review", "review", (
            "member:core/csharp-conventions.md", "member:references/review-routing.yaml"))
        binding["package"] = "dotnet"
        desired = self.desired(("code-reviewer",), knowledge=selected, bindings=(binding,))
        result = catalog.resolve_selection(self.parent_catalog, desired)
        self.assertEqual(result["binding_observations"][0]["status"], "available")
        profile = next(row for row in self.parent_catalog.packages[("knowledge", "dotnet")].metadata["resources"]
                       if row["id"] == "engineering-rule-catalog")
        self.assertEqual(profile["technology_profile"], "dotnet-backend")
        binding["resources"] = ["engineering-rule-catalog"]
        with self.assertRaisesRegex(DistributionError, "binding-unresolved: technology profile"):
            catalog.resolve_selection(self.parent_catalog, self.desired(
                ("code-reviewer",), knowledge=selected, bindings=(binding,)))
        with self.assertRaisesRegex(DistributionError, "selection-unavailable: knowledge=dotnet-backend") as unavailable:
            catalog.resolve_selection(self.parent_catalog, self.desired(
                ("code-reviewer",), knowledge=("dotnet-backend", "engineering-common")))
        self.assertEqual(unavailable.exception.code, "selection-unavailable")
        binding["resources"] = ["member:standards/coding-standards.md"]
        with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
            catalog.resolve_selection(self.parent_catalog, self.desired(
                ("code-reviewer",), knowledge=selected, bindings=(binding,)))

    def test_new_operation_bindings_match_source_consumption(self):
        discovery = ("member:bdd/discovery.md", "member:ddd/domain-discovery.md",
                     "member:discovery/collaborative-discovery.md")
        cases = (("domain-model-designer", "architecture", "explore", discovery),
                 ("user-story-author", "requirements", "plan", discovery),
                 ("spec-author", "specification", "draft", ("member:bdd/formulation.md",)))
        packages = self.parent_catalog.packages
        common = packages[("knowledge", "engineering-common")]
        for skill_id, capability, operation, resources in cases:
            with self.subTest(skill=skill_id, operation=operation):
                consumer = packages[("skill", skill_id)]
                self.assertIn(operation, {row["id"] for row in consumer.metadata["operations"]})
                uses = [row for row in consumer.metadata.get("knowledge_consumption", [])
                        if row["package"] == "engineering-common" and operation in row["operations"]]
                self.assertTrue(uses)
                for row in uses:
                    self.assertEqual(row["version"], common.version)
                allowed = {resource for row in uses for resource in row["resources"]}
                self.assertTrue(set(resources) <= allowed)
                binding = self.binding(capability, operation, resources)
                result = catalog.resolve_selection(
                    self.parent_catalog, self.desired((skill_id,), knowledge=("engineering-common",),
                                                      bindings=(binding,)))
                self.assertEqual(result["binding_observations"], [{"binding": binding,
                                 "status": "available", "semantic_applicability": "target-owned"}])

    def test_specification_by_example_is_available_without_selecting_bdd_or_testing_resources(self):
        resource = "member:discovery/specification-by-example.md"
        for name, capability, operations in (
                ("requirement-author", "requirements", ("explore", "draft", "normalize")),
                ("user-story-author", "requirements", ("plan", "draft", "normalize", "review")),
                ("spec-author", "specification", ("draft", "normalize")),
                ("test-designer", "test-design", ("design", "review"))):
            uses = self.parent_catalog.packages[("skill", name)].metadata["knowledge_consumption"]
            for operation in operations:
                with self.subTest(owner=name, operation=operation):
                    self.assertTrue(any(row["package"] == "engineering-common" and
                                        row["requirement"] == "optional" and operation in row["operations"]
                                        and resource in row["resources"] for row in uses))
                    binding = self.binding(capability, operation, (resource,))
                    desired = self.desired((name,), knowledge=("engineering-common",), bindings=(binding,))
                    result = catalog.resolve_selection(self.parent_catalog, desired)
                    self.assertEqual(result["binding_observations"], [
                        {"binding": binding, "status": "available", "semantic_applicability": "target-owned"}])

    def test_mutation_guides_resolve_only_for_selected_knowledge_and_consumer_operation(self):
        consumers = (
            ("test-designer", "test-design", "design"),
            ("test-designer", "test-design", "review"),
            ("code-implementer", "local-change", "implement"),
            ("code-implementer", "implementation", "implement"),
            ("code-reviewer", "review", "review"),
        )
        common = "engineering-common"
        guides = (
            ("testing", "member:references/mutation-testing.md", ("testing",), None),
            ("dotnet", "member:testing/mutation-testing.md", (common, "dotnet"), "dotnet-backend"),
        )
        for owner, capability, operation in consumers:
            consumer = self.parent_catalog.packages[("skill", owner)]
            for package, resource, knowledge, profile in guides:
                with self.subTest(owner=owner, capability=capability, operation=operation, package=package):
                    consumption = next(row for row in consumer.metadata["knowledge_consumption"]
                                       if row["package"] == package and operation in row["operations"]
                                       and (owner != "code-implementer" or row["id"].endswith("-" + capability)))
                    self.assertIn(resource, consumption["resources"])
                    self.assertEqual(consumption["requirement"], "optional")
                    selection = self.desired((owner,), knowledge=knowledge[:-1])
                    omitted = catalog.resolve_selection(self.parent_catalog, selection)
                    self.assertTrue(any(item.get("consumption") == consumption["id"]
                                        for item in omitted["unavailable"]))
                    binding = self.binding(capability, operation, (resource,))
                    binding["package"] = package
                    binding["selector"]["technology_profile"] = profile
                    selection = self.desired((owner,), knowledge=knowledge, bindings=(binding,))
                    observed = catalog.resolve_selection(self.parent_catalog, selection)
                    self.assertEqual(observed["binding_observations"][0]["status"], "available")

    def test_test_designer_guides_require_selected_package_operation_and_profile(self):
        guides = ("member:testing/gherkin-feature-storage.md",
                  "member:testing/mutation-testing.md",
                  "member:testing/test-spec-guide.md")
        consumer = self.parent_catalog.packages[("skill", "test-designer")]
        absent = catalog.resolve_selection(self.parent_catalog, self.desired(("test-designer",)))
        self.assertTrue(any(row.get("consumption") == "dotnet-test-design"
                            and row["status"] == "unavailable" for row in absent["unavailable"]))
        knowledge = ("dotnet", "engineering-common")
        unbound = catalog.resolve_selection(self.parent_catalog,
                                            self.desired(("test-designer",), knowledge=knowledge))
        self.assertEqual(unbound["binding_observations"], [])
        for operation in ("design", "review"):
            allowed = {resource for row in consumer.metadata["knowledge_consumption"]
                       if row["package"] == "dotnet" and operation in row["operations"]
                       for resource in row["resources"]}
            self.assertTrue(set(guides) <= allowed)
            for resource in guides:
                with self.subTest(operation=operation, resource=resource):
                    binding = self.binding("test-design", operation, (resource,))
                    binding["package"] = "dotnet"
                    binding["selector"]["technology_profile"] = "dotnet-backend"
                    selected = catalog.resolve_selection(self.parent_catalog, self.desired(
                        ("test-designer",), knowledge=knowledge, bindings=(binding,)))
                    self.assertEqual(selected["binding_observations"][0]["status"], "available")
                    self.assertEqual(selected["binding_observations"][0]["semantic_applicability"],
                                     "target-owned")
                    binding["selector"]["technology_profile"] = None
                    with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
                        catalog.resolve_selection(self.parent_catalog, self.desired(
                            ("test-designer",), knowledge=knowledge, bindings=(binding,)))
        binding = self.binding("test-design", "plan", guides)
        binding["package"] = "dotnet"
        binding["selector"]["technology_profile"] = "dotnet-backend"
        with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
            catalog.resolve_selection(self.parent_catalog, self.desired(
                ("test-designer",), knowledge=knowledge, bindings=(binding,)))

    def test_test_designer_common_architecture_guide_is_independently_selected(self):
        consumer = self.parent_catalog.packages[("skill", "test-designer")]
        resource = "member:bdd/architecture-boundaries.md"
        for operation in ("design", "review"):
            allowed = {resource_id for row in consumer.metadata["knowledge_consumption"]
                       if row["package"] == "engineering-common" and operation in row["operations"]
                       for resource_id in row["resources"]}
            self.assertIn(resource, allowed)
            binding = self.binding("test-design", operation, (resource,))
            selected = catalog.resolve_selection(self.parent_catalog, self.desired(
                ("test-designer",), knowledge=("engineering-common",), bindings=(binding,)))
            self.assertNotIn(("knowledge", "dotnet"),
                             {(row["kind"], row["id"]) for row in selected["components"]})
            self.assertEqual(selected["binding_observations"][0]["status"], "available")
            with self.assertRaisesRegex(DistributionError, "binding-unresolved"):
                catalog.resolve_selection(self.parent_catalog, self.desired(
                    ("test-designer",), bindings=(binding,)))

    def test_story_plan_cannot_bind_formulation(self):
        story = self.parent_catalog.packages[("skill", "user-story-author")]
        plan_resources = {resource for row in story.metadata.get("knowledge_consumption", [])
                          if row["package"] == "engineering-common" and "plan" in row["operations"]
                          for resource in row["resources"]}
        self.assertNotIn("member:bdd/formulation.md", plan_resources)
        binding = self.binding("requirements", "plan",
                               ("member:bdd/discovery.md", "member:bdd/formulation.md"))
        desired = self.desired(("user-story-author",), knowledge=("engineering-common",), bindings=(binding,))
        desired_shape(desired)
        with self.assertRaisesRegex(DistributionError, "binding-unresolved: resource capability/operation"):
            catalog.resolve_selection(self.parent_catalog, desired)


def blob(name, value):
    raw = value if type(value) is bytes else json_bytes(value)
    return Blob(name, '0' * 40, '100644', raw)

def load_synthetic(document):
    return load_package(blob('synthetic/skill-package.yaml', document))

def instruction(owner):
    return {'metadata_version': 3, 'id': owner, 'version': '0.1.0',
            'delivery_status': 'implemented', 'entrypoint': 'SKILL.md',
            'dependencies': {'required': [], 'optional': []},
            'runtime': [{'id': 'skill-instruction-reader', 'requirement': 'Read text',
                         'for_operations': ['review'], 'on_missing': 'unavailable'}],
            'configuration': None, 'artifact_roles': [],
            'resources': {'references': ['review.md'], 'schemas': [], 'templates': [], 'tools': []},
            'operations': [{'id': 'review', 'execution': 'instruction', 'inputs': ['text'],
                            'outputs': ['prose'], 'instructions': 'review.md',
                            'implementation_status': 'implemented'}]}

class MetadataTests(unittest.TestCase):
    def test_minimal_synthetic_v1(self):
        data = instruction('tiny')
        data['metadata_version'] = 1
        data['runtime'] = []
        data['configuration'] = {'namespace': 'tiny', 'defaults': {
            'store': {'kind': 'filesystem', 'root': 'records', 'tracking': 'tracked'},
            'template': {'origin': 'package', 'path': 'view.md'}}}
        data['artifact_roles'] = [
            {'role': 'tiny.record', 'owner': 'project', 'schema': 'tiny.record@1.0.0',
             'store_binding': 'tiny.store', 'identity': 'tiny-id', 'filename': '<id>.json',
             'read_operations': ['read'], 'write_operations': []},
            {'role': 'tiny.view', 'owner': 'derived', 'source_role': 'tiny.record',
             'output': 'text', 'persistence': 'caller-owned', 'produce_operations': ['read']}]
        data['resources'].update(
            schemas=[{'id': 'tiny.record', 'version': '1.0.0', 'path': 'record.json', 'owner': 'tiny', 'migration': 'unsupported'}],
            templates=[{'id': 'tiny.template', 'path': 'view.md', 'input_role': 'tiny.record', 'output_role': 'tiny.view', 'owner': 'tiny'}],
            tools=[{'id': 'tiny.tool', 'owner': 'tiny', 'implementation_status': 'implemented',
                    'entrypoint': 'read.py', 'operation_contract': 'review.md', 'operations': ['read']}])
        data['operations'] = [{'id': 'read', 'tool': 'tiny.tool', 'inputs': ['record'],
                               'outputs': ['view'], 'implementation_status': 'implemented'}]
        result = load_synthetic(data)
        self.assertEqual(result.members, {'SKILL.md', 'skill-package.yaml', 'review.md', 'record.json', 'view.md', 'read.py'})
        self.assertNotIn('read_schemas', result.metadata['artifact_roles'][0])

    def test_reject_version_types_and_duplicate_schema(self):
        for version in (True, 1.0, 2.0, 3.0, 4.0, 0, 99):
            with self.subTest(version=repr(version)):
                data = metadata('lesson-author')
                data['metadata_version'] = version
                with self.assertRaisesRegex(DistributionError, 'integer metadata versions|unsupported-version'):
                    load_synthetic(data)
        data = metadata('lesson-author')
        data['resources']['schemas'].append(deepcopy(data['resources']['schemas'][0]))
        with self.assertRaisesRegex(DistributionError, 'duplicate schema identity'):
            load_synthetic(data)

    def test_reject_owner_and_undeclared_tool_or_reference(self):
        for defect in ('owner', 'tool', 'reference'):
            with self.subTest(defect=defect):
                data = metadata('lesson-author')
                if defect == 'owner':
                    data['resources']['schemas'][0]['owner'] = 'foreign'
                    pattern = 'resource owner mismatch'
                elif defect == 'tool':
                    data['operations'][0]['tool'] = 'unknown'
                    pattern = 'tool mapping is inconsistent'
                else:
                    data['resources']['tools'][0]['operation_contract'] = 'missing.md'
                    pattern = 'declared reference'
                with self.assertRaisesRegex(DistributionError, pattern):
                    load_synthetic(data)
        data = instruction('tiny')
        data['operations'][0]['instructions'] = 'undeclared.md'
        with self.assertRaisesRegex(DistributionError, 'declared reference'):
            load_synthetic(data)

    def test_restricted_yaml_rejects_anchors_and_duplicate_keys(self):
        for raw, reason in [(b'value: &alias [tiny]\ncopy: *alias\n', 'anchors are forbidden'),
                            (b'value: one\nvalue: two\n', 'duplicate or merge key')]:
            with self.subTest(reason=reason), self.assertRaisesRegex(DistributionError, reason):
                yaml_object(raw, 'synthetic restricted YAML')

    def test_reject_mixed_union_and_null_config_artifact(self):
        data = metadata('problem-frame-author')
        for arm in ('instruction', 'tool'):
            broken = deepcopy(data)
            operation = next(o for o in broken['operations'] if o['execution'] == arm)
            operation['tool' if arm == 'instruction' else 'instructions'] = 'extra'
            with self.subTest(arm=arm), self.assertRaisesRegex(DistributionError, 'unknown keys'):
                load_synthetic(broken)
        data['configuration'] = None
        with self.assertRaisesRegex(DistributionError, 'null configuration requires empty'):
            load_synthetic(data)


if __name__ == "__main__":
    unittest.main()
