"""Project namespace compatibility and explicit relocation; no runtime model calls."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from distribution import project_layout as layout, subagent_policy as p, subagent_registry as r
from distribution import installation_state as state, catalog, contracts, installation
from distribution.data import json_bytes
from distribution.installation_plan import project_bindings
sys.path.insert(0, str(ROOT / 'tests'))
from framework_next.test_subagent_registry import fixture


def engine():
    return {'id': 'framework-managed-installation', 'version': '2.0.0', 'source_commit': '1' * 40,
            'files': [{'path': n, 'sha256': sha256((ROOT / n).read_bytes()).hexdigest()} for n in state.ENGINE_FILES]}


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.project = str(self.root)

    def seed(self, legacy=True):
        base = layout.LEGACY if legacy else layout.CANONICAL
        (self.root / base).mkdir(parents=True)
        proposed = p.plan(self.project, p.defaults())
        p.apply(self.project, proposed['plan'], proposed['plan_sha256'])
        registry, files = fixture()
        files = {n.replace(layout.CANONICAL, base): v for n, v in files.items()}
        name = base + '/sub-agents/team-reviewer/profile.toml'
        files[name] += '# Read .ai/custom/sub-agents/team-reviewer/references/method.md\n'
        registry['roles']['team-reviewer']['members']['profile.toml'] = p.digest(files[name].encode())
        registry['extensions']['team'] = {'opaque': True}
        proposed = r.plan(self.project, registry, files)
        r.apply(self.project, proposed['plan'], proposed['plan_sha256'])
        return registry

    def test_fresh_canonical_and_legacy_coherent_routes(self):
        self.assertEqual(p.inspect(self.project)['path'], p.POLICY_PATH)
        self.seed()
        self.assertEqual(p.inspect(self.project)['path'], layout.LEGACY + '/sub-agent-policy.json')
        self.assertEqual(r.inspect(self.project)['path'], layout.LEGACY + '/sub-agent-registry.json')
        self.assertTrue(all(n.startswith(layout.LEGACY) for n in
                            r.resolve(self.project, 'review', 'codex', 'inventory')['resources']))
        self.assertFalse((self.root / layout.CANONICAL).exists())

    def test_ambiguous_roots_and_changed_layout_reject_policy_plan(self):
        planned = p.plan(self.project, p.defaults())
        (self.root / layout.LEGACY).mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'plan target'):
            p.apply(self.project, planned['plan'], planned['plan_sha256'])
        (self.root / layout.CANONICAL).mkdir()
        for operation in (p.inspect, r.inspect, layout.inspect):
            with self.assertRaisesRegex(ValueError, 'ambiguous'):
                operation(self.project)

    def test_migration_preserves_unknown_binary_empty_dirs_history_and_routes(self):
        before = self.seed()
        base = self.root / layout.LEGACY
        (base / 'unknown.bin').write_bytes(b'\x00\xff\xfe.ai/custom/\x00')
        (base / 'empty').mkdir()
        native = self.root / '.codex/agents/unregistered.toml'
        native.write_bytes(b'unknown .ai/custom/reference')
        policy_before = p.location(self.project).read_bytes()
        planned = layout.plan(self.project, engine())
        self.assertTrue((base / 'unknown.bin').exists())
        result = layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertEqual(result['outcome'], 'applied')
        self.assertEqual(layout.inventory(self.project, layout.CANONICAL), planned['plan']['after'])
        self.assertEqual((self.root / layout.CANONICAL / 'unknown.bin').read_bytes(), b'\x00\xff\xfe.ai/custom/\x00')
        self.assertTrue((self.root / layout.CANONICAL / 'empty').is_dir())
        self.assertEqual(native.read_bytes(), b'unknown .ai/custom/reference')
        after = r.inspect(self.project)['registry']
        for key in ('routes', 'extensions'):
            self.assertEqual(after[key], before[key])
        for key in ('origin', 'source_ref', 'baseline', 'integration'):
            self.assertEqual(after['roles']['team-reviewer'][key], before['roles']['team-reviewer'][key])
        self.assertEqual(p.location(self.project).read_bytes(), policy_before)
        self.assertIn('.ai/project/', (self.root / '.codex/agents/local-reviewer.toml').read_text())
        self.assertEqual(r.resolve(self.project, 'review', 'codex', 'inventory')['model'], 'gpt-6-luna')
        self.assertEqual(layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())['outcome'], 'unchanged')
        base.mkdir()
        (base / 'foreign').write_text('recreated')
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertEqual((base / 'foreign').read_text(), 'recreated')

    def test_drift_and_linked_unknown_fail_before_rename(self):
        self.seed()
        planned = layout.plan(self.project, engine())
        unknown = self.root / layout.LEGACY / 'unknown'
        unknown.write_bytes(b'new')
        with self.assertRaisesRegex(ValueError, 'stale'):
            layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertFalse((self.root / layout.CANONICAL).exists())
        external = self.root / 'external'
        external.write_bytes(b'linked')
        unknown.unlink()
        os.link(external, unknown)
        with self.assertRaisesRegex(ValueError, 'file type'):
            layout.plan(self.project, engine())

    def test_native_drift_and_managed_collision_preserved(self):
        self.seed()
        target = self.root / '.codex/agents/local-reviewer.toml'
        original = target.read_bytes()
        target.write_bytes(b'foreign')
        with self.assertRaisesRegex(ValueError, 'native drift'):
            layout.plan(self.project, engine())
        target.write_bytes(original)
        with patch.object(r, 'lock', return_value=('a' * 64, {'.codex/agents/local-reviewer.toml': {}})):
            with self.assertRaisesRegex(ValueError, 'managed native'):
                layout.plan(self.project, engine())
        self.assertFalse((self.root / layout.CANONICAL).exists())

    def test_interruption_resumes_only_exact_accepted_plan(self):
        self.seed()
        planned = layout.plan(self.project, engine())
        with patch.object(layout, '_replace', side_effect=OSError('injected interruption')):
            result = layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertEqual(result['outcome'], 'interrupted')
        self.assertTrue((self.root / layout.CANONICAL).exists())
        forged = deepcopy(planned['plan'])
        forged['writes'][0]['content'] = 'unaccepted'
        forged['writes'][0]['after_sha256'] = p.digest(b'unaccepted')
        with self.assertRaisesRegex(ValueError, 'accepted migration'):
            layout.apply(self.project, forged, p.digest(p.encode(forged)), engine())
        result = layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertEqual(result['outcome'], 'applied')
        self.assertEqual(layout.inventory(self.project, layout.CANONICAL), planned['plan']['after'])

    def test_incomplete_standalone_migration_blocks_installation_until_exact_resume(self):
        self.seed()
        pinned_engine = engine()
        planned = layout.plan(self.project, pinned_engine)
        document, digest = planned['plan'], planned['plan_sha256']

        def admitted():
            return layout.standalone_completion(self.root, state._Reader(), lockless=True)

        def attempt():
            return layout.apply(self.project, document, digest, pinned_engine)

        self.assertIsNone(admitted())
        with patch.object(layout.os, 'rename', side_effect=OSError('before rename')):
            self.assertEqual(attempt()['outcome'], 'interrupted')
        self.assertTrue((self.root / layout.LEGACY).is_dir())
        with self.assertRaises(state.InstallationError) as interrupted:
            admitted()
        self.assertEqual(interrupted.exception.diagnostic['code'], 'layout-migration-pending')

        with patch.object(layout, '_replace', side_effect=OSError('after rename')):
            self.assertEqual(attempt()['outcome'], 'interrupted')
        self.assertTrue((self.root / layout.CANONICAL).is_dir())
        with self.assertRaises(state.InstallationError) as interrupted:
            admitted()
        self.assertEqual(interrupted.exception.diagnostic['code'], 'layout-migration-pending')

        self.assertEqual(attempt()['outcome'], 'applied')
        self.assertEqual(admitted(), digest)
        self.assertEqual((self.root / state.GUARD_PATH).read_bytes(), b'')
        (self.root / layout.CANONICAL / 'changed.txt').write_bytes(b'owner edit')
        with self.assertRaises(state.InstallationError) as stale:
            admitted()
        diagnostic = stale.exception.diagnostic
        self.assertEqual(diagnostic['code'], 'layout-receipt-conflict')
        self.assertEqual(diagnostic['path'], layout.CANONICAL)
        self.assertIn('lockless', diagnostic['reason'])
        self.assertIn('owner edits', diagnostic['next_action'])

    def test_matching_receipts_do_not_authorize_a_renamed_or_copied_project(self):
        self.seed()
        plan = layout.plan(self.project, engine())
        layout.apply(self.project, plan['plan'], plan['plan_sha256'], engine())
        moved = self.root / 'private-renamed-checkout'
        moved.mkdir()
        (self.root / '.ai').rename(moved / '.ai')
        for lockless in (True, False):
            with self.subTest(lockless=lockless):
                diagnostic = self.receipt_conflict(moved, lockless=lockless)
                self.assertEqual(diagnostic['path'], layout.STANDALONE_PLAN)
                self.assertIn('different project root', diagnostic['reason'])
                self.assertIn('rename', diagnostic['next_action'])
                self.assertNotIn(self.project, str(diagnostic))
                self.assertNotIn(moved.name, str(diagnostic))

    def receipt_conflict(self, root, *, lockless=False):
        def snapshot():
            return {path: path.read_bytes() for path in root.rglob('*') if path.is_file()}

        before = snapshot()
        with self.assertRaises(state.InstallationError) as caught:
            layout.standalone_completion(root, state._Reader(), lockless=lockless)
        self.assertEqual(snapshot(), before)
        self.assertEqual(caught.exception.outcome, 'conflict')
        diagnostic = caught.exception.diagnostic
        self.assertEqual(diagnostic['code'], 'layout-receipt-conflict')
        self.assertIn('Preserve', diagnostic['next_action'])
        self.assertNotIn('private-value', str(diagnostic))
        return diagnostic

    def test_unverified_receipts_still_block_when_an_installation_lock_exists(self):
        self.seed()
        plan = layout.plan(self.project, engine())
        layout.apply(self.project, plan['plan'], plan['plan_sha256'], engine())
        (self.root / state.LOCK_PATH).write_bytes(state.read_lock(str(ROOT)).raw)
        accepted = self.root / layout.STANDALONE_PLAN
        complete = self.root / layout.STANDALONE_COMPLETE
        completion = complete.read_bytes()
        complete.write_bytes(b'private-value')
        diagnostic = self.receipt_conflict(self.root)
        self.assertEqual(diagnostic['path'], layout.STANDALONE_COMPLETE)
        self.assertIn('SHA-256', diagnostic['next_action'])
        complete.write_bytes(completion)
        accepted.unlink()
        self.assertIn('without the accepted', self.receipt_conflict(self.root)['reason'])

        for key, value, reason in (
                ('plan_version', 0, 'format'),
                ('engine', {'id': 'private-value'}, 'engine pin'),
                ('after', [], 'inventory'),
                ('lock', {'content': 'private-value'}, 'lock transition')):
            with self.subTest(key=key):
                raw = p.encode({**plan['plan'], key: value})
                accepted.write_bytes(raw)
                complete.write_bytes(p.encode({'plan_sha256': sha256(raw).hexdigest()}))
                diagnostic = self.receipt_conflict(self.root)
                self.assertEqual(diagnostic['path'], layout.STANDALONE_PLAN)
                self.assertIn(reason, diagnostic['reason'])

        accepted.write_bytes(p.encode(plan['plan']))
        complete.write_bytes(completion)
        (self.root / layout.LEGACY).mkdir()
        self.assertIn('current project layout', self.receipt_conflict(self.root)['reason'])
        complete.unlink()
        complete.mkdir()
        diagnostic = self.receipt_conflict(self.root)
        self.assertEqual(diagnostic['path'], layout.STANDALONE_COMPLETE)
        self.assertIn('read safely', diagnostic['reason'])

    def test_completed_lockless_replay_rejects_restored_preimage(self):
        self.seed()
        before = (self.root / '.codex/agents/local-reviewer.toml').read_bytes()
        planned = layout.plan(self.project, engine())
        layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        target = self.root / '.codex/agents/local-reviewer.toml'
        target.write_bytes(before)
        with self.assertRaisesRegex(ValueError, 'resource drift'):
            layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertEqual(target.read_bytes(), before)

    def test_legacy_writer_guards_and_shared_exclusion(self):
        self.seed()
        guard = self.root / layout.LEGACY / 'sub-agent-policy.json.writer'
        guard.write_bytes(b'owner')
        with self.assertRaisesRegex(ValueError, 'writer active'):
            layout.plan(self.project, engine())
        guard.unlink()
        planned = p.plan(self.project, p.defaults())
        registry, files = fixture()
        files = {n.replace(layout.CANONICAL, layout.LEGACY): v for n, v in files.items()}
        with layout.writer(self.project):
            with self.assertRaises(state.InstallationError):
                p.apply(self.project, planned['plan'], planned['plan_sha256'])
            with self.assertRaises(state.InstallationError):
                r.apply(self.project, {}, '0' * 64)
        self.assertTrue((self.root / layout.LEGACY).exists())

    def test_existing_lock_relocation_keeps_candidate_owned_assets_and_other_inputs(self):
        self.seed()
        original = state.read_lock(str(ROOT))
        self.assertIsNotNone(original)
        # Keep the legacy-input fixture meaningful after this source project has
        # itself migrated. Retain its real catalog/selection/member closure.
        document = deepcopy(original.document)
        moved_inputs = {
            layout.LEGACY + '/framework.json': json_bytes({'config_version': 2, 'skills': {}, 'constraints': {}}),
            layout.LEGACY + '/installation.json': json_bytes(document['selection']['desired']),
        }
        moved_paths = set()
        for row in document['project_inputs']:
            if row['path'].startswith(layout.CANONICAL + '/'):
                row['path'] = layout.LEGACY + row['path'][len(layout.CANONICAL):]
            if row['path'].startswith(layout.LEGACY + '/'):
                moved_paths.add(row['path'])
                row['sha256'] = p.digest(moved_inputs[row['path']])
        self.assertEqual(moved_paths, set(moved_inputs))
        document['project_inputs'].sort(key=lambda row: row['path'])
        original = catalog.lock_bytes(json_bytes(document))
        self.assertTrue(any(row['path'].startswith(layout.LEGACY + '/')
                            for row in original.document['project_inputs']))
        (self.root / state.LOCK_PATH).write_bytes(original.raw)
        for row in original.document['project_inputs']:
            if row['path'].startswith(layout.LEGACY + '/'):
                raw = moved_inputs[row['path']]
                self.assertEqual(p.digest(raw), row['sha256'])
                target = self.root / row['path']
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
        planned = layout.plan(self.project, engine())
        result = layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertEqual(result['outcome'], 'applied')
        after = state.read_lock(self.project)
        for key in ('candidate_identity', 'selection', 'inventory', 'catalog_document', 'catalog_inventory',
                    'installation_id', 'mode_policy'):
            self.assertEqual(after.document[key], original.document[key])
        self.assertEqual(after.members, original.members)
        for old in original.document['project_inputs']:
            # Sorted order may change across relocation; select by translated path.
            new = next(row for row in after.document['project_inputs'] if row['path'] == layout.relocated(old['path']))
            self.assertEqual(old['sha256'], new['sha256'])
            if old['path'].startswith(layout.LEGACY + '/'):
                self.assertEqual(p.digest((self.root / new['path']).read_bytes()), new['sha256'])
        self.assertEqual(layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())['outcome'], 'unchanged')

        # Subsequent project work must not turn a verified historical pair into
        # an instruction to reapply old bytes. The installed lock is observed separately.
        note = self.root / layout.CANONICAL / 'later.txt'
        note.write_bytes(b'owner edit')
        self.assertIsNone(layout.standalone_completion(self.root, state._Reader(), lockless=False))
        self.assertEqual(note.read_bytes(), b'owner edit')
        self.assertEqual(state.read_lock(self.project).sha256, after.sha256)
        note.unlink()
        (self.root / state.LOCK_PATH).unlink()
        diagnostic = self.receipt_conflict(self.root, lockless=True)
        self.assertEqual(diagnostic['path'], state.LOCK_PATH)
        self.assertIn('installation lock', diagnostic['reason'])

        # Completion is not permission to undo a later owner restoration.
        (self.root / state.LOCK_PATH).write_bytes(original.raw)
        with self.assertRaisesRegex(ValueError, 'completed migration lock drift'):
            layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertEqual((self.root / state.LOCK_PATH).read_bytes(), original.raw)

    def test_equal_lock_first_migration_rewrites_skill_resources_then_protects_replay(self):
        from distribution import skill_registry as skills
        from framework_next.test_skill_registry import fixture as skill_fixture
        (self.root / layout.LEGACY).mkdir(parents=True)
        registry, files = skill_fixture()
        files = {n.replace(layout.CANONICAL, layout.LEGACY): v for n, v in files.items()}
        method = layout.LEGACY + '/skills/team-check/references/method.md'
        files[method] += 'Read .ai/custom/skills/team-check/templates/report.md\n'
        registry['skills']['team-check']['members']['references/method.md'] = p.digest(files[method].encode())
        planned = skills.plan(self.project, registry, files)
        skills.apply(self.project, planned['plan'], planned['plan_sha256'])
        # Keep authentic catalog/selection/ownership from a real lock while the
        # engine is already current and no protected input needs relocation.
        document = deepcopy(state.read_lock(str(ROOT)).document)
        document['engine'] = engine()
        document['project_inputs'] = []
        original = catalog.lock_bytes(json_bytes(document))
        (self.root / state.LOCK_PATH).write_bytes(original.raw)
        native = self.root / '.agents/skills/team-check/references/method.md'
        preimage = native.read_bytes()
        planned = layout.plan(self.project, engine())
        lock = planned['plan']['lock']
        self.assertEqual(lock['before_sha256'], lock['after_sha256'])
        self.assertTrue(any(row['path'] == '.agents/skills/team-check/references/method.md'
                            for row in planned['plan']['writes']))
        result = layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertEqual(result['outcome'], 'applied')
        self.assertFalse((self.root / layout.LEGACY).exists())
        self.assertEqual((self.root / state.LOCK_PATH).read_bytes(), original.raw)
        self.assertIn(b'.ai/project/skills/', native.read_bytes())
        self.assertNotIn(b'.ai/custom/', native.read_bytes())
        self.assertEqual(skills.resolve(self.project, 'review', 'codex')['runtime_id'], 'team-check')
        self.assertEqual(layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())['outcome'], 'unchanged')
        native.write_bytes(preimage)
        with self.assertRaisesRegex(ValueError, 'resource drift'):
            layout.apply(self.project, planned['plan'], planned['plan_sha256'], engine())
        self.assertEqual(native.read_bytes(), preimage)

    def test_upgrade_finishes_registered_rewrites_and_edited_selection_after_an_interruption(self):
        self.seed()
        legacy = self.root / layout.LEGACY
        canonical = self.root / layout.CANONICAL
        (legacy / 'opaque.bin').write_bytes(b'opaque .ai/custom/')
        (legacy / 'empty').mkdir()
        native = self.root / '.codex/agents/local-reviewer.toml'
        new_engine = engine()
        old_document = deepcopy(state.read_lock(str(ROOT)).document)
        new_selection = json_bytes(old_document['selection']['desired'])
        old_selection = new_selection + b'\n'
        selection_name = layout.LEGACY + '/installation.json'
        (self.root / selection_name).write_bytes(old_selection)
        previous = {'path': selection_name, 'sha256': p.digest(old_selection)}
        old_document['project_inputs'] = [previous]
        old = catalog.lock_bytes(json_bytes(old_document))
        (self.root / state.LOCK_PATH).write_bytes(old.raw)
        after_document = deepcopy(old_document)
        after_document['engine'] = new_engine
        after_document['project_inputs'] = [{'path': selection_name, 'sha256': p.digest(new_selection)}]
        after = catalog.lock_bytes(json_bytes(after_document))
        # Isolate the project files from unrelated managed content. The operation's
        # complete lock documents and the native filesystem stay real.
        before_side = state.InstalledLock(old.document, old.raw, old.sha256, {})
        after_side = state.InstalledLock(after.document, after.raw, after.sha256, {})

        def descriptor(raw):
            return {'sha256': p.digest(raw), 'size': len(raw), 'mode': '100644'}

        edit = {'intent': {'path': selection_name}, 'before': descriptor(old_selection),
                'after': descriptor(new_selection)}
        original_native = native.read_bytes()
        protected = [{'path': '.codex/agents/local-reviewer.toml', 'sha256': p.digest(original_native)}]
        with self.assertRaisesRegex(state.InstallationError, 'rewrite a protected input'):
            layout.upgrade_plan(self.root, new_engine, after, [edit], protected)
        self.assertFalse(canonical.exists())
        self.assertEqual(native.read_bytes(), original_native)
        migration = layout.upgrade_plan(self.root, new_engine, after, [edit], [])
        self.assertTrue(legacy.is_dir())
        self.assertEqual((self.root / selection_name).read_bytes(), old_selection)
        layout.validate_upgrade(self.root, migration, after, new_engine, [])
        readme = self.root / 'README.md'
        readme.write_bytes(b'approved project navigation')
        protected = [{'path': 'README.md', 'sha256': p.digest(readme.read_bytes())}]
        document = {'protected_inputs': protected, 'project_edits': [edit], 'operation_id': '2' * 32}
        objects = {p.digest(raw): raw for raw in (old_selection, new_selection)}
        operation = installation.Operation(document, b'fixture operation', before_side, after_side, objects, migration)
        for name in state.MARKERS:
            (self.root / name).write_bytes(operation.raw)
        with layout.writer(self.project) as guard:
            current = installation._current(guard.io, self.root, operation)
            installation._transition(guard.io, guard, self.root, operation, current, operation.after)
            with patch.object(layout, '_replace', side_effect=OSError('interrupted after rename')):
                with self.assertRaisesRegex(OSError, 'after rename'):
                    installation._finish(guard.io, guard, self.root, operation, operation.after, old.raw)
        self.assertFalse(legacy.exists())
        self.assertEqual((canonical / 'installation.json').read_bytes(), new_selection)
        self.assertTrue(all((self.root / name).exists() for name in state.MARKERS))
        self.assertEqual(state.read_lock(self.project).sha256, after.sha256)
        self.assertIn(b'.ai/custom/', native.read_bytes())
        readme.write_bytes(b'owner edited during interruption')
        with layout.writer(self.project) as guard:
            with self.assertRaisesRegex(state.InstallationError, 'Selected protected input differs'):
                installation._finish_layout(guard.io, guard, self.root, operation)
        self.assertEqual(native.read_bytes(), original_native)
        self.assertEqual(state.read_lock(self.project).raw, after.raw)
        self.assertEqual(readme.read_bytes(), b'owner edited during interruption')
        self.assertTrue(all((self.root / name).read_bytes() == operation.raw for name in state.MARKERS))
        readme.write_bytes(b'approved project navigation')
        with layout.writer(self.project) as guard:
            installation._finish_layout(guard.io, guard, self.root, operation)
        self.assertEqual((canonical / 'opaque.bin').read_bytes(), b'opaque .ai/custom/')
        self.assertTrue((canonical / 'empty').is_dir())
        self.assertIn(b'.ai/project/', native.read_bytes())
        self.assertFalse(any((self.root / name).exists() for name in state.MARKERS))
        self.assertEqual(state.read_lock(self.project).document['project_inputs'],
                         [{'path': '.ai/project/installation.json', 'sha256': p.digest(new_selection)}])

    def test_moved_lock_input_drift_rejected_without_mutation(self):
        self.seed()
        original = deepcopy(state.read_lock(str(ROOT)).document)
        original['project_inputs'] = [{'path': layout.LEGACY + '/unavailable.json', 'sha256': '0' * 64}]
        (self.root / state.LOCK_PATH).write_bytes(json_bytes(original))
        with self.assertRaises((ValueError, OSError)):
            layout.plan(self.project, engine())
        self.assertFalse((self.root / layout.CANONICAL).exists())

    def test_old_metadata_paths_and_exact_historical_closures_remain_readable(self):
        self.assertEqual([len(x) for x in (state.LEGACY_ENGINE_FILES, state.POLICY_ENGINE_FILES,
                                          state.REGISTRY_ENGINE_FILES, state.LAYOUT_ENGINE_FILES, state.ENGINE_FILES)], [23, 25, 26, 27, 29])
        value = {'policy_version': 3, 'codex': {'selection': 'task'}, 'claude': {'selection': 'task'},
                 'escalation': 'explicit-user-authorized-visible-task', 'default_task': 'inventory',
                 'on_unavailable': 'stop', 'policy_path': p.POLICY_PATH}
        for name in (p.POLICY_PATH, layout.LEGACY + '/sub-agent-policy.json'):
            contracts.validate('SubAgentModelPolicyV3', {**value, 'policy_path': name})

    def test_configured_old_wrappers_remain_reproducible_after_layout_migration(self):
        # This configured ADR 0.1.0 baseline predates the current installation.
        # Keep exact historical bytes locally: CI intentionally fetches only HEAD.
        fixture = json.loads((Path(__file__).parent / 'fixtures/configured-adr-layout-history.json').read_bytes())
        self.assertEqual(fixture['source_commit'], '15dd211e90f433be4ceb586f1f0643b078c7f180')
        self.assertEqual(tuple(fixture['installed_engine_files']), state.LAYOUT_ENGINE_FILES)
        contents = {name: raw.encode('utf-8') for name, raw in fixture['contents'].items()}
        for name, expected in (
            ('.agents/skills/adr-author/SKILL.md', 'b0aaf2f221b3fdd85d0e2b57d3f910d4cc0f29fda6f36a6043619ab2ac3bf15a'),
            ('.claude/skills/adr-author/SKILL.md', 'a792df7c5a0a463688c1295e2d1320eac528b40f7c0935f73142243560011bfc'),
        ):
            self.assertEqual(p.digest(contents[name]), expected)
            self.assertIn(b'.ai/custom/framework.json', contents[name])
        historical = fixture['catalog_document']
        files = fixture['catalog_inventory']
        selected = fixture['selection']
        self.assertEqual(p.digest(json_bytes(selected['desired'])), selected['desired_sha256'])
        # Validate exact payload, wrapper and descriptor provenance under the old
        # 23-file generator before comparing 27-file and current conventions.
        self.assertEqual(tuple(row['path'] for row in historical['generator']['implementation']), state.LEGACY_ENGINE_FILES)
        catalog.verify_subset_contents(historical, files, selected, fixture['inventory'], contents)
        doc = deepcopy(historical)
        # Exercise convention dispatch while holding selected payload, templates
        # and naming constant; this unit projection is not a new build receipt.
        doc['generator']['implementation'] = [{'path': name} for name in state.ENGINE_FILES]
        inventory, projected = catalog.project_members(doc, files, selected, contents)
        catalog.verify_subset_contents(doc, files, selected, inventory, projected)
        # The immediately previous 27-file engine already used canonical paths;
        # accepting it as historical metadata must preserve those exact wrappers.
        old_doc = deepcopy(doc)
        old_doc['generator']['implementation'] = [{'path': name} for name in state.LAYOUT_ENGINE_FILES]
        old_inventory, old_projected = catalog.project_members(old_doc, files, selected, contents)
        catalog.verify_subset_contents(old_doc, files, selected, old_inventory, old_projected)
        self.assertEqual(old_projected, projected)
        self.assertEqual(old_inventory, inventory)
        for name in contents:
            expected = contents[name]
            if name.startswith(('.agents/skills/', '.claude/skills/')):
                expected = expected.replace(b'.ai/custom/framework.json', b'.ai/project/framework.json')
            self.assertEqual(projected[name], expected)
        # Even coherent alternate byte hashes cannot override provenance.
        with self.assertRaisesRegex(ValueError, 'projection/inventory/content'):
            catalog.verify_subset_contents(doc, files, selected, fixture['inventory'], contents)
        with self.assertRaisesRegex(ValueError, 'projection/inventory/content'):
            catalog.verify_subset_contents(historical, files,
                                           selected, inventory, projected)

    def test_saved_selection_and_config_protection_follow_resolved_layout(self):
        desired = state.read_lock(str(ROOT)).document['selection']['desired']
        for base in (layout.LEGACY, layout.CANONICAL):
            with self.subTest(layout=base), tempfile.TemporaryDirectory() as project:
                root = Path(project).resolve()
                (root / base).mkdir(parents=True)
                config = base + '/framework.json'
                selection = base + '/installation.json'
                (root / config).write_bytes(b'{}\n')
                (root / selection).write_bytes(json_bytes(desired))
                candidate = SimpleNamespace(selection={'desired': desired})
                protected = [{'path': selection, 'sha256': p.digest(json_bytes(desired))}]
                with self.assertRaises(state.InstallationError):
                    project_bindings(state._Reader(), root, candidate, protected, [], {})
                protected.append({'path': config, 'sha256': p.digest(b'{}\n')})
                rows = project_bindings(state._Reader(), root, candidate, protected, [], {})
                self.assertEqual({row['path'] for row in rows}, {selection, config})
                mismatch = deepcopy(desired)
                mismatch['skills'] = []
                (root / selection).write_bytes(json_bytes(mismatch))
                with self.assertRaises(state.InstallationError):
                    project_bindings(state._Reader(), root, candidate, protected, [], {})
                wrong = (layout.CANONICAL if base == layout.LEGACY else layout.LEGACY) + '/installation.json'
                with self.assertRaises(state.InstallationError):
                    project_bindings(state._Reader(), root, candidate, protected,
                                     [{'intent': {'path': wrong}, 'after': None}], {})

    def test_portable_pinned_layout_cli_plan_apply_and_replay(self):
        self.seed()
        host = self.root / 'engine'
        pin = engine()
        for name in state.ENGINE_FILES:
            target = host / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
        (host / 'engine.json').write_bytes(p.encode({'engine_package_version': 1, 'engine': pin}))
        common = {'project_root': self.project, 'engine_root': str(host), 'engine': pin}
        def invoke(operation, **values):
            process = subprocess.run([sys.executable, '-I', '-B', str(host / 'src/tools/manage-sub-agents.py')],
                input=p.encode({**common, 'operation': operation, **values}), capture_output=True, check=False)
            self.assertEqual(process.returncode, 0, process.stdout.decode() + process.stderr.decode())
            return json.loads(process.stdout)
        planned = invoke('layout-plan')
        result = invoke('layout-apply', plan=planned['plan'], plan_sha256=planned['plan_sha256'])
        self.assertEqual(result['outcome'], 'applied')
        self.assertEqual(invoke('layout-inspect')['layout'], layout.CANONICAL)
        self.assertEqual(invoke('layout-apply', plan=planned['plan'], plan_sha256=planned['plan_sha256'])['outcome'], 'unchanged')


if __name__ == '__main__':
    unittest.main()
