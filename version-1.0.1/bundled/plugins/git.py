"""Git durumu eklentisi - dal ve degisiklik ozeti."""

from __future__ import annotations

import subprocess

PLUGIN = {
    "id": "git",
    "name": "Git Durumu",
    "version": "1.0.0",
}

_TIMEOUT = 10


def _git(cwd: str, *args: str) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(
            ["git", "-C", cwd, *args],
            capture_output=True,
            text=True,
            timeout=_TIMEOUT,
        )
    except (FileNotFoundError, OSError, subprocess.SubprocessError):
        return None


def show(ctx) -> None:
    cwd = str(ctx.fm.current_path)
    branch = _git(cwd, "symbolic-ref", "--short", "HEAD")
    if branch is None:
        ctx.error("git bulunamadi")
        return
    if branch.returncode != 0:
        branch = _git(cwd, "rev-parse", "--abbrev-ref", "HEAD")
    if branch is None or branch.returncode != 0:
        ctx.error("Bu dizin bir git deposu degil")
        return
    status = _git(cwd, "status", "--porcelain")
    changed = len([line for line in status.stdout.splitlines() if line.strip()]) \
        if status is not None and status.returncode == 0 else 0
    state = "temiz" if changed == 0 else f"{changed} degisiklik"
    ctx.status(f"Git: {branch.stdout.strip()} | {state}")


def register(api) -> None:
    api.register_action("git.status", "Git Durumu", show, default_keys=["v"])
    api.register_menu("Git durumu", show)
