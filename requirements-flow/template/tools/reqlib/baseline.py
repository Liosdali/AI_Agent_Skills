from __future__ import annotations

from pathlib import Path
from typing import List

from .gitutil import latest_baseline_tag, read_tree
from .model import Issue, ParseError, Requirement, _join, parse_frontmatter, parse_sections

_IGNORED = ("status", "review_by")


def _canon(fm: dict, sections: dict):
    return {k: v for k, v in fm.items() if k not in _IGNORED}, sections


def check_baseline(repo: Path, req_root: str, reqs: List[Requirement]) -> List[Issue]:
    tag = latest_baseline_tag(repo)
    if tag is None:
        return []
    current = {r.path: r for r in reqs}
    issues: List[Issue] = []
    for path, blob in sorted(read_tree(repo, tag, _join(req_root, "reqs")).items()):
        if not path.endswith(".md"):
            continue
        try:
            fm, body = parse_frontmatter(blob.decode("utf-8-sig").replace("\r\n", "\n"))
        except (ParseError, UnicodeDecodeError):
            continue  # unparsable baseline file: nothing to compare against
        now = current.get(path)
        if now is None:
            issues.append(Issue("error", path, "requirement files are never deleted (baseline %s)" % tag))
        elif _canon(now.fields, now.sections) != _canon(fm, parse_sections(body)):
            issues.append(Issue("error", path, "baselined requirement changed; use supersedes (baseline %s)" % tag))
    return issues
