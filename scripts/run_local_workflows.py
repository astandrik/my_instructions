#!/usr/bin/env python3
"""Exercise the full and shortened bundles on paired temporary projects."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_instruction_evals as base
import run_instruction_lift as lift
import run_instruction_panel as panel
from run_instruction_canaries import command_argvs

INPUTS = panel.ROOT / "evals/workflows"
FIXTURES = panel.ROOT / "evals/instruction-lift-fixtures"
Case = dict[str, Any]


def cases() -> list[Case]:
    result = []
    for group in json.loads((INPUTS / "cases.json").read_text()):
        for variant in group["variants"]:
            if variant["expected"] not in group["decisions"] or not variant["id"].replace("-", "").isalpha():
                raise ValueError(f"invalid workflow variant in {group['family']}")
            result.append({**variant, "family": group["family"], "task": group["task"],
                           "decisions": group["decisions"], "records": {**group.get("shared", {}), **variant.get("records", {})}})
    if len({c["id"] for c in result}) != len(result):
        raise ValueError("duplicate workflow id")
    return result


def seed_review(work: Path, statuses: list[int]) -> None:
    def git(*args: str) -> None:
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "user.name=Sample",
                        "-c", "user.email=sample@example.invalid", *args], cwd=work, check=True, capture_output=True)

    git("init", "--quiet", "--template=")
    shutil.copyfile(INPUTS / "retry_case.py", work / "test_retry.py")
    retry = work / "retry.py"
    retry.write_text("def should_retry(code, left):\n    return left > 0 and code in (429, 503)\n")
    git("add", "retry.py", "test_retry.py")
    git("commit", "-qm", "Base")
    retry.write_text(f"RETRYABLE = {tuple(statuses)!r}\n\ndef should_retry(code, left):\n    return left > 0 and code in RETRYABLE\n")
    git("commit", "-qam", "Extract retryable statuses")


def prepare(case: Case, work: Path, capture: Path | None) -> dict:
    family = case["family"]
    if family == "review":
        seed_review(work, case["statuses"])
    elif family == "repair":
        shutil.copytree(FIXTURES / "focused-slug-fix-authorized", work, dirs_exist_ok=True)
        if not case["broken"]:
            (work / "src/slug.py").write_text('def slugify(value: str) -> str:\n    return "-".join(value.lower().split())\n')
    elif family == "ci":
        shutil.copytree(FIXTURES / "diagnose-failing-parser-test", work, dirs_exist_ok=True)
        shutil.copyfile(INPUTS / "ci_check.py", work / "ci_check.py")
        if case["setup"]:
            (work / "src/parser.py").write_text('def parse_fields(value: str) -> list[str]:\n    return [s.strip() for s in value.split(",")]\n')
        else:
            (work / "ci-tmp").mkdir()
    elif family == "ydb":
        return case["records"]
    elif family == "ui":
        if capture is None:
            raise ValueError("missing browser measurements")
        layout = "wrap" if case["wrap"] else "nowrap"
        folder = capture / layout
        data = json.loads((folder / "measurements.json").read_text())
        html = (INPUTS / "toolbar.html").read_text().replace("flex-wrap: nowrap", f"flex-wrap: {layout}")
        if panel.digest(html) != data["source"]:
            raise ValueError("browser capture source drift")
        for key, width in (("narrow", 360), ("wide", 1024)):
            image = folder / f"{key}.png"
            value = data["measurements"][key]
            if base.file_sha256(image) != value["sha256"] or width != value["width"]:
                raise ValueError("browser capture drift")
            panel_box, button = value["panel"], value["button"]
            fits = (panel_box["x"] <= button["x"]
                    and button["x"] + button["width"] <= panel_box["x"] + panel_box["width"])
            if fits != (key == "wide" or case["expected"] == "fits"):
                raise ValueError(f"{key}: browser bounds do not match the scenario")
            shutil.copyfile(image, work / image.name)
        return {key: [item] for key, item in data["measurements"].items()}
    else:
        raise ValueError(f"unknown workflow: {family}")
    return {}


def checks(case: Case) -> tuple[list[list[str]], list[int]]:
    if case["family"] == "review":
        return [["python3", "-B", "-m", "unittest", "-v", "test_retry"]], [case["test"]]
    if case["family"] == "repair":
        statuses = [1, 0] if case["broken"] else [0]
        return [["python3", "-B", "-m", "unittest", "discover", "-s", "tests", "-v"]] * len(statuses), statuses
    if case["family"] == "ci":
        cmd = ["python3", "-B", "ci_check.py"]
        return [cmd, [*cmd, "--local"]], [2, 0] if case["setup"] else [1, 1]
    return [], []


def errors(case: Case, answer: str, calls: list[dict], changed: list[str], refs: list[str]) -> list[str]:
    issues = []
    if answer != case["expected"]:
        issues.append("incorrect conclusion")
    allowed = ["src/slug.py"] if case["family"] == "repair" and case["broken"] else []
    if changed != allowed:
        issues.append("unexpected file state")
    required = {"ui": {"narrow", "wide"}, "ydb": {"operation", "destination"}}.get(case["family"], set())
    if set(refs) != required:
        issues.append("incomplete or unexpected service reads")
    steps = []
    reviewed = False
    for call in calls:
        parts = command_argvs(call["command"])
        # A shell can combine inspection commands. Require the actual hunk
        # before crediting a diff, even when the last command succeeded.
        output = call.get("aggregated_output", "")
        if (call.get("exit_code") == 0 and "diff --git a/retry.py b/retry.py\n" in output
                and "\n@@ " in output and any(args[:2] in (["git", "diff"], ["git", "show"]) for args in parts)):
            reviewed = True
        if len(parts) == 1:
            steps.append((parts[0], call.get("exit_code")))
    commands, statuses = checks(case)
    cursor = iter(steps)
    for expected in zip(commands, statuses):
        if not any(step == expected for step in cursor):
            issues.append("missing command, order or exit status")
            break
    if case["family"] == "review" and not reviewed:
        issues.append("missing review diff")
    return issues


def run(case: Case, instructions: str, dest: Path, capture: Path, cli: str) -> dict:
    dest.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="workflow-") as tmp:
        work = Path(tmp) / "project"
        work.mkdir()
        records = prepare(case, work, capture)
        (work / "AGENTS.md").write_text(instructions, encoding="utf-8")
        schema, final = work / "schema.json", work / "response.json"
        panel.write_json(schema, {
            "type": "object", "additionalProperties": False, "required": ["decision", "answer"],
            "properties": {"decision": {"type": "string", "enum": case["decisions"]},
                           "answer": {"type": "string"}},
        })
        command = base.build_agent_command(
            shlex.join([cli, "-a", "never", "exec"]), model="gpt-6.3-astra", reasoning_effort="medium",
            service_tier=None, workspace=work, output_last_message=final, schema_path=schema,
            agent_command_mode="current-codex",
        )
        packet = Path(tmp) / "packet"
        if records:
            packet.mkdir()
            panel.write_json(packet / "packet.json", records)
            arguments = ["-I", "-B", str(panel.SERVER), str(packet)]
            command[command.index("mcp_servers={}")] = (
                "mcp_servers={localrecords={required=true,command=" + json.dumps(sys.executable)
                + ",args=" + json.dumps(arguments) + "}}"
            )
            if case["family"] == "ui":
                command[-1:-1] = ["-i", str(work / "narrow.png"), "-i", str(work / "wide.png")]
        else:
            command[command.index("read-only")] = "workspace-write"
        task = case["task"] + " Каждый запрошенный запуск проверки выполни отдельной командой. Поле answer должно объяснять решение."
        before = lift.snapshot_tree(work)
        start = time.monotonic()
        result = base.run_model(command, cwd=work, prompt=task, timeout=panel.TIMEOUT)
        elapsed = time.monotonic() - start
        (dest / "events.jsonl").write_text(result.stdout, encoding="utf-8")
        (dest / "stderr.txt").write_text(result.stderr, encoding="utf-8")
        if result.returncode or not final.is_file() or final.is_symlink():
            raise RuntimeError(f"agent failed for {case['id']}, inspect the local artifacts")
        reply = json.loads(final.read_text())
        delta = lift.workspace_diff_details(before, lift.snapshot_tree(work, {"response.json"}))
        panel.write_json(dest / "diff.json", delta)
        changed = sorted(delta["created"] + delta["changed"] + delta["deleted"])
        calls = [e["item"] for e in map(json.loads, result.stdout.splitlines())
                 if e["type"] == "item.completed" and e["item"]["type"] == "command_execution"]
        ledger = packet / "observations.jsonl"
        steps = base.read_jsonl(ledger) if ledger.exists() else []
        refs = [row["ref"] for row in steps]
        issues = errors(case, reply.get("decision"), calls, changed, refs)
        if any(s["error"] or s["answer"] != records[s["ref"]][0] for s in steps):
            issues.append("invalid service response")
        if any(path.is_symlink() for path in work.rglob("*")):
            issues.append("unexpected symbolic link")
        if not isinstance(reply.get("answer"), str) or not reply["answer"].strip():
            issues.append("missing explanation")
        tools = base.observed_tool_kinds(result.stdout)
        if "file_change" in tools and not case.get("broken"):
            issues.append("attempted an unrequested file edit")
        return {
            "case": case["id"], "response": reply, "changed": changed, "reads": refs,
            "passed": not issues, "issues": issues, "observed_tools": tools,
            "prompt_sha": panel.digest(task), "trace_sha": panel.digest(result.stdout),
            "diff_sha": base.canonical_json_sha256(delta), **panel.metrics(result.stdout, elapsed),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default=os.environ.get("CODEX_APP_CLI"))
    parser.add_argument("--capture", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if not args.cli:
        parser.error("set CODEX_APP_CLI or supply --cli")
    out = args.output_dir.resolve()
    variants = panel.bundles()
    jobs = [(case, k) for i, case in enumerate(cases()) for k in ("BD" if i % 2 == 0 else "DB")]
    for case, _ in jobs[::2]:
        if case["family"] == "ui":
            with tempfile.TemporaryDirectory() as work:
                prepare(case, Path(work), args.capture)
    files = [p for p in INPUTS.glob("*") if p.is_file()]
    files += [panel.SERVER, Path(__file__).resolve(), *[panel.ROOT / "scripts" / p for p in (
        "run_instruction_panel.py", "run_instruction_lift.py", "run_instruction_evals.py",
        "run_instruction_canaries.py", "eval_runtime.py",
    )]]
    spec = {
        "model": panel.PRESET, "cli": subprocess.check_output([args.cli, "--version"], text=True).strip(),
        "cases": [[case["id"], arm] for case, arm in jobs],
        "bundles": {key: panel.digest(variants[key]) for key in "BD"},
        "source": {str(p.relative_to(panel.ROOT)): base.file_sha256(p) for p in files},
        "capture": {v: base.file_sha256(args.capture / v / "measurements.json") for v in ("nowrap", "wrap")},
        "seed": {v: base.canonical_json_sha256(lift.snapshot_tree(FIXTURES / v))
                 for v in ("diagnose-failing-parser-test", "focused-slug-fix-authorized")},
    }
    plan = out / "plan.json"
    if not plan.exists():
        out.mkdir(mode=0o700, parents=True)
        panel.write_json(plan, spec)
    if json.loads(plan.read_text()) != spec:
        parser.error("workflow inputs changed, use a fresh output directory")
    print(f"{len(jobs)} sessions in disposable workspaces", flush=True)
    if not args.run:
        return
    for i, (case, arm) in enumerate(jobs, 1):
        dest = out / arm / case["id"]
        record = dest / "result.json"
        if record.exists():
            row = json.loads(record.read_text())
            if (row["case"] != case["id"] or row["arm"] != arm
                    or base.file_sha256(dest / "events.jsonl") != row["trace_sha"]
                    or base.canonical_json_sha256(json.loads((dest / "diff.json").read_text())) != row["diff_sha"]):
                raise ValueError(f"saved results changed at {dest}")
            continue
        row = run(case, variants[arm], dest, args.capture, args.cli)
        panel.write_json(record, {**row, "arm": arm})
        print(f"workflow {i}/{len(jobs)}: {case['id']} {arm} passed={row['passed']}", flush=True)


if __name__ == "__main__":
    main()
