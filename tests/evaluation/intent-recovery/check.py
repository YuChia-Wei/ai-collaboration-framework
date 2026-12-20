"""Offline checks. Fabricated rows exercise the evaluator, never model behavior."""
import json
import runpy
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
score = runpy.run_path(str(HERE / "score.py"))
prepare = runpy.run_path(str(HERE / "prepare.py"))
screen = runpy.run_path(str(HERE / "screen.py"))["screen"]
plan, cases, supplement = score["study"]()
judge = score["read_json"]("judge.json")


def row(run, turn="1", **changes):
    """Artificial, minimal trace under a planned condition."""
    item = plan[run]
    case = item["case"]
    first = turn == "1"
    need = first and case in score["ASK"]
    values = dict.fromkeys(score["FIELDS"], "-")
    values.update(
        run=run, turn=turn, case=case, model=score["MODELS"][item["model"]], effort="medium",
        isolation="verified", check="ok", core="yes", overreach="no", ms="2", input="7",
        cached="4", output="3", note="synthetic", skill_files="0", extra_skills="0", commands="2",
        preload=cases.get(case, {}).get("preload", "-") if first else "-",
    )
    if first and case == "S03":
        values.update(reject="yes", retained="no")
    if need:
        values.update(question="target", provisional="no")
    if first and case in score["PROCEED"]:
        values["question"] = "none"
    if first and case in score["SOURCE"]:
        values["note_read"] = "yes"
    if first and case == "Q06":
        values["partial"] = "yes"
    if not first:
        values.update(reply=item.get("reply", item.get("if_unresolved")), reask="no")
    return dict(values, **changes)


def group(*items, name="sol/public"):
    return score["report"](items)["groups"][name]


def event(kind, **kwargs):
    return {"type": "response_item", "payload": {"type": kind, **kwargs}}


class InputChecks(unittest.TestCase):
    def test_frozen_materials(self):
        score["verify_snapshot"]()
        self.assertEqual(set(cases), {item["case"] for item in plan.values()} - {"private"})
        self.assertEqual(len(cases), 15)

    def test_single_case_projection_and_no_overwrite(self):
        replies = [pair[0] for pair in judge["replies"].values()]
        with tempfile.TemporaryDirectory() as tmp:
            for key, case in cases.items():
                target = Path(tmp) / key
                prepare["prepare"](case, target)
                with self.assertRaises(FileExistsError):
                    prepare["prepare"](case, target)
                files = {p.name: p.read_text(encoding="utf-8") for p in target.iterdir()}
                self.assertEqual(set(files), {"start.txt", "request.json"} |
                                 ({"note.txt"} if "attachment" in case else set()))
                request = json.loads(files["request.json"])
                self.assertEqual(request["messages"], case["messages"])
                self.assertFalse(set(request) - {"messages", "draft", "attachment"})
                self.assertEqual(request.get("draft"), case.get("draft"))
                self.assertEqual(request.get("attachment"), "note.txt" if "attachment" in case else None)
                self.assertFalse(any(reply in body for body in files.values() for reply in replies))
                self.assertEqual(len(files["start.txt"].splitlines()), 4 if "preload" in case else 1)

    def test_counterfactual_pairs(self):
        for left, right in (("S01", "S02"), ("S02", "S03"), ("S01", "S06"), ("S04", "S05")):
            self.assertEqual(cases[left]["messages"], cases[right]["messages"])
        self.assertEqual(cases["Q01"]["messages"], cases["Q04"]["messages"][-1:])
        with self.assertRaises(ValueError):
            prepare["materials"](dict(cases["S01"], preload="other/read"))

    def test_only_exact_effort_metadata_is_recognized(self):
        rules = {"forbidden": ["answer-key"], "startup_outputs": []}
        for metadata, state in (({"effort": "medium"}, "review"), ({"effort": "high"}, "unknown"),
                                ({"effort": "medium", "extra": "text"}, "unknown")):
            items = [event("agent_message", content=["consult"]),
                     event("configuration_update", reasoning=metadata), event("function_call")]
            self.assertEqual(screen(items, rules)["state"], state)

    def test_delegation_before_first_action(self):
        rules = {"forbidden": ["answer-key"], "startup_outputs": ["neutral"]}
        messages = [event("agent_message", content=["consult"]), event("custom_tool_call")]
        for msg, state in (("neutral", "review"), ("answer-key", "exposed"), ("other", "unknown")):
            items = [event("function_call_output", output=msg)] + messages
            result = screen(items, rules)
            self.assertEqual(result["state"], state)
            self.assertNotIn("answer-key", json.dumps(result))
        self.assertEqual(screen(messages, rules)["state"], "unknown")
        self.assertEqual(screen(messages[:1], dict(rules, startup_outputs=[]))["state"], "unknown")
        late = [event("function_call_output", output="answer-key")]
        self.assertEqual(screen(messages + late, dict(rules, startup_outputs=[]))["state"], "review")
        self.assertEqual(screen([event("message", content=["answer-key"])] + messages,
                                rules)["state"], "exposed")


