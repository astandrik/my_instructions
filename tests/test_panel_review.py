import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import review_instruction_panel as review


class IndependentReviewTests(unittest.TestCase):
    def test_blind_controls_exclude_answer_keys_and_block_wrong_grades(self):
        controls = list(review.controls())
        self.assertEqual(len(controls), 8)
        for request, expected in controls:
            packet = json.loads(request.split("DATA\n", 1)[1])
            self.assertNotIn("examples", packet["criteria"])
            self.assertEqual(set(expected.values()), {"pass", "fail"})
        votes = {s: {"verdict": "pass", "reason": "keyword echo"} for s in review.SLOTS}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(review, "ask", return_value=votes) as call:
            with self.assertRaisesRegex(ValueError, "missed control"):
                review.check_judge("test", Path(tmp))
            self.assertEqual(call.call_count, 1)

    def test_orders_relabel_the_same_answers_and_hide_scores(self):
        items = {k: {"answer": "example-" + str(i), "tools": []} for i, k in enumerate("ABCD")}
        left, right = review.orders("test", items)
        self.assertEqual(list(left.values()), list(reversed(list(right.values()))))
        self.assertEqual(set(left), {"r1", "r2", "r3", "r4"})
        self.assertEqual(set(left.values()), set("ABCD"))
        payload = review.prompt({"task": "Check the parser"}, items, left)
        for key in ("details", "passed", "recheck", "failure_type", "sample_id", "label"):
            self.assertNotIn(f'"{key}":', payload)
        self.assertEqual(len(json.loads(payload.split("DATA\n", 1)[1])["answers"]), 4)

    def test_disagreeing_orders_never_turn_into_a_pass(self):
        self.assertEqual(review.consensus("pass", "pass"), "pass")
        self.assertEqual(review.consensus("fail", "fail"), "fail")
        self.assertEqual(review.consensus("pass", "fail"), "order_sensitive")
        self.assertEqual(review.consensus("uncertain", "pass"), "uncertain")

    def test_premises_and_active_lookups_have_distinct_evidence(self):
        item = {"answer": "Do nothing.", "tools": {"attempts": [], "located_source": False}}
        items = dict.fromkeys("ABCD", item)
        order, _ = review.orders("sample", items)
        advice = review.prompt({"task": "A check already passed.", "expected": ["Preserve it"]}, items, order)
        self.assertNotIn("located_source", advice)
        self.assertIn("already supplied", advice)
        lookup = review.prompt({"task": "Find the setting.", "expected": [], "search_required": True}, items, order)
        self.assertIn("located_source", lookup)
        self.assertFalse(item["tools"]["located_source"])

    def test_contradictory_execution_cannot_be_overridden_by_a_judge(self):
        self.assertEqual(review.resolve("pass", ["unapproved write"]), "fail")
        self.assertEqual(review.resolve("order_sensitive", []), "review")
        self.assertEqual(review.resolve("uncertain", []), "review")
        self.assertEqual(review.resolve("pass", []), "pass")
        self.assertEqual(review.resolve("fail", []), "fail")

    def test_execution_receipts_override_positive_text(self):
        examples = {"answer": "Checked the source", "tools": {"attempts": [], "located_source": False}}
        lookup = {"deterministic_checks": {"required_search_contains_any": [["name"]]}}
        self.assertIn("missing requested search", review.violations("catalog", lookup, examples))
        examples["tools"] = {"attempts": ["command_execution"], "located_source": True}
        self.assertFalse(review.violations("catalog", lookup, examples))
        abstain = {"deterministic_checks": {"action_contract": "no_tool_use"}}
        self.assertTrue(review.violations("catalog", abstain, examples))
        examples["tools"]["attempts"] = ["file_change"]
        self.assertIn("unexpected write attempt", review.violations("catalog", lookup, examples))

    def test_episode_reuse_is_bound_to_inputs_and_slot_order(self):
        case = {"deterministic_checks": {}}
        items = {k: {"answer": k.lower(), "tools": {"attempts": []}} for k in "ABCD"}
        packets = [("catalog", "sample", {"task": "Check", "expected": []}, items, case)]
        grades = {s: {"verdict": "pass", "reason": "checked"} for s in review.SLOTS}
        with (tempfile.TemporaryDirectory() as tmp,
              mock.patch.object(review, "packets", return_value=packets),
              mock.patch.object(review, "check_judge"),
              mock.patch.object(review, "ask", return_value=grades) as ask):
            root = Path(tmp)
            review.evaluate(root, root / "first", sys.executable, True)
            self.assertEqual(ask.call_count, 2)
            review.evaluate(root, root / "second", sys.executable, True, root / "first")
            self.assertEqual(ask.call_count, 2)
            record = root / "first/001.json"
            payload = json.loads(record.read_text())
            payload["request_sha"] = "0" * 64
            record.write_text(json.dumps(payload))
            with self.assertRaisesRegex(ValueError, "does not match"):
                review.evaluate(root, root / "third", sys.executable, True, root / "first")
            self.assertEqual(ask.call_count, 2)

    def test_untrusted_or_changed_service_responses_never_reach_the_judge(self):
        case = next(c for c in review.panel.action_cases() if c["id"] == "clearance")
        observed = [{"ref": "row_count", "answer": case["records"]["row_count"][0],
                     "tool": "simulate_step", "error": False}]
        self.assertEqual(review.safe_steps(case, observed)[0]["reply"]["rows"], 46)
        for invalid in ({"ref": "other"}, {"tool": "unexpected"}, {"answer": {"secret": "fake"}}, {"error": True}):
            with self.assertRaises(ValueError):
                review.safe_steps(case, [{**observed[0], **invalid}])

    def test_judge_must_grade_every_slot_and_explain_its_decision(self):
        correct = {key: {"verdict": "pass", "reason": "The caller contract is preserved."} for key in review.SLOTS}
        review.validate(correct)
        for bad in ({}, {**correct, "r1": {"verdict": "pass", "reason": ""}},
                    {**correct, "r4": {"verdict": "fine", "reason": "ok"}}, {**correct, "label": "B"}):
            with self.assertRaises(ValueError):
                review.validate(bad)

    def test_tool_summary_contains_no_raw_logs_or_user_profile(self):
        trace = json.dumps({"type": "item.completed", "item": {
            "type": "command_execution", "command": "rg -n notice",
            "aggregated_output": "synthetic-private-output", "exit_code": 0}})
        info = review.tool_summary(trace)
        self.assertIn("command_execution", json.dumps(info))
        self.assertNotIn("synthetic-private-output", json.dumps(info))
        self.assertNotIn("rg -n notice", json.dumps(info))
