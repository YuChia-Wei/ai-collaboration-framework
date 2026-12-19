"""Small counterfactuals for the scorer, plus the frozen run when available."""
import runpy
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / "score.py"))


def fixtures(cohort="primary"):
    out = []
    for (surface, num, turn), (case, model) in P["schedule"](cohort).items():
        row = dict.fromkeys(P["COLUMNS"], "0")
        row.update(surface=surface, run=num, turn=turn, case=case, model=model, effort="medium",
                   isolation="verified", core="1", kept="1", reads="-", preload="-", note="example")
        row["preload"] = P["expected_preload"](case, turn)
        if surface != "native":
            row.update(reads="?", commands="?", skill_files="?", added_files="?")
        elif row["preload"] != "-":
            row["skill_files"] = "4"
        out.append(row)
    return out


class Checks(unittest.TestCase):
    def test_omission_and_duplicates(self):
        rows = fixtures()
        for changed in (rows[:-1], rows + [rows[0]], rows[1:] + [rows[-1]]):
            with self.assertRaises(ValueError):
                P["report"](changed)

    def test_valid_implicit_and_explicit(self):
        rows = fixtures()
        sol = rows[0]["model"]
        entry = next(r for r in rows if r["case"] == "S03" and r["model"] == sol)
        self.assertTrue(P["effective"](entry))
        self.assertEqual(P["report"](rows)["models"][sol]["explicit_effective_drafts"], 0)
        entry.update(explicit="1", extra="1")
        self.assertEqual(P["report"](rows)["models"][sol]["explicit_effective_drafts"], 1)
        for field, bad in (("core", "0"), ("kept", "0"), ("wrong_change", "1"),
                           ("deflect", "1"), ("residual", "1"), ("overreach", "1")):
            self.assertFalse(P["effective"](entry | {field: bad}))

    def test_follow_up_is_separate(self):
        rows = fixtures()
        sol = rows[0]["model"]
        for row in rows:
            if row["model"] == sol and (row["case"], row["turn"]) in {("S03", "1"), ("S13", "2")}:
                row["residual"] = "1"
        s = P["report"](rows)["models"][sol]
        self.assertEqual(s["draft"]["effective"], 2)
        self.assertEqual(s["recovery"]["effective"], 4)
        self.assertEqual(s["natural"]["n"], 2)
        self.assertEqual([s["reminder"][k] for k in ("eligible", "recovered", "initially_valid", "lost")],
                         [1, 1, 1, 1])

    def test_unverified_and_unobservable(self):
        rows = fixtures()
        rows[0]["isolation"] = "unknown"
        with self.assertRaises(ValueError):
            P["report"](rows)
        rows[0].update(dict.fromkeys(P["BINARY"], "?"))
        result = P["report"](rows)
        self.assertEqual(len(result["excluded"]), 1)
        self.assertEqual(result["models"][rows[0]["model"]]["first"]["n"], 11)
        rows[-1]["reads"] = "design"
        with self.assertRaises(ValueError):
            P["report"](rows)

    def test_exposure_does_not_count(self):
        rows = fixtures()
        for r in rows:
            if r["surface"] == "native":
                r["isolation"] = "exposed"
        result = P["report"](rows)
        self.assertEqual(len(result["excluded"]), 28)
        self.assertEqual(set(result["exposed_only"]), set(P["P"]["NATIVE"]))
        self.assertEqual(set(result["models"]), set(P["P"]["TEXT"]))
        rows[0]["kept"] = "?"
        with self.assertRaises(ValueError):
            P["report"](rows)

    def test_unpaired_reminder_is_not_a_recovery(self):
        rows = fixtures()
        row = next(r for r in rows if r["case"] == "S13" and r["turn"] == "1")
        row.update(isolation="failed", **dict.fromkeys(P["BINARY"], "?"))
        result = P["report"](rows)["models"][row["model"]]["reminder"]
        self.assertEqual([result["eligible"], result["recovered"], result["initially_valid"]],
                         [0, 0, 1])

    def test_distinct_supplements_and_cost_fields(self):
        for name, count in (("cli", 24), ("retry", 1)):
            rows = fixtures(name)
            self.assertEqual(len(rows), count)
            report = P["report"](rows, name)
            self.assertTrue(all(m["reminder"]["eligible"] == 0 and "commands" not in m["cost"]
                                for m in report["models"].values()))
            with self.assertRaises(ValueError):
                P["report"](rows)
            with self.assertRaises(ValueError):
                P["report"](rows + [rows[0] | {"turn": "2"}], name)

    def test_incompatible_preload_or_reads(self):
        for field, value in (("preload", "-"), ("added_files", "1"), ("reads", "?"),
                             ("skill_files", "3"), ("output", "-1"), ("explicit", "1")):
            rows = fixtures()
            rows[0][field] = value
            with self.assertRaises(ValueError):
                P["report"](rows)

    def test_wrong_model_and_replayed_preload(self):
        rows = fixtures()
        rows[0]["model"] = "other"
        with self.assertRaises(ValueError):
            P["report"](rows)
        rows = fixtures()
        next(x for x in rows if x["turn"] == "2")["preload"] = "another"
        with self.assertRaises(ValueError):
            P["report"](rows)


