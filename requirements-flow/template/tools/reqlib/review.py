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

from .gitutil import current_branch, merge_base, read_files, read_tree, ref_exists, worktree_changes
from .model import (Issue, ParseError, Requirement, _join, _value, parse_frontmatter, parse_sections,
                    read_text)

# the eight quality criteria of one requirement, the criterion of a set (coverage: the requirements of a tree
# together cover its request) and the check of a low risk marking
CRITERIA = ("necessary", "singular", "unambiguous", "complete", "verifiable", "feasible", "leaf", "consistent",
            "coverage", "risk")
KINDS = ("fix", "ask")
LIVE = ("approved", "in-progress", "done")
# changing these does not change what a reviewer read
_VOLATILE = ("status", "release", "review_by", "carried_from", "priority", "stakeholder")
_HEADING = re.compile(r"^### (Q\d+) · (%s) · (%s)$" % ("|".join(CRITERIA), "|".join(KINDS)))
_ENTRY = re.compile(r"^- (REQ-[a-z0-9]+(?:-[a-z0-9]+)+): ([0-9a-f]{12})$")
_KEEP = re.compile(r"^keep:\s*\S+\s+\S")  # a reason is a sentence, not a mark: two words or more
_KEEP_MARK = re.compile(r"^keep:")
# who reviewed: a reviewer agent, a fresh session, or the session that wrote the requirements
REVIEWERS = ("subagent", "session", "inline")


def canonical(fields: dict, sections: dict) -> str:
    """The content a reviewer or a comparison reads, as one string: every field except status, release and
    review_by, and every non-empty section."""
    return json.dumps([sorted((k, v) for k, v in fields.items() if k not in _VOLATILE),
                       sorted((k, v) for k, v in sections.items() if v)], ensure_ascii=False)


def content_hash(fields: dict, sections: dict) -> str:
    """Hash of the content of one requirement."""
    return hashlib.sha256(canonical(fields, sections).encode("utf-8")).hexdigest()[:12]


def review_hash(r: Requirement, by_id: Dict[str, Requirement]) -> str:
    """Hash of what a reviewer read for this requirement: its own content and the content of each requirement it
    depends on. When one of those changes, the hash changes: the review was of a text that rested on another one.
    Without depends_on it is the content hash."""
    own = content_hash(r.fields, r.sections)
    deps = ["%s %s" % (d, content_hash(by_id[d].fields, by_id[d].sections))
            for d in sorted(set(r.depends_on)) if d in by_id]
    if not deps:
        return own
    return hashlib.sha256("\n".join([own] + deps).encode("utf-8")).hexdigest()[:12]


@dataclass
class QFinding:
    qid: str
    criterion: str
    kind: str
    rid: str  # the 'id:' line: one requirement, or several for a finding on a set ('REQ-a, REQ-b')
    decision: str

    @property
    def ids(self) -> List[str]:
        return [i.strip() for i in self.rid.split(",") if i.strip()]


@dataclass
class Review:
    entries: Dict[str, str]
    findings: List[QFinding]
    reviewer: str = ""
    round: str = ""
    model: str = ""
    kit: str = ""


def _str(v) -> str:
    return v if isinstance(v, str) else ", ".join(v or [])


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
    return Review(entries, findings, _str(_fm.get("reviewer")), _str(_fm.get("round")), _str(_fm.get("model")),
                  _str(_fm.get("kit")))


def own_review_path(repo: Path, req_root: str) -> str:
    """Repo-relative path of this branch's review report ('~' name, or the older '-' name while only that
    file exists)."""
    branch = current_branch(repo)
    new = _join(req_root, "reports", "review", branch.replace("/", "~") + ".md")
    old = _join(req_root, "reports", "review", branch.replace("/", "-") + ".md")
    return old if old != new and not (Path(repo) / new).is_file() and (Path(repo) / old).is_file() else new


def header_issues(rel: str, rv: Review) -> List[Issue]:
    """The header of a review report says who reviewed and in which round. The pull-request text shows both."""
    out: List[Issue] = []
    if rv.reviewer not in REVIEWERS:
        out.append(Issue("error", rel, "reviewer: '%s' must be one of %s (inline: the session that wrote the "
                         "requirements reviewed them)" % (rv.reviewer, ", ".join(REVIEWERS))))
    if not (rv.round.isdigit() and int(rv.round) > 0):
        out.append(Issue("error", rel, "round: '%s' must be the number of the review round, 1 or more" % rv.round))
    return out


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
    paths = [p for p in worktree_changes(repo, start, _join(req_root, "reqs")) if p in current]
    blobs = read_files(repo, start, paths)  # one git process for all of them
    for path in paths:  # a path that is no requirement file, or does not parse, is left out; plain check reports it
        r = current[path]
        old = None
        blob = blobs.get(path)
        if blob is not None:
            try:
                fm, body = parse_frontmatter(blob.decode("utf-8-sig").replace("\r\n", "\n"))
                old = (Requirement(path, fm).status, content_hash(fm, parse_sections(body)))
            except (ParseError, UnicodeDecodeError):
                old = None
        out.append((r, content_hash(r.fields, r.sections), old))
    return out


