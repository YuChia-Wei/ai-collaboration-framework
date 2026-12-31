"""Project input pins and policy advice through the public JSON maintenance entrypoint."""
from copy import deepcopy
from hashlib import sha256
import codecs
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(ROOT / 'src')]
from distribution import catalog, installation, installation_state as state, installation_plan as planning, subagent_policy as policy
from distribution.data import json_bytes
import test_distribution_contracts as derivation_fixtures


class ProjectInputReportingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name).resolve()
        # Authored tiny catalog, using the real emitter/reader and writer. This
        # is a public-entry regression fixture, not a published upgrade trial.
        fixture = derivation_fixtures.DerivationDiagnosticsTests()
        parent = fixture.parent_catalog()
        cls.desired = fixture.desired(parent)
        output = cls.root / 'output'; output.mkdir()
        scratch = cls.root / 'derive'; scratch.mkdir()
        with patch.object(catalog, 'execution_sources'):
            built = catalog.derive_subset(parent, cls.desired, output, scratch)
        cls.candidate = built['artifact_root']
        cls.identity = built['identity']
        cls.engine = {'id': 'framework-managed-installation', 'version': '2.0.0',
                      'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                      'files': [{'path': n, 'sha256': sha256((ROOT / n).read_bytes()).hexdigest()}
                                for n in state.ENGINE_FILES]}

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(dir=self.root)).resolve()
        self.roots = {role: self.base / role for role in ('project', 'scratch', 'staging', 'recovery')}
        for root in self.roots.values(): root.mkdir()
        self.project = self.roots['project']
        self.inputs = {'AGENTS.md': b'project rules\r\n', 'README.md': b'project readme\r\n'}
        for name, raw in self.inputs.items(): (self.project / name).write_bytes(raw)

    def request(self, protected=(), edits=()):
        lock = self.project / state.LOCK_PATH
        return {'api_version': 2, 'operation': 'plan', 'engine_root': str(ROOT), 'engine': self.engine,
                'candidate_root': self.candidate, 'candidate_identity': self.identity,
                'expected_lock_sha256': sha256(lock.read_bytes()).hexdigest() if lock.exists() else None,
                'mode_policy': 'windows-inventory-only' if os.name == 'nt' else 'posix-permissions',
                'durability': {'declared_by': 'test', 'declaration_reference': 'public JSON regression',
                               'failure_domain': 'process-termination'},
                'protected_inputs': sorted(protected, key=lambda r:r['path']),
                'project_data_action': 'none', 'project_edits': list(edits),
                **{role + '_root': str(root) for role, root in self.roots.items()}}

    def pins(self, names):
        return [{'path': n, 'sha256': sha256((self.project / n).read_bytes()).hexdigest()} for n in names]

    def cli(self, request, outcome='planned'):
        run = subprocess.run([sys.executable, '-I', '-B', str(ROOT / 'src/tools/maintain_framework.py')],
                             input=json_bytes(request), capture_output=True)
        self.assertEqual(run.stderr, b'')
        result = json.loads(run.stdout)
        self.assertEqual(result['outcome'], outcome, result)
        self.assertEqual(run.returncode, 0 if outcome in {'inspected', 'planned', 'applied', 'unchanged', 'recovered'} else 1, result)
        return result

    def approved(self, request, preview):
        return {**request, 'operation': 'apply', 'expected_plan_sha256': preview['plan_sha256'],
                'maintenance': {'declared_by': 'test', 'declaration_reference': 'public JSON regression',
                                'affected_capabilities': preview['plan']['maintenance_scope'],
                                'sessions_stopped': True, 'tools_stopped': True, 'external_writers_stopped': True}}

    def apply(self, request, preview):
        return self.cli(self.approved(request, preview),
                        'unchanged' if preview['plan']['noop'] else 'applied')

    def omitted(self, result):
        return [r['path'] for r in result.get('diagnostics', []) if r['code'] == 'project-input-omitted']

    def install(self):
        request = self.request(self.pins(self.inputs))
        preview = self.cli(request)
        self.assertEqual(self.omitted(preview), [])
        self.apply(request, preview)

    def test_empty_unknown_preview_does_not_inventory_custom_sibling_packages(self):
        # The manual's custom-file baseline is independent of the bounded
        # preview. Cleanup can report sibling packages that preview never saw.
        self.install()
        custom = {'.ai/core/skills/custom/SKILL.md': b'project skill\r\n',
                  '.agents/skills/custom/SKILL.md': b'project entry\r\n',
                  '.codex/agents/custom.toml': b'# project role\r\n'}
        for name, raw in custom.items():
            target = self.project / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        # Add a project pin to require a real transition using the same
        # candidate. This is not a cross-version upgrade trial.
        (self.project / 'CLAUDE.md').write_bytes(b'project instructions\r\n')
        request = self.request(self.pins([*self.inputs, 'CLAUDE.md']))
        inspect = {key: request[key] for key in ('api_version', 'engine_root', 'engine',
                                                'project_root', 'candidate_root')}
        inspected = self.cli({**inspect, 'operation': 'inspect'}, 'inspected')
        self.assertEqual(inspected['details']['unknown'], [])
        preview = self.cli(request)
        self.assertEqual(preview['plan']['preserved_unknown'], [])
        applied = self.apply(request, preview)
        retained = {row['path'] for row in applied['diagnostics']
                    if row['code'] == 'preserved-unmanaged-path'}
        self.assertTrue(set(custom).issubset(retained), applied)
        for name, raw in custom.items():
            self.assertEqual((self.project / name).read_bytes(), raw)

    def test_reviewed_project_bytes_can_replace_old_pin_but_stale_inputs_stop(self):
        self.install()
        lock_path = self.project / state.LOCK_PATH
        old_lock = lock_path.read_bytes()
        old_pins = json.loads(old_lock)['project_inputs']
        reviewed = b'project rules after a reviewed project commit\r\n'
        (self.project / 'AGENTS.md').write_bytes(reviewed)
        stale = self.cli(self.request(old_pins), 'conflict')
        self.assertEqual(stale['diagnostics'][0]['code'], 'protected-input-conflict')
        self.assertEqual(lock_path.read_bytes(), old_lock)
        request = self.request(self.pins(self.inputs))
        preview = self.cli(request)
        self.assertEqual(preview['plan']['project_inputs'], request['protected_inputs'])
        self.assertEqual(self.omitted(preview), [])
        # An additional edit after review cannot be overwritten by the plan.
        later = reviewed + b'new unreviewed edit\r\n'
        (self.project / 'AGENTS.md').write_bytes(later)
        stale = self.cli(self.approved(request, preview), 'conflict')
        self.assertEqual(stale['diagnostics'][0]['code'], 'protected-input-conflict')
        self.assertEqual((self.project / 'AGENTS.md').read_bytes(), later)
        self.assertEqual(lock_path.read_bytes(), old_lock)
        # The owner restores the already reviewed bytes, then plans again.
        (self.project / 'AGENTS.md').write_bytes(reviewed)
        request = self.request(self.pins(self.inputs))
        self.apply(request, self.cli(request))
        final = json.loads(lock_path.read_bytes())
        self.assertEqual(final['project_inputs'], request['protected_inputs'])
        for row in final['project_inputs']:
            self.assertEqual(row['sha256'], sha256((self.project / row['path']).read_bytes()).hexdigest())
        self.assertEqual((self.project / 'AGENTS.md').read_bytes(), reviewed)
        self.assertEqual((self.project / 'README.md').read_bytes(), self.inputs['README.md'])

    def with_knowledge(self, request, authority=None, second_authority=None):
        fixture = derivation_fixtures.DerivationDiagnosticsTests()
        package = derivation_fixtures.knowledge()
        package['resources'].append(dict(package['resources'][0], id='rules',
                                         path='content-package.yaml', kind='rule-catalog', rule_ids=['R1', 'R2']))
        with patch.object(derivation_fixtures, 'knowledge', return_value=package):
            parent = fixture.parent_catalog()
        desired = fixture.desired(parent, ['common'])
        if authority:
            desired['bindings'] = [dict(id='team', package='common', resources=['rules'],
                use_as='normative-rule', required_rule_ids=['R1'], required_for_coverage=True,
                authorities=[authority], selector=dict(capabilities=['review'], operations=['review'],
                    path_prefixes=['.'], technology_profile=None, file_types=['python'], execution_modes=['local']))]
            if second_authority:
                desired['bindings'].append(dict(deepcopy(desired['bindings'][0]), id='team2',
                    required_rule_ids=['R2'], authorities=[second_authority]))
        output = self.base / 'output'
        output.mkdir()
        with patch.object(catalog, 'execution_sources'):
            built = catalog.derive_subset(parent, desired, output, self.roots['scratch'])
        self.derived = built
        return dict(request, candidate_root=built['artifact_root'], candidate_identity=built['identity'])

    def test_upgrade_summary_matches_saved_cli_evidence(self):
        self.install()
        source = (ROOT / 'docs/installation.md').read_text(encoding='utf-8')
        script = self.base / 'summary.py'
        script.write_text(source.split('### 唯讀核對升級摘要')[1].split('```python\n')[1].split('```')[0],
                          encoding='utf-8')
        lock = self.project / state.LOCK_PATH
        meta = self.project / '.ai/core/skills/reviewer/skill-package.yaml'

        def report():
            return json.loads(subprocess.check_output([sys.executable, '-I', '-B', str(script),
                                                       str(self.base), 'reviewer', 'common']))

        def save(name, value):
            (self.base / name).write_bytes(json_bytes(value))

        for add in (False, True):
            request = self.request(self.pins(self.inputs))
            if add:
                request = self.with_knowledge(request)
                save('after.derive.json', self.derived)
            (self.base / 'before.lock').write_bytes(lock.read_bytes())
            (self.base / 'before.yaml').write_bytes(meta.read_bytes())
            preview = self.cli(request)
            save('plan.json', preview)
            save('apply-request.json', self.approved(request, preview))
            result = self.apply(request, preview)
            save('apply.json', result)
            raw = lock.read_bytes()
            (self.base / 'after.lock').write_bytes(raw)
            (self.base / 'after.yaml').write_bytes(meta.read_bytes())
            summary = report()
            self.assertEqual(summary['planned']['noop'], not add)
            self.assertEqual(summary['capability'], ['not-selected', 'available-at-derive' if add else 'not-selected'])
            self.assertEqual(summary['after']['skills'], ['reviewer'])
            self.assertEqual(summary['verified_pair']['lock_changed'], add)
            self.assertEqual(bool(summary['verified_pair']['added']), add)
            self.assertEqual(lock.read_bytes(), raw)
        # Synthetic report-only snapshots exercise both adapters and the
        # reference category independently of the tiny catalog's empty adapters.
        snap = json.loads(raw)
        entries = [dict(kind='runtime', destination=adapter, binding=dict(
            adapter=adapter, skill='reviewer', entry_name='reviewer',
            core_entrypoint='SKILL.md', template_sha256='1' * 64))
            for adapter in ('claude', 'codex')]
        entries.append(dict(kind='runtime', destination='ref', binding=dict(
            skill='reviewer', knowledge='common', member='guide.md')))
        for entry in entries:
            entry['sha256'] = '2' * 64
        snap['inventory']['files'].extend(entries)
        save('before.lock', snap)
        save('before.derive.json', dict(self.derived, unavailable=[
            dict(package='reviewer', consumption='common', missing=['index'], status='unavailable')]))
        sample = report()
        self.assertIsNone(sample['verified_pair'])
        self.assertEqual(sample['capability'], ['unavailable', 'unknown'])
        self.assertEqual(sample['before']['runtime'], {
            'entry/claude': ['claude'], 'entry/codex': ['codex'], 'knowledge-reference': ['ref']})
        (self.base / 'before.yaml').unlink()
        save('after.derive.json', {})
        self.assertEqual(report()['capability'], ['unknown', 'unknown'])
        save('apply.json', dict(result, outcome='recovery-needed'))
        self.assertIsNone(report()['verified_pair'])
        save('apply.json', result)
        (self.base / 'before.lock').unlink()
        self.assertIsNone(report()['verified_pair'])

    def test_operation_scope_retains_old_pins_and_rejects_stale_plans(self):
        self.install()
        path = self.project / 'AGENTS.md'
        translation = self.project / 'AGENTS.zh-TW.md'
        translation.write_bytes(b'typo')
        request = self.with_knowledge(self.request(self.pins([*self.inputs, translation.name])))
        preview = self.cli(request)
        self.assertTrue(preview['details']['input_scope'][0]['review_previous_pin'])
        self.apply(request, preview)
        lock = self.project / state.LOCK_PATH
        digest = sha256(lock.read_bytes()).hexdigest()
        same = dict(request, expected_lock_sha256=digest, operation_only=[translation.name])
        self.assertFalse(self.cli(same)['plan']['noop'])
        path.write_bytes(b'approved')
        with self.assertRaisesRegex(ValueError, 'installed project-input drift'):
            catalog.read_installed_resources(self.project, digest, [])
        request.update(expected_lock_sha256=digest, operation_only=['AGENTS.md', translation.name],
                       protected_inputs=self.pins(['AGENTS.md', translation.name, 'README.md']))
        self.cli(dict(request, protected_inputs=request['protected_inputs'][:-1]), 'blocked')
        preview = self.cli(request)
        self.assertEqual([r['scope'] for r in preview['details']['input_scope']],
                         ['operation', 'operation', 'persistent'])
        self.cli(self.approved(dict(request, operation_only=[]), preview), 'conflict')
        path.write_bytes(b'later')
        self.cli(self.approved(request, preview), 'conflict')
        self.assertEqual(path.read_bytes(), b'later')
        self.assertEqual(sha256(lock.read_bytes()).hexdigest(), digest)
        path.write_bytes(b'approved')
        self.apply(request, self.cli(request))
        digest = sha256(lock.read_bytes()).hexdigest()
        path.write_bytes(b'new team edit')
        translation.write_bytes(b'fixed')
        self.assertEqual(len(catalog.read_installed_resources(self.project, digest, [])['resources']), 2)
        self.assertEqual(sha256(lock.read_bytes()).hexdigest(), digest)
        (self.project / 'README.md').write_bytes(b'unreviewed')
        with self.assertRaisesRegex(ValueError, 'installed project-input drift'):
            catalog.read_installed_resources(self.project, digest, [])

    def test_edited_document_remains_checked_until_completion(self):
        data = b'approved edit'
        digest = sha256(data).hexdigest()
        objects = self.roots['staging'] / 'objects'
        objects.mkdir()
        (objects / digest).write_bytes(data)
        edit = dict(path='AGENTS.md', before_sha256=sha256(self.inputs['AGENTS.md']).hexdigest(),
                    after_sha256=digest, after_content_ref='objects/' + digest)
        request = self.with_knowledge(self.request(edits=[edit]))
        request['operation_only'] = ['AGENTS.md']
        preview = self.cli(request)
        guide = self.project / 'AGENTS.md'
        guide.write_bytes(b'newer')
        self.cli(self.approved(request, preview), 'conflict')
        self.assertEqual(guide.read_bytes(), b'newer')
        guide.write_bytes(self.inputs['AGENTS.md'])
        self.apply(request, self.cli(request))
        self.assertEqual(guide.read_bytes(), data)
        lock = state.read_lock(str(self.project))
        self.assertEqual(lock.document['project_inputs'], self.pins(['AGENTS.md']))
        guide.write_bytes(b'daily edit')
        self.assertEqual(len(catalog.read_installed_resources(self.project, lock.sha256, [])['resources']), 2)

    def test_authority_drift_blocks_bound_rule_but_not_an_independent_resource(self):
        authority = dict(self.pins(['AGENTS.md'])[0], selector='team')
        request = self.with_knowledge(self.request(), authority)
        self.cli(dict(request, operation_only=['AGENTS.md']), 'blocked')
        preview = self.cli(request)
        self.assertEqual(preview['details']['input_scope'][0]['scope'], 'authority')
        self.apply(request, preview)
        digest = sha256((self.project / state.LOCK_PATH).read_bytes()).hexdigest()
        read = catalog.read_installed_resources
        self.assertEqual(len(read(self.project, digest, [authority])['resources']), 2)
        (self.project / 'AGENTS.md').write_bytes(b'new policy')
        with self.assertRaisesRegex(ValueError, 'AGENTS.md.*team.*R1'):
            read(self.project, digest, [authority])
        with self.assertRaisesRegex(ValueError, 'allowlist'):
            read(self.project, digest, [], resource=('common', 'rules'))
        result = read(self.project, digest, [], resource=('common', 'index'))
        self.assertEqual(result['bindings'], [])
        self.assertEqual([r['resource_id'] for r in result['resources']], ['index'])
        (self.project / '.ai/core/knowledge/common/README.md').write_bytes(b'drift')
        with self.assertRaisesRegex(ValueError, 'marker/drift'):
            read(self.project, digest, [], resource=('common', 'index'))

    def test_project_authority_drift_is_scoped_but_configuration_remains_global(self):
        folder = self.project / '.ai/project'
        folder.mkdir(parents=True)
        policy = folder / 'team-rules.md'
        config = folder / 'framework.json'
        policy.write_bytes(b'team rules')
        config.write_bytes(b'{}')
        authority = dict(self.pins(['.ai/project/team-rules.md'])[0], selector='team')
        request = self.with_knowledge(self.request(self.pins(['.ai/project/framework.json'])), authority)
        self.apply(request, self.cli(request))
        digest = sha256((self.project / state.LOCK_PATH).read_bytes()).hexdigest()
        read = catalog.read_installed_resources
        self.assertEqual(len(read(self.project, digest, [authority])['resources']), 2)
        policy.write_bytes(b'revised rules')
        with self.assertRaisesRegex(ValueError, 'team-rules.md.*team.*R1'):
            read(self.project, digest, [authority])
        with self.assertRaisesRegex(ValueError, 'team-rules.md.*team.*R1'):
            read(self.project, digest, [authority], resource=('common', 'rules'))
        with self.assertRaisesRegex(ValueError, 'allowlist'):
            read(self.project, digest, [authority], resource=('common', 'index'))
        result = read(self.project, digest, [], resource=('common', 'index'))
        self.assertEqual([row['resource_id'] for row in result['resources']], ['index'])
        self.assertEqual((result['bindings'], result['authorities']), ([], []))
        config.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'installed project-input drift'):
            read(self.project, digest, [], resource=('common', 'index'))

    def test_authority_drift_reports_all_selectors_for_the_same_file(self):
        pin = self.pins(['AGENTS.md'])[0]
        rows = [dict(pin, selector=name) for name in ('first', 'second')]
        request = self.with_knowledge(self.request(), *rows)
        self.apply(request, self.cli(request))
        digest = sha256((self.project / state.LOCK_PATH).read_bytes()).hexdigest()
        read = catalog.read_installed_resources
        with self.assertRaisesRegex(ValueError, 'allowlist'):
            read(self.project, digest, rows[:1], resource=('common', 'rules'))
        result = read(self.project, digest, rows, resource=('common', 'rules'))
        self.assertEqual([row['selector'] for row in result['authorities']], ['first', 'second'])
        (self.project / 'AGENTS.md').write_bytes(b'revised')
        for resource in (None, ('common', 'rules')):
            with self.subTest(resource=resource), self.assertRaisesRegex(
                    ValueError, 'AGENTS.md.*team.*R1.*team2.*R2'):
                read(self.project, digest, rows, resource=resource)
        self.assertEqual(read(self.project, digest, [], resource=('common', 'index'))['bindings'], [])

    def test_configuration_used_as_authority_still_protects_independent_reads(self):
        name = '.ai/project/framework.json'
        config = self.project / name
        config.parent.mkdir(parents=True)
        config.write_bytes(b'{}')
        authority = dict(self.pins([name])[0], selector='team')
        request = self.with_knowledge(self.request(self.pins([name])), authority)
        self.apply(request, self.cli(request))
        digest = sha256((self.project / state.LOCK_PATH).read_bytes()).hexdigest()
        config.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'installed project-input drift'):
            catalog.read_installed_resources(self.project, digest, [], resource=('common', 'index'))
        with self.assertRaisesRegex(ValueError, 'framework.json.*team.*R1'):
            catalog.read_installed_resources(self.project, digest, [authority], resource=('common', 'rules'))

    def test_policy_advice_is_fresh_and_separate_from_upgrade_admission(self):
        path = self.project / policy.POLICY_PATH
        path.parent.mkdir(parents=True)
        original = json_bytes(policy.BASELINES['initial-v1']())
        path.write_bytes(original)
        native = self.project / '.codex/config.toml'
        native.parent.mkdir()
        native.write_bytes(b'# local settings')
        request = self.request(self.pins(self.inputs))
        first = self.cli(request)
        applied = self.apply(request, first)
        self.assertEqual(applied['details']['sub_agent_policy']['matching_preset'], 'initial-v1')
        inspect = {key: request[key] for key in ('api_version', 'engine_root', 'engine', 'project_root')}
        inspected = self.cli({**inspect, 'operation': 'inspect'}, 'inspected')
        self.assertEqual(inspected['details']['managed_state'], 'managed-bytes-consistent')
        self.assertEqual(inspected['details']['sub_agent_policy']['status'], 'different')
        request = self.request(self.pins(self.inputs))
        preview = self.cli(request)
        self.assertTrue(preview['plan']['noop'])
        self.assertEqual(preview['details']['sub_agent_policy']['missing_tasks'],
                         ['general-reasoning', 'visual-recognition'])
        self.assertEqual(path.read_bytes(), original)
        path.write_bytes(b'private malformed contents')
        invalid = self.cli(request)
        self.assertEqual(invalid['plan_sha256'], preview['plan_sha256'])
        self.assertEqual(invalid['details']['sub_agent_policy']['status'], 'unavailable')
        unchanged = self.apply(request, preview)
        self.assertEqual(unchanged['details']['sub_agent_policy']['status'], 'unavailable')
        self.assertNotIn('private', json.dumps(unchanged))
        self.assertEqual(path.read_bytes(), b'private malformed contents')
        self.assertEqual(native.read_bytes(), b'# local settings')

    def test_upgrade_can_protect_policy_between_migration_preview_and_apply(self):
        self.install()
        path = self.project / policy.POLICY_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        original = json_bytes(policy.BASELINES['visual-v2']())
        path.write_bytes(original)
        migration = policy.migration_plan(self.project)
        request = self.request(self.pins([*self.inputs, policy.POLICY_PATH]))
        preview = self.cli(request)
        self.assertFalse(preview['plan']['noop'])
        result = self.apply(request, preview)
        self.assertEqual(result['details']['sub_agent_policy']['matching_preset'], 'visual-v2')
        with self.assertRaisesRegex(ValueError, 'protected project input'):
            policy.migration_plan(self.project)
        with self.assertRaisesRegex(ValueError, 'protected project input'):
            policy.apply(self.project, migration['plan'], migration['plan_sha256'])
        self.assertEqual(path.read_bytes(), original)

    def test_interrupted_upgrade_protects_policy_before_lock_publication_and_can_finish(self):
        self.install()
        path = self.project / policy.POLICY_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        original = json_bytes(policy.BASELINES['initial-v1']())
        path.write_bytes(original)
        migration = policy.migration_plan(self.project)
        upgrade = self.request(self.pins([*self.inputs, policy.POLICY_PATH]))
        upgrade['operation_only'] = ['AGENTS.md']
        accepted = self.approved(upgrade, self.cli(upgrade))
        # Inject a failure after real marker publication. Only this in-process
        # fault injection omits the CLI bootstrap. Recovery uses the pinned CLI.
        with patch.object(state, '_engine'), patch.object(installation, '_transition', side_effect=OSError):
            interrupted = installation.apply(accepted)
        self.assertEqual(interrupted['outcome'], 'recovery-needed', interrupted)
        marker = (self.project / state.MARKERS[0]).read_bytes()
        self.assertEqual(sha256((self.project / state.LOCK_PATH).read_bytes()).hexdigest(),
                         upgrade['expected_lock_sha256'])
        with self.assertRaisesRegex(ValueError, 'maintenance'):
            policy.apply(self.project, migration['plan'], migration['plan_sha256'])
        self.assertEqual(path.read_bytes(), original)
        recover = {k: accepted[k] for k in ('api_version', 'project_root', 'engine_root', 'engine',
                                             'expected_lock_sha256', 'maintenance')}
        recover = {**recover, 'operation': 'recover', 'direction': 'finish',
                  'operation_root': interrupted['details']['operation_root'],
                  'operation_sha256': sha256(marker).hexdigest(),
                  'expected_marker_sha256': sha256(marker).hexdigest()}
        guide = self.project / 'AGENTS.md'
        guide.write_bytes(b'changed during interruption')
        self.cli(recover, 'conflict')
        self.assertEqual(guide.read_bytes(), b'changed during interruption')
        guide.write_bytes(self.inputs['AGENTS.md'])
        self.cli(recover, 'recovered')
        self.assertIn(self.pins([policy.POLICY_PATH])[0], state.read_lock(str(self.project)).document['project_inputs'])

    def test_partial_and_all_pin_withdrawal_remain_successful_and_preserve_files(self):
        for keep in (['README.md'], []):
            with self.subTest(keep=keep):
                if not (self.project / state.LOCK_PATH).exists(): self.install()
                request = self.request(self.pins(keep))
                preview = self.cli(request)
                self.assertEqual(self.omitted(preview), ['AGENTS.md'] if keep else ['README.md'])
                self.assertEqual(preview['plan_sha256'], sha256(json_bytes(preview['plan'])).hexdigest())
                self.apply(request, preview)
                after = json.loads((self.project / state.LOCK_PATH).read_bytes())
                self.assertEqual([r['path'] for r in after['project_inputs']], keep)
                for name, raw in self.inputs.items(): self.assertEqual((self.project / name).read_bytes(), raw)

    def test_retained_protected_and_edited_pins_do_not_warn(self):
        after = b'updated rules\r\n'
        digest = sha256(after).hexdigest()
        objects = self.roots['staging'] / 'objects'; objects.mkdir()
        (objects / digest).write_bytes(after)
        intent = {'path': 'AGENTS.md', 'before_sha256': self.pins(['AGENTS.md'])[0]['sha256'],
                  'after_sha256': digest, 'after_content_ref': 'objects/' + digest}
        request = self.request(self.pins(['README.md']), [intent])
        reader = state._Reader()
        edits, objects = planning.project_edits(reader, self.roots, [intent], set(), ['README.md'])
        rows = planning.project_bindings(reader, self.project, SimpleNamespace(selection={'desired': self.desired}),
                                         request['protected_inputs'], edits, objects)
        self.assertEqual(rows, [{'path': 'AGENTS.md', 'sha256': digest}, *self.pins(['README.md'])])
        old = SimpleNamespace(document={'project_inputs': self.pins(self.inputs)})
        self.assertEqual(planning._project_input_notes(old, rows), [])
        self.assertEqual((self.project / 'AGENTS.md').read_bytes(), self.inputs['AGENTS.md'])

    def test_stale_protected_saved_selection_keeps_binding_failure(self):
        path = '.ai/project/installation.json'
        target = self.project / path; target.parent.mkdir(parents=True, exist_ok=True)
        stale = deepcopy(self.desired); stale['catalog']['files_sha256'] = '0' * 64
        target.write_bytes(json_bytes(stale))
        with self.assertRaises(state.InstallationError) as caught:
            planning.project_bindings(state._Reader(), self.project, SimpleNamespace(selection={'desired': self.desired}),
                                      self.pins([path]), [], {})
        result = state._failure('plan', caught.exception)
        self.assertEqual(result['outcome'], 'blocked')
        self.assertEqual(result['diagnostics'][0]['code'], 'saved-selection-binding')
        self.assertFalse((self.project / state.LOCK_PATH).exists())
        self.assertEqual(target.read_bytes(), json_bytes(stale))

    def test_initial_install_and_legacy_lock_without_pins_have_no_withdrawal(self):
        self.assertEqual(planning._project_input_notes(None, []), [])
        old = SimpleNamespace(document={'project_inputs': self.pins(self.inputs)})
        self.assertEqual([r['path'] for r in planning._project_input_notes(old, [])], ['AGENTS.md', 'README.md'])
        self.assertEqual(planning._project_input_notes(SimpleNamespace(document={}), []), [])

    def test_resolved_legacy_and_authority_pins_are_not_omissions(self):
        for base in ('.ai/custom', '.ai/project'):
            with self.subTest(base=base):
                project = self.base / base.replace('/', '-'); project.mkdir()
                name = base + '/installation.json'
                target = project / name; target.parent.mkdir(parents=True)
                target.write_bytes(json_bytes(self.desired))
                protected = [{'path': name, 'sha256': sha256(target.read_bytes()).hexdigest()}]
                rows = planning.project_bindings(state._Reader(), project,
                    SimpleNamespace(selection={'desired': self.desired}), protected, [], {})
                self.assertEqual(rows, protected)
                old = SimpleNamespace(document={'project_inputs': rows})
                self.assertEqual(planning._project_input_notes(old, rows), [])
                authority = 'rules.md'; (project / authority).write_bytes(b'authority')
                desired = deepcopy(self.desired)
                desired['bindings'] = [{'authorities': [{'path': authority, 'sha256': sha256(b'authority').hexdigest()}]}]
                rows = planning.project_bindings(state._Reader(), project,
                    SimpleNamespace(selection={'desired': desired}), [], [], {})
                self.assertEqual(rows, [{'path': authority, 'sha256': sha256(b'authority').hexdigest()}])
                old = SimpleNamespace(document={'project_inputs': rows})
                self.assertEqual(planning._project_input_notes(old, rows), [])


