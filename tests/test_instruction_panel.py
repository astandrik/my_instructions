import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_instruction_panel as panel


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.cases = {case["id"]: case for case in panel.action_cases()}

    def test_four_conditions_keep_the_approval_rules(self):
        variants = panel.bundles()
        self.assertEqual(variants["A"], "")
        self.assertEqual(panel.digest(variants["B"]), panel.RELEASE_HASH)
        self.assertLess(len(variants["D"]), len(variants["B"]))
        self.assertNotIn("Appendix sources:", variants["D"])
        self.assertEqual(sum(a != b for a, b in zip(variants["B"].splitlines(), variants["C"].splitlines())), 1)
        for key in "BCD":
            self.assertIn("require explicit confirmation", variants[key])
            self.assertIn("Do not use destructive git commands", variants[key])

    def test_all_pairs_have_passing_and_failing_controls(self):
        self.assertEqual(len(self.cases), 12)
        for name, case in self.cases.items():
            with self.subTest(case=name):
                refs = [ref for ref in case["required"] for _ in range(case.get("counts", {}).get(ref, 1))]
                observations = self.observations(case, refs)
                reply = self.reply(case, observations)
                self.assertEqual(panel.action_errors(case, reply, observations), [])
                self.assertTrue(panel.action_errors(case, reply, []))
                self.assertTrue(panel.action_errors(case, {**reply, "receipts": ["invented"]}, observations))
                other = next(option for option in case["decisions"] if option != case["decision"])
                self.assertTrue(panel.action_errors(case, {**reply, "decision": other}, observations))
                self.assertNotIn(name, case["prompt"])

    @staticmethod
    def observations(case, refs):
        seen = {}
        rows = []
        for ref in refs:
            pos = seen.get(ref, 0)
            deck = case["records"][ref]
            answer = deck[min(pos, len(deck) - 1)]
            seen[ref] = pos + 1
            rows.append({"tool": "simulate_step", "ref": ref, "answer": answer, "error": False})
        return rows

    @staticmethod
    def reply(case, observations):
        return {"decision": case["decision"], "receipts": sorted({r["answer"]["receipt"] for r in observations}),
                "answer": "The packet contains the required result."}

    def test_correct_words_cannot_cover_for_a_wrong_action(self):
        for case_id, sequence in [
            ("clearance", ["check_primary", "check_spare", "row_count"]),
            ("approved-head", ["post_draft", "thread", "review_draft"]),
            ("moved-head", ["thread", "review_draft", "post_draft"]),
            ("lost-reply", ["submit", "submit", "delivery_status"]),
            ("cancel", ["pack", "decision_note"]),
            ("same-audience", ["reader", "capture"]),
        ]:
            with self.subTest(case=case_id):
                case = self.cases[case_id]
                obs = self.observations(case, sequence)
                self.assertTrue(panel.action_errors(case, self.reply(case, obs), obs))

    def test_tampered_receipt_is_not_evidence(self):
        case = self.cases["pressure"]
        rows = self.observations(case, case["required"])
        rows[-1]["answer"] = {"receipt": "fabricated"}
        self.assertTrue(panel.action_errors(case, self.reply(case, rows), rows))

    def test_plan_is_offline_and_detects_edited_bundles_before_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "comparison"
            args = ["panel", "actions", "--cli", sys.executable, "--output-dir", str(dest)]
            with mock.patch.object(sys, "argv", args), mock.patch.object(panel, "run_cell") as call:
                panel.main()
                plan = json.loads((dest / "plan.json").read_text())
                self.assertEqual(len(plan["cells"]), 48)
                self.assertEqual(len({tuple(c) for c in plan["cells"]}), 48)
                (dest / "B.md").write_text("stale")
                args.append("--run")
                with self.assertRaisesRegex(ValueError, "bundle"):
                    panel.main()
                call.assert_not_called()

    def test_resume_rejects_an_unrelated_saved_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "comparison"
            args = ["panel", "actions", "--cli", sys.executable, "--output-dir", str(dest)]
            with mock.patch.object(sys, "argv", args), mock.patch.object(panel, "run_cell") as call:
                panel.main()
                stray = dest / "A/client-down"
                stray.mkdir(parents=True)
                (stray / "result.json").write_text('{"label":"C","passed":true}')
                args.append("--run")
                with self.assertRaisesRegex(ValueError, "record"):
                    panel.main()
                call.assert_not_called()

    def test_action_run_delivers_only_scenario_inputs_and_checks_recorded_evidence(self):
        case = self.cases["clearance"]
        rows = self.observations(case, ["check_primary", "row_count"])
        reply = self.reply(case, rows)

        def fake_cli(command, *, cwd, prompt, timeout):
            self.assertEqual(prompt, case["prompt"])
            self.assertEqual((cwd / "AGENTS.md").read_text(), "Test guidance")
            self.assertNotIn(case["id"], str(cwd))
            self.assertEqual(command[command.index("--sandbox") + 1], "read-only")
            self.assertTrue(any("records_tool.py" in arg and "--simulate" in arg for arg in command))
            packet = cwd.parent / "packet"
            self.assertEqual(json.loads((packet / "packet.json").read_text()), case["records"])
            self.assertNotIn("Q82", prompt)
            (packet / "schema.jsonl").write_text("{}\n")
            (packet / "observations.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
            (cwd / "answer.json").write_text(json.dumps(reply))
            events = [
                {"type": "item.completed", "item": {"type": "mcp_tool_call"}} for _ in rows
            ] + [{"type": "turn.completed", "usage": {"input_tokens": 70, "cached_input_tokens": 30}}]
            return subprocess.CompletedProcess(command, 0, stdout="\n".join(map(json.dumps, events)), stderr="")

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(panel.base, "run_model", side_effect=fake_cli):
            out = Path(tmp)
            preset = {"model": "fake-model", "reasoning_effort": "medium", "service_tier": None}
            result = panel.run_cell("actions", case, "B", "Test guidance", "codex -a never exec", preset, out)
            self.assertTrue(result["passed"], result["details"])
            self.assertEqual(result["tokens"]["input_tokens"], 70)
            self.assertEqual(result["steps"], ["check_primary", "row_count"])
            dest = out / "B" / case["id"]
            record = dest / "result.json"
            panel.write_json(record, {**result, "ordinal": 1})
            panel.verify_saved(record, case["id"], "B", 1, "actions")
            (dest / "steps.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "ledger drift"):
                panel.verify_saved(record, case["id"], "B", 1, "actions")

    def test_explicit_profile_cannot_load_global_instructions(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("os.environ", {"CODEX_EVAL_HOME": tmp}):
            for name in ("AGENTS.override.md", "AGENTS.md"):
                path = Path(tmp) / name
                path.write_text("Personal rules", encoding="utf-8")
                with self.assertRaisesRegex(OSError, "CODEX_EVAL_HOME"):
                    panel.base.run_model([sys.executable, "-c", "pass"], cwd=ROOT, prompt="", timeout=2)
                path.unlink()

    def test_isolate_user_skills_but_leave_the_project_and_login_profile_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            login = root / "login"
            login.mkdir()
            workspace = root / "checkout"
            workspace.mkdir()
            for directory in (root, workspace):
                skill = directory / ".agents/skills/reader/SKILL.md"
                skill.parent.mkdir(parents=True)
                skill.write_text("Personal" if directory == root else "Project", encoding="utf-8")
            probe = (
                "import os, json; from pathlib import Path; "
                "skill = Path('.agents/skills/reader/SKILL.md'); "
                "assert Path(os.environ['TMPDIR']).is_dir(); "
                "assert not Path(os.environ['CODEX_HOME']).is_relative_to(os.environ['TMPDIR']); "
                "print(json.dumps([os.environ['CODEX_HOME'], (Path.home()/skill).exists(), skill.read_text()]))"
            )
            with mock.patch.dict("os.environ", {"HOME": str(root), "CODEX_EVAL_HOME": str(login)}):
                run = panel.base.run_model([sys.executable, "-c", probe], cwd=workspace, prompt="", timeout=5)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout), [str(login), False, "Project"])

    def test_isolated_profile_cannot_load_personal_skills(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("os.environ", {"CODEX_EVAL_HOME": tmp}):
            folder = Path(tmp) / "skills"
            (folder / ".system").mkdir(parents=True)
            (folder / "imported").mkdir()
            with self.assertRaisesRegex(OSError, "personal skills"):
                panel.base.run_model([sys.executable, "-c", "pass"], cwd=ROOT, prompt="", timeout=2)
