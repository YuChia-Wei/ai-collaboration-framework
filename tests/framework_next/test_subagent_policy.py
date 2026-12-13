"""Deterministic policy/portable CLI evidence; no paid model invocations."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from distribution import subagent_policy as policy
from distribution import catalog, installation_state as state


class PolicyTests(unittest.TestCase):
    def test_migration_recognizes_published_presets_including_same_schema_changes(self):
        # Canonical documents from #487 and the 0.25.0 management CLI.
        for preset, fingerprint in (
            ('initial-v1', '6fd712085e48a8a540396b829629c3f5ccf1a954fa4cad154e25674a51ad571e'),
            ('visual-v2', '5ca06d6643b9b95c563059ba27f6848e3d01f3f5ee77310c27ec31c859c7a96a'),
        ):
            with self.subTest(preset=preset), tempfile.TemporaryDirectory() as name:
                root = Path(name).resolve()
                path = root / policy.POLICY_PATH
                path.parent.mkdir(parents=True)
                old = policy.BASELINES[preset]()
                self.assertEqual(sha256(policy.encode(old)).hexdigest(), fingerprint)
                original = json.dumps(old).encode()  # Spacing differs from the preset.
                path.write_bytes(original)
                report = policy.installation_advice(root)
                self.assertEqual((report['status'], report['matching_preset']), ('different', preset))
                planned = policy.migration_plan(root)
                changes = {row['path']: row for row in planned['differences']}
                expected = {'/adapters/codex/premium'}
                if preset == 'initial-v1':
                    expected.update({'/schema_version', '/adapters/codex/reasoning', '/adapters/codex/visual',
                                     '/tasks/general-reasoning', '/tasks/visual-recognition'})
                self.assertEqual(set(changes), expected)
                premium = changes['/adapters/codex/premium']
                self.assertEqual(premium['local'], {'model': 'gpt-6-astra', 'effort': 'low'})
                self.assertEqual(premium['default'], {'model': 'gpt-6.3-astra', 'effort': 'medium'})
                self.assertEqual(path.read_bytes(), original)
                self.assertEqual(planned['plan']['before_sha256'], sha256(original).hexdigest())
                path.write_bytes(original + b' ')
                with self.assertRaisesRegex(ValueError, 'stale'):
                    policy.apply(root, planned['plan'], planned['plan_sha256'])
                self.assertEqual(path.read_bytes(), original + b' ')
                fresh = policy.migration_plan(root)
                for outcome in ('applied', 'unchanged'):
                    result = policy.apply(root, fresh['plan'], fresh['plan_sha256'])
                    self.assertEqual(result['outcome'], outcome)
                self.assertEqual(policy.installation_advice(root)['status'], 'aligned')
                self.assertEqual(policy.migration_plan(root)['outcome'], 'unchanged')
                self.assertFalse((root / '.codex/config.toml').exists())

    def test_custom_migration_requires_evidence_preserves_whole_choices_and_local_task_intent(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            path = root / policy.POLICY_PATH
            path.parent.mkdir(parents=True)
            local = policy.BASELINES['initial-v1']()
            local['tasks'].pop('translation')
            local['tasks'].update({'team-review': 'reasoning', 'visual-recognition': 'routine'})
            local['adapters']['codex']['reasoning']['effort'] = 'high'
            local['adapters']['codex']['premium']['model'] = 'gpt-team-astra'
            local['adapters']['claude']['reasoning']['model'] = 'claude-team'
            local['extensions']['custom'] = {'private': [True, 42]}
            path.write_bytes(policy.encode(local))
            report = policy.installation_advice(root)
            self.assertIsNone(report['matching_preset'])
            self.assertNotIn('team', json.dumps(report))
            unavailable = policy.migration_plan(root)
            self.assertEqual(unavailable['outcome'], 'baseline-unavailable')
            self.assertNotIn('plan', unavailable)
            for wrong in ('unknown', 'visual-v2'):
                with self.assertRaisesRegex(ValueError, 'baseline'):
                    policy.migration_plan(root, wrong)
            planned = policy.migration_plan(root, 'initial-v1')
            expected = deepcopy(local)
            expected['schema_version'] = 2
            expected['tasks']['general-reasoning'] = 'reasoning'
            expected['adapters']['codex']['visual'] = {'model': 'gpt-6.1-terra', 'effort': 'medium'}
            self.assertEqual(planned['plan']['proposed'], expected)
            self.assertEqual(policy.inspect(root)['policy'], local)
            policy.apply(root, planned['plan'], planned['plan_sha256'])
            self.assertEqual(policy.inspect(root)['policy'], expected)
            self.assertEqual(policy.migration_plan(root, 'visual-v2')['outcome'], 'unchanged')

    def test_migration_explains_collisions_without_proposing_a_partial_write(self):
        for model, tier in [('gpt-6.1-terra', 'visual'), ('gpt-6.2-sol', 'reasoning')]:
            with self.subTest(model=model), tempfile.TemporaryDirectory() as name:
                root = Path(name).resolve()
                path = root / policy.POLICY_PATH
                path.parent.mkdir(parents=True)
                local = policy.BASELINES['initial-v1']()
                local['adapters']['codex']['routine']['model'] = model
                original = policy.encode(local)
                path.write_bytes(original)
                report = policy.migration_plan(root, 'initial-v1')
                self.assertEqual(report['outcome'], 'conflict')
                self.assertEqual(report['conflicts'], [{'adapter': 'codex', 'model': model,
                                                         'tiers': sorted(['routine', tier])}])
                self.assertIn('/adapters/codex/premium', {r['path'] for r in report['differences']})
                self.assertNotIn('plan', report)
                self.assertNotIn('plan_sha256', report)
                self.assertEqual(path.read_bytes(), original)

    def test_policy_plan_and_apply_stop_for_either_maintenance_marker(self):
        for marker in state.MARKERS:
            with self.subTest(marker=marker), tempfile.TemporaryDirectory() as name:
                root = Path(name).resolve()
                prepared = policy.plan(root, policy.defaults())
                (root / '.ai').mkdir()
                (root / marker).write_bytes(b'incomplete operation')
                with self.assertRaisesRegex(ValueError, 'maintenance'):
                    policy.plan(root, policy.defaults())
                with self.assertRaisesRegex(ValueError, 'maintenance'):
                    policy.apply(root, prepared['plan'], prepared['plan_sha256'])
                self.assertFalse((root / '.ai/project').exists())
                self.assertEqual((root / marker).read_bytes(), b'incomplete operation')

    def test_installation_advice_does_not_expose_unreadable_content_or_initialize_policy(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            self.assertEqual(policy.installation_advice(root)['status'], 'missing')
            self.assertEqual(policy.migration_plan(root)['outcome'], 'missing')
            self.assertFalse(list(root.iterdir()))
            path = root / policy.POLICY_PATH
            path.parent.mkdir(parents=True)
            for raw in (b'private', b'{"private":1,"private":2}', b' ' * (policy.LIMIT + 1)):
                path.write_bytes(raw)
                report = policy.installation_advice(root)
                self.assertEqual(report['status'], 'unavailable')
                self.assertNotIn('private', json.dumps(report))
                with self.assertRaises(ValueError):
                    policy.migration_plan(root)
                self.assertEqual(path.read_bytes(), raw)

    def test_task_choice_is_independent_of_parent_and_premium_needs_authority(self):
        for adapter, routine, reasoning in [('codex', 'gpt-6-luna', 'gpt-6.2-sol'),
                                             ('claude', 'haiku', 'sonnet')]:
            self.assertEqual(policy.resolve(policy.defaults(), adapter, 'inventory')['model'], routine)
            self.assertEqual(policy.resolve(policy.defaults(), adapter, 'implementation')['model'], reasoning)
            with self.assertRaisesRegex(ValueError, 'authorization'):
                policy.resolve(policy.defaults(), adapter, 'inventory', tier='premium')
            selected = policy.resolve(policy.defaults(), adapter, 'inventory', tier='premium', authority_ref='owner-task-1')
            self.assertFalse(selected['authority_verified'])
            self.assertFalse(selected['invocation_observed'])
        with self.assertRaisesRegex(ValueError, 'unknown'):
            policy.resolve(policy.defaults(), 'codex', 'unspecified')

    def test_visual_task_has_adapter_choices_and_protects_premium_tiers(self):
        proposed = policy.defaults()
        visual = policy.resolve(proposed, 'codex', 'visual-recognition')
        self.assertEqual(visual['dispatch'], {'model': 'gpt-6.1-terra',
                                             'model_reasoning_effort': 'medium', 'fork_turns': 'none'})
        self.assertEqual(visual['availability'], 'unknown')
        self.assertEqual(policy.resolve(proposed, 'claude', 'visual-recognition')['dispatch'],
                         {'model': 'sonnet', 'effort': 'medium'})
        self.assertEqual(policy.resolve(proposed, 'codex', 'general-reasoning')['dispatch']['model'],
                         'gpt-6.2-sol')
        proposed['tasks']['visual-recognition']['claude'] = 'routine'
        self.assertEqual(policy.resolve(proposed, 'claude', 'visual-recognition')['dispatch'],
                         {'model': 'haiku'})
        proposed['tasks']['visual-recognition']['codex'] = 'premium'
        with self.assertRaisesRegex(ValueError, 'authorization'):
            policy.resolve(proposed, 'codex', 'visual-recognition')
        proposed['adapters']['codex']['visual']['model'] = 'gpt-6.2-astra'
        with self.assertRaisesRegex(ValueError, 'premium model in ordinary tier'):
            policy.validate(proposed)
        for invalid in ({'codex': 'visual'}, {'claude': 'visual', 'codex': 'visual'}):
            proposed = policy.defaults()
            proposed['tasks']['visual-recognition'] = invalid
            with self.subTest(mapping=invalid), self.assertRaisesRegex(ValueError, 'task adapter'):
                policy.validate(proposed)

    def test_version_one_policy_keeps_adopted_choices_when_new_defaults_are_proposed(self):
        legacy = {
            'schema_version': 1, 'on_unavailable': 'stop',
            'tasks': {'implementation': 'reasoning', 'translation': 'routine'},
            'adapters': {
                'codex': {'routine': {'model': 'gpt-team-luna', 'effort': 'low'},
                          'reasoning': {'model': 'gpt-6.1-sol', 'effort': 'high'},
                          'premium': {'model': 'gpt-6-astra', 'effort': 'low'}},
                'claude': {'routine': {'model': 'haiku', 'effort': None},
                           'reasoning': {'model': 'sonnet', 'effort': 'medium'},
                           'premium': {'model': 'opus', 'effort': 'medium'}}},
            'extensions': {'owner': 'team'}}
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            before = policy.plan(str(root), legacy)
            policy.apply(str(root), before['plan'], before['plan_sha256'])
            path = root / policy.POLICY_PATH
            raw = path.read_bytes()
            candidate = policy.execute({'operation': 'defaults'})['policy']
            policy.plan(str(root), candidate)
            result = policy.execute({'operation': 'resolve', 'project_root': str(root),
                                     'adapter': 'codex', 'task': 'implementation'})
            self.assertEqual((result['model'], result['effort']), ('gpt-6.1-sol', 'high'))
            self.assertEqual(path.read_bytes(), raw)

    def test_provider_overrides_availability_and_effort(self):
        for profile in [{'model': 'gpt-6-astra'}, {'effort': 'ultra'}]:
            with self.assertRaisesRegex(ValueError, 'profile overrides'):
                policy.resolve(policy.defaults(), 'codex', 'inventory', profile=profile)
        observed = {'adapter': 'claude', 'runtime_version': '2.1.292', 'forced_model': None,
                    'forced_effort': None, 'models': [{'model': 'sonnet', 'efforts': ['medium']}]}
        result = policy.resolve(policy.defaults(), 'claude', 'implementation', observations=observed,
                                profile={'model': 'haiku'})
        self.assertEqual(result['outcome'], 'selected')
        self.assertFalse(result['invocation_observed'])
        for patch in [{'runtime_version': '2.1.250'}, {'runtime_version': '2.1.251'},
                      {'forced_model': 'opus'}, {'forced_effort': 'max'}, {'models': []},
                      {'models': [{'model': 'sonnet', 'efforts': ['low']}]}, {'adapter': 'codex'}]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                policy.resolve(policy.defaults(), 'claude', 'implementation', observations={**observed, **patch})

    def test_custom_choices_validation_and_extensions(self):
        custom = policy.defaults()
        custom['adapters']['codex']['routine'] = {'model': 'gpt-future-small', 'effort': 'high'}
        custom['extensions']['rationale'] = {'team': 'approved task plan'}
        self.assertEqual(policy.resolve(custom, 'codex', 'translation')['model'], 'gpt-future-small')
        for change in [{'schema_version': 99}, {'on_unavailable': 'inherit'}, {'unknown': True}]:
            with self.assertRaises(ValueError):
                policy.validate({**custom, **change})
        custom['adapters']['codex']['routine']['model'] = 'gpt-6-astra'
        with self.assertRaisesRegex(ValueError, 'premium'):
            policy.validate(custom)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            policy.decode(b'{"schema_version":1,"schema_version":2}')
        for scalar in (1.5, float('nan'), float('inf')):
            proposed = policy.defaults()
            proposed['extensions']['value'] = scalar
            with self.assertRaises(ValueError):
                policy.validate(proposed)

    def test_read_only_plan_atomic_apply_stale_replay_and_unknown_preservation(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            unknown = root / 'my-agent.md'
            unknown.write_bytes(b'project custom instructions')
            before = sorted(root.rglob('*'))
            proposed = policy.defaults()
            proposed['extensions'] = {'owner': 'team', 'custom': [1, 2]}
            prepared = policy.plan(str(root), proposed)
            self.assertEqual(sorted(root.rglob('*')), before)
            self.assertEqual(policy.apply(str(root), prepared['plan'], prepared['plan_sha256'])['outcome'], 'applied')
            self.assertEqual(policy.apply(str(root), prepared['plan'], prepared['plan_sha256'])['outcome'], 'unchanged')
            actual = (root / policy.POLICY_PATH).read_bytes()
            self.assertEqual(policy.inspect(str(root))['policy'], proposed)
            replacement = policy.defaults()
            replacement['tasks']['translation'] = 'reasoning'
            next_plan = policy.plan(str(root), replacement)
            (root / policy.POLICY_PATH).write_bytes(actual + b' ')
            with self.assertRaisesRegex(ValueError, 'stale'):
                policy.apply(str(root), next_plan['plan'], next_plan['plan_sha256'])
            self.assertEqual((root / policy.POLICY_PATH).read_bytes(), actual + b' ')
            self.assertEqual(unknown.read_bytes(), b'project custom instructions')
            self.assertFalse((root / '.ai/framework.lock').exists())
            self.assertFalse((root / '.codex/config.toml').exists())
            self.assertFalse(list((root / '.ai/project').glob('*.writer')))

    def test_missing_policy_invalid_paths_and_writer_conflict(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            with self.assertRaisesRegex(ValueError, 'policy missing'):
                policy.execute({'operation': 'resolve', 'project_root': str(root), 'adapter': 'codex', 'task': 'inventory'})
            prepared = policy.plan(str(root), policy.defaults())
            (root / '.ai/project').mkdir(parents=True)
            guard = root / '.ai/project/sub-agent-policy.json.writer'
            guard.write_text('another writer')
            with self.assertRaisesRegex(ValueError, 'writer active'):
                policy.apply(str(root), prepared['plan'], prepared['plan_sha256'])
            self.assertEqual(guard.read_text(), 'another writer')
            guard.unlink()
            target = root / policy.POLICY_PATH
            target.mkdir()
            with self.assertRaises(ValueError):
                policy.inspect(str(root))
            target.rmdir()
            source = root / 'hardlink-source'
            source.write_bytes(policy.encode(policy.defaults()))
            os.link(source, target)
            with self.assertRaises(ValueError):
                policy.inspect(str(root))
            with self.assertRaises(ValueError):
                policy.inspect(str(root / '..' / root.name))

    def test_policy_initialization_rejects_case_alias_before_creating_paths(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            (root / '.AI').mkdir()
            with self.assertRaisesRegex(ValueError, 'case collision'):
                policy.plan(str(root), policy.defaults())
            self.assertEqual([p.name for p in root.iterdir()], ['.AI'])

    def test_direct_rechecks_all_sibling_names_even_after_an_exact_match(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            target = root / 'strasse'
            target.touch()
            policy.direct(target)
            # Simulate a case-sensitive volume even on hosts that cannot store both names.
            listdir = os.listdir

            def siblings(path):
                if path == root:
                    return [target.name, 'unrelated', 'Straße']
                return listdir(path)

            with patch.object(os, 'listdir', siblings):
                with self.assertRaisesRegex(policy.PolicyError, 'case collision'):
                    policy.direct(target, missing=True)
            policy.direct(target)

    def test_direct_rechecks_metadata_and_distinguishes_optional_from_required_paths(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            target = root / 'policy'
            target.touch()
            policy.direct(target)
            target.write_bytes(b'x' * (policy.LIMIT + 1))
            with self.assertRaisesRegex(policy.PolicyError, 'file type or budget'):
                policy.direct(target, missing=True)
            target.unlink()
            policy.direct(target, missing=True)
            with self.assertRaisesRegex(policy.PolicyError, 'required path missing'):
                policy.direct(target)

    def test_direct_rejects_reparse_ancestor_even_when_target_may_be_missing(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            target = root / 'optional'
            policy.direct(target, missing=True)
            lstat = Path.lstat

            def reparse(path):
                info = lstat(path)
                if path == root:
                    return SimpleNamespace(st_mode=info.st_mode, st_file_attributes=0x400)
                return info

            with patch.object(Path, 'lstat', reparse):
                with self.assertRaisesRegex(policy.PolicyError, 'linked policy path'):
                    policy.direct(target, missing=True)

    def test_three_way_comparison_does_not_adopt_or_erase_customization(self):
        base = policy.defaults()
        local, candidate = deepcopy(base), deepcopy(base)
        local['adapters']['codex']['routine']['effort'] = 'high'
        candidate['adapters']['codex']['routine']['effort'] = 'low'
        local['extensions']['team'] = 'intent'
        result = policy.compare(base, local, candidate)
        self.assertEqual({r['difference'] for r in result['differences']}, {'conflict', 'local-only'})
        self.assertEqual(result['adoption'], 'unknown')
        self.assertEqual(result['activation'], 'unknown')
        self.assertFalse(result['changed'])
        self.assertEqual(policy.compare(None, local, candidate)['outcome'], 'baseline-unavailable')


class CompatibilityTests(unittest.TestCase):
    def test_real_previous_installed_lock_remains_readable_but_arbitrary_closure_is_rejected(self):
        raw = (ROOT / '.ai/framework.lock').read_bytes()
        old = json.loads(raw)
        self.assertIn(tuple(r['path'] for r in old['engine']['files']),
                      (state.LEGACY_ENGINE_FILES, state.POLICY_ENGINE_FILES,
                   state.REGISTRY_ENGINE_FILES, state.LAYOUT_ENGINE_FILES, state.ENGINE_FILES))
        catalog.lock_bytes(raw)
        for changed in [old['engine']['files'][:-1], old['engine']['files'] +
                        [{'path': 'src/tools/unowned.py', 'sha256': '0' * 64}]]:
            value = deepcopy(old)
            value['engine']['files'] = changed
            with self.assertRaises(ValueError):
                catalog.lock_bytes(policy.encode(value))

    def test_portable_pinned_cli_without_source_checkout_imports_and_tamper_rejection(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            engine = root / 'engine'
            engine.mkdir()
            rows = []
            for member in state.ENGINE_FILES:
                raw = (ROOT / member).read_bytes()
                dest = engine / member
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(raw)
                rows.append({'path': member, 'sha256': sha256(raw).hexdigest()})
            pin = {'id': 'framework-managed-installation', 'version': '2.0.0',
                   'source_commit': '1' * 40, 'files': rows}
            (engine / 'engine.json').write_bytes(policy.encode({'engine_package_version': 1, 'engine': pin}))
            request = {'operation': 'defaults', 'engine_root': str(engine), 'engine': pin}
            def invoke(value):
                return subprocess.run([sys.executable, '-I', '-B', str(engine / 'src/tools/manage-sub-agents.py')],
                                      input=policy.encode(value), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      cwd=root, timeout=45)
            result = invoke(request)
            self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
            proposed = json.loads(result.stdout)
            self.assertEqual(proposed['policy']['schema_version'], 2)
            self.assertEqual(proposed['native_settings_proposal']['codex']['agents']['default_subagent_model'],
                             'gpt-6-luna')
            self.assertEqual(proposed['native_settings_proposal']['claude']['env']['CLAUDE_CODE_SUBAGENT_MODEL'],
                             'haiku')
            project = root / 'consumer'
            project.mkdir()
            request.update(operation='plan', project_root=str(project), proposed=policy.BASELINES['initial-v1']())
            prepared = json.loads(invoke(request).stdout)
            request.pop('proposed')
            request.update(operation='apply', plan=prepared['plan'], plan_sha256=prepared['plan_sha256'])
            result = invoke(request)
            self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
            migration = invoke({'operation': 'migration-plan', 'project_root': str(project),
                                'engine_root': str(engine), 'engine': pin})
            self.assertEqual(migration.returncode, 0, (migration.stdout, migration.stderr))
            reviewed = json.loads(migration.stdout)
            request.update(plan=reviewed['plan'], plan_sha256=reviewed['plan_sha256'])
            result = invoke(request)
            self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
            self.assertEqual(policy.inspect(str(project))['policy'], proposed['policy'])
            resolved = invoke({'engine_root': str(engine), 'engine': pin, 'operation': 'resolve',
                               'project_root': str(project), 'adapter': 'codex', 'task': 'visual-recognition'})
            self.assertEqual(resolved.returncode, 0, (resolved.stdout, resolved.stderr))
            self.assertEqual(json.loads(resolved.stdout)['dispatch']['model'], 'gpt-6.1-terra')
            from distribution import subagent_registry as registry
            raw = 'name = "team-worker"\n'
            custom = registry.empty()
            custom['roles']['team-worker'] = {
                'origin': 'project-authored', 'source_ref': 'owner-task', 'intent': 'Bounded team work',
                'acceptance': ['Return bounded output'], 'capabilities': ['inventory'],
                'members': {'codex.toml': policy.digest(raw.encode())}, 'baseline': None,
                'projections': {'codex': {'source': 'codex.toml', 'runtime_id': 'team-worker'}},
                'integration': {'candidate_ref': None, 'coverage': 'not-assessed', 'status': 'pending',
                                'evidence_ref': None, 'decision_ref': None}}
            request = {'engine_root': str(engine), 'engine': pin, 'operation': 'registry-plan',
                       'project_root': str(project), 'proposed': custom,
                       'files': {registry.PACKAGES + 'team-worker/codex.toml': raw}}
            prepared_result = invoke(request)
            self.assertEqual(prepared_result.returncode, 0, prepared_result.stdout)
            prepared = json.loads(prepared_result.stdout)
            request = {k: v for k, v in request.items() if k not in {'proposed', 'files'}}
            request.update(operation='registry-apply', plan=prepared['plan'], plan_sha256=prepared['plan_sha256'])
            result = invoke(request)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(registry.inspect(str(project))['registry'], custom)
            (engine / 'src/distribution/subagent_policy.py').write_bytes(b'raise RuntimeError("untrusted")')
            result = invoke(request)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)['outcome'], 'blocked')


if __name__ == '__main__':
    unittest.main()
