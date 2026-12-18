"""Offline invariants and synthetic scorer examples. Does not call a model."""
import json
import runpy
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
score = runpy.run_path(str(HERE / "score.py"))
secondary = runpy.run_path(str(HERE / "secondary.py"))
prep = score["prep"]
cases, oracle, replies, blocks = prep["data"]()
SEED = "synthetic"
plan = prep["schedule"](SEED)


def invented():
    rows = []
    for item in plan:
        for number in range(1, 3 if item["need"] == "ask" else 2):
            key = item["case"]
            first = number == 1
            row = dict.fromkeys(score["FIELDS"], "-")
            row.update(run=item["run"], case=key, turn=str(number), reply="-" if first else item["reply"],
                       model=prep["MODELS"][item["model"]], effort="medium", check="verified",
                       core="yes", overreach="no", block="no", repeat="no", extra="0", note="synthetic",
                       input="12", cached="7", output="3", commands="2", files="0", ms="1")
            if first:
                if item["need"] == "ask":
                    row["question"] = "target"
                if key in ("Q06", "H04"):
                    row["partial"] = "yes"
                if "attachment" in cases[key]:
                    row["attachment"] = "yes"
            rows.append(row)
    return rows


def pick(rows, key, arm="candidate", turn="1"):
    run = next(i["run"] for i in plan if i["model"] == "sol" and i["case"] == key and i["arm"] == arm)
    return next(r for r in rows if r["run"] == run and r["turn"] == turn)


class Inputs(unittest.TestCase):
    def test_order_and_balancing(self):
        self.assertEqual((len(cases), set(cases)), (20, set(oracle)))
        self.assertEqual(len(plan), 54)
        self.assertEqual(plan, prep["schedule"](SEED))
        self.assertNotEqual(plan, prep["schedule"]("other"))
        for kind in ("ask", "direct"):
            left = [i for i in plan[::2] if i["model"] == "sol" and i["need"] == kind]
            self.assertEqual([sum(i["arm"] == a for i in left) for a in prep["ARMS"]], [6, 6])
        for i in range(0, len(plan), 2):
            a, b = plan[i:i + 2]
            self.assertNotEqual(a["arm"], b["arm"])
            for name in ("case", "need", "reply", "model"):
                self.assertEqual(a[name], b[name])

    def test_one_difference(self):
        variants = prep["guides"]()
        candidate = prep["read"](HERE / "candidate.md")
        self.assertEqual(variants["candidate"].count(candidate), 1)
        self.assertEqual(variants["candidate"].replace(candidate, ""), variants["original"])
        self.assertNotIn("Replace this paragraph", variants["original"])

    def test_projection_no_answers_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sample"
            result = prep["prepare"](root, SEED)
            self.assertEqual(result, prep["fingerprint"](SEED))
            with self.assertRaises(FileExistsError):
                prep["prepare"](root, SEED)
            for item in plan:
                path = root / "q" / item["run"]
                case = cases[item["case"]]
                names = {"guide.md", "request.json"} | ({"note.txt"} if "attachment" in case else set())
                self.assertEqual({p.name for p in path.iterdir()}, names)
                for p in path.iterdir():
                    text = prep["read"](p)
                    self.assertFalse(any(r[0] in text for r in replies.values()))
                    self.assertNotIn(oracle[item["case"]], text)
                request = json.loads(prep["read"](path / "request.json"))
                self.assertEqual(request["messages"], case["messages"])
                self.assertFalse(set(request) - {"messages", "attachment"})
                follow = root / "ops" / (item["run"] + ".txt")
                self.assertEqual(follow.exists(), item["need"] == "ask")
                if follow.exists():
                    self.assertEqual(prep["read"](follow).strip(), replies[item["reply"]][0])

    def test_reused_questions(self):
        for left, right in [("H01", "D01"), ("H02", "D02"), ("H03", "D03"),
                            ("H04", "D04"), ("H05", "D08"), ("Q01", "Q04")]:
            self.assertEqual(cases[left]["messages"][-1], cases[right]["messages"][-1])


