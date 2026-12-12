import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import astra_figures


class AstraFigureTests(unittest.TestCase):
    def test_reject_incomplete_or_inconsistent_rows(self):
        rows = [
            {"Bundle": name, "Rules": "12", "First review": "42", "Sol pass": "40",
             "Sol fail": "5", "Unresolved": "3"} for name in "ABCD"
        ]
        self.assertEqual(len(astra_figures.scores(rows)), 4)
        for invalid in [rows[:-1], rows + rows[:1], [{**rows[0], "Sol pass": "41"}, *rows[1:]],
                        [{**rows[0], "Rules": "-1"}, *rows[1:]]]:
            with self.assertRaises(ValueError):
                astra_figures.scores(invalid)

    def test_checked_in_chart_and_standalone_freshness(self):
        script = ROOT / "scripts/build_readme_infographics.py"
        relative = Path("docs/assets/readme") / astra_figures.DIRECTORY / "decisions.svg"
        xml = ET.parse(ROOT / relative).getroot()
        self.assertEqual(xml.attrib["aria-labelledby"], "title desc")
        self.assertIn("48", xml.find("{*}title").text)
        self.assertIn("Sol", xml.find("{*}desc").text)
        self.assertIn(str(relative), (ROOT / "README.md").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "evals").mkdir()
            (root / "evals/RESULTS.md").write_bytes((ROOT / "evals/RESULTS.md").read_bytes())
            cmd = [sys.executable, "-B", str(script), "--astra-only"]
            subprocess.run(cmd, check=True, cwd=root, capture_output=True)
            graphic = root / relative
            self.assertEqual(graphic.read_bytes(), (ROOT / relative).read_bytes())
            subprocess.run(cmd + ["--check"], check=True, cwd=root, capture_output=True)
            graphic.write_text("<svg/>")
            result = subprocess.run(cmd + ["--check"], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("decisions.svg", result.stderr)
            self.assertEqual(graphic.read_text(), "<svg/>")
            self.assertFalse((root / ".eval-results").exists())

    def test_partial_saved_judgments_do_not_validate_a_complete_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            catalog = root / ".eval-results/2026-12-12-astra63/catalog-results.csv"
            scores = root / ".eval-results/2026-12-12-astra-calibration/corrected/summary.json"
            catalog.parent.mkdir(parents=True)
            scores.parent.mkdir(parents=True)
            catalog.write_text("label,case,recheck,review\nB,one,1,1\n")
            scores.write_text("[]")
            with self.assertRaisesRegex(ValueError, "coverage"):
                astra_figures.verify_archive(root, {})