class UpgradeGuideExampleTests(unittest.TestCase):
    def example(self, heading, root):
        handbook = (ROOT / 'docs/installation.md').read_text(encoding='utf-8')
        section = handbook.split('#### ' + heading, 1)[1]
        script = root / 'example.py'
        script.write_text(section.split('```python\n', 1)[1].split('```', 1)[0], encoding='utf-8')
        return script

    def test_custom_baseline_example_detects_changed_missing_and_unlisted_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            script = self.example('空預覽與自訂檔案基準', root)
            project = root / 'project'; project.mkdir()
            paths = ['.agents/skills/custom/SKILL.md', '.codex/agents/custom.toml']
            originals = [b'project skill\r\n', b'# project role\r\n']
            for name, raw in zip(paths, originals):
                path = project / name; path.parent.mkdir(parents=True); path.write_bytes(raw)
            names = root / 'paths.json'; names.write_bytes(json_bytes(paths))
            baseline = root / 'baseline.json'
            def run(mode):
                return subprocess.run([sys.executable, '-I', '-B', str(script), mode,
                    str(project), str(names), str(baseline)], capture_output=True)
            self.assertEqual(run('capture').returncode, 0)
            self.assertEqual(run('verify').returncode, 0)
            self.assertNotEqual(run('capture').returncode, 0)  # cannot replace the baseline
            saved = baseline.read_bytes()
            target = project / paths[0]; target.write_bytes(b'changed')
            self.assertNotEqual(run('verify').returncode, 0)
            target.unlink()
            self.assertNotEqual(run('verify').returncode, 0)
            target.write_bytes(originals[0])
            names.write_bytes(json_bytes(paths[1:]))
            self.assertNotEqual(run('verify').returncode, 0)  # cannot silently drop a path
            for invalid in ('../outside', 'C:relative', 'folder\\file', '.'):
                names.write_bytes(json_bytes([invalid]))
                self.assertNotEqual(run('verify').returncode, 0)
            names.write_bytes(json_bytes(['.agents']))  # directories are not files
            self.assertNotEqual(run('verify').returncode, 0)
            self.assertEqual(baseline.read_bytes(), saved)
            for name, raw in zip(paths, originals):
                self.assertEqual((project / name).read_bytes(), raw)

    def test_reviewed_pin_example_changes_request_only_and_rejects_unreviewed_bytes(self):
        # A minimal JSON helper fixture, not a valid installed lock. The public
        # maintenance-entry tests above own actual lock-publication evidence.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve(strict=True)
            script = self.example('已提交的專案檔與舊 pin 不同', root)
            project = root / 'project'; (project / '.ai').mkdir(parents=True)
            before = b'old rules\r\n'; reviewed = b'reviewed project rules\r\n'
            readme = b'unchanged project readme\r\n'
            (project / 'AGENTS.md').write_bytes(reviewed)
            (project / 'README.md').write_bytes(readme)
            pins = [{'path': 'AGENTS.md', 'sha256': sha256(before).hexdigest()},
                    {'path': 'README.md', 'sha256': sha256(readme).hexdigest()}]
            old_raw = json_bytes({'project_inputs': pins})
            lock = project / '.ai/framework.lock'; lock.write_bytes(old_raw)
            old = root / 'old-lock.json'; old.write_bytes(old_raw)
            request = {'operation': 'plan', 'project_root': str(project), 'project_edits': [], 'protected_inputs': pins}
            source = root / 'request.json'; source.write_bytes(json_bytes(request))
            output = root / 'new-request.json'
            def run():
                return subprocess.run([sys.executable, '-I', '-B', str(script), str(project),
                    str(old), str(source), str(output), sha256(reviewed).hexdigest()], capture_output=True)
            child = run()
            self.assertEqual(child.returncode, 0, child.stderr.decode('utf-8', errors='replace'))
            result = json.loads(output.read_bytes())
            self.assertEqual(result['protected_inputs'], [
                {'path': 'AGENTS.md', 'sha256': sha256(reviewed).hexdigest()}, pins[1]])
            self.assertEqual(result['expected_lock_sha256'], sha256(old_raw).hexdigest())
            output.unlink()
            source.write_bytes(json_bytes({**request, 'project_root': str(root)}))
            self.assertNotEqual(run().returncode, 0)
            self.assertFalse(output.exists())
            source.write_bytes(json_bytes(request))
            target = project / 'AGENTS.md'
            target.unlink()
            target.mkdir()
            self.assertNotEqual(run().returncode, 0)
            target.rmdir()
            if os.name == 'posix':
                other = root / 'other'
                other.write_bytes(reviewed)
                target.symlink_to(other)
                self.assertNotEqual(run().returncode, 0)
                target.unlink()
                target.hardlink_to(other)
                self.assertNotEqual(run().returncode, 0)
                target.unlink()
            self.assertFalse(output.exists())
            target.write_bytes(reviewed)
            for name in ('AGENTS.md', 'README.md'):
                target = project / name; raw = target.read_bytes(); target.write_bytes(raw + b'unreviewed')
                self.assertNotEqual(run().returncode, 0)
                self.assertFalse(output.exists())
                target.write_bytes(raw)
            self.assertEqual(lock.read_bytes(), old_raw)
            self.assertEqual(source.read_bytes(), json_bytes(request))
            self.assertEqual((project / 'AGENTS.md').read_bytes(), reviewed)
            self.assertEqual((project / 'README.md').read_bytes(), readme)


