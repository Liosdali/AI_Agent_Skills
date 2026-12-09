"""Quality-review reports: <req-root>/reports/review/<branch>.md, written by req-check.

The reviewer (an agent) judges; a person fixes the text or keeps it with a reason; this module only gates:
an approved requirement needs a review of its current text, and no finding on it without a decision."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .gitutil import merge_base, ref_exists, show, worktree_changes
from .model import (Issue, ParseError, Requirement, _join, _value, parse_frontmatter, parse_sections,
                    read_text)

CRITERIA = ("necessary", "singular", "unambiguous", "complete", "verifiable", "feasible", "leaf", "consistent")
KINDS = ("fix", "ask")
LIVE = ("approved", "in-progress", "done")
_VOLATILE = ("status", "release", "review_by")  # changing these does not change what a reviewer read
_HEADING = re.compile(r"^### (Q\d+) · (%s) · (%s)$" % ("|".join(CRITERIA), "|".join(KINDS)))
_ENTRY = re.compile(r"^- (REQ-[a-z0-9]+(?:-[a-z0-9]+)+): ([0-9a-f]{12})$")
_KEEP = re.compile(r"^keep:\s*\S")


def content_hash(fields: dict, sections: dict) -> str:
    """Hash of the reviewed content: every field except status, release and review_by, and every non-empty
    section."""
    canon = json.dumps([sorted((k, v) for k, v in fields.items() if k not in _VOLATILE),
                        sorted((k, v) for k, v in sections.items() if v)], ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:12]


@dataclass
class QFinding:
    qid: str
    criterion: str
    kind: str
    rid: str
    decision: str


@dataclass
class Review:
    entries: Dict[str, str]
    findings: List[QFinding]


def parse_review(text: str) -> Review:
    _fm, body = parse_frontmatter(text)
    entries: Dict[str, str] = {}
    findings: List[QFinding] = []
    section = None  # None | a '## ' title | "finding"
    for n, line in enumerate(body.split("\n"), start=1):
        if line.startswith("###"):
            m = _HEADING.match(line.rstrip())
            if not m:
                raise ParseError("body line %d: finding heading must be '### Q<n> · <criterion> · fix|ask' "
                                 "(criterion: %s)" % (n, ", ".join(CRITERIA)))
            findings.append(QFinding(m.group(1), m.group(2), m.group(3), "", ""))
            section = "finding"
        elif line.startswith("## "):
            section = line[3:].strip()
        elif section == "Reviewed" and line.startswith("- "):
            m = _ENTRY.match(line.rstrip())
            if not m:
                raise ParseError("body line %d: a Reviewed entry must look like '- <REQ-id>: <hash>', "
                                 "with the hash from review-hash" % n)
            entries[m.group(1)] = m.group(2)
        elif section == "finding":
            key, sep, raw = line.partition(":")
            if sep and key.strip() in ("id", "decision"):
                v = _value(raw)
                v = v if isinstance(v, str) else ", ".join(v)
                if key.strip() == "id":
                    findings[-1].rid = v
                else:
                    findings[-1].decision = v
    for f in findings:
        if not f.rid:
            raise ParseError("%s has no id: line" % f.qid)
    return Review(entries, findings)


def load_reviews(repo: Path, req_root: str) -> Tuple[List[Tuple[str, Review]], List[Issue]]:
    out: List[Tuple[str, Review]] = []
    issues: List[Issue] = []
    base = Path(repo) / _join(req_root, "reports", "review")
    for p in sorted(base.glob("*.md")) if base.is_dir() else []:
        rel = p.relative_to(repo).as_posix()
        try:
            out.append((rel, parse_review(read_text(p))))
        except ParseError as e:
            issues.append(Issue("error", rel, str(e)))
    return out, issues


def changed_requirements(repo: Path, req_root: str, base: str,
                         reqs: List[Requirement]) -> List[Tuple[Requirement, str, Optional[Tuple[str, str]]]]:
    """Requirement files that differ from the merge base with <base>, committed or not:
    (requirement, hash now, (status, hash) at the merge base or None when it is new)."""
    start = merge_base(repo, base)
    current = {r.path: r for r in reqs}
    out = []
    for path in worktree_changes(repo, start, _join(req_root, "reqs")):
        r = current.get(path)
        if r is None:
            continue  # not a requirement file, or one that does not parse; plain check reports that
        old = None
        blob = show(repo, start, path)
        if blob is not None:
            try:
                fm, body = parse_frontmatter(blob.decode("utf-8-sig").replace("\r\n", "\n"))
                old = (Requirement(path, fm).status, content_hash(fm, parse_sections(body)))
            except (ParseError, UnicodeDecodeError):
                old = None
        out.append((r, content_hash(r.fields, r.sections), old))
    return out


def to_review(repo: Path, req_root: str, base: str, reqs: List[Requirement]) -> List[Tuple[Requirement, str]]:
    """What req-check reviews on this branch: requirements that are new, whose reviewed content changed, or that
    become approved here. A change of status, release or review_by alone needs no review."""
    out = []
    for r, h, old in changed_requirements(repo, req_root, base, reqs):
        if r.status in ("cancelled", "superseded"):
            continue
        if old is None or old[1] != h or (r.status in LIVE and old[0] not in LIVE):
            out.append((r, h))
    return out


def check_review(repo: Path, req_root: str, base: str, reqs: List[Requirement]) -> List[Issue]:
    """A requirement that is approved (or later) on this branch with new or changed text, or that becomes
    approved here, needs a review entry with its current hash in some reports/review/*.md, and every finding on
    it in that report needs a decision. Drafts are not gated."""
    if not ref_exists(repo, base):
        return []  # check_pr reports the missing base
    need = [(r, h) for r, h in to_review(repo, req_root, base, reqs) if r.status in LIVE]
    if not need:
        return []
    reviews, issues = load_reviews(repo, req_root)
    folder = _join(req_root, "reports", "review")
    for r, h in need:
        fresh = [(rel, rv) for rel, rv in reviews if rv.entries.get(r.id) == h]
        if not fresh:
            stale = [rel for rel, rv in reviews if r.id in rv.entries]
            if stale:
                issues.append(Issue("error", stale[-1], "review of %s is stale: its text changed after the review; "
                                    "run req-check again" % r.id))
            else:
                issues.append(Issue("error", r.path, "status %s needs a review; no report in %s lists %s. "
                                    "Run req-check" % (r.status, folder, r.id)))
            continue
        # several reports may list the same text; one of them with every finding decided is enough
        problems: List[Issue] = []
        for rel, rv in fresh:
            problems = []
            for f in rv.findings:
                if f.rid != r.id or _KEEP.match(f.decision):
                    continue
                if f.decision:
                    problems.append(Issue("error", rel, "%s: invalid decision '%s' on %s; allowed: keep: <reason>"
                                          % (f.qid, f.decision, r.id)))
                else:
                    problems.append(Issue("error", rel, "%s (%s) on %s has no decision; fix the text and review "
                                          "again, or write 'decision: keep: <reason>'" % (f.qid, f.criterion, r.id)))
            if not problems:
                break
        issues += problems
    return issues