def _to_review(repo: Path, req_root: str, base: str,
               reqs: List[Requirement]) -> List[Tuple[Requirement, str, str]]:
    """(requirement, review hash, the changed requirements it depends on or '') for everything to_review lists."""
    by_id = {r.id: r for r in reqs}
    out: List[Tuple[Requirement, str, str]] = []
    rewritten, listed = set(), set()
    for r, h, old in changed_requirements(repo, req_root, base, reqs):
        if old is not None and old[1] != h:
            rewritten.add(r.id)
        if r.status in ("cancelled", "superseded"):
            continue
        if old is None or old[1] != h or (r.status in LIVE and old[0] not in LIVE):
            out.append((r, review_hash(r, by_id), ""))
            listed.add(r.id)
    # A suspect link: the text of a requirement changed here, and an approved requirement that this branch did
    # not touch depends on it. Its review was of a text that rested on the old one.
    for r in sorted(reqs, key=lambda r: r.id):
        why = sorted(rewritten & set(r.depends_on))
        if why and r.id not in listed and r.status in LIVE:
            out.append((r, review_hash(r, by_id), ", ".join(why)))
    return out


def to_review(repo: Path, req_root: str, base: str, reqs: List[Requirement]) -> List[Tuple[Requirement, str]]:
    """What req-check reviews on this branch: requirements that are new, whose reviewed content changed, or that
    become approved here, and approved requirements that depend on one whose text changed here. A change of
    status, release or review_by alone needs no review. The hash is the review hash."""
    return [(r, h) for r, h, _ in _to_review(repo, req_root, base, reqs)]


def check_review(repo: Path, req_root: str, base: str, reqs: List[Requirement]) -> List[Issue]:
    """A requirement that is approved (or later) on this branch with new or changed text, or that becomes
    approved here, needs a review entry with its current hash in some reports/review/*.md, and every finding on
    it in that report needs a decision. Drafts are not gated."""
    if not ref_exists(repo, base):
        return []  # check_pr reports the missing base
    rows = [x for x in _to_review(repo, req_root, base, reqs) if x[0].status in LIVE]
    need = [(r, h) for r, h, _ in rows]
    suspect = {r.id: why for r, _, why in rows if why}
    if not need:
        return []
    reviews, issues = load_reviews(repo, req_root)
    folder = _join(req_root, "reports", "review")
    # The reports that count: the one of this branch, and those the base already holds unchanged (the review of a
    # draft that an earlier branch merged). Another file of this branch that lists the same text does not count.
    own = own_review_path(repo, req_root)
    merged = {p: b.replace(b"\r\n", b"\n") for p, b in read_tree(repo, base, folder).items()}

    def counts(rel: str) -> bool:
        if rel == own:
            return True
        try:
            return merged.get(rel) == (Path(repo) / rel).read_bytes().replace(b"\r\n", b"\n")
        except OSError:
            return False

    judged = set()
    for r, h in need:
        listed = [(rel, rv) for rel, rv in reviews if rv.entries.get(r.id) == h]
        fresh = [(rel, rv) for rel, rv in listed if counts(rel)]
        if not fresh:
            stale = [rel for rel, rv in reviews if r.id in rv.entries]
            if listed:
                issues.append(Issue("error", listed[-1][0], "this report lists %s, but it is not the review report "
                                    "of this branch (%s) and not a report that the base holds. The review of a "
                                    "branch goes into its own report; run req-check" % (r.id, own)))
            elif r.id in suspect:
                issues.append(Issue("error", stale[-1] if stale else r.path, "review of %s is stale: %s, which it "
                                    "depends on, changed on this branch. Review %s again (req-check)"
                                    % (r.id, suspect[r.id], r.id)))
            elif stale:
                issues.append(Issue("error", stale[-1], "review of %s is stale: its text, or the text of a "
                                    "requirement it depends on, changed after the review; run req-check again"
                                    % r.id))
            else:
                issues.append(Issue("error", r.path, "status %s needs a review; no report in %s lists %s. "
                                    "Run req-check" % (r.status, folder, r.id)))
            continue
        # every report that lists this text is read: a second one cannot drop a finding of the first
        for rel, rv in fresh:
            if rel == own and rel not in judged:
                judged.add(rel)
                issues += header_issues(rel, rv)
            for f in rv.findings:
                if r.id not in f.ids or _KEEP.match(f.decision):
                    continue
                if _KEEP_MARK.match(f.decision):
                    issues.append(Issue("error", rel, "%s on %s: 'decision: %s' gives no reason; write the "
                                        "author's reason in words after 'keep:'" % (f.qid, r.id, f.decision)))
                elif f.decision:
                    issues.append(Issue("error", rel, "%s: invalid decision '%s' on %s; allowed: keep: <reason>"
                                        % (f.qid, f.decision, r.id)))
                else:
                    issues.append(Issue("error", rel, "%s (%s) on %s has no decision; fix the text and review "
                                        "again, or write 'decision: keep: <reason>'" % (f.qid, f.criterion, r.id)))
    return issues
