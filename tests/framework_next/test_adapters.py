"""Adapter projection, naming and selected-member contracts."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from distribution import catalog, claude, codex
from distribution.data import DistributionError


CODEX_V2 = ROOT / "src/adapters/codex/skill-entry-v2.md.template"
CLAUDE_V2 = ROOT / "src/adapters/claude/skill-entry-v2.md.template"
CODEX_LEGACY = ROOT / "src/adapters/codex/skill-entry.md.template"
MEMBERS = {
    "SKILL.md": ".ai/core/skills/example/SKILL.md",
    "skill-package.yaml": ".ai/core/skills/example/skill-package.yaml",
    "references/guide.md": ".ai/core/skills/example/references/guide.md",
}


class AdapterProjectionTests(unittest.TestCase):
    def test_public_v019_templates_remain_readable_by_current_engine(self):
        from hashlib import sha256
        for aid, module, expected in (
            ('codex', codex, '68b0d2718e3b8db008ac5d8f29696b6a37e0c07da761ffdc56fc910cd0065af4'),
            ('claude', claude, '11eeedac1452cc78e9ab7726791c5032b2379815ea15e8fb0f8fb11d921d032e'),
        ):
            with self.subTest(adapter=aid):
                historical = catalog.template_bytes(aid, expected)
                self.assertEqual(sha256(historical).hexdigest(), expected)
                _, rendered = self.render(module, CODEX_V2, template_bytes=historical)
                self.assertIn(b'For metadata version 4,', rendered)
                self.assertNotIn(b'Metadata 5 also declares', rendered)
                current = (ROOT / f'src/adapters/{aid}/skill-entry-v2.md.template').read_bytes()
                self.assertEqual(catalog.template_bytes(aid, sha256(current).hexdigest()), current)
                for supplied in (current, historical + b'\n'):
                    with self.assertRaises(DistributionError):
                        catalog.template_bytes(aid, expected, supplied)
                with self.assertRaises(DistributionError):
                    catalog.template_bytes(aid, '0' * 64)
        with self.assertRaises(DistributionError):
            catalog.template_bytes('claude', '68b0d2718e3b8db008ac5d8f29696b6a37e0c07da761ffdc56fc910cd0065af4')

    def render(self, module, template, **overrides):
        values = {
            "template_bytes": template.read_bytes(),
            "package_id": "example",
            "package_version": "0.1.0",
            "description": "A quoted: \"example\"",
            "destinations": MEMBERS,
            "configuration": None,
            "metadata_version": 4,
            "knowledge_consumption": True,
        }
        values.update(overrides)
        return module.project_entry_v2(**values)

    def test_current_entries_select_metadata_contract_and_declared_capabilities(self):
        for module, template in ((codex, CODEX_V2), (claude, CLAUDE_V2)):
            for metadata_version in range(1, 6):
                with self.subTest(adapter=module.__name__, metadata_version=metadata_version):
                    _, raw = self.render(module, template, metadata_version=metadata_version,
                                         knowledge_consumption=False)
                    self.assertNotIn(b"knowledge_consumption", raw)
                    self.assertNotIn(b"support_files", raw)
                    self.assertNotIn(b"generated projection", raw)
                    self.assertNotIn(b"metadata versions", raw)
                    self.assertEqual(b"execution: instruction" in raw, metadata_version >= 3)
                    self.assertIn(b"for_operations", raw)
                    if metadata_version >= 4:
                        _, selected = self.render(module, template, metadata_version=metadata_version)
                        self.assertIn(b"knowledge_consumption", selected)
                    if metadata_version == 5:
                        _, tool = self.render(module, template, metadata_version=5, tool_support=True)
                        self.assertIn(b"support_files", tool)
                        self.assertIn(b"installed closure", tool)

    def test_current_entry_requires_versioned_capability_contract(self):
        for module, template in ((codex, CODEX_V2), (claude, CLAUDE_V2)):
            for bad in (None, True, "4", 0, 6):
                with self.subTest(adapter=module.__name__, metadata_version=bad):
                    with self.assertRaises(DistributionError):
                        self.render(module, template, metadata_version=bad)
            for version, knowledge, support in ((3, True, False), (4, False, True), (2, False, True)):
                with self.assertRaises(DistributionError):
                    self.render(module, template, metadata_version=version,
                                knowledge_consumption=knowledge, tool_support=support)

    def test_pre_typed_templates_keep_exact_historical_contract(self):
        from hashlib import sha256
        for aid, module, expected in (
            ('codex', codex, '786fba6b9ed3eaba711d39d2366d39ccfbfe4a5f2a39947256ceab7ed37fd4f6'),
            ('claude', claude, '4a0ef01a22ecb4511e003da9998274d8c1a4ec482b6acf03c8f4c508a9efd966'),
        ):
            with self.subTest(adapter=aid):
                historical = catalog.template_bytes(aid, expected)
                self.assertEqual(sha256(historical).hexdigest(), expected)
                _, raw = self.render(module, CODEX_V2, template_bytes=historical, metadata_version=None)
                _, with_new_inputs = self.render(module, CODEX_V2, template_bytes=historical,
                                                metadata_version=5, tool_support=True)
                self.assertEqual(raw, with_new_inputs)
                self.assertIn(b'For metadata versions 4 and 5,', raw)
                self.assertIn(b'Metadata 5 also declares', raw)
                with self.assertRaises(DistributionError):
                    catalog.template_bytes(aid, expected, historical + b'\n')

    def test_selected_members_and_runtime_roots(self):
        for module, template, expected in (
            (codex, CODEX_V2, ".agents/skills/example/SKILL.md"),
            (claude, CLAUDE_V2, ".claude/skills/example/SKILL.md"),
        ):
            with self.subTest(runtime=module.__name__):
                destination, raw = self.render(module, template)
                text = raw.decode("utf-8")
                self.assertEqual(expected, destination)
                self.assertIn('description: "A quoted: \\"example\\""', text)
                self.assertIn("../../../.ai/core/skills/example/SKILL.md", text)
                self.assertIn("../../../.ai/core/skills/example/skill-package.yaml", text)
                self.assertIn("../../../.ai/core/skills/example/references/guide.md", text)
                self.assertIn("optional missing package or resource", text)
                self.assertNotIn("unselected.md", text)

    def test_names_frontmatter_heading_and_invalid_mode(self):
        for module, template, root in ((codex, CODEX_V2, ".agents"), (claude, CLAUDE_V2, ".claude")):
            for naming, name in (("original", "example"), ("prefixed", "aicf-example")):
                with self.subTest(runtime=module.__name__, naming=naming):
                    destination, raw = self.render(module, template, skill_naming=naming)
                    self.assertEqual(f"{root}/skills/{name}/SKILL.md", destination)
                    self.assertIn(f"name: {name}\n".encode(), raw)
                    self.assertIn(f"# {name}\n".encode(), raw)
                    if naming == "original":
                        self.assertNotIn(b"aicf-", raw)
                        self.assertNotIn(b"framework-example", raw)
            for bad in (None, True, 1, [], "", "Original", "framework"):
                with self.subTest(runtime=module.__name__, bad=bad), self.assertRaises(DistributionError):
                    self.render(module, template, skill_naming=bad)

    def test_wrong_or_modified_template_rejected(self):
        for module, other in ((codex, CLAUDE_V2), (claude, CODEX_V2)):
            with self.subTest(runtime=module.__name__):
                with self.assertRaises(DistributionError):
                    self.render(module, other)
                with self.assertRaises(DistributionError):
                    self.render(module, other, template_bytes=other.read_bytes() + b"\n")

    def test_only_selected_skill_members_are_allowed(self):
        for module, template in ((codex, CODEX_V2), (claude, CLAUDE_V2)):
            with self.subTest(runtime=module.__name__):
                with self.assertRaises(DistributionError):
                    self.render(module, template, destinations={
                        **MEMBERS, "unselected.md": ".ai/core/skills/other/unselected.md"
                    })
                with self.assertRaises(DistributionError):
                    self.render(module, template, destinations={
                        "SKILL.md": MEMBERS["SKILL.md"]
                    })

    def test_legacy_codex_seam_stays_separate(self):
        destination, raw = codex.project_entry(
            CODEX_LEGACY.read_bytes(), "example", "0.1.0", "Example",
            MEMBERS, configuration=None
        )
        self.assertEqual(".agents/skills/framework-example/SKILL.md", destination)
        self.assertIn(b"name: framework-example", raw)
        self.assertNotIn(b"aicf-example", raw)
        _, configured = codex.project_entry(
            CODEX_LEGACY.read_bytes(), "example", "0.1.0", "Example",
            MEMBERS, configuration={}
        )
        self.assertIn(b"`.ai/custom/framework.json`; it remains project-owned", configured)
        self.assertNotIn(b".ai/project/", configured)

    def test_configured_guidance_is_explicit_and_null_configuration_unchanged(self):
        for module, template in ((codex, CODEX_V2), (claude, CLAUDE_V2)):
            with self.subTest(adapter=module.__name__):
                _, legacy = self.render(module, template, configuration={})
                _, current = self.render(module, template, configuration={},
                                         configuration_path=".ai/project/framework.json")
                self.assertIn(b"The project-owned `.ai/custom/framework.json` is not", legacy)
                self.assertEqual(current, legacy.replace(b".ai/custom/", b".ai/project/"))
                self.assertEqual(self.render(module, template), self.render(
                    module, template, configuration_path=".ai/project/framework.json"))
                with self.assertRaises(DistributionError):
                    self.render(module, template, configuration_path="unrecognized.json")


if __name__ == "__main__":
    unittest.main()
