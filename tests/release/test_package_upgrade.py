"""Guard the opt-in archive trial without launching or downloading a bundle."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "package_upgrade", ROOT / "tools/maintenance/check-package-upgrade.py")
trial = importlib.util.module_from_spec(spec)
with patch.object(sys, "path", sys.path.copy()):
    spec.loader.exec_module(trial)


class PackageUpgradeTests(unittest.TestCase):
    def test_work_root_must_be_fresh_and_outside_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            bundle = Path(folder) / "bundle"
            bundle.mkdir()
            for path in (ROOT / "trial", bundle / "trial", Path("relative"), bundle / ".." / "trial"):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    trial.fresh_root(path, [bundle])
            work = trial.fresh_root(Path(folder) / "work", [bundle])
            with self.assertRaises(FileExistsError):
                trial.fresh_root(work, [bundle])
            self.assertEqual(list(bundle.iterdir()), [])

    def test_wrong_manifest_pin_stops_before_reading_the_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            bundle = Path(folder)
            (bundle / "release-manifest.json").write_bytes(b"changed")
            with patch.object(trial, "verify_bundle") as verify:
                with self.assertRaisesRegex(ValueError, "untrusted release manifest"):
                    trial.unpack(bundle, "0" * 64, bundle / "unpacked")
                verify.assert_not_called()
            self.assertFalse((bundle / "unpacked").exists())

    def test_unrelated_conflict_or_successful_exit_cannot_prove_drift_refusal(self):
        request = {"operation": "plan", "engine_root": "unused"}
        for code, outcome in ((1, "unsupported"), (0, "conflict"), (2, "conflict")):
            with self.subTest(code=code, outcome=outcome), patch.object(trial.subprocess, "run") as run:
                run.return_value.returncode = code
                run.return_value.stdout = ('{"outcome":"%s"}' % outcome).encode()
                with self.assertRaises(ValueError):
                    trial.invoke(request, "conflict")
