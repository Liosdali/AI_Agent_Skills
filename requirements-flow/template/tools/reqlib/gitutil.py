from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class GitError(Exception):
    pass


def git(repo: Path, *args: str) -> bytes:
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(repo), capture_output=True)
    if r.returncode != 0:
        raise GitError(r.stderr.decode("utf-8", "replace").strip())
    return r.stdout


def _text(b: bytes) -> str:
    return b.decode("utf-8", "replace")


def ref_exists(repo: Path, ref: str) -> bool:
    try:
        git(repo, "rev-parse", "--verify", "--quiet", ref + "^{commit}")
        return True
    except GitError:
        return False


def latest_baseline_tag(repo: Path) -> Optional[str]:
    tags = [t for t in _text(git(repo, "tag", "--list", "req/*")).split("\n") if t.strip()]
    return max(tags) if tags else None


def read_tree(repo: Path, ref: str, prefix: str) -> Dict[str, bytes]:
    names = git(repo, "ls-tree", "-r", "-z", "--name-only", ref, "--", prefix).split(b"\0")
    return {n: git(repo, "show", "%s:%s" % (ref, n)) for n in map(_text, names) if n}


def changed_files(repo: Path, base: str, prefix: str) -> Tuple[List[str], List[str]]:
    out = git(repo, "diff", "--name-status", "--no-renames", base + "...HEAD", "--", prefix)
    changed: List[str] = []
    deleted: List[str] = []
    for line in _text(out).split("\n"):
        status, _, path = line.partition("\t")
        if path:
            (deleted if status == "D" else changed).append(path)
    return changed, deleted


def dirty(repo: Path, prefix: str) -> bool:
    """True if files under prefix have uncommitted or untracked changes."""
    return bool(git(repo, "status", "--porcelain", "--", prefix).strip())


def last_commit_email(repo: Path, path: str) -> Optional[str]:
    return _text(git(repo, "log", "-1", "--format=%ae", "--", path)).strip() or None


def current_branch(repo: Path) -> str:
    return os.environ.get("GITHUB_HEAD_REF") or _text(git(repo, "rev-parse", "--abbrev-ref", "HEAD")).strip()
