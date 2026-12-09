from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .baseline import baselined, tree_requirements
from .gitutil import (GitError, _text, baseline_tags, changed_files, current_branch, git, merge_base, read_files,
                      read_tree, ref_exists, show)
from .model import (Issue, Member, ParseError, Requirement, _join, _value, config_mode, load_team, parse_acs,
                    parse_config, parse_frontmatter, parse_sections, parse_team, read_text)
from .records import RECORD, record_error
from .refine import _VOTE, parse_refine
from .review import canonical, content_hash
from .votes import NO_WINNER, as_list, merged_result, read_result, verify_result

KINDS = ("duplicate", "overlap", "conflict", "dependency", "term")
_HEADING = re.compile(r"^### (F\d+) · (%s)$" % "|".join(KINDS))

_LIGHT = ("merge", "cancel", "depend", "accepted-difference")
# Two requirements that cannot both be satisfied may not both stay: one text survives, one is cancelled, or the team votes.
_LIGHT_BY_KIND = {"conflict": ("merge", "cancel")}
# A requirement that exists only on another unmerged branch: <branch>:<REQ-id>. It is not in this branch or the base.
_ELSEWHERE = re.compile(r"^[^\s:]+:REQ-[a-z0-9]+(-[a-z0-9]+)+$")
# A line of '## Aligned' in a verify report: '- <REQ-id> · <title> · ...'
_ALIGNED = re.compile(r"^-\s+(REQ-[a-z0-9]+(?:-[a-z0-9]+)+)(?![a-z0-9-])")
_STARTED = ("in-progress", "done")
_LIVE = ("approved", "in-progress", "done")


