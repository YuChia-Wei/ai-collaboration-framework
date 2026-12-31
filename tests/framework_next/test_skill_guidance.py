"""Standalone skill resources and selected knowledge in projected installations."""
from copy import deepcopy
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'src')]
from distribution import catalog
from distribution.content import descriptor, load_content_package, skill_guidance_text
from distribution.data import json_bytes
from distribution.package import load_package
from test_distribution_contracts import knowledge, skill
from test_skill_naming import source_blob, tiny_catalog


def guidance_catalog(*, consume=True, operations=('review',), duplicate=False):
    parent = tiny_catalog()
    consumer = skill()
    consumer['knowledge_consumption'] = []
    payload = {}
    for pid in ('common', 'other'):
        doc = knowledge()
        doc['id'] = pid
        doc['members'].append({'path': 'guidance.md', 'kind': 'skill-guidance'})
        doc['resources'].insert(0, {'id': 'guidance', 'path': 'guidance.md',
            'kind': 'skill-guidance', 'rule_ids': [], 'capabilities': ['review'],
            'operations': list(operations), 'technology_profile': None})
        payload[('knowledge', pid, 'content-package.yaml')] = json_bytes(doc)
        payload[('knowledge', pid, 'README.md')] = b'# Ordinary knowledge\n'
        payload[('knowledge', pid, 'guidance.md')] = f'Use {pid.upper()} guidance for this operation.\n'.encode()
        consumer['knowledge_consumption'].append({'id': pid, 'package': pid, 'version': '0.1.0',
            'operations': ['review'], 'resources': ['guidance', 'index'] if consume else ['index'],
            'requirement': 'optional', 'on_missing': 'unavailable'})
    if duplicate:
        row = deepcopy(consumer['knowledge_consumption'][0])
        row['id'] = 'common-again'
        consumer['knowledge_consumption'].insert(1, row)
    payload[('skill', 'reviewer', 'skill-package.yaml')] = json_bytes(consumer)
    return replace_payload(parent, payload)


def replace_payload(parent, payload):
    """Rebuild fictional source identities after authoring fixture package bytes."""
    doc, inventory, contents = deepcopy(parent.document), deepcopy(parent.inventory), dict(parent.contents)
    sources = {r['path']: r for r in doc['build_inputs']}
    rows = {(r['kind'], r['owner'], r['member']): r for r in inventory['files']}
    packages = dict(parent.packages)
    for (kind, pid, member), raw in payload.items():
        directory = 'skills' if kind == 'skill' else 'knowledge'
        source = source_blob(f'src/{directory}/{pid}/{member}', raw)
        sources[source.path] = source.identity()
        name = f'packages/{kind}/{pid}/{member}'
        rows[(kind, pid, member)] = {'path': name, 'kind': kind, 'owner': pid,
                                    'member': member, 'source': source.identity()}
        contents[name] = raw
        if member in ('skill-package.yaml', 'content-package.yaml'):
            packages[(kind, pid)] = (load_package if kind == 'skill' else load_content_package)(source)
    doc['components'] = sorted((descriptor(kind, package) for (kind, _), package in packages.items()),
                               key=lambda row: (row['kind'], row['id']))
    doc['build_inputs'] = [sources[name] for name in sorted(sources)]
    inventory['files'] = sorted(rows.values(), key=lambda row: row['path'])
    raw = {catalog.PARENT_METADATA[0]: json_bytes(doc), catalog.PARENT_METADATA[1]: json_bytes(inventory)}
    doc, inventory, pin = catalog.parent_documents(raw)
    packages = catalog.packages_from(doc, inventory, contents)
    return catalog.Catalog(None, doc, inventory, pin, raw, contents, packages)


def project(parent, knowledge_ids=(), skills=('reviewer',)):
    desired = {'selection_version': 2, 'catalog': parent.pin, 'skills': list(skills),
               'knowledge': list(knowledge_ids), 'adapters': ['claude', 'codex'],
               'bindings': [], 'skill_naming': 'original'}
    selected = catalog.resolve_selection(parent, desired)
    selected['catalog'] = parent.pin
    keys = {(c['kind'], c['id']) for c in selected['components']}
    payload, templates = {}, {}
    for row in parent.inventory['files']:
        if (row['kind'], row['owner']) in keys:
            directory = 'skills' if row['kind'] == 'skill' else 'knowledge'
            payload[f".ai/core/{directory}/{row['owner']}/{row['member']}"] = parent.contents[row['path']]
        elif row['kind'] == 'adapter':
            templates[row['owner']] = parent.contents[row['path']]
    rows, output = catalog.project_members(parent.document, parent.inventory, selected, payload, templates)
    return selected, rows, output


