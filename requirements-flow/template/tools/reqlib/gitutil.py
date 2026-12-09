from __future__ import annotations

import os
import subprocess
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .model import release_key


class GitError(Exception):
    pass


def git(repo: Path, *args: str, input: Optional[bytes] = None) -> bytes:
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(repo), capture_output=True,
                       input=input)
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


def is_ancestor(repo: Path, older: str, newer: str) -> bool:
    r = subprocess.run(["git", "merge-base", "--is-ancestor", older, newer], cwd=str(repo), capture_output=True)
    return r.returncode == 0


def baseline_tags(repo: Path) -> List[str]:
    """Every req/<release> tag of this clone."""
    return [t.strip() for t in _text(git(repo, "tag", "--list", "req/*")).split("\n") if t.strip()]


def latest_baseline_tag(repo: Path, tags: Optional[List[str]] = None) -> Optional[str]:
    """The newest req/<release> tag. Release names sort naturally (req/v9 before req/v10). When a tag whose
    name sorts lower was made later in history, history wins: the tag that contains the other one is newer."""
    tags = baseline_tags(repo) if tags is None else tags
    if not tags:
        return None
    ordered = sorted(tags, key=lambda t: release_key(t[len("req/"):]))
    latest = ordered[-1]
    if len(ordered) > 1:
        # tags the name-latest one does not reach: made later in history, or on a line of their own
        apart = {t.strip() for t in _text(git(repo, "tag", "--list", "req/*", "--no-merged", latest)).split("\n")}
        later = [t for t in ordered if t in apart and is_ancestor(repo, latest, t)]
        if later:
            return latest_baseline_tag(repo, later)
    return latest


def _batch(repo: Path, names: List[str]) -> List[Optional[bytes]]:
    """The blob behind each object name ('<sha>' or '<ref>:<path>'), with one git process for all of them.
    None for a name that is missing or is not a file."""
    if not names:
        return []
    data = git(repo, "cat-file", "--batch", input="".join(n + "\n" for n in names).encode("utf-8"))
    out: List[Optional[bytes]] = []
    pos = 0
    for _ in names:
        end = data.index(b"\n", pos)
        head = data[pos:end].split(b" ")
        if len(head) < 3 or not head[-1].isdigit():  # '<name> missing'
            out.append(None)
            pos = end + 1
            continue
        size = int(head[-1])
        out.append(data[end + 1:end + 1 + size] if head[-2] == b"blob" else None)
        pos = end + 1 + size + 1
    return out


def read_tree(repo: Path, ref: str, prefix: str) -> Dict[str, bytes]:
    """Every file under prefix at a ref: path -> bytes. Two git processes, however many files there are."""
    entries: List[Tuple[str, str]] = []
    for rec in git(repo, "ls-tree", "-r", "-z", ref, "--", prefix).split(b"\0"):
        meta, tab, name = rec.partition(b"\t")
        parts = meta.split()
        if tab and len(parts) == 3 and parts[1] == b"blob":
            entries.append((parts[2].decode("ascii"), _text(name)))
    blobs = _batch(repo, [sha for sha, _ in entries])
    return {name: blob for (_, name), blob in zip(entries, blobs) if blob is not None}


def read_files(repo: Path, ref: str, paths: List[str]) -> Dict[str, bytes]:
    """The named files at a ref, with one git process: path -> bytes. A path that is not there is left out."""
    blobs = _batch(repo, ["%s:%s" % (ref, p) for p in paths])
    return {p: b for p, b in zip(paths, blobs) if b is not None}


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


def remote_branches(repo: Path, base: str, max_age_days: Optional[int] = None,
                    today: Optional[date] = None) -> List[Tuple[str, str]]:
    """(name, short sha) of every remote-tracking branch that has commits the base does not have.
    When the base is itself a remote-tracking branch (origin/main), only branches of that remote are read:
    a fork's copy of the same branches is not other people's work. max_age_days leaves out branches whose
    last commit is older."""
    fmt = "%(refname:short)%09%(objectname:short)%09%(symref)%09%(committerdate:short)"
    scope = "refs/remotes"
    remote = base.split("/", 1)[0] if "/" in base else ""
    if remote and ref_exists(repo, "refs/remotes/" + base):
        scope = "refs/remotes/%s" % remote
    out = _text(git(repo, "for-each-ref", "--format=" + fmt, "--no-merged", base, scope))
    rows = [line.split("\t") for line in out.splitlines() if line.strip()]
    oldest = ((today or date.today()) - timedelta(days=max_age_days)).isoformat() if max_age_days else ""
    # a symbolic ref such as origin/HEAD only points at another branch
    return sorted((r[0], r[1]) for r in rows
                  if len(r) >= 2 and not (len(r) > 2 and r[2]) and r[0] != base
                  and not (oldest and len(r) > 3 and r[3] and r[3] < oldest))
