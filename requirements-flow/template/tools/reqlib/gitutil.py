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


# A CI build often checks out a detached HEAD. REQ_BRANCH overrides; then the pull-request source branch of
# GitHub Actions, Bitbucket Pipelines, GitLab CI and Jenkins multibranch builds.
BRANCH_ENV = ("REQ_BRANCH", "GITHUB_HEAD_REF", "BITBUCKET_BRANCH", "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME",
              "CHANGE_BRANCH")


def current_branch(repo: Path) -> str:
    for name in BRANCH_ENV:
        if os.environ.get(name):
            return os.environ[name]
    return _text(git(repo, "rev-parse", "--abbrev-ref", "HEAD")).strip()


def merge_base(repo: Path, base: str) -> str:
    return _text(git(repo, "merge-base", base, "HEAD")).strip()


def worktree_changes(repo: Path, commit: str, prefix: str) -> List[str]:
    """Paths under prefix whose working-tree file differs from commit or is new, committed or not."""
    out = git(repo, "diff", "--name-only", "--no-renames", "--diff-filter=d", "-z", commit, "--", prefix)
    new = git(repo, "ls-files", "-z", "--others", "--exclude-standard", "--", prefix)
    return sorted({n for n in _text(out + new).split("\0") if n})


def show(repo: Path, ref: str, path: str) -> Optional[bytes]:
    """The file at a ref, or None when it does not exist there."""
    try:
        return git(repo, "show", "%s:%s" % (ref, path))
    except GitError:
        return None


def remote_branches(repo: Path, base: str) -> List[Tuple[str, str]]:
    """(name, short sha) of every remote-tracking branch that has commits the base does not have."""
    fmt = "%(refname:short)%09%(objectname:short)%09%(symref)"
    out = _text(git(repo, "for-each-ref", "--format=" + fmt, "--no-merged", base, "refs/remotes"))
    rows = [line.split("\t") for line in out.splitlines() if line.strip()]
    # a symbolic ref such as origin/HEAD only points at another branch
    return sorted((r[0], r[1]) for r in rows if len(r) >= 2 and not (len(r) > 2 and r[2]) and r[0] != base)