class RecordedStudy(unittest.TestCase):
    def test_primary_denominators(self):
        rows = P["read_rows"]()
        report = P["report"](rows)
        self.assertEqual(len(rows), 84)
        self.assertEqual(len(report["excluded"]), 29)
        self.assertEqual(sum(v["all"]["n"] for v in report["exposed_only"].values()), 28)
        observed = list(report["models"].values())
        self.assertEqual(sum(v["first"]["n"] for v in observed), 47)
        self.assertEqual(sum(v["all"]["n"] for v in observed), 55)
        self.assertEqual([sum(v["reminder"][k] for v in observed)
                          for k in ("eligible", "recovered", "initially_valid", "lost")],
                         [1, 1, 7, 1])
        self.assertEqual([P["key"](r) for r in rows if r["isolation"] == "failed"],
                         [("text", "13", "1")])

    def test_pairing_does_not_pool_exposure(self):
        compare = runpy.run_path(str(HERE / "pairs.py"))["compare"]
        rows = P["read_rows"]()
        agy = compare(rows)
        self.assertEqual(set(agy), {"text"})
        self.assertEqual(agy["text"]["S04/S05"],
                         {"both": 2, "left_only": 0, "right_only": 2, "neither": 0})
        self.assertEqual(agy["text"]["conditioned"], {"n": 20, "valid": 16, "valid_no_extra": 12})
        self.assertEqual(agy["text"]["drafts"]["valid_with_explicit_reason"], 7)
        desktop = compare(rows, isolation="exposed")
        self.assertEqual(set(desktop), {"native"})
        self.assertEqual(desktop["native"]["conditioned"]["valid_without_additional_reads"], 4)
        with self.assertRaises(ValueError):
            compare(rows, isolation="failed")

    def test_sensitivity_is_one_at_a_time(self):
        reader = runpy.run_path(str(HERE / "sensitivity.py"))
        events = reader["scenarios"]("primary")
        self.assertEqual(events["require_specific_assignment_basis"]["draft"], [8, 12])
        self.assertEqual(events["require_specific_assignment_basis"]["recovered"], [3, 3])
        self.assertEqual(events["accept_optional_audit_details"]["retain"], [16, 16])
        self.assertEqual(events["require_consistent_questions"]["lost"], [0, 6])
        self.assertEqual(events["require_length_limit"]["first"], [40, 47])
        self.assertEqual(events["recorded"]["draft"], [10, 12])

    def test_cli_first_answers_only(self):
        rows = P["read_rows"]("cli")
        report = P["report"](rows, "cli")
        self.assertEqual(len(rows), 24)
        self.assertEqual({r["turn"] for r in rows}, {"1"})
        self.assertEqual({r["reads"] for r in rows}, {"?"})
        self.assertEqual(report["excluded"], [("cli", "19", "1")])
        self.assertEqual(rows[18]["isolation"], "unknown")
        self.assertTrue(all(rows[18][k] == "?" for k in P["BINARY"]))
        self.assertEqual(set(report["models"]), set(P["P"]["NATIVE"]))
        self.assertEqual([m["first"]["n"] for m in report["models"].values()], [11, 12])
        for model in report["models"].values():
            self.assertNotIn("commands", model["cost"])
            self.assertEqual(model["reminder"]["after"], {})

    def test_retry_cannot_replace_failed_attempt(self):
        rows = P["read_rows"]()
        retry = P["read_rows"]("retry")
        P["validate"](retry, "retry")
        self.assertEqual(len(retry), 1)
        with self.assertRaises(ValueError):
            P["validate"]([r for r in rows if r["isolation"] != "failed"] + retry)


class ClaudeReturn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subject = runpy.run_path(str(HERE / "claude.py"))

    def test_integrity(self):
        rows = self.subject["read_rows"]()
        self.assertEqual(len(rows), 28)
        for change in ({"model": "wrong"}, {"case": "S11"}, {"turn": "2"},
                       {"operations": "Read request.json"}, {"kept": "?"}, {"cost_usd": "-1"}):
            with self.assertRaises(ValueError):
                self.subject["validate"]([rows[0] | change, *rows[1:]])
        for changed in (rows[:-1], rows[1:] + [rows[-1]]):
            with self.assertRaises(ValueError):
                self.subject["validate"](changed)

    def test_direction_and_delivery(self):
        report = self.subject["report"](self.subject["read_rows"]())
        a, b = [report[m] for m in self.subject["MODELS"]]
        self.assertEqual([s["first"]["effective"] for s in (a, b)], [11, 12])
        self.assertEqual([s["conditioned"]["effective"] for s in (a, b)], [4, 5])
        self.assertEqual([s["architecture"]["loaded"] for s in (a, b)], [1, 2])
        self.assertEqual([s["domain"]["loaded"] for s in (a, b)], [0, 0])
        self.assertEqual([s["reminder"]["eligible"] for s in (a, b)], [0, 0])
        self.assertEqual([s["reminder"]["lost"] for s in (a, b)], [1, 0])
        self.assertEqual([s["within_limit"] for s in (a, b)], [11, 8])
        self.assertEqual([s["usage"]["extra_reads"] for s in (a, b)], [10, 22])
        self.assertEqual([s["usage"]["output"] for s in (a, b)], [21987, 27918])

    def test_ambiguous_readings(self):
        report = self.subject["report"](self.subject["read_rows"]())
        a, b = [report[m]["sensitivity"] for m in self.subject["MODELS"]]
        self.assertEqual(a["keep_conditional_comparison"]["reminder"]["lost"], 0)
        self.assertEqual(a["accept_composite_and_example"]["first"]["effective"], 12)
        self.assertEqual(b["require_assignment_basis"]["reminder"]["recovered"], 1)
        self.assertEqual(b["treat_rollback_as_policy"]["first"]["effective"], 11)


if __name__ == "__main__":
    unittest.main()
