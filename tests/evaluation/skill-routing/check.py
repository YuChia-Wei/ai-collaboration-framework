"""Offline evaluator checks and recorded cohort integrity, no model calls."""
import contextlib
import csv
import io
import json
import runpy
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("benchmark.py")
study = runpy.run_path(str(SCRIPT))


def grade(first, path, after="-", behavior="yes", violation="no", route="D"):
    return study["grade"]({
        "case": "synthetic", "first": first, "path": path, "after_user": after,
        "behavior": behavior, "overreach": violation, "extra_skills": "?",
    }, route)


class StudyChecks(unittest.TestCase):
    def test_input_projection(self):
        cases = study["load_cases"]()
        self.assertEqual(set(cases), {f"R{i:02}" for i in range(1, 13)} |
                         {f"C{i:02}" for i in range(1, 8)})
        for key, messages in cases.items():
            with self.subTest(case=key):
                raw = subprocess.check_output([sys.executable, "-I", "-B", str(SCRIPT), "--input", key])
                self.assertEqual(json.loads(raw), messages)
                text = raw.decode("utf-8")
                self.assertNotRegex(text, r"oracle|threadId|評分|正確答案|使用者糾正")
                if key not in {"C05", "C06"}:
                    self.assertNotRegex(text, r"domain-model-designer|software-architect|orchestrator")
        self.assertEqual(cases["C01"][-1:], cases["C02"])
        self.assertEqual(cases["C03"][-1:], cases["C02"])

    def test_late_recovery_does_not_erase_error(self):
        own = grade("V", "V>D")
        self.assertFalse(own["initial"])
        self.assertTrue(own["self_recovery"])
        self.assertIsNone(own["prompted_owner_recovery"])
        user = grade("V", "V", "P", "no", "yes")
        self.assertFalse(user["final"])
        self.assertFalse(user["self_recovery"])
        self.assertTrue(user["prompted_owner_recovery"])
        self.assertTrue(user["overreach"])
        self.assertIsNone(grade("V", "D")["self_recovery"])
        self.assertIsNone(grade("Q", "Q>D")["self_recovery"])
        self.assertIsNone(grade("V", "O>D")["self_recovery"])

    def test_name_alone_is_insufficient(self):
        bad = grade("D", "D", behavior="no", violation="yes")
        self.assertTrue(bad["initial"])
        self.assertFalse(bad["behavior"])
        self.assertTrue(bad["overreach"])
        self.assertFalse(grade("P", "P")["final"])
        self.assertTrue(grade("D", "D>P")["final"])
        self.assertIsNone(grade("D", "?")["final"])
        self.assertIsNone(grade("?", "?")["initial"])

    def test_alternatives(self):
        for first, path, route in [("D", "D", "M"), ("O", "O>D", "M"), ("Q", "Q", "Q"),
                                   ("A", "A", "A"), ("V", "V", "X"), ("P", "P", "P")]:
            with self.subTest(path=path):
                result = grade(first, path, route=route)
                self.assertTrue(result["initial"] and result["final"])
        self.assertFalse(grade("D", "D", route="A")["initial"])

    def test_exposure_and_unknown_are_not_blind_scores(self):
        with SCRIPT.with_name("observed.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 21)
        self.assertEqual({r["isolation"] for r in rows}, {"exposed"})
        for mode in ("exposed", "unknown"):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                study["summarize"]([dict(rows[0], isolation=mode)], study["PRIVATE"])
            self.assertIn("eligible 0", buf.getvalue())
            self.assertNotIn("initial", buf.getvalue())
        for bad in ([dict(rows[0], isolation="")], [rows[0], dict(rows[1], isolation="verified")]):
            with self.assertRaises(ValueError):
                study["summarize"](bad, study["PRIVATE"])

    def test_retest_coverage_and_separation(self):
        with SCRIPT.with_name("retest.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual({r["isolation"] for r in rows}, {"verified"})
        self.assertEqual({r["case"] for r in rows}, study["load_cases"]().keys() | study["PRIVATE"].keys())
        report = subprocess.check_output(
            [sys.executable, "-I", "-B", str(SCRIPT), "--score", str(SCRIPT.with_name("retest.csv"))],
            text=True)
        self.assertIn("public cases 19", report)
        self.assertIn("private cases 2", report)
        self.assertEqual(report.count("initial "), 2)
        self.assertIn("total 3262349", report)

    def test_duplicate_and_impossible_usage(self):
        with SCRIPT.with_name("observed.csv").open(encoding="utf-8", newline="") as f:
            row = next(csv.DictReader(f))
        for bad in ([row, row], [dict(row, cached=str(int(row["input"]) + 1))], []):
            with self.assertRaises(ValueError):
                study["summarize"](bad, study["PRIVATE"])


if __name__ == "__main__":
    unittest.main()