class SkillGuidanceTests(unittest.TestCase):
    def test_init_only_projection_links_each_optional_topic_from_the_authoring_method(self):
        from test_contracts import source_inventory
        _, _, contents = source_inventory()
        owner = 'ai-context-init'
        payload = {k: raw for k, raw in contents.items() if k[:2] == ('skill', owner)}
        parent = replace_payload(tiny_catalog(), payload)
        _, _, output = project(parent, skills=(owner,))
        root = f'.ai/core/skills/{owner}/'
        method = output[root + 'references/initialize.md'].decode()

        # The package checker validates file paths, but a broken fragment can
        # still leave an author without the rule for a selected capability.
        def anchors(content):
            headings = re.findall(r'^## (.+)$', content, re.MULTILINE)
            return {heading.lower().replace(' ', '-') for heading in headings}

        entry = output[root + 'SKILL.md'].decode()
        routes = re.findall(r'\]\(references/initialize\.md#([^)]+)\)', entry)
        self.assertTrue(routes, 'no task route in the installed entry')
        self.assertLessEqual(set(routes), anchors(method))
        topics = 'templates/collaboration-topics.md'
        fragments = re.findall(r'\]\(\.\./' + re.escape(topics) + r'#([^)]+)\)', method)
        self.assertTrue(fragments, 'no topic links in the installed method')
        self.assertEqual(set(fragments), anchors(output[root + topics].decode()))
        self.assertNotIn('AGENTS.md', output)
        self.assertIn(root + 'templates/public-root/AGENTS.md', output)

    def test_standalone_skills_ship_the_same_optional_knowledge_protocol(self):
        from test_contracts import source_inventory
        _, _, contents = source_inventory()
        owners = ('code-implementer', 'code-reviewer', 'test-designer')
        payload = {key: raw for key, raw in contents.items() if key[0] == 'skill' and key[1] in owners}
        parent = replace_payload(tiny_catalog(), payload)
        # Maintain the shared protocol in code-implementer. Ship identical
        # copies because a package may only reference its own installed files.
        member = 'references/knowledge.md'
        for owner in owners:
            with self.subTest(owner=owner):
                selected, _, output = project(parent, skills=(owner,))
                self.assertEqual([(c['kind'], c['id']) for c in selected['components']], [('skill', owner)])
                root = f'.ai/core/skills/{owner}/'
                for op in parent.packages[('skill', owner)].metadata['operations']:
                    method = output[root + op['instructions']]
                    self.assertNotIn(b'distribution.catalog.read_installed_resources(', method, op['id'])
                    self.assertIn(b'](knowledge.md)', method, op['id'])
                self.assertEqual(output[root + member], contents[('skill', 'code-implementer', member)])
                if owner == 'code-implementer':
                    self.assertEqual(output[root + 'references/testing.md'],
                                     contents[('skill', owner, 'references/testing.md')])

    def test_knowledge_consumers_request_one_resource_before_reading(self):
        from test_contracts import source_inventory
        _, packages, contents = source_inventory()
        owners = [pid for (kind, pid), package in packages.items()
                  if kind == 'skill' and package.metadata.get('knowledge_consumption')]
        self.assertIn('code-reviewer', owners)
        self.assertIn('code-implementer', owners)
        for owner in owners:
            with self.subTest(owner=owner):
                guide = contents[('skill', owner, 'references/knowledge.md')].decode()
                call = ('distribution.catalog.read_installed_resources(project_root, '
                        'expected_lock_sha256, authorities, resource=(package, resource_id))')
                self.assertIn(call, guide, owner)
                before = guide.split(call)[0]
                self.assertIn('knowledge_consumption', before)
                self.assertIn('all bindings for that package and resource', before)
                self.assertNotIn('from all saved bindings', before)
                self.assertIn('full index', guide)
                # Installed member already includes the knowledge root and
                # package. Prepending either makes a valid scoped read fail.
                self.assertNotIn('.ai/core/knowledge/<id>/<member>', guide)

    def test_selected_unselected_other_and_deselected_references_preserve_entries(self):
        parent = guidance_catalog()
        empty = project(parent)
        for selected, included, excluded in ((('common',), 'COMMON', 'OTHER'),
                                              (('other',), 'OTHER', 'COMMON')):
            _, rows, output = project(parent, selected)
            reference = f'.ai/core/skills/reviewer/references/knowledge/{selected[0]}/guidance.md'
            self.assertEqual(output[reference], f'Use {included} guidance for this operation.\n'.encode())
            self.assertNotIn(reference, empty[2])
            self.assertNotIn(f'.ai/core/skills/reviewer/references/knowledge/{excluded.lower()}/guidance.md', output)
            for runtime in ('agents', 'claude'):
                target = f'.{runtime}/skills/reviewer/SKILL.md'
                self.assertEqual(output[target], empty[2][target])
            self.assertEqual(output['.ai/core/skills/reviewer/SKILL.md'], empty[2]['.ai/core/skills/reviewer/SKILL.md'])
            catalog.subset_inventory(parent.document, parent.inventory, project(parent, selected)[0], rows)
            for row in rows['files']:
                self.assertEqual(row['sha256'], catalog.digest(output[row['destination']]))
                if row['kind'] == 'payload':
                    kind, pid = row['owner'].split('/')
                    member = row['destination'].split('/', 4)[4]
                    self.assertEqual(output[row['destination']], parent.contents[f'packages/{kind}/{pid}/{member}'])
        self.assertEqual(project(parent), empty)  # Deselecting reproduces the original entries.

    def test_consumption_and_operation_are_required_and_duplicates_emit_once(self):
        for parent in (guidance_catalog(consume=False), guidance_catalog(operations=('implement',))):
            output = project(parent, ('common',))[2]
            self.assertFalse(any('/references/knowledge/' in name for name in output))
        parent = guidance_catalog(duplicate=True)
        first = project(parent, ('common',))
        self.assertEqual(first, project(parent, ('common',)))
        self.assertEqual(sum('/references/knowledge/' in name for name in first[2]), 1)

    def test_source_and_generated_guidance_tampering_are_rejected(self):
        parent = guidance_catalog()
        selected, rows, output = project(parent, ('common',))
        catalog.verify_subset_contents(parent.document, parent.inventory, selected, rows, output)
        for name in ('.ai/core/knowledge/common/guidance.md',
                     '.ai/core/skills/reviewer/references/knowledge/common/guidance.md'):
            altered = dict(output)
            altered[name] += b'Injected text.\n'
            with self.subTest(name=name), self.assertRaises(ValueError):
                catalog.verify_subset_contents(parent.document, parent.inventory, selected, rows, altered)

    def test_guidance_is_bounded_portable_prose_and_cannot_allocate_rules(self):
        for raw in (b'', b' ' * 8193, b'---\nname: override', b'\xef\xbb\xbf---\nname: override',
                    b'[link](other.md)',
                    b'[link][ref]', b'[ref]: other.md', b'<a href="other.md">',
                    b'[choose [this]](other.md)', b'[multi\nline](other.md)',
                    b'![image [label]](other.png)', b'<https://example.test>',
                    b'Use C:\\private\\file', b'Read src/private.md', b'null\x00'):
            with self.subTest(raw=raw[:40]), self.assertRaises(ValueError):
                skill_guidance_text(raw)
        self.assertEqual(skill_guidance_text(b'Example text: https://example.test'),
                         'Example text: https://example.test')
        doc = knowledge()
        doc['resources'][0].update(kind='skill-guidance')
        with self.assertRaisesRegex(ValueError, 'requires a matching Markdown member'):
            load_content_package(source_blob('content-package.yaml', json_bytes(doc)))
        for field, value in (('rule_ids', ['RULE-001']), ('technology_profile', 'dotnet-backend')):
            altered = deepcopy(doc)
            member = next(row for row in altered['members'] if row['path'] == altered['resources'][0]['path'])
            member['kind'] = 'skill-guidance'
            altered['resources'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                load_content_package(source_blob('content-package.yaml', json_bytes(altered)))

    def test_code_implementer_has_dotnet_text_only_when_selected(self):
        from test_contracts import source_inventory
        _, _, contents = source_inventory()
        owner = 'code-implementer'
        selected = {('skill', owner), ('knowledge', 'dotnet'), ('knowledge', 'engineering-common')}
        payload = {key: raw for key, raw in contents.items() if key[:2] in selected}
        parent = replace_payload(tiny_catalog(), payload)
        neutral = project(parent, skills=(owner,))[2]
        specialized = project(parent, ('dotnet', 'engineering-common'), (owner,))[2]
        fragment = contents[('knowledge', 'dotnet', 'tooling/implementation-guidance.md')]
        for member in ('SKILL.md', 'references/implement.md'):
            self.assertNotIn(b'.NET', neutral[f'.ai/core/skills/{owner}/{member}'])
        for runtime in ('agents', 'claude'):
            target = f'.{runtime}/skills/{owner}/SKILL.md'
            self.assertNotIn(b'.NET', neutral[target])
            self.assertEqual(neutral[target], specialized[target])
        target = f'.ai/core/skills/{owner}/references/knowledge/dotnet/tooling/implementation-guidance.md'
        self.assertNotIn(target, neutral)
        self.assertEqual(specialized[target], fragment)
        # A guidance link does not project the linked knowledge into the skill.
        for path in ('tooling/development-tools.md', 'tooling/generation/README.md'):
            self.assertIn(('member:' + path).encode(), fragment)
            self.assertEqual(specialized[f'.ai/core/knowledge/dotnet/{path}'],
                             contents[('knowledge', 'dotnet', path)])
            self.assertNotIn(f'.ai/core/skills/{owner}/references/knowledge/dotnet/{path}', specialized)

    def test_independent_guidance_and_shared_implementer_on_both_adapters(self):
        from test_contracts import source_inventory
        _, _, contents = source_inventory()
        owners = ('code-implementer', 'code-reviewer', 'test-designer')
        dotnet = ('dotnet', 'engineering-common')
        topics = {'rust': 'examples/behavior.md', 'testing': 'examples/account-lock.md'}
        selected = {('skill', owner) for owner in owners}
        selected.update(('knowledge', package) for package in (*dotnet, *topics))
        parent = replace_payload(tiny_catalog(), {key: raw for key, raw in contents.items()
                                                  if key[:2] in selected})
        baseline = project(parent, skills=owners)[2]
        roots = ('.agents/skills/', '.claude/skills/')
        implementation = '.ai/core/skills/code-implementer/'
        method = baseline[implementation + 'references/implement.md'].decode()
        for mode in ('command', 'query', 'reactor', 'generic'):
            self.assertIn(implementation + f'references/modes/{mode}.md', baseline)
            self.assertIn(f'](modes/{mode}.md)', method)
        for route in ('test-handoff', 'remediation', 'testing'):
            self.assertIn(implementation + f'references/{route}.md', baseline)
            self.assertIn(f']({route}.md)', method)
        # Both scopes have the same operation. Check the projected routing
        # table as well as the package declarations to catch a swapped row.
        for scope, capability in (('Local', 'local-change'), ('Coordinated', 'implementation')):
            rows = re.findall(r'^\|\s*' + scope + r'\s*\|([^|]+)\|', method, re.MULTILINE)
            ids = {item for row in rows for item in re.findall(r'`([^`]+)`', row)}
            self.assertEqual(ids, {f'{name}-{capability}' for name in ('common', 'dotnet', 'testing')})
        for choice in ((), dotnet, ('testing',), ('rust',), (*dotnet, 'testing'),
                       ('rust', 'testing'), (*dotnet, 'rust', 'testing')):
            with self.subTest(knowledge=choice):
                selection, inventory, output = project(parent, choice, owners)
                catalog.verify_subset_contents(parent.document, parent.inventory, selection, inventory, output)
                # A projected navigation fragment can grant access without a saved
                # binding. Both moved resources still need explicit coverage.
                for name in ('TEST-DESIGN-HANDOFF-CONTRACT.md', 'mutation-testing.md'):
                    path = 'references/' + name
                    self.assertNotIn('.ai/core/knowledge/engineering-common/' + path, output)
                    self.assertEqual('.ai/core/knowledge/testing/' + path in output, 'testing' in choice)
                    if 'testing' in choice:
                        fragment = output[implementation + 'references/knowledge/testing/guidance.md']
                        self.assertNotIn(('member:' + path).encode(), fragment)
                self.assertEqual('.ai/core/knowledge/engineering-common/bdd/gwt-test-handoff.md' in output,
                                 'engineering-common' in choice)
                for root in roots:
                    entries = {path for path in output if path.startswith(root) and path.endswith('/SKILL.md')}
                    self.assertEqual(entries, {root + owner + '/SKILL.md' for owner in owners})
                    for path in entries:
                        self.assertEqual(output[path], baseline[path])
                for package, example in topics.items():
                    prefix = f'.ai/core/knowledge/{package}/'
                    copies = {path for path in output if f'/references/knowledge/{package}/' in path}
                    if package not in choice:
                        self.assertFalse(any(path.startswith(prefix) for path in output))
                        self.assertFalse(copies)
                        continue
                    copy = implementation + f'references/knowledge/{package}/guidance.md'
                    self.assertEqual(copies, {copy})
                    self.assertEqual(output[copy], contents[('knowledge', package, 'guidance.md')])
                    self.assertIn(('member:' + example).encode(), output[copy])
                    self.assertEqual(output[prefix + example], contents[('knowledge', package, example)])
                    changed = dict(output)
                    changed[copy] += b'changed'
                    with self.assertRaises(ValueError):
                        catalog.verify_subset_contents(parent.document, parent.inventory,
                                                       selection, inventory, changed)

    def test_real_problem_frames_guidance_requires_selection_and_verified_bytes(self):
        from test_contracts import source_inventory
        _, _, contents = source_inventory()
        owners = ('requirement-author', 'spec-author')
        selected = {('skill', name) for name in owners} | {('knowledge', 'problem-frames')}
        parent = replace_payload(tiny_catalog(), {key: raw for key, raw in contents.items()
                                                 if key[:2] in selected})
        absent = project(parent, skills=owners)[2]
        selection, inventory, output = project(parent, ('problem-frames',), owners)
        catalog.verify_subset_contents(parent.document, parent.inventory, selection, inventory, output)
        for owner in owners:
            target = f'.ai/core/skills/{owner}/references/knowledge/problem-frames/guidance.md'
            protocol = output[f'.ai/core/skills/{owner}/references/knowledge.md'].decode()
            self.assertNotIn('resources through that index', protocol)
            self.assertIn('repeat the scoped read', protocol)
            for member in ('method.md', 'examples/dispatch-confirmation.md'):
                self.assertIn(('member:' + member).encode(), output[target])
                self.assertIn('.ai/core/knowledge/problem-frames/' + member, output)
            self.assertNotIn(target, absent)
            self.assertEqual(output[target], contents[('knowledge', 'problem-frames', 'guidance.md')])
            self.assertEqual(output[f'.agents/skills/{owner}/SKILL.md'], absent[f'.agents/skills/{owner}/SKILL.md'])
            changed = dict(output)
            changed[target] += b'Changed guidance.\n'
            with self.assertRaises(ValueError):
                catalog.verify_subset_contents(parent.document, parent.inventory, selection, inventory, changed)

    def test_reference_inventory_rejects_relocation_unselected_sources_and_missing_consumer(self):
        parent = guidance_catalog()
        selected, rows, output = project(parent, ('common',))
        reference = next(row for row in rows['files'] if '/references/knowledge/' in row['destination'])
        for field, value in (('destination', '.ai/core/skills/reviewer/references/implement.md'),
                             ('owner', 'skill/other/knowledge/common'),
                             ('sha256', '0' * 64)):
            changed = deepcopy(rows)
            next(row for row in changed['files'] if row['destination'] == reference['destination'])[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                catalog.subset_inventory(parent.document, parent.inventory, selected, changed)
        absent, absent_rows, absent_output = project(parent)
        absent_rows['files'].append(reference)
        with self.assertRaises(ValueError):
            catalog.subset_inventory(parent.document, parent.inventory, absent, absent_rows)
        unconsuming = guidance_catalog(consume=False)
        selection, inventory, content = project(unconsuming, ('common',))
        inventory['files'].append(reference)
        inventory['files'].sort(key=lambda row: row['path'])
        content[reference['destination']] = output[reference['destination']]
        # The path/source is safe, but only full projection can admit consumption.
        catalog.subset_inventory(unconsuming.document, unconsuming.inventory, selection, inventory)
        with self.assertRaises(ValueError):
            catalog.verify_subset_contents(unconsuming.document, unconsuming.inventory, selection, inventory, content)


if __name__ == '__main__':
    unittest.main()