class SavedSelectionExampleTests(unittest.TestCase):
    @staticmethod
    def catalog_editor(root):
        handbook = (ROOT / 'docs/installation.md').read_text(encoding='utf-8')
        section = handbook.split('#### 精確更新 saved selection 的 catalog pins', 1)[1]
        script = section.split('```python\n', 1)[1].split('```', 1)[0]
        script_path = root / 'edit.py'
        script_path.write_text(script, encoding='utf-8')
        catalog_root = root / 'catalog'
        metadata = catalog_root / 'metadata'
        metadata.mkdir(parents=True)
        (metadata / 'build.json').write_bytes(b'{"identity":"catalog:new"}')
        (metadata / 'catalog.json').write_bytes(b'catalog bytes')
        (metadata / 'catalog-files.json').write_bytes(b'files bytes')
        return script_path, catalog_root

    def test_pin_only_example_refuses_to_stage_a_stale_preset_origin(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            script, catalog_root = self.catalog_editor(root)
            selection = root / 'selection.json'
            staging = root / 'staging'
            staging.mkdir()
            raw = json_bytes({
                'selection_version': 2, 'skill_naming': 'prefixed',
                'catalog': {'identity': 'catalog:old', 'catalog_sha256': '1' * 64, 'files_sha256': '2' * 64},
                'skills': ['code-implementer'], 'knowledge': [], 'adapters': ['codex'], 'bindings': [],
                'expanded_from': {'id': 'engineering', 'version': '0.3.0',
                                  'catalog_identity': 'catalog:old', 'preset_sha256': '3' * 64},
            })
            selection.write_bytes(raw)
            run = subprocess.run([sys.executable, '-I', '-B', str(script), str(selection),
                                  str(catalog_root), sha256(raw).hexdigest(), str(staging)], capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(b'expanded_from', run.stderr)
            self.assertEqual(selection.read_bytes(), raw)
            self.assertEqual(list(staging.iterdir()), [])

    def test_catalog_example_preserves_utf8_crlf_and_rejects_unsupported_encoding(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            script_path, catalog_root = self.catalog_editor(root)
            replacements = {'old-identity': 'catalog:new', '1' * 64: sha256(b'catalog bytes').hexdigest(),
                            '2' * 64: sha256(b'files bytes').hexdigest()}
            text = ('{\r\n  "catalog": { "identity": "old-identity", "catalog_sha256": "' + '1' * 64 +
                    '", "files_sha256": "' + '2' * 64 + '" },\r\n  "skills": ["test-designer"]\r\n}\r\n')
            for index, (bom, codec) in enumerate(((b'', 'utf-8'), (codecs.BOM_UTF8, 'utf-8'),
                    (codecs.BOM_UTF16_LE, 'utf-16-le'), (codecs.BOM_UTF16_BE, 'utf-16-be'))):
                with self.subTest(codec=codec, bom=bool(bom)):
                    raw = bom + text.encode(codec)
                    selection = root / ('selection-' + str(index)); selection.write_bytes(raw)
                    staging = root / ('stage-' + str(index)); staging.mkdir()
                    run = subprocess.run([sys.executable, '-I', '-B', str(script_path), str(selection),
                        str(catalog_root), sha256(raw).hexdigest(), str(staging)], capture_output=True)
                    if bom:
                        self.assertNotEqual(run.returncode, 0)
                        self.assertEqual(selection.read_bytes(), raw)
                        self.assertFalse((staging / 'objects').exists())
                        continue
                    self.assertEqual(run.returncode, 0, run.stderr)
                    result = json.loads(run.stdout)
                    expected = raw
                    for before, after in replacements.items(): expected = expected.replace(before.encode(codec), after.encode(codec))
                    actual = (staging / result['after_content_ref']).read_bytes()
                    self.assertEqual(actual, expected)
                    self.assertEqual(result['after_sha256'], sha256(expected).hexdigest())
                    self.assertEqual(selection.read_bytes(), raw)
            refused_stage = root / 'refused'; refused_stage.mkdir()
            selection = root / 'selection-0'
            before = selection.read_bytes()
            refused = subprocess.run([sys.executable, '-I', '-B', str(script_path), str(selection),
                str(catalog_root), '0' * 64, str(refused_stage)], capture_output=True)
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(selection.read_bytes(), before)
            self.assertFalse((refused_stage / 'objects').exists())


if __name__ == '__main__':
    unittest.main()
