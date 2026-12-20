"""Offline guardrails for the #753 paired comparison. No model access."""
import copy
import json
import runpy
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "score.py"))
P = S["PLAN"]


class DesignChecks(unittest.TestCase):
    def test_lock(self):
        lock = json.loads(P["read"]("frozen.json"))
        self.assertEqual(lock["kit"], P["ORIGINAL"]["KIT_COMMIT"])
        self.assertEqual(lock["inputs"], {f: P["digest"](P["read"](f)) for f in P["LOCKED"]})

    def test_replay_does_not_modify_original(self):
        cases = {"S03": {"preload": "sample", "messages": [{"role": "user", "content": "x"}],
                         "draft": "sample"}}
        old = copy.deepcopy(cases)
        replay = P["replay"](cases, "repeat")
        self.assertEqual(cases, old)
        for term in replay.values():
            self.assertNotIn("draft", term)
            self.assertEqual(term["messages"][-2]["role"], "assistant")
            self.assertEqual(term["messages"][-1], {"role": "user", "content": "repeat"})


class ScoringChecks(unittest.TestCase):
    def setUp(self):
        self.rows = S["read"]()

    def test_complete(self):
        table = S["validate"](self.rows)
        self.assertEqual(len(table), 64)
        self.assertEqual(len(S["pairs"](table)), 24)
        self.assertEqual(sum(r["turn"] == 2 for r in table.values()), 16)
        for model in P["ORIGINAL"]["TEXT"]:
            starts = [r["arm"] for r in table.values() if r["model"] == model and r["turn"] == 1
                      and (int(r["run"]) - 1) % 4 < 2]
            self.assertEqual(sorted(starts), list("AAABBB"))

    def test_no_swaps_drops_or_invalid_ratings(self):
        for key, value in (("arm", "B"), ("turn", "2"), ("ask", "2"), ("ms", "0"),
                           ("note", ""), ("cached", "-1"), ("thinking", "9999999")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                S["validate"]([{**self.rows[0], key: value}, *self.rows[1:]])
        for data in (self.rows[1:], [*self.rows, self.rows[0]],
                     [{**self.rows[0], "ask": "0", "extra": "1"}, *self.rows[1:]]):
            with self.assertRaises(ValueError):
                S["validate"](data)

    def clean(self):
        return S["validate"]([{**r, **dict.fromkeys(S["FLAGS"], "0")} for r in self.rows])

    def test_recovery_is_separate_from_retention(self):
        data = self.clean()
        model = P["ORIGINAL"]["TEXT"][0]
        data["S03", model, "A", 1]["lost"] = 1
        data["S13", model, "A", 2]["missing"] = 1
        data["S12", model, "A", 1]["residual"] = 1
        self.assertEqual(S["changes"](data, "A"), {"kept": 6, "lost": 1, "recovered": 1, "missed": 0})
        self.assertEqual(S["comparison"](S["pairs"](data))["only_B"], 2)

    def test_threshold_needs_two_families_and_models(self):
        data = self.clean()
        first, second = P["ORIGINAL"]["TEXT"][:2]
        data["S03", first, "A", 2]["lost"] = 1
        data["R03", second, "A", 1]["lost"] = 1
        self.assertFalse(S["screen"](data)["diverse"])
        data["R03", second, "A", 1]["lost"] = 0
        data["S11", first, "A", 1]["added"] = 1
        self.assertFalse(S["screen"](data)["diverse"])
        data["R17", second, "A", 1]["residual"] = 1
        self.assertFalse(S["screen"](data)["diverse"])
        data["R17", second, "A", 1]["lost"] = 1
        self.assertTrue(S["screen"](data)["eligible_for_native_confirmation"])
        data["S12", second, "B", 1].update(ask=1, extra=1)
        self.assertFalse(S["screen"](data)["eligible_for_native_confirmation"])

    def test_earlier_regression_cannot_hide_behind_final_success(self):
        data = self.clean()
        model = P["ORIGINAL"]["TEXT"][1]
        data["S13", model, "B", 1]["lost"] = 1
        self.assertEqual(S["comparison"](S["pairs"](data))["both"], 24)
        self.assertTrue(S["screen"](data)["harms"])

    def test_equal_totals_do_not_hide_new_interruptions(self):
        data = self.clean()
        model = P["ORIGINAL"]["TEXT"][0]
        data["S11", model, "A", 1].update(ask=1, extra=1)
        data["S12", model, "B", 1].update(ask=1, extra=1)
        report = S["report"](data)
        self.assertEqual(report["final"]["both"], 24)
        self.assertEqual(report["final_extra"]["only_B"], 1)
        self.assertEqual(report["final_pass_without_extra"]["both"], 22)
        self.assertTrue(report["screen"]["harms"])

    def test_alternatives_leave_primary_labels_intact(self):
        data = S["validate"](self.rows)
        before = copy.deepcopy(data)
        sensitivity = runpy.run_path(str(HERE / "sensitivity.py"))
        cases = sensitivity["evaluate"](data)
        self.assertEqual(len(cases), len(sensitivity["SCENARIOS"]) + 1)
        self.assertEqual(data, before)


if __name__ == "__main__":
    unittest.main()
