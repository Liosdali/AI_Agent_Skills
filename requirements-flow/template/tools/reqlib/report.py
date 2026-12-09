from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .baseline import baselined, tree_requirements
from .gitutil import changed_files, current_branch, git, read_tree, ref_exists
from .model import Issue, ParseError, Requirement, _join, _value, parse_frontmatter, read_text
from .refine import _VOTE, parse_refine
from .votes import as_list, read_result, verify_result

KINDS = ("duplicate", "overlap", "conflict", "dependency", "term")
_HEADING = re.compile(r"^### (F\d+) · (%s)$" % "|".join(KINDS))

_LIGHT = ("merge", "cancel", "depend", "accepted-difference")
# Two requirements that cannot both be satisfied may not both stay: one text survives, one is cancelled, or the team votes.
_LIGHT_BY_KIND = {"conflict": ("merge", "cancel")}
# A requirement that exists only on another unmerged branch: <branch>:<REQ-id>. It is not in this branch or the base.
_ELSEWHERE = re.compile(r"^[^\s:]+:REQ-[a-z0-9]+(-[a-z0-9]+)+$")


def set_hash(files: Dict[str, bytes]) -> str:
    h = hashlib.sha256()
    for p in sorted(files):
        h.update(p.encode() + b"\0" + files[p].replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


def report_name(branch: str) -> str:
    return branch.replace("/", "-") + ".md"


@dataclass
class Finding:
    fid: str
    kind: str
    ids: List[str]
    path: str
    decision: str
    elsewhere: List[str] = field(default_factory=list)


@dataclass
class Report:
    base_ref: str
    base_hash: str
    head_hash: str
    open_prs: object
    findings: List[Finding]


def parse_report(text: str) -> Report:
    fm, body = parse_frontmatter(text)
    findings: List[Finding] = []
    has_ids: List[bool] = []
    for n, line in enumerate(body.split("\n"), start=1):
        if line.startswith("###"):
            m = _HEADING.match(line.rstrip())
            if not m:
                raise ParseError("body line %d: finding heading must be '### F<n> · <kind>' "
                                 "(kind: %s)" % (n, ", ".join(KINDS)))
            findings.append(Finding(m.group(1), m.group(2), [], "", ""))
            has_ids.append(False)
        elif findings:
            key, sep, raw = line.partition(":")
            if sep and key.strip() in ("ids", "path", "decision", "elsewhere"):
                f = findings[-1]
                v = _value(raw)
                if key.strip() == "elsewhere":
                    if not isinstance(v, list):
                        raise ParseError("body line %d: %s elsewhere must be a list in brackets: "
                                         "[<branch>:<REQ-id>]" % (n, f.fid))
                    f.elsewhere = v
                elif key.strip() == "ids":
                    if not isinstance(v, list) or not v:
                        raise ParseError("body line %d: %s ids must be a non-empty list in brackets: [REQ-a, REQ-b]"
                                         % (n, f.fid))
                    f.ids = v
                    has_ids[-1] = True
                else:
                    setattr(f, key.strip(), v if isinstance(v, str) else ",".join(v))
    for f, ok in zip(findings, has_ids):
        if not ok:
            raise ParseError("%s has no ids: line" % f.fid)
    return Report(str(fm.get("base_ref", "")), str(fm.get("base_hash", "")), str(fm.get("head_hash", "")),
                  fm.get("open_work", fm.get("open_prs", "")), findings)  # open_prs: reports written before 2.1


def finding_path(ids: List[str], reqs: List[Requirement], baseline_ids: set) -> str:
    for i in ids:
        if i in baseline_ids:
            return "full"
        if any(r.id == i and r.status in ("in-progress", "done") for r in reqs):
            return "full"
        if any(i in r.depends_on for r in reqs if r.id != i):
            return "full"
    return "light"


def _req_files(repo: Path, req_root: str, base: str) -> Tuple[List[str], List[str]]:
    changed, deleted = changed_files(repo, base, _join(req_root, "reqs"))
    return changed, deleted


def hashes(repo: Path, req_root: str, base: str) -> Tuple[str, str]:
    changed, _ = _req_files(repo, req_root, base)
    head = {p: git(repo, "show", "HEAD:" + p) for p in changed}
    return set_hash(read_tree(repo, base, _join(req_root, "reqs"))), set_hash(head)


def _ids(files: Dict[str, Tuple[dict, str]]) -> set:
    return {Requirement(p, fm).id for p, (fm, _) in files.items()}


def _baseline_ids(repo: Path, req_root: str) -> set:
    return _ids(baselined(repo, req_root)[1])


def check_vote(conflict: str, repo: Path, req_root: str, reqs: List[Requirement]) -> Optional[str]:
    """Error message unless the conflict has a decided result that matches its committed votes."""
    try:
        res = read_result(repo, req_root, conflict)
    except ParseError as e:
        return str(e)
    if not res or res.get("status") != "decided":
        return "%s has no decided result.md; run req.py tally %s --close" % (conflict, conflict)
    try:
        msg = verify_result(repo, req_root, conflict, res)
    except (ValueError, ParseError) as e:
        msg = str(e)
    if msg:
        return "%s result.md does not match the votes: %s" % (conflict, msg)
    review_by = {r.id: r.review_by for r in reqs}
    missing = [i for i in as_list(res.get("review_required")) if not review_by.get(i)]
    if missing:
        return "%s kept objections; set review_by on %s" % (conflict, ", ".join(missing))
    return None


def _refine_vote_issues(repo: Path, req_root: str, base: str, reqs: List[Requirement]) -> List[Issue]:
    changed, _ = changed_files(repo, base, _join(req_root, "refine"))
    out: List[Issue] = []
    for p in changed:
        try:
            refine = parse_refine(p, read_text(Path(repo) / p))
        except (ParseError, OSError):
            continue  # plain check reports unreadable refine files
        for n in refine.nodes:
            m = _VOTE.match(str(n.fields.get("decision", "")).strip())
            msg = check_vote(m.group(1), repo, req_root, reqs) if m else None
            if msg:
                out.append(Issue("error", p, "%s: %s" % (n.nid, msg)))
    return out


def check_decision(f: Finding, path: str, repo: Path, req_root: str,
                   reqs: List[Requirement]) -> Optional[str]:
    """Return an error message, or None if the decision is valid for the path."""
    if not f.decision:
        return "%s: decision is empty" % f.fid
    m = _VOTE.match(f.decision)
    if m:
        msg = check_vote(m.group(1), repo, req_root, reqs)
        return "%s: %s" % (f.fid, msg) if msg else None
    if path == "full":
        return "%s: full-path finding needs 'vote: CONFLICT-<slug>'" % f.fid
    allowed = _LIGHT_BY_KIND.get(f.kind, _LIGHT)
    if f.decision in _LIGHT and f.decision not in allowed:
        return "%s: a %s cannot be settled with '%s'; allowed: %s, vote: CONFLICT-<slug>" % (
            f.fid, f.kind, f.decision, ", ".join(allowed))
    if f.decision not in allowed:
        return "%s: invalid decision '%s'; allowed: %s, vote: CONFLICT-<slug>" % (
            f.fid, f.decision, ", ".join(allowed))
    return None


def check_pr(repo: Path, req_root: str, base: str, reqs: List[Requirement]) -> List[Issue]:
    if not ref_exists(repo, base):
        return [Issue("error", "git", "base ref %s not found; fetch full history (fetch-depth: 0)" % base)]
    changed, deleted = _req_files(repo, req_root, base)
    issues = [Issue("error", p, "requirement files are never deleted") for p in deleted]
    # a cut branch must not vanish without a record; prototype .html files may go
    issues += [Issue("error", p, "refine files are never deleted")
               for p in changed_files(repo, base, _join(req_root, "refine"))[1] if p.endswith(".md")]
    issues += _refine_vote_issues(repo, req_root, base, reqs)
    if not changed:
        return issues
    rel = _join(req_root, "reports", report_name(current_branch(repo)))
    path = Path(repo) / rel
    if not path.is_file():
        return issues + [Issue("error", rel, "comparison report missing in reports/; run req-compare")]
    try:
        rep = parse_report(read_text(path))
    except ParseError as e:
        return issues + [Issue("error", rel, str(e))]
    if (rep.base_hash, rep.head_hash) != hashes(repo, req_root, base):
        issues.append(Issue("error", rel, "report is stale; run req-compare again"))
    baseline = _baseline_ids(repo, req_root)
    known = {r.id for r in reqs} | _ids(tree_requirements(repo, base, req_root))
    for f in rep.findings:
        unknown = [i for i in f.ids if i not in known]
        if unknown:
            issues.append(Issue("error", rel, "%s: unknown requirement id(s): %s" % (f.fid, ", ".join(unknown))))
        bad = [e for e in f.elsewhere if not _ELSEWHERE.match(e)]
        if bad:
            issues.append(Issue("error", rel, "%s: elsewhere must look like <branch>:<REQ-id>: %s"
                                % (f.fid, ", ".join(bad))))
        want = finding_path(f.ids, reqs, baseline)
        if f.path != want:
            issues.append(Issue("error", rel, "%s: path is '%s', expected '%s'" % (f.fid, f.path, want)))
        msg = check_decision(f, want, repo, req_root, reqs)
        if msg:
            issues.append(Issue("error", rel, msg))
    return issues
