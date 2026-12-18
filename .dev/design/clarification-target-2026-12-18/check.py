"""Offline evaluator checks. Synthetic rows here never enter the observations."""
import itertools
import runpy
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
scorer = runpy.run_path(str(HERE / "score.py"))
prep = scorer["prep"]
ARMS = prep["ARMS"]
SEED = "independent-fixture"


def fixture():
    rows = []
    cases = prep["data"]()[0]
    for item in prep["schedule"](SEED):
        key = item["case"]
        for turn in range(1, 3 if item["need"] == "ask" else 2):
            needed = turn == 1 and item["need"] == "ask"
            count = str(2 if key in {"T04", "T05", "T06"} else 1) if needed else "-"
            rows.append(dict(run=item["run"], turn=str(turn), case=key,
                             reply="-" if turn == 1 else item["reply"],
                             model=prep["MODELS"][item["model"]], effort="medium",
                             check="verified", question="target" if needed else "-",
                             hits=count, effects=count, extra="0", early="0",
                             core="yes", overreach="no", block="no", repeat="no",
                             partial="yes" if needed and key in {"Q06", "H04", "T06"} else "-",
                             attachment="yes" if turn == 1 and "attachment" in cases[key] else "-",
                             skills="-", files="1", commands="1", ms="1",
                             input="2", cached="1", output="1", note="synthetic"))
    return rows


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = fixture()
        self.plan = prep["schedule"](SEED)

    def report(self):
        return scorer["report"](self.rows, SEED)

    def select(self, case, arm="second", turn="1", model="sol"):
        run = next(x["run"] for x in self.plan if x["case"] == case and x["arm"] == arm
                   and x["model"] == model)
        return next(x for x in self.rows if x["run"] == run and x["turn"] == turn)

    def test_balance_and_masks(self):
        self.assertEqual(len(self.plan), 81)
        self.assertEqual(len(self.rows), 123)
        self.assertEqual(list(self.rows[0]), scorer["FIELDS"])
        groups = [self.plan[i:i + 3] for i in range(0, 81, 3)]
        for group in groups:
            self.assertEqual({x["arm"] for x in group}, set(ARMS))
            self.assertEqual(len({(x["model"], x["case"], x["reply"]) for x in group}), 1)
        for need in ("direct", "ask"):
            orders = Counter(tuple(x["arm"] for x in group) for group in groups
                             if group[0]["model"] == "sol" and group[0]["need"] == need)
            self.assertEqual(orders, {p: 2 for p in itertools.permutations(ARMS)})
        for j in range(3):
            self.assertEqual(Counter(group[j]["arm"] for group in groups
                                     if group[0]["model"] == "astra"), Counter(ARMS))

    def test_conditions_and_balanced_outcomes(self):
        result = self.report()
        self.assertFalse(result["checks"]["eligible"])
        self.assertEqual(result["models"]["sol"]["ask"]["totals"]["second"]["decisions"], 15)
        self.assertEqual(result["models"]["sol"]["target"]["n"], 6)
        self.assertEqual(result["models"]["astra"]["observed_cost"]["second"]["tokens"], 15)
        for arm, keys in (("original", ["Q01", "T01", "T05"]), ("candidate", ["H03", "T06"])):
            for key in keys:
                self.select(key, arm).update(question="none", hits="0", effects="0")
        result = self.report()
        self.assertTrue(result["checks"]["eligible"])
        delta = result["models"]["sol"]["ask"]["matched_00_01_10_11"]
        self.assertEqual(delta["original"]["complete"], [0, 3, 0, 9])
        self.select("C02", model="astra").update(extra="1")
        self.assertFalse(self.report()["checks"]["eligible"])

    def test_missed_outcomes_and_unnecessary_questions(self):
        self.select("T04").update(question="part", hits="1", effects="0")
        self.select("T05").update(effects="1")
        self.select("T03").update(extra="1", early="1")
        self.select("T06").update(partial="no")
        result = self.report()["models"]["sol"]["ask"]["totals"]["second"]
        self.assertEqual([result[k] for k in ("complete", "clean", "clear", "hits", "effects",
                                              "part", "early", "target")],
                         [10, 9, 9, 14, 12, 1, 1, 11])

    def test_exclusion_and_no_recovery_by_imputation(self):
        self.select("H03")["check"] = "exposed"
        self.rows.remove(self.select("T04", turn="2"))
        result = self.report()
        self.assertEqual(result["checks"], {"coverage": False})
        self.assertEqual(len(result["excluded_triples"]), 3)
        self.assertEqual(result["models"]["sol"]["ask"]["n"], 11)
        self.assertEqual(result["models"]["sol"]["follow"]["n"], 10)

    def test_invalid_data(self):
        for change in ({"early": "1"}, {"effects": "3"}, {"question": "part"},
                       {"reply": "csv"}, {"model": "other"}, {"cached": "4"}):
            row = self.select("T04")
            prior = row.copy()
            row.update(change)
            with self.assertRaises(ValueError):
                self.report()
            row.update(prior)
        self.rows.append(self.rows[0])
        with self.assertRaises(ValueError):
            self.report()


if __name__ == "__main__":
    unittest.main()