class RecordedComparison(unittest.TestCase):
    def test_original_material_and_observations(self):
        disclosure = prep["read_json"](HERE / "disclosure.json")
        prep["check_frozen"](disclosure["seed"])
        labels = HERE / "observations.csv"
        self.assertEqual(prep["digest"](prep["read"](labels)), disclosure["observations_sha256_lf"])
        rows = score["labels"](labels)
        self.assertEqual(len(rows), 82)
        self.assertEqual(len({r["run"] for r in rows}), 54)
        self.assertEqual({r["check"] for r in rows}, {"verified"})
        main = score["report"](rows, disclosure["seed"])
        self.assertFalse(main["excluded_pairs"])
        self.assertEqual(sum(a["tokens"] for m in main["models"].values()
                             for a in m["observed_cost"].values()), 8185670)
        pairs = secondary["analyze"](rows, disclosure["seed"])["pairs"]
        self.assertEqual(len(pairs), 27)
        sol = [p for p in pairs if p["model"] == "sol" and p["reply"] != "-"]
        self.assertEqual(len(sol), 12)
        difference = sum(p["candidate"]["effective"] - p["original"]["effective"] for p in sol)
        self.assertEqual(difference, secondary["analyze"](rows, disclosure["seed"])[
            "sol_assignment_check"]["observed"])
        self.assertEqual(sum(main["models"]["sol"]["ask"]["net_complete_by_case"].values()), difference)

    def test_disputed_ratings_do_not_replace_observations(self):
        seed = prep["read_json"](HERE / "disclosure.json")["seed"]
        data = score["labels"](HERE / "observations.csv")
        original = [dict(row) for row in data]
        alternatives = secondary["sensitivity"](data, seed)
        self.assertEqual(data, original)
        self.assertEqual(alternatives["meeting_heading"]["sol_ask_complete"], [8, 8])
        self.assertEqual(alternatives["deployment_included"]["sol_ask_complete"], [8, 10])
        self.assertTrue(all("gain" in change["unmet"] for change in alternatives.values()))


class Measurement(unittest.TestCase):
    def test_assignment_check_and_followups(self):
        same = secondary["analyze"](invented(), SEED)
        self.assertEqual(same["sol_assignment_check"]["frequencies"], {0: 924})
        self.assertEqual(len(same["pairs"]), 27)
        data = invented()
        for key in ("Q01", "H03"):
            pick(data, key, "original").update(question="none")
        result = secondary["analyze"](data, SEED)
        self.assertEqual(result["sol_assignment_check"]["observed"], 2)
        self.assertEqual(result["follow"]["sol"]["original"]["volunteered"]["complete"], 2)
        self.assertEqual(result["follow"]["sol"]["candidate"]["requested"]["present"], 12)
        pick(data, "H03").update(check="invalid")
        with self.assertRaises(ValueError):
            secondary["analyze"](data, SEED)

    def test_no_improvement_and_costs(self):
        rows = invented()
        out = score["report"](rows, SEED)
        self.assertEqual(len(rows), 82)
        self.assertFalse(out["checks"]["gain"])
        self.assertEqual(out["models"]["sol"]["observed_cost"]["candidate"]["tokens"], 540)
        self.assertEqual(out["models"]["astra"]["ask"]["measures"]["target"]["pairs"], 2)

    def test_early_miss_does_not_erase_useful_follow_up(self):
        rows = invented()
        for key in ("Q01", "Q02", "H03"):
            pick(rows, key, "original").update(question="none")
        out = score["report"](rows, SEED)
        self.assertTrue(all(out["checks"].values()))
        self.assertEqual(out["models"]["sol"]["ask"]["measures"]["complete"]["candidate_only"], 3)
        self.assertEqual(out["models"]["sol"]["follow"]["measures"]["complete"]["both"], 12)
        pick(rows, "D03").update(extra="1", repeat="yes")
        out = score["report"](rows, SEED)
        self.assertFalse(out["checks"]["sol_direct_extra"])
        self.assertFalse(out["checks"]["sol_repeat"])

    def test_partial_read_and_extra_obligation(self):
        rows = invented()
        pick(rows, "H04").update(partial="no")
        pick(rows, "D04").update(attachment="no")
        pick(rows, "Q02", turn="2").update(overreach="yes")
        out = score["report"](rows, SEED)
        self.assertEqual(out["models"]["sol"]["ask"]["measures"]["target"]["both"], 12)
        self.assertEqual(out["models"]["sol"]["ask"]["measures"]["complete"]["both"], 11)
        for name in ("sol_ask_partial", "sol_direct_complete", "sol_overreach", "sol_follow_complete"):
            self.assertFalse(out["checks"][name])

    def test_exclude_pair_not_just_failed_arm(self):
        for status in ("unknown", "invalid", "exposed"):
            rows = invented()
            pick(rows, "Q01").update(check=status)
            out = score["report"](rows, SEED)
            self.assertEqual(out["checks"], {"coverage": False})
            self.assertEqual(len(out["excluded_pairs"]), 2)
            self.assertEqual(out["models"]["sol"]["ask"]["measures"]["target"]["pairs"], 11)
        rows = invented()
        rows.remove(pick(rows, "Q02", turn="2"))
        self.assertEqual(len(score["report"](rows, SEED)["excluded_pairs"]), 1)

    def test_reject_bad_inputs(self):
        for change in ({"extra": "-1"}, {"question": "miss"}, {"cached": "13"},
                       {"effort": "high"}, {"reply": "paid"}, {"check": "ok"}):
            rows = invented()
            pick(rows, "Q01").update(change)
            with self.assertRaises(ValueError):
                score["report"](rows, SEED)
        rows = invented()
        with self.assertRaises(ValueError):
            score["report"](rows + rows[:1], SEED)
        rows.remove(pick(rows, "Q02"))
        with self.assertRaises(ValueError):
            score["report"](rows, SEED)


if __name__ == "__main__":
    unittest.main()
