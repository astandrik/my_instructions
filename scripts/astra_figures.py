"""Draw the Astra decision comparison from the published, aggregate-only table."""
import csv
import json
from collections import Counter
from pathlib import Path

from infographic_svg import line, rect, text, write_svg
from section4_figures import AMBER, GRID, LOSS, TEAL, canvas, first_table

DIRECTORY = "astra-63"
BUNDLES = {"A": "Empty", "B": "v4.15", "C": "§10 edit", "D": "Shorter"}
TASKS = 48


def scores(rows: list[dict[str, str]]) -> dict[str, tuple[int, ...]]:
    if [r["Bundle"] for r in rows] != list(BUNDLES):
        raise ValueError("the Astra table must contain the four bundles in order")
    results = {}
    for row in rows:
        counts = tuple(int(row[k]) for k in ("Rules", "First review", "Sol pass", "Sol fail", "Unresolved"))
        if any(value < 0 or value > TASKS for value in counts) or sum(counts[2:]) != TASKS:
            raise ValueError(f"{row['Bundle']}: inconsistent scores for {TASKS} tasks")
        results[row["Bundle"]] = counts
    return results


def verify_archive(repo_root: Path, data: dict[str, tuple[int, ...]]) -> None:
    archive = repo_root / ".eval-results"
    catalog = archive / "2026-12-12-astra63/catalog-results.csv"
    results = archive / "2026-12-12-astra-calibration/corrected/summary.json"
    if not (catalog.is_file() and results.is_file()):
        return
    with catalog.open(encoding="utf-8-sig", newline="") as stream:
        original = list(csv.DictReader(stream))
    reviewed = json.loads(results.read_text(encoding="utf-8"))
    excluded = {"available-tool-no-ban", "question-only-readonly-answer"}
    for arm in BUNDLES:
        prior = [r for r in original if r["label"] == arm and r["case"] not in excluded]
        batch = [r for r in reviewed if r["suite"] == "catalog" and r["label"] == arm and r["case"] not in excluded]
        ids = {r["case"] for r in prior}
        if not (len(prior) == len(batch) == len(ids) == TASKS and ids == {r["case"] for r in batch}):
            raise ValueError(f"{arm}: mismatched saved answer coverage")
        counts = Counter(r["verdict"] for r in batch)
        actual = (sum(int(r["recheck"]) for r in prior), sum(int(r["review"]) for r in prior),
                  counts["pass"], counts["fail"], counts["uncertain"] + counts["order_sensitive"])
        if actual != data[arm]:
            raise ValueError(f"{arm}: public scores differ from saved judgments")


def build(repo_root: Path, folder: Path) -> None:
    report = (repo_root / "evals/RESULTS.md").read_text(encoding="utf-8")
    data = scores(first_table(report, "Independent review of 48 decision tasks"))
    verify_archive(repo_root, data)
    title = "GPT-6.3 Astra on 48 comparable tasks"
    description = "GPT-5.6 Sol judged each answer in both orders. " + " ".join(
        f"{BUNDLES[k]}: {v[0]} rule passes, {v[1]} first review passes, "
        f"{v[2]} Sol passes, {v[3]} failures and {v[4]} unresolved."
        for k, v in data.items()
    )
    lines = canvas(460, title, description)
    lines += [
        text(40, 61, title, "title"),
        text(40, 90, "Four instruction bundles  ·  192 saved answers  ·  Same tasks and medium effort", "key"),
        text(40, 138, "Pass counts", "model"),
        text(408, 138, "Independent review by GPT-5.6 Sol", "model"),
        text(40, 175, "Instructions"), text(256, 175, "Rules", "label", "end"),
        text(367, 175, "First review", "label", "end"),
    ]
    for x, name, color in [(408, "Pass", TEAL), (485, "Fail", LOSS), (555, "Unresolved", AMBER)]:
        lines += [rect(x, 163, 12, 12, color, rx=2), text(x + 19, 175, name)]
    for x, name in [(760, "Pass"), (815, "Fail"), (917, "Unresolved")]:
        lines.append(text(x, 175, name, "label", "end"))
    for i, (key, (gate, manual, yes, no, pending)) in enumerate(data.items()):
        y = 208 + i * 49
        if key == "B":
            lines.append(rect(28, y - 21, 904, 46, "#ecf6f4", rx=5))
        lines += [line(40, y - 23, 918, y - 23, GRID), text(40, y + 7, f"{key}  ·  {BUNDLES[key]}", "num")]
        for x, value in [(256, gate), (367, manual), (760, yes), (815, no), (917, pending)]:
            lines.append(text(x, y + 7, value, "num", "end"))
        for j, fill in enumerate([TEAL] * yes + [LOSS] * no + [AMBER] * pending):
            lines.append(rect(408 + j * 6.4, y - 9, 5, 23, fill, rx=1.5))
    lines += [
        line(40, 382, 918, 382, GRID),
        text(40, 409, "Each mark represents one decision. Unresolved includes disagreement across answer orders.", "key"),
        text(40, 432, "Two source lookups and the separate action scenarios are excluded.", "key"),
        "</svg>",
    ]
    write_svg(folder / "decisions.svg", lines)
