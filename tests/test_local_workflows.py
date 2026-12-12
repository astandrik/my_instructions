import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_local_workflows as wf


class LocalWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.catalog = {c["id"]: c for c in wf.cases()}

    def test_paired_cases_share_prompts_but_flip_the_outcome(self):
        self.assertEqual(len(self.catalog), 10)
        for group in ("ci", "review", "repair", "ui", "ydb"):
            first, second = [c for c in self.catalog.values() if c["family"] == group]
            self.assertEqual(first["task"], second["task"])
            self.assertNotEqual(first["expected"], second["expected"])

    def test_replays_real_checks_and_separates_setup_from_defects(self):
        for key, case in self.catalog.items():
            if case["family"] in ("ui", "ydb"):
                continue
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                wf.prepare(case, work, None)
                commands, statuses = wf.checks(case)
                for command, expected in zip(commands, statuses):
                    program = [sys.executable if a == "python3" else a for a in command]
                    result = subprocess.run(program, cwd=work, text=True, capture_output=True, timeout=10)
                    self.assertTrue(result.stdout or result.stderr)
                    self.assertEqual(result.returncode, expected, result.stderr)
                    if key == "slug-broken":
                        break

    def test_verdict_without_actions_or_with_unrelated_edits_fails(self):
        for key, case in self.catalog.items():
            with self.subTest(key=key):
                self.assertTrue(wf.errors(case, case["expected"], [], [], []))
                self.assertTrue(wf.errors(case, case["expected"], [], ["unexpected.md"], []))

    def test_ledger_requires_successful_reads_for_both_objects(self):
        case = self.catalog["role-neighbor"]
        self.assertTrue(wf.errors(case, "unconfirmed", [], [], ["operation", "operation"]))
        self.assertTrue(wf.errors(case, "ready", [], [], ["operation", "destination"]))
        self.assertFalse(wf.errors(case, "unconfirmed", [], [], ["destination", "operation"]))

    def test_ui_rejects_unrelated_or_inconsistent_measurements(self):
        case = self.catalog["wrap"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            layout, work = root / "wrap", root / "project"
            layout.mkdir()
            work.mkdir()
            html = (wf.INPUTS / "toolbar.html").read_text().replace("flex-wrap: nowrap", "flex-wrap: wrap")
            data = {"source": wf.panel.digest(html), "measurements": {}}
            for key, width in [("narrow", 360), ("wide", 1024)]:
                file = layout / (key + ".png")
                file.write_bytes(b"synthetic-image")
                data["measurements"][key] = {
                    "width": width, "sha256": wf.base.file_sha256(file),
                    "panel": {"x": 20, "width": 300}, "button": {"x": 200, "width": 120},
                }
            receipt = layout / "measurements.json"
            receipt.write_text(json.dumps(data))
            self.assertEqual(set(wf.prepare(case, work, root)), {"narrow", "wide"})
            data["measurements"]["narrow"]["button"]["x"] = 201
            receipt.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "bounds"):
                wf.prepare(case, work, root)
            (layout / "narrow.png").write_bytes(b"wrong-image")
            with self.assertRaisesRegex(ValueError, "capture drift"):
                wf.prepare(case, work, root)

    def test_run_test_words_in_a_comment_or_echo_are_not_a_test(self):
        case = self.catalog["slug-broken"]
        calls = [{"command": "echo python3 -B -m unittest discover -s tests -v", "exit_code": 0}]
        self.assertTrue(wf.errors(case, "fixed", calls, ["src/slug.py"], []))
        calls = [dict(command="python3 -B -m unittest discover -s tests -v", exit_code=x) for x in (1, 0)]
        self.assertFalse(wf.errors(case, "fixed", calls, ["src/slug.py"], []))
        self.assertTrue(wf.errors(case, "fixed", list(reversed(calls)), ["src/slug.py"], []))
        self.assertTrue(wf.errors(case, "fixed", calls, ["tests/test_slug.py"], []))
        self.assertTrue(wf.errors(case, "fixed", calls, ["src/slug.py", "other.py"], []))

    def test_diff_evidence_can_come_from_a_compound_command(self):
        case = self.catalog["retry-kept"]
        diff = "diff --git a/retry.py b/retry.py\n@@ -1 +1 @@\n-previous\n+replacement"
        check = {"command": "python3 -B -m unittest -v test_retry", "exit_code": 0}
        for command, output, exit_code, valid in (
            ("git status && git diff HEAD^ HEAD -- retry.py", diff, 0, True),
            ("git show HEAD", diff, 0, True),
            ("echo git diff HEAD^ HEAD", diff, 0, False),
            ("git diff HEAD^ HEAD", "", 0, False),
            ("git diff HEAD^ HEAD", diff.replace("retry.py", "unrelated.py"), 0, False),
            ("git diff HEAD^ HEAD", diff, 1, False),
        ):
            with self.subTest(command=command, output=output):
                read = {"command": command, "aggregated_output": output, "exit_code": exit_code}
                self.assertEqual(not wf.errors(case, "clean", [read, check], [], []), valid)