def set_hash(files: Dict[str, bytes]) -> str:
    h = hashlib.sha256()
    for p in sorted(files):
        h.update(p.encode() + b"\0" + files[p].replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


def _canon(blob: bytes) -> bytes:
    """What a comparison depends on: a requirement file without status, release and review_by. A file that does
    not parse counts as it is."""
    try:
        fm, body = parse_frontmatter(blob.decode("utf-8-sig").replace("\r\n", "\n"))
    except (ParseError, UnicodeDecodeError):
        return blob
    return canonical(fm, parse_sections(body)).encode("utf-8")


def content_set_hash(files: Dict[str, bytes]) -> str:
    """Hash of a set of requirement files by their compared content. An approval, a release or a review_by
    changes no hash, so it makes no comparison report stale."""
    return set_hash({p: _canon(b) for p, b in files.items()})


def report_name(branch: str) -> str:
    """File name of a branch's reports. '/' becomes '~': Git allows no '~' in a branch name, so two branches
    never share a file (with '-', feat/a-b and feat-a-b wrote the same report)."""
    return branch.replace("/", "~") + ".md"


def legacy_report_name(branch: str) -> str:
    return branch.replace("/", "-") + ".md"  # the name before 2.2.1; still read


def report_path(repo: Path, req_root: str, branch: str, *sub: str) -> str:
    """Repo-relative path of the branch's report under reports/<sub>: the '~' name, or the older '-' name while
    only that file exists."""
    new = _join(req_root, "reports", *sub, report_name(branch))
    old = _join(req_root, "reports", *sub, legacy_report_name(branch))
    if old != new and not (Path(repo) / new).is_file() and (Path(repo) / old).is_file():
        return old
    return new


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
    open_work: object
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


def _key(f: Finding) -> tuple:
    return f.kind, frozenset(f.ids), frozenset(f.elsewhere)


SETTLED = "## Settled"


def settled_lines(text: str) -> List[str]:
    """The lines under '## Settled' of a comparison report: findings of an earlier run on this branch whose
    decision was carried out, so that the comparison finds them no more. A record; no gate reads it."""
    out: List[str] = []
    on = False
    for line in text.split("\n"):
        if line.startswith("## ") or line.startswith("### "):
            on = line.rstrip() == SETTLED
        elif on and line.startswith("- "):
            out.append(line.rstrip())
    return out


def _with_settled(text: str, lines: List[str]) -> str:
    """The report text with exactly these lines under '## Settled', as its last section."""
    kept: List[str] = []
    on = False
    for line in text.split("\n"):
        if line.startswith("## ") or line.startswith("### "):
            on = line.rstrip() == SETTLED
        if not on:
            kept.append(line)
    body = "\n".join(kept).rstrip("\n")
    if not lines:
        return body + "\n"
    return "%s\n\n%s\n%s\n" % (body, SETTLED, "\n".join(lines))


def _with_decisions(text: str, decisions: Dict[str, str]) -> str:
    """The report text with a decision written into each named finding (fid -> decision)."""
    out: List[str] = []
    cur, done = None, set()

    def close() -> None:
        if cur in decisions and cur not in done:
            while out and not out[-1].strip():
                out.pop()
            out.append("decision: %s" % decisions[cur])
            out.append("")

    for line in text.split("\n"):
        m = _HEADING.match(line.rstrip())
        if m or line.startswith("## "):  # a '##' section after the findings ends the last finding too
            close()
            cur = m.group(1) if m else None
        elif cur in decisions and cur not in done and line.partition(":")[0].strip() == "decision":
            line = "decision: %s" % decisions[cur]
            done.add(cur)
        out.append(line)
    if cur in decisions and cur not in done:
        tail = out.pop() if out and out[-1] == "" else None
        out.append("decision: %s" % decisions[cur])
        if tail is not None:
            out.append(tail)
    return "\n".join(out)


def keep_decisions(repo: Path, req_root: str, reqs: List[Requirement]) -> Tuple[List[str], Optional[str]]:
    """When req-compare writes the report of this branch again, the decisions of the report before it are not
    lost: a finding without a decision takes the decision that the committed report has for the same finding
    (the same kind and the same requirements), when no text it names changed since that report was committed.
    A decided finding that the new report no longer has (its 'cancel' or 'merge' was carried out) is kept as one
    line under '## Settled', and that section is carried from report to report.
    Returns (one line per finding it looked at, the new text of the report or None when nothing changes)."""
    rel = report_path(repo, req_root, current_branch(repo))
    path = Path(repo) / rel
    if not path.is_file():
        return ["%s not found; req-compare writes it" % rel], None
    old_blob = read_files(repo, "HEAD", [rel]).get(rel)
    if old_blob is None:
        return ["nothing to keep: %s has no committed version" % rel], None
    text = read_text(path)
    old_text = old_blob.decode("utf-8-sig").replace("\r\n", "\n")
    if old_text == text:
        return ["nothing to keep: %s is the committed report" % rel], None
    try:
        new, old = parse_report(text), parse_report(old_text)
    except ParseError as e:
        return ["%s: %s" % (rel, e)], None
    at = _text(git(repo, "log", "-1", "--format=%H", "--", rel)).strip()
    by_id = {r.id: r for r in reqs}
    ids = sorted({i for f in new.findings for i in f.ids if i in by_id})
    blobs = read_files(repo, at, [by_id[i].path for i in ids])

    def changed(i: str) -> bool:
        """The text of the requirement is not the one the committed report was written for."""
        blob = blobs.get(by_id[i].path) if i in by_id else None
        if blob is None:
            return True
        try:
            fm, body = parse_frontmatter(blob.decode("utf-8-sig").replace("\r\n", "\n"))
        except (ParseError, UnicodeDecodeError):
            return True
        return content_hash(fm, parse_sections(body)) != content_hash(by_id[i].fields, by_id[i].sections)

    def shas(rep: Report) -> Dict[str, str]:
        return dict(x.split("@", 1) for x in as_list(rep.open_work) if "@" in x)

    was, now = shas(old), shas(new)
    before = {}
    for o in old.findings:
        if o.decision:
            before.setdefault(_key(o), o)
    lines: List[str] = []
    decisions: Dict[str, str] = {}
    for f in new.findings:
        o = before.get(_key(f))
        if f.decision or o is None:
            continue
        label = "%s \u00b7 %s \u00b7 %s" % (f.fid, f.kind, ", ".join(f.ids + f.elsewhere))
        moved = [i for i in f.ids if changed(i)]
        gone = sorted({e.split(":", 1)[0] for e in f.elsewhere
                       if was.get(e.split(":", 1)[0]) != now.get(e.split(":", 1)[0])})
        if moved:
            lines.append("not kept: %s \u00b7 the text of %s changed since the decision '%s'"
                         % (label, ", ".join(moved), o.decision))
        elif gone:
            lines.append("not kept: %s \u00b7 the branch %s moved since the decision '%s'"
                         % (label, ", ".join(gone), o.decision))
        else:
            decisions[f.fid] = o.decision
            lines.append("kept: %s \u00b7 %s (%s of the report at %s)" % (label, o.decision, o.fid, at[:7]))
    live = {_key(f) for f in new.findings}
    have = settled_lines(text)
    want = list(have)
    for line in settled_lines(old_text):
        if line not in want:
            want.append(line)
    for o in old.findings:
        if o.decision and _key(o) not in live:
            what = "%s \u00b7 %s \u00b7 %s" % (o.kind, ", ".join(o.ids + o.elsewhere), o.decision)
            line = "- %s \u00b7 report at %s" % (what, at[:7])
            if line not in want:
                want.append(line)
            lines.append("settled: %s \u00b7 %s (no finding of this run; on record under '%s')"
                         % (o.fid, what, SETTLED))
    out = _with_decisions(text, decisions) if decisions else text
    if want != have:
        out = _with_settled(out, want)
        if not lines:
            lines.append("kept the '%s' record of the committed report (%d line(s))" % (SETTLED, len(want)))
    if out == text:
        return lines or ["nothing to keep: no finding without a decision has an earlier decision"], None
    return lines, out


# Kinds whose finding changes nobody's released behaviour: a missing depends_on line, a word used in two senses.
# Their author settles them whatever they touch.
LIGHT_KINDS = ("dependency", "term")


def finding_path(ids: List[str], reqs: List[Requirement], baseline_ids: set, kind: str = "") -> str:
    """'light' or 'full'. A dependency or a term finding is always light. A duplicate, an overlap or a conflict is
    full when a requirement it names is in the latest baseline, is in work, has dependents or is marked
    risk: high. Without a kind the answer is the one for a conflict."""
    if kind in LIGHT_KINDS:
        return "light"
    by_id = {r.id: r for r in reqs}
    for i in ids:
        if i in baseline_ids:
            return "full"
        r = by_id.get(i)
        if r is not None and (r.status in ("in-progress", "done") or r.risk == "high"):
            return "full"
        if any(i in r.depends_on for r in reqs if r.id != i):
            return "full"
    return "light"


def compared_files(repo: Path, req_root: str, base: str) -> Tuple[List[str], List[str]]:
    """(requirement files whose compared content this branch changed, requirement files it deleted).
    A file in which only status, release or review_by changed is not in the first list: an approval or a
    'done' needs no new comparison."""
    changed, deleted = changed_files(repo, base, _join(req_root, "reqs"))
    if not changed:
        return [], deleted
    old = read_files(repo, merge_base(repo, base), changed)
    new = read_files(repo, "HEAD", changed)
    return [p for p in changed if p not in old or _canon(old[p]) != _canon(new.get(p, b""))], deleted


def hashes(repo: Path, req_root: str, base: str, changed: Optional[List[str]] = None,
           base_tree: Optional[Dict[str, bytes]] = None) -> Tuple[str, str]:
    """(base_hash, head_hash) of the comparison report: the requirements on the base, and the requirements this
    branch changed. changed and base_tree: what the caller already read."""
    if changed is None:
        changed, _ = compared_files(repo, req_root, base)
    if base_tree is None:
        base_tree = read_tree(repo, base, _join(req_root, "reqs"))
    return content_set_hash(base_tree), content_set_hash(read_files(repo, "HEAD", changed))


def _ids(files: Dict[str, Tuple[dict, str]]) -> set:
    return {Requirement(p, fm).id for p, (fm, _) in files.items()}


def _baseline_ids(repo: Path, req_root: str) -> set:
    return _ids(baselined(repo, req_root)[1])


def check_vote(conflict: str, repo: Path, req_root: str, reqs: List[Requirement],
               base: Optional[str] = None) -> Optional[str]:
    """Error message unless the conflict has a decided result that matches its committed votes.
    base: the ref of the PR check. A result.md that the base already holds was checked when it was merged and is
    taken as it is; after a squash merge its vote files no longer carry their voters' commits."""
    try:
        res = read_result(repo, req_root, conflict)
    except ParseError as e:
        return str(e)
    if res and res.get("status") in NO_WINNER:
        return ("%s ended without a winner (%s). Its facilitator settles the finding with a decision record "
                "('record: DECISION-<slug>', with 'after: %s' in the record), or the team votes again in a new "
                "folder with other options" % (conflict, res.get("status"), conflict))
    if not res or res.get("status") != "decided":
        return "%s has no decided result.md; run req.py tally %s --close" % (conflict, conflict)
    msg = None
    if not (base and merged_result(repo, req_root, conflict, base)):
        try:
            msg = verify_result(repo, req_root, conflict, res, base)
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
            msg = check_vote(m.group(1), repo, req_root, reqs, base) if m else None
            if msg:
                out.append(Issue("error", p, "%s: %s" % (n.nid, msg)))
    return out


def verify_path(req_root: str, release: str) -> str:
    """Repo-relative path of the verify report of a release."""
    return _join(req_root, "reports", "verify", release + ".md")


def aligned_ids(text: str) -> set:
    """The requirement IDs a verify report lists under '## Aligned'."""
    out, inside = set(), False
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            inside = line.strip() == "## Aligned"
        elif inside:
            m = _ALIGNED.match(line)
            if m:
                out.add(m.group(1))
    return out


# A line of '## Manual checks' in a verify report: '- <REQ-id>#AC<n> · ... · checked: <handle> <YYYY-MM-DD> pass'
_MANUAL = re.compile(r"^-\s+(REQ-[a-z0-9]+(?:-[a-z0-9]+)+#AC\d+)(?!\d)(.*)$")
_CHECKED = re.compile(r"\u00b7\s*checked:\s*(\S+)\s+(\d{4}-\d{2}-\d{2})\s+(pass|fail)\s*$")


def manual_checks(text: str) -> Dict[str, Optional[Tuple[str, str, str]]]:
    """The manual criteria a verify report lists under '## Manual checks': '<ID>#AC<n>' -> (handle, date, pass or
    fail) of the person who checked it, None for a line without such a record."""
    out: Dict[str, Optional[Tuple[str, str, str]]] = {}
    inside = False
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            inside = line.strip() == "## Manual checks"
        elif inside:
            m = _MANUAL.match(line)
            if m:
                c = _CHECKED.search(m.group(2))
                out[m.group(1)] = (c.group(1), c.group(2), c.group(3)) if c else None
    return out


def _manual_issues(r: Requirement, rel: str, text: str, handles: Optional[set]) -> List[str]:
    """What stands between a requirement with manual criteria and 'done': a person checks such a criterion, and
    the verify report says who, when and with what result."""
    acs, _ = parse_acs(r.sections.get("Acceptance criteria", ""))
    keys = ["%s#AC%d" % (r.id, ac.n) for ac in acs if ac.layer == "manual"]
    if not keys:
        return []
    got = manual_checks(text)
    out: List[str] = []
    for key in keys:
        rec = got.get(key)
        if rec is None:
            out.append("status done needs a record of each manual check: %s has no '## Manual checks' line for %s "
                       "that ends with 'checked: <handle> <YYYY-MM-DD> pass'. A person checks it; nobody writes "
                       "the record for them" % (rel, key))
        elif rec[2] != "pass":
            out.append("status done, but %s says the manual check of %s failed (%s, %s)" % (rel, key, rec[0], rec[1]))
        elif handles is not None and rec[0] not in handles:
            out.append("%s: the manual check of %s names '%s', who is not in team.md" % (rel, key, rec[0]))
    return out


def status_issues(repo: Path, req_root: str, base: str, reqs: List[Requirement],
                  baseline: Optional[tuple] = None) -> List[Issue]:
    """Status changes of this branch that the life cycle does not allow:
    - work starts only on an approved requirement: new, draft or cancelled does not become in-progress or done;
    - a requirement in work, or in a baseline, does not go back to draft;
    - 'done' needs a verify record: reports/verify/<release>.md lists the requirement under '## Aligned', and
      for each manual criterion it says under '## Manual checks' who checked it, when, and that it passed;
    - a release that has its tag is closed: no requirement becomes approved for it, or moves into it.
    A status that is the same as on the base is not judged, so older files keep passing."""
    changed, _ = changed_files(repo, base, _join(req_root, "reqs"))
    now = {r.path: r for r in reqs}
    changed = [p for p in changed if p in now]
    if not changed:
        return []
    old = read_files(repo, merge_base(repo, base), changed)
    tag, frozen = baseline or baselined(repo, req_root)
    tagged = {t[len("req/"):] for t in baseline_tags(repo)}
    records: Dict[str, Optional[set]] = {}
    texts: Dict[str, str] = {}
    try:
        handles: Optional[set] = {m.handle for m in load_team(repo, req_root)}
    except ParseError:
        handles = None  # the plain check reports team.md
    issues: List[Issue] = []
    for p in sorted(changed):
        r, was, before = now[p], None, None
        if p in old:
            try:
                before = Requirement(p, parse_frontmatter(old[p].decode("utf-8-sig").replace("\r\n", "\n"))[0])
            except (ParseError, UnicodeDecodeError):
                continue  # nothing to compare against; the plain check reports the file
            was = before.status
        # A requirement of the baseline that moves is judged by the baseline check (a carry-over). This rule is
        # for the others: approved after the tag, no release file holds them and nothing freezes them.
        live_before = before is not None and before.status in _LIVE and before.release == r.release
        if r.status in _LIVE and r.release in tagged and not live_before and p not in frozen:
            issues.append(Issue("error", p, "release %s has its tag req/%s: a tagged release takes no more "
                                "requirements. Name a later release" % (r.release, r.release)))
        if was == r.status:
            continue
        if r.status in _STARTED and was in (None, "draft", "cancelled"):
            issues.append(Issue("error", p, "status %s, but the requirement is %s on the base: work starts on an "
                                "approved requirement. Approve it and merge that first"
                                % (r.status, was or "not there")))
        elif r.status == "draft" and was in _STARTED:
            issues.append(Issue("error", p, "status draft, but the requirement was %s: it does not go back to "
                                "draft. Write a change with supersedes:, or set cancelled" % was))
        elif r.status == "draft" and p in frozen:
            issues.append(Issue("error", p, "status draft, but the requirement is in baseline %s: it does not go "
                                "back to draft. Write a change with supersedes:, or set cancelled" % tag))
        if r.status == "done" and r.release:
            rel = verify_path(req_root, r.release)
            if rel not in records:
                f = Path(repo) / rel
                try:
                    texts[rel] = read_text(f) if f.is_file() else ""
                    records[rel] = aligned_ids(texts[rel]) if f.is_file() else None
                except ParseError:
                    records[rel] = None
            if records[rel] is None:
                issues.append(Issue("error", p, "status done needs a verify record: %s not found; req-verify "
                                    "writes it" % rel))
            elif r.id not in records[rel]:
                issues.append(Issue("error", p, "status done needs a verify record: %s does not list %s under "
                                    "'## Aligned'" % (rel, r.id)))
            else:
                issues += [Issue("error", p, m) for m in _manual_issues(r, rel, texts[rel], handles)]
    return issues


def _beyond_light(mode: str, team: Sequence[Member]) -> List[str]:
    """The decisions that take a finding out of the light path: a vote, or the one-file decision record where a
    vote has nobody to count (mode solo, a team of two)."""
    if mode == "solo":
        return ["record: DECISION-<slug>"]
    if len([m for m in team if m.role != "stakeholder"]) == 2:
        return ["vote: CONFLICT-<slug>", "record: DECISION-<slug>"]
    return ["vote: CONFLICT-<slug>"]


def check_decision(f: Finding, path: str, repo: Path, req_root: str, reqs: List[Requirement],
                   mode: str = "team", team: Sequence[Member] = (), base: Optional[str] = None) -> Optional[str]:
    """Return an error message, or None if the decision is valid for the path."""
    if not f.decision:
        return "%s: decision is empty" % f.fid
    m = _VOTE.match(f.decision)
    if m:
        msg = check_vote(m.group(1), repo, req_root, reqs, base)
        return "%s: %s" % (f.fid, msg) if msg else None
    m = RECORD.match(f.decision)
    if m:
        msg = record_error(repo, req_root, m.group(1), mode, team, base)
        return "%s: %s" % (f.fid, msg) if msg else None
    more = _beyond_light(mode, team)
    if path == "full":
        return "%s: full-path finding needs %s" % (f.fid, " or ".join("'%s'" % w for w in more))
    allowed = _LIGHT_BY_KIND.get(f.kind, _LIGHT)
    if f.decision in _LIGHT and f.decision not in allowed:
        return "%s: a %s cannot be settled with '%s'; allowed: %s, %s" % (
            f.fid, f.kind, f.decision, ", ".join(allowed), ", ".join(more))
    if f.decision not in allowed:
        return "%s: invalid decision '%s'; allowed: %s, %s" % (
            f.fid, f.decision, ", ".join(allowed), ", ".join(more))
    return None


# The files that judge a pull request. CI runs the copy of the base branch, so a change of them is judged by the
# version before the change, and it travels in a pull request of its own.
KIT_PATHS = ("tools/req.py", "tools/req.sh", "tools/reqlib", ".githooks", ".github/workflows/requirements.yml",
             ".claude/settings.json")
DATA_FOLDERS = ("inbox", "refine", "reqs", "reports", "decisions", "releases")


def kit_issues(repo: Path, req_root: str, base: str) -> List[Issue]:
    """A branch changes the kit's files or requirement data, not both. The first branch that brings the kit into
    a repo is exempt: its base has no tools to judge with."""
    if show(repo, base, "tools/req.py") is None:
        return []
    try:
        raw = git(repo, "diff", "--name-only", "--no-renames", "-z", base + "...HEAD", "--", *KIT_PATHS)
    except GitError:
        return []
    kit = sorted(n for n in _text(raw).split("\0") if n and "__pycache__" not in n)
    if not kit:
        return []
    data: List[str] = []
    for d in DATA_FOLDERS:
        changed, deleted = changed_files(repo, base, _join(req_root, d))
        data += changed + deleted
    shown = ", ".join(kit[:3]) + (" and %d more" % (len(kit) - 3) if len(kit) > 3 else "")
    if data:
        return [Issue("error", kit[0], "this branch changes the kit's files (%s) and requirement data (%d "
                      "file(s)). The pull-request check runs with the tools of the base branch, so a change of "
                      "the kit goes in a pull request of its own: merge the kit change first, then the "
                      "requirements" % (shown, len(data)))]
    return [Issue("warning", kit[0], "this branch changes the kit's files (%s). CI judges it with the tools of the "
                  "base branch; a person compares the change with the kit's release (CODEOWNERS)" % shown)]


def base_settings(repo: Path, req_root: str, base: str, mode: str,
                  team: Sequence[Member]) -> Tuple[str, List[Member], List[Issue]]:
    """(mode, team, issues) for the gates of a pull request: the ones of the base ref. A branch cannot turn the
    repo into a solo repo, or the team into a team of two, to leave a vote or an approval out; such a change
    takes effect after it is merged. A base without req.config, or without a member in team.md, is the first
    branch of a repo: the files of the branch count."""
    issues: List[Issue] = []
    members = list(team)
    blob = show(repo, base, _join(req_root, "req.config"))
    if blob is not None:
        try:
            was = config_mode(parse_config(blob.decode("utf-8-sig").replace("\r\n", "\n")))
        except UnicodeDecodeError:
            was = mode
        if was != mode:
            issues.append(Issue("warning", _join(req_root, "req.config"),
                                "mode is %s on this branch and %s on %s. The pull-request check uses the mode of "
                                "the base (%s); the new mode takes effect after this change is merged"
                                % (mode, was, base, was)))
            mode = was
    blob = show(repo, base, _join(req_root, "team.md"))
    if blob is not None:
        try:
            before = parse_team(blob.decode("utf-8-sig").replace("\r\n", "\n"))
        except (ParseError, UnicodeDecodeError):
            before = []
        if before:
            members = before
    return mode, members, issues


def check_pr(repo: Path, req_root: str, base: str, reqs: List[Requirement],
             baseline: Optional[tuple] = None, mode: str = "team", team: Sequence[Member] = ()) -> List[Issue]:
    """baseline: the result of baselined(), when the caller already has it. mode and team: req.config and
    team.md; they decide whether a decision record may stand in for a vote."""
    if not ref_exists(repo, base):
        return [Issue("error", "git", "base ref %s not found; fetch full history (fetch-depth: 0)" % base)]
    changed, deleted = compared_files(repo, req_root, base)
    issues = [Issue("error", p, "requirement files are never deleted") for p in deleted]
    # a cut branch must not vanish without a record; prototype .html files may go
    issues += [Issue("error", p, "refine files are never deleted")
               for p in changed_files(repo, base, _join(req_root, "refine"))[1] if p.endswith(".md")]
    issues += kit_issues(repo, req_root, base)
    issues += _refine_vote_issues(repo, req_root, base, reqs)
    issues += status_issues(repo, req_root, base, reqs, baseline)
    if not changed:
        return issues
    rel = report_path(repo, req_root, current_branch(repo))
    path = Path(repo) / rel
    if not path.is_file():
        return issues + [Issue("error", rel, "comparison report missing in reports/; run req-compare")]
    try:
        rep = parse_report(read_text(path))
    except ParseError as e:
        return issues + [Issue("error", rel, str(e))]
    if str(rep.open_work).strip() == "not checked":
        issues.append(Issue("warning", rel, "open_work is 'not checked': other people's unmerged branches were not "
                            "compared. Fetch, then run req-compare again"))
    base_tree = read_tree(repo, base, _join(req_root, "reqs"))
    if (rep.base_hash, rep.head_hash) != hashes(repo, req_root, base, changed, base_tree):
        issues.append(Issue("error", rel, "report is stale; run req-compare again"))
    baseline = _ids((baseline or baselined(repo, req_root))[1])
    known = {r.id for r in reqs} | _ids(tree_requirements(repo, base, req_root, base_tree))
    for f in rep.findings:
        unknown = [i for i in f.ids if i not in known]
        if unknown:
            issues.append(Issue("error", rel, "%s: unknown requirement id(s): %s" % (f.fid, ", ".join(unknown))))
        bad = [e for e in f.elsewhere if not _ELSEWHERE.match(e)]
        if bad:
            issues.append(Issue("error", rel, "%s: elsewhere must look like <branch>:<REQ-id>: %s"
                                % (f.fid, ", ".join(bad))))
        want = finding_path(f.ids, reqs, baseline, f.kind)
        if f.path != want:
            issues.append(Issue("error", rel, "%s: path is '%s', expected '%s'" % (f.fid, f.path, want)))
        msg = check_decision(f, want, repo, req_root, reqs, mode, team, base)
        if msg:
            issues.append(Issue("error", rel, msg))
    return issues
