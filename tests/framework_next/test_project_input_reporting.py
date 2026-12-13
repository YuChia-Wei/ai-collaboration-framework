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
        self.cli({**recover, 'operation': 'recover', 'direction': 'finish',
                  'operation_root': interrupted['details']['operation_root'],
                  'operation_sha256': sha256(marker).hexdigest(),
                  'expected_marker_sha256': sha256(marker).hexdigest()}, 'recovered')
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


class SavedSelectionExampleTests(unittest.TestCase):
    def test_catalog_example_preserves_utf8_crlf_and_rejects_unsupported_encoding(self):
        handbook = (ROOT / 'docs/installation.md').read_text(encoding='utf-8')
        section = handbook.split('#### 精確更新 saved selection 的 catalog pins', 1)[1]
        script = section.split('```python\n', 1)[1].split('```', 1)[0]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            catalog_root = root / 'catalog'; (catalog_root / 'metadata').mkdir(parents=True)
            (catalog_root / 'metadata/build.json').write_bytes(b'{"identity":"catalog:new"}')
            (catalog_root / 'metadata/catalog.json').write_bytes(b'catalog bytes')
            (catalog_root / 'metadata/catalog-files.json').write_bytes(b'files bytes')
            replacements = {'old-identity': 'catalog:new', '1' * 64: sha256(b'catalog bytes').hexdigest(),
                            '2' * 64: sha256(b'files bytes').hexdigest()}
            script_path = root / 'edit.py'; script_path.write_text(script, encoding='utf-8')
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