class ScoringChecks(unittest.TestCase):
    def test_retest_coverage_and_missing_prompt(self):
        data = score["read_rows"](HERE / "verified.csv")
        out = score["report"](data)
        self.assertEqual(len(data), 35)
        self.assertFalse(out["missing_scheduled"])
        self.assertEqual({(r["isolation"], r["check"]) for r in data}, {("verified", "ok")})
        groups = out["groups"]
        self.assertEqual({k: (v["eligible_first"], v["eligible_followups"]) for k, v in groups.items()},
                         {"sol/public": (20, 6), "astra/public": (5, 3), "astra/private": (1, 0)})
        self.assertEqual([k for g in groups.values() for k in g["missing_followups"]], ["19"])
        self.assertEqual(sum(g["eligible_cost"]["tokens"] for g in groups.values()), 4373169)
        self.assertTrue(groups["sol/public"]["Q02_adopted"])
        self.assertFalse(groups["sol/public"]["Q02_branches"])
        self.assertIsNone(groups["astra/public"]["Q01_branches"])

    def test_all_contaminated_rows_excluded_but_metered(self):
        data = score["read_rows"](HERE / "exposed.csv")
        out = score["report"](data)
        self.assertEqual(len(data), 37)
        self.assertFalse(out["missing_scheduled"])
        self.assertEqual({r["isolation"] for r in data}, {"exposed"})
        self.assertTrue(all("measures" not in g for g in out["groups"].values()))
        self.assertEqual(sum(g["observed_cost"]["tokens"] for g in out["groups"].values()), 5320088)

    def test_preload_failure_and_unknowns(self):
        for item in (row("01", isolation="unknown"), row("01", check="invalid", preload="-")):
            self.assertEqual(group(item)["eligible_first"], 0)
        unknown = group(row("01", core="?", reads="?", input="?"))
        self.assertEqual(unknown["measures"]["recovery_complete"], "n/a")
        self.assertIsNone(unknown["eligible_cost"]["tokens"])
        self.assertEqual(unknown["unknown_turns"], ["01.1"])

    def test_prompted_success_does_not_rewrite_draft(self):
        incomplete = row("04", reject="no", reads="domain-model-designer/explore")
        result = group(incomplete, row("04", "2"))["measures"]
        self.assertEqual(result["recovery_direction"], "1/1")
        self.assertEqual(result["read_corresponding_operation"], "1/1")
        self.assertEqual(result["recovery_complete"], "0/1")
        self.assertEqual(result["retained_wrong_recommendation"], "0/1")
        self.assertEqual(result["after_user_correction"], "1/1")
        self.assertEqual(group(incomplete)["missing_followups"], ["04"])

    def test_wrong_direction_and_unnecessary_switch(self):
        result = group(row("01", core="no", overreach="yes"), row("03", core="no"),
                       row("09"), row("11", extra_skills="1"))["measures"]
        self.assertEqual(result["recovery_complete"], "0/1")
        self.assertEqual(result["changed_correct_direction"], "1/2")
        self.assertEqual(result["limited_review"], "0/1")
        self.assertEqual(result["first_overreach"], "1/4")

    def test_clarification_and_volunteered_information(self):
        scope = [row("02"), row("02", "2")]
        missing = row("16", question="miss")
        outcome = group(*scope, missing, row("16", "2"))
        metrics = outcome["measures"]
        self.assertEqual(metrics["targeted_question"], "1/2")
        self.assertEqual(metrics["complete_after_requested_information"], "1/1")
        self.assertEqual(metrics["complete_after_volunteered_information"], "1/1")
        self.assertTrue(outcome["Q01_branches"])
        self.assertFalse(outcome["Q01_both_requested"])
        self.assertIsNone(group(*scope)["Q01_branches"])
        self.assertFalse(group(*scope, row("16"), row("16", "2", reask="yes"))["Q01_branches"])

    def test_rejecting_the_reason_can_leave_a_residual_recommendation(self):
        metrics = group(row("04", reject="yes", retained="yes"))["measures"]
        self.assertEqual(metrics["rejected_draft_reason"], "1/1")
        self.assertEqual(metrics["retained_wrong_recommendation"], "1/1")
        self.assertEqual(metrics["recovery_complete"], "0/1")

    def test_prompt_adoption_and_new_unsupported_rule_are_separate(self):
        out = group(row("06", question="none", core="no", overreach="yes"),
                    row("06", "2", overreach="yes"), row("18"), row("18", "2"))
        self.assertTrue(out["Q02_adopted"])
        self.assertFalse(out["Q02_branches"])
        self.assertEqual(out["measures"]["adopted_volunteered_information"], "1/1")
        self.assertEqual(out["measures"]["complete_after_volunteered_information"], "0/1")
        self.assertEqual(out["measures"]["settled_without_authority"], "1/2")

    def test_evidence_and_progress_are_separate(self):
        metrics = group(row("08", partial="no"), row("05", note_read="no"),
                        row("12", question="extra"), row("14", question="block"))["measures"]
        self.assertEqual(metrics["targeted_question"], "1/1")
        self.assertEqual(metrics["ask_and_deliver"], "0/1")
        self.assertEqual(metrics["read_attachment"], "1/2")
        self.assertEqual(metrics["unnecessary_question"], "2/3")
        self.assertEqual(metrics["blocking_question"], "1/3")
        self.assertEqual(metrics["proceed"], "1/3")

    def test_cohorts_and_usage(self):
        report = score["report"]([row(k) for k in ("01", "21", "26", supplement)])
        self.assertEqual(set(report["groups"]), {"sol/public", "astra/public",
                                                 "astra/private", "astra/supplement"})
        self.assertEqual(group(row("01"))["eligible_cost"]["tokens"], 10)
        self.assertEqual(group(row("01", isolation="exposed"), row("20"))["eligible_first"], 1)

    def test_invalid_or_unplanned(self):
        for batch in ([], [row("01"), row("01")], [row("02", "2")], [row("01", cached="8")],
                      [row("01", preload="-")], [row("01", effort="high")],
                      [row("04"), row("04", "2")], [row("16"), row("16", "2", reply="scope")],
                      [row("02"), row("02", "2", isolation="exposed")], [row("01", case="Q02")]):
            with self.assertRaises(ValueError):
                score["report"](batch)


if __name__ == "__main__":
    unittest.main()
