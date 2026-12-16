"""Observable runner outcomes: failures, import errors, skips and empty selections fail."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import unittest
from unittest.mock import call, patch

import run


class RunnerTests(unittest.TestCase):
    def invoke(self, case):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(run, "load_suite", return_value=case), redirect_stdout(stdout), redirect_stderr(stderr):
            code = run.main(["--suite", "source"])
        return code, json.loads(stdout.getvalue())["framework_tests"], stderr.getvalue()

    def test_success_reports_executed_selection(self):
        code, report, stderr = self.invoke(unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]))
        self.assertEqual(code, 0)
        self.assertEqual((report["suites"], report["tests"], report["outcome"]), (["source"], 1, "passed"))
        self.assertIn("Ran 1 test", stderr)

    def test_failures_errors_and_skips_cannot_pass(self):
        for exception, field in ((AssertionError("bad assertion"), "failures"),
                                 (ImportError("missing dependency"), "errors"),
                                 (unittest.SkipTest("unavailable"), "skipped")):
            def fail(exc=exception):
                raise exc
            with self.subTest(field=field):
                code, report, _ = self.invoke(unittest.TestSuite([unittest.FunctionTestCase(fail)]))
                self.assertEqual((code, report["outcome"], report[field]), (1, "failed", 1))

    def test_empty_suite_cannot_pass(self):
        code, report, stderr = self.invoke(unittest.TestSuite())
        self.assertEqual((code, report["tests"], report["errors"]), (1, 0, 1))
        self.assertIn("contains no tests", stderr)

    def selection(self, host, names, action=lambda: None):
        stdout, stderr = io.StringIO(), io.StringIO()
        def load(name):
            return unittest.TestSuite([unittest.FunctionTestCase(action)])
        argv = [arg for name in names for arg in ("--suite", name)]
        with patch.object(run.sys, "platform", host), patch.object(run, "load_suite", side_effect=load) as loader, \
                redirect_stdout(stdout), redirect_stderr(stderr):
            code = run.main(argv)
        return code, json.loads(stdout.getvalue())["framework_tests"], stderr.getvalue(), loader.call_args_list

    def test_default_selection_does_not_add_optional_suites(self):
        expected = ["schemas", "tools", "distribution", "release", "source"]
        for host in ("linux", "win32"):
            with self.subTest(host=host):
                code, report, _, calls = self.selection(host, [])
                self.assertEqual((code, report["suites"], calls), (0, expected, [call(n) for n in expected]))

    def test_non_windows_platform_is_rejected_before_loading(self):
        for host in ("linux", "darwin"):
            with self.subTest(host=host):
                code, report, stderr, calls = self.selection(host, ["platform", "platform"])
                self.assertEqual(calls, [])
                self.assertEqual((code, report["outcome"], report["tests"]), (1, "failed", 0))
                self.assertEqual(report["unavailable_suites"], ["platform"])
                self.assertEqual(stderr.count("requires Windows Python"), 1)
                self.assertIn(host, stderr)

    def test_mixed_selection_runs_applicable_suite_and_preserves_counts(self):
        for error in (None, AssertionError("real failure")):
            def action():
                if error:
                    raise error
            with self.subTest(error=error):
                names = ["platform", "loader"]
                code, report, _, calls = self.selection("linux", names, action)
                self.assertEqual(calls, [call("loader")])
                self.assertEqual((code, report["outcome"], report["suites"]), (1, "failed", names))
                self.assertEqual(report["unavailable_suites"], ["platform"])
                self.assertEqual((report["tests"], report["failures"], report["errors"], report["skipped"]),
                                 (1, int(error is not None), 0, 0))

    def test_windows_loads_platform_and_keeps_dependency_errors(self):
        def missing():
            raise ImportError("dependency")
        for action, status in ((lambda: None, 0), (missing, 1)):
            with self.subTest(status=status):
                code, report, _, calls = self.selection("win32", ["platform"], action)
                self.assertEqual(calls, [call("platform")])
                self.assertEqual((code, report["tests"], report["errors"]), (status, 1, status))
                self.assertNotIn("unavailable_suites", report)

    def test_unknown_selection_is_rejected(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            run.main(["--suite", "missing"])
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
