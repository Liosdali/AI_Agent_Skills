"""The approval record of mode solo: <req-root>/reports/approval/<branch>.md.

In a team a teammate approves the pull request. A person who works alone has nobody to ask, so the author
records the approval: `req.py approve` lists every requirement that this branch approves, with the hash of its
text. In mode solo the PR check asks for that record, and for a new one when a listed text changes.
The script checks that the record is there, current and committed. Whether the person read the pull-request
text, it cannot check; AGENTS.md forbids an agent to run `approve` on its own."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from .gitutil import current_branch, git, ref_exists
from .model import Issue, Member, ParseError, Requirement, parse_frontmatter, read_text
from .report import report_path
from .review import LIVE, to_review

_ENTRY = re.compile(r"^- (REQ-[a-z0-9]+(?:-[a-z0-9]+)+): ([0-9a-f]{12})$")


def approval_path(repo: Path, req_root: str) -> str:
    return report_path(repo, req_root, current_branch(repo), "approval")


def to_approve(repo: Path, req_root: str, base: str, reqs: List[Requirement]) -> List[Tuple[Requirement, str]]:
    """(requirement, hash of its text) for what this branch approves: a requirement that is approved (or later)
    here and is new, has new text or becomes approved on this branch. A step from approved to done is not in it:
    req-verify asks for that one, and the verify report records it."""
    return sorted(((r, h) for r, h in to_review(repo, req_root, base, reqs) if r.status in LIVE),
                  key=lambda x: x[0].id)


def approval_text(branch: str, base: str, by: str, today: date, rows: List[Tuple[Requirement, str]]) -> str:
    return ("---\napproved_by: %s\ndate: %s\nbase_ref: %s\n---\n# Approval: %s\n\n"
            "Mode solo: nobody else approves this pull request. %s approves these requirements with the text "
            "that has the hash below. `req.py approve` wrote this file; do not edit it.\n\n## Approved\n%s"
            % (by, today.isoformat(), base, branch, by, "".join("- %s: %s\n" % (r.id, h) for r, h in rows)))


def parse_approval(text: str) -> Tuple[str, Dict[str, str]]:
    fm, body = parse_frontmatter(text)
    entries: Dict[str, str] = {}
    inside = False
    for line in body.split("\n"):
        if line.startswith("## "):
            inside = line.strip() == "## Approved"
        elif inside and line.startswith("- "):
            m = _ENTRY.match(line.rstrip())
            if not m:
                raise ParseError("an Approved entry must look like '- <REQ-id>: <hash>'; req.py approve writes "
                                 "the file")
            entries[m.group(1)] = m.group(2)
    by = fm.get("approved_by", "")
    return (by if isinstance(by, str) else ", ".join(by)), entries


def check_approval(repo: Path, req_root: str, base: str, reqs: List[Requirement],
                   team: Sequence[Member]) -> List[Issue]:
    """Mode solo: a branch that approves requirements needs the author's approval record, with the current hash
    of each of them, committed."""
    if not ref_exists(repo, base):
        return []  # check_pr reports the missing base
    need = to_approve(repo, req_root, base, reqs)
    if not need:
        return []
    rel = approval_path(repo, req_root)
    again = "req.py approve --base %s --by <your handle>" % base
    if not (Path(repo) / rel).is_file():
        return [Issue("error", rel, "mode solo: this branch approves %d requirement(s) and has no approval record. "
                      "Nobody else approves the pull request, so the author does: read req.py pr-text --base %s, "
                      "then run %s" % (len(need), base, again))]
    try:
        by, entries = parse_approval(read_text(Path(repo) / rel))
    except ParseError as e:
        return [Issue("error", rel, str(e))]
    issues: List[Issue] = []
    if by not in {m.handle for m in team}:
        issues.append(Issue("error", rel, "approved_by '%s' is not in team.md" % by))
    elif by not in {m.handle for m in team if m.role != "stakeholder"}:
        issues.append(Issue("error", rel, "approved_by '%s' is a stakeholder in team.md; a stakeholder answers "
                            "questions and does not approve" % by))
    for r, h in need:
        if r.id not in entries:
            issues.append(Issue("error", rel, "the approval does not list %s; run %s" % (r.id, again)))
        elif entries[r.id] != h:
            issues.append(Issue("error", rel, "the approval of %s is stale: its text changed after the approval; "
                                "run %s" % (r.id, again)))
    if not issues and git(repo, "status", "--porcelain", "--", rel).strip():
        issues.append(Issue("error", rel, "the approval record has uncommitted changes; commit it"))
    return issues
