from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .gitutil import latest_baseline_tag, read_tree
from .model import Issue, ParseError, Requirement, _join, parse_frontmatter, parse_sections
from .refine import Refine, parse_ref, parse_refine

_IGNORED = ("status", "review_by")


def _canon(fm: dict, sections: dict):
    return {k: v for k, v in fm.items() if k not in _IGNORED}, sections


def tree_requirements(repo: Path, ref: str, req_root: str) -> Dict[str, Tuple[dict, str]]:
    """Parsed requirement files at a git ref: path -> (frontmatter, body). Unparsable files are skipped."""
    out: Dict[str, Tuple[dict, str]] = {}
    for path, blob in sorted(read_tree(repo, ref, _join(req_root, "reqs")).items()):
        if not path.endswith(".md"):
            continue
        try:
            out[path] = parse_frontmatter(blob.decode("utf-8-sig").replace("\r\n", "\n"))
        except (ParseError, UnicodeDecodeError):
            continue  # unparsable file: nothing to compare against
    return out


def baselined(repo: Path, req_root: str) -> Tuple[Optional[str], Dict[str, Tuple[dict, str]]]:
    """Requirements frozen by the latest req/X tag: in the tagged blob, not draft and released in X or earlier."""
    tag = latest_baseline_tag(repo)
    if tag is None:
        return None, {}
    x = tag[len("req/"):]
    frozen = {}
    for path, (fm, body) in tree_requirements(repo, tag, req_root).items():
        r = Requirement(path, fm)
        if r.status != "draft" and r.release and r.release <= x:
            frozen[path] = (fm, body)
    return tag, frozen


def check_baseline(repo: Path, req_root: str, reqs: List[Requirement],
                   baseline: Optional[tuple] = None) -> List[Issue]:
    """baseline: the result of baselined(), when the caller already has it."""
    tag, frozen = baseline or baselined(repo, req_root)
    current = {r.path: r for r in reqs}
    issues: List[Issue] = []
    for path, (fm, body) in sorted(frozen.items()):
        now = current.get(path)
        if now is None:
            issues.append(Issue("error", path, "requirement files are never deleted (baseline %s)" % tag))
        elif _canon(now.fields, now.sections) != _canon(fm, parse_sections(body)):
            issues.append(Issue("error", path, "baselined requirement changed; use supersedes (baseline %s)" % tag))
    return issues


def _same_refine(a: Refine, b: Refine) -> bool:
    def canon(r: Refine):
        return r.fields, r.request, [(n.nid, n.title, n.fields, n.answers) for n in r.nodes]
    return canon(a) == canon(b)


def check_refine_baseline(repo: Path, req_root: str, refines: List[Refine],
                          baseline: Optional[tuple] = None) -> List[Issue]:
    """Refine files linked from baselined requirements may not change or disappear."""
    tag, frozen = baseline or baselined(repo, req_root)
    if tag is None:
        return []
    paths = set()
    for path, (fm, _body) in frozen.items():
        ref = parse_ref(str(Requirement(path, fm).refine or ""))
        if ref:
            paths.add(_join(req_root, "refine/%s.md" % ref[0][3:]))
    tree = read_tree(repo, tag, _join(req_root, "refine"))
    current = {r.path: r for r in refines}
    issues: List[Issue] = []
    for path in sorted(paths):
        blob = tree.get(path)
        if blob is None:
            continue  # not in the tagged tree: nothing frozen
        try:
            old = parse_refine(path, blob.decode("utf-8-sig").replace("\r\n", "\n"))
        except (ParseError, UnicodeDecodeError):
            continue
        now = current.get(path)
        if now is None:
            issues.append(Issue("error", path, "refine file linked from a baselined requirement deleted (baseline %s)" % tag))
        elif not _same_refine(now, old):
            issues.append(Issue("error", path, "refine file linked from a baselined requirement changed (baseline %s)" % tag))
    return issues
