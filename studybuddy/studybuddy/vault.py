"""Read-only, Recall-only checkout of the second-brain vault.

Blob-filtered clone with --no-checkout, then a non-cone sparse checkout of
/Recall/: no other file's content is ever downloaded or written to disk.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .config import Settings


def _git(s: Settings, *args: str, cwd: Path | None = None) -> str:
    env = dict(os.environ)
    if s.git_ssh_command:
        env["GIT_SSH_COMMAND"] = s.git_ssh_command
    r = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed: {(r.stderr or r.stdout).strip()[-400:]}")
    return r.stdout


def update(s: Settings) -> Path:
    """Clone on first run, fast-forward pull afterwards. Returns the Recall/ path."""
    if not s.vault_repo:
        raise RuntimeError("VAULT_REPO is not set")
    d = s.vault_dir
    if not (d / ".git").is_dir():
        d.parent.mkdir(parents=True, exist_ok=True)
        _git(s, "clone", "--quiet", "--filter=blob:none", "--no-checkout",
             "--branch", s.vault_branch, s.vault_repo, str(d))
        _git(s, "sparse-checkout", "set", "--no-cone", "/Recall/", cwd=d)
        _git(s, "checkout", "--quiet", s.vault_branch, cwd=d)
    else:
        _git(s, "pull", "--quiet", "--ff-only", cwd=d)
    return d / "Recall"
