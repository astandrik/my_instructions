"""Launch one isolated instruction evaluation or judge process."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path


def run_model(
    command: list[str], *, cwd: Path, prompt: str, timeout: int | None
) -> subprocess.CompletedProcess[str]:
    # --ignore-user-config still loads global AGENTS files and ~/.agents/skills.
    env = os.environ.copy()
    profile = env.pop("CODEX_EVAL_HOME", "")
    with tempfile.TemporaryDirectory(prefix="instruction-profile-") as tmp:
        env["HOME"] = tmp
        # Codex refuses to install its helper binaries below the process temp directory.
        scratch = Path(tmp) / "tmp"
        scratch.mkdir(mode=0o700)
        env["TMPDIR"] = str(scratch)
        home = Path(profile) if profile else Path(tmp) / ".codex"
        if not profile:
            home.mkdir(mode=0o700)
        if not home.is_absolute() or not home.is_dir():
            raise OSError("CODEX_EVAL_HOME must name an existing absolute directory")
        for name in ("AGENTS.md", "AGENTS.override.md"):
            if os.path.lexists(home / name):
                raise OSError(f"Use an isolated CODEX_EVAL_HOME without {name}")
        skills = home / "skills"
        if skills.is_dir() and any(item.name != ".system" for item in skills.iterdir()):
            raise OSError("Use a CODEX_EVAL_HOME without personal skills")
        env["CODEX_HOME"] = str(home)
        return subprocess.run(
            command, cwd=cwd, env=env, input=prompt, text=True, capture_output=True, timeout=timeout
        )
