"""Read-only overviews for people and agents: summary, candidates, impact and status.

They list facts with the same result on every machine. They judge nothing and decide nothing."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .baseline import tree_requirements
from .checks import check_inbox
from .gitutil import (GitError, _text, changed_files, current_branch, dirty, git, latest_baseline_tag, merge_base,
                      ref_exists, remote_branches, show, worktree_changes)
from .model import (ParseError, Requirement, _join, fold, list_items, parse_frontmatter, parse_sections,
                    read_text)
from .refine import Refine, list_value, load_refines, node_status
from .report import _baseline_ids, finding_path, hashes, parse_report, report_name
from .review import LIVE, _KEEP, load_reviews, to_review
from .trace import MARKER, code_files, excluded
from .votes import read_result, tally

GONE = ("cancelled", "superseded")
_WORD = re.compile(r"[^\W\d_]{4,}")
# Words every statement shares; they say nothing about two requirements being related.
STOP = {
    "en": set("system shall when while where then given with from that this have must user users page each every "
              "only also than other their there which within after before shows show into".split()),
    "tr": set("sistem olduğunda iken eğer varsa için veya ancak gibi olarak tarafından kullanıcı kullanıcının "
              "sonra önce her bir ise ile".split()),
}
SHARED_WORDS = 3  # this many shared words make two statements candidates


def statement(r: Requirement) -> str:
    return " ".join(r.sections.get("Statement", "").split())


def _from_blob(path: str, blob: bytes) -> Optional[Requirement]:
    try:
        fm, body = parse_frontmatter(blob.decode("utf-8-sig").replace("\r\n", "\n"))
    except (ParseError, UnicodeDecodeError):
        return None
    return Requirement(path, fm, parse_sections(body))


def remote_work(repo: Path, req_root: str, base: str) -> List[Tuple[str, Requirement]]:
    """Requirements that other unmerged remote branches add or change: ('<branch>@<sha>', requirement).
    Works on any Git host: it reads the fetched remote-tracking branches, not pull requests."""
    mine = current_branch(repo)
    out: List[Tuple[str, Requirement]] = []
    for name, sha in remote_branches(repo, base):
        if name.split("/", 1)[-1] == mine:
            continue  # this branch's own copy on the remote
        names = git(repo, "diff", "--name-only", "--no-renames", "--diff-filter=d", "-z",
                    "%s...%s" % (base, name), "--", _join(req_root, "reqs"))
        for path in sorted(n for n in _text(names).split("\0") if n.endswith(".md")):
            blob = show(repo, name, path)
            r = _from_blob(path, blob) if blob is not None else None
            if r is not None and r.id:
                out.append(("%s@%s" % (name, sha), r))
    return out


def summary_lines(reqs: List[Requirement], remote: List[Tuple[str, Requirement]]) -> List[str]:
    def line(r: Requirement, where: str = "") -> str:
        return "%s · %s · %s · %s · %s — %s%s" % (
            r.id, r.status or "?", r.area or "?", r.screen or "-", r.fields.get("title", ""), statement(r),
            "  [%s]" % where if where else "")
    out = [line(r) for r in sorted(reqs, key=lambda r: r.id)]
    out += [line(r, where) for where, r in sorted(remote, key=lambda x: (x[1].id, x[0]))]
    return out or ["no requirements"]


def _words(r: Requirement, lang: str) -> set:
    text = fold("%s %s" % (r.fields.get("title", ""), statement(r)), lang)
    return set(_WORD.findall(text)) - STOP.get(lang, STOP["en"])


def _screen(r: Requirement) -> str:
    return r.screen.split("#", 1)[0]


def _reasons(a: Requirement, b: Requirement, terms: List[str], lang: str) -> List[str]:
    out: List[str] = []
    if a.area and a.area == b.area:
        out.append("area")
    if a.screen and _screen(a) == _screen(b):
        out.append("screen %s" % _screen(a))
    if b.id in a.depends_on or a.id in b.depends_on:
        out.append("depends_on")
    ta, tb = fold(statement(a), lang), fold(statement(b), lang)
    shared_terms = [t for t in terms if re.search(r"(?<!\w)%s(?!\w)" % re.escape(fold(t, lang)), ta)
                    and re.search(r"(?<!\w)%s(?!\w)" % re.escape(fold(t, lang)), tb)]
    if shared_terms:
        out.append("terms: %s" % ", ".join(sorted(shared_terms)))
    words = sorted(_words(a, lang) & _words(b, lang))
    if len(words) >= SHARED_WORDS:
        out.append("words: %s" % ", ".join(words))
    return out


def candidate_lines(repo: Path, req_root: str, base: str, reqs: List[Requirement], terms: List[str],
                    lang: str, remote: List[Tuple[str, Requirement]]) -> List[str]:
    """For each requirement this branch changed: the requirements on the base, on this branch and on other
    unmerged branches that share its area, screen, a dependency, a glossary term or several words. The agent
    compares only these. Two requirements of this branch are listed once, under the smaller ID."""
    changed, _ = changed_files(repo, base, _join(req_root, "reqs"))
    by_path = {r.path: r for r in reqs}
    touched = [by_path[p] for p in changed if p in by_path]
    mine = sorted((r for r in touched if r.status not in GONE), key=lambda r: r.id)
    here = {r.id for r in touched}  # the branch's own version counts, not the one on the base
    pool: List[Tuple[str, Requirement]] = []
    for path, (fm, body) in sorted(tree_requirements(repo, base, req_root).items()):
        c = Requirement(path, fm, parse_sections(body))
        if c.id not in here:
            pool.append(("", c))
    pool += remote
    out: List[str] = []
    for r in mine:
        out.append(r.id)
        replaced = {x.strip() for x in r.supersedes.split(",") if x.strip()}
        rows = []
        for where, c in pool + [("", m) for m in mine if m.id > r.id]:
            if c.id == r.id or c.id in replaced or c.status in GONE:
                continue
            why = _reasons(r, c, terms, lang)
            if why:
                rows.append("  %s%s · %s" % (where.split("@")[0] + ":" if where else "", c.id, "; ".join(why)))
        out += sorted(rows) or ["  no candidates"]
    return out or ["no changed requirements"]


def impact_lines(repo: Path, req_root: str, rid: str, reqs: List[Requirement],
                 code_dir: Optional[Path]) -> List[str]:
    """What a change of one requirement touches. Facts only; a person decides what to do about them."""
    by_id = {r.id: r for r in reqs}
    r = by_id[rid]
    path = finding_path([rid], reqs, _baseline_ids(repo, req_root))
    out = ["%s · %s · release %s · author %s · %s path" % (rid, r.status, r.release or "-", r.author, path)]
    deps = sorted(x.id for x in reqs if rid in x.depends_on and x.status not in GONE)
    out.append("depended on by: %s" % (", ".join(deps) or "none"))
    same = sorted(x.id for x in reqs if x.id != rid and r.screen and _screen(x) == _screen(r)
                  and x.status not in GONE)
    out.append("same screen (%s): %s" % (_screen(r) or "-", ", ".join(same) or "none"))
    by = sorted(x.id for x in reqs if rid in [s.strip() for s in x.supersedes.split(",")])
    out.append("superseded by: %s" % (", ".join(by) or "none"))
    out.append("refine: %s" % (r.refine or "-"))
    if code_dir is None:
        out.append("tests with its markers: not searched; give --code <dir>")
        return out
    same_repo = code_dir.resolve() == Path(repo).resolve()
    found: Dict[str, List[str]] = {}
    for f in code_files(code_dir):
        if excluded(f, req_root, same_repo):
            continue
        try:
            text = (code_dir / f).read_bytes().decode("utf-8", "replace")
        except OSError:
            continue
        marks = sorted({m for m in MARKER.findall(text) if m.startswith(rid + "#")})
        if marks:
            found[f] = marks
    out.append("tests with its markers: %s" % ("; ".join(
        "%s (%s)" % (f, ", ".join(m.split("#")[1] for m in ms)) for f, ms in sorted(found.items())) or "none"))
    return out


def pr_lines(repo: Path, req_root: str, base: str, reqs: List[Requirement]) -> List[str]:
    """A pull-request description from the committed files of this branch: what a reviewer must know
    without opening every file."""
    def changed(folder: str) -> List[str]:
        return sorted(changed_files(repo, base, _join(req_root, folder))[0])

    at_base = set(_text(git(repo, "ls-tree", "-r", "-z", "--name-only", base, "--",
                            _join(req_root, "reqs"))).split("\0"))
    by_path = {r.path: r for r in reqs}
    mine = [by_path[p] for p in changed("reqs") if p in by_path]
    out = ["## Requirements"]
    for r in mine:
        kind = r.status if r.status in GONE else ("changed" if r.path in at_base else "added")
        out.append("- %s: %s · %s · %s%s%s" % (
            kind, r.id, r.fields.get("title", ""), r.status, " " + r.release if r.release else "",
            " · supersedes %s" % r.supersedes if r.supersedes else ""))
    if not mine:
        out.append("None.")

    refines, _ = load_refines(repo, req_root)
    touched = set(changed("refine"))
    cuts: List[str] = []
    open_nodes: List[str] = []
    for rf in refines:
        if rf.path not in touched:
            continue
        for n in rf.nodes:
            cuts += ["- %s (%s#%s)" % (item, rf.id, n.nid) for item in list_value(n.fields.get("out_of_scope"))]
            settled = n.fields.get("answer") or "closed_with_missing" in n.fields
            if not settled:
                who = n.fields.get("owner") or ", ".join(list_value(n.fields.get("audience"))) or "no owner"
                open_nodes.append("- %s#%s · %s · %s" % (rf.id, n.nid, n.fields.get("question", ""), who))
    skipped: List[str] = []
    for p in changed("inbox"):
        try:
            text = read_text(Path(repo) / p)
        except (ParseError, OSError):
            continue
        skipped += ["- %s:%d · %s" % (p, i, line.strip()[2:]) for i, line in enumerate(text.split("\n"), start=1)
                    if line.strip().startswith("- ") and "skip:" in line]
    assumed = ["- %s · %s" % (r.id, item) for r in mine for item in list_items(r.sections.get("Assumptions", ""))]
    for title, items in (("Cut from scope", cuts), ("Inbox items skipped", skipped), ("Assumptions", assumed),
                         ("Open nodes", open_nodes)):
        if items:
            out += ["", "## " + title] + items

    branch = report_name(current_branch(repo))
    ids = {r.id for r in mine}
    kept = ["- %s · %s · %s · %s" % (f.qid, f.criterion, f.rid, f.decision)
            for rel, rv in load_reviews(repo, req_root)[0] if rel.endswith("/" + branch)
            for f in rv.findings if f.rid in ids and _KEEP.match(f.decision)]
    out += ["", "## Review findings the author kept"] + (kept or ["None."])
    path = Path(repo) / _join(req_root, "reports", branch)
    out += ["", "## Comparison findings"]
    try:
        rep = parse_report(read_text(path)) if path.is_file() else None
    except ParseError:
        rep = None
    if rep is None:
        out.append("No comparison report yet; run req-compare.")
    else:
        out += ["- %s · %s · %s · %s" % (f.fid, f.kind, ", ".join(f.ids + f.elsewhere), f.decision or "no decision")
                for f in rep.findings] or ["None."]
    return out


def _tree_line(rf: Refine, today: str) -> Tuple[str, bool]:
    """One line for an open tree, and whether a node still waits for a person."""
    parts: List[str] = []
    for n in rf.nodes:
        f = n.fields
        if "audience" in f:
            if f.get("answer") or "closed_with_missing" in f:
                continue
            st = node_status(n)
            deadline = str(f.get("deadline", ""))
            late = ", past deadline" if deadline and deadline < today else ""
            if st == "disagreed":
                parts.append("%s (team answers differ; %s)" % (
                    n.nid, f.get("decision") or "needs a vote: req-decide"))
            elif st == "agreed":
                parts.append("%s (team agreed; write answer:)" % n.nid)
            else:
                got = len({a.handle for a in n.answers})
                parts.append("%s (team: %d of %d answered, %s, deadline %s%s)" % (
                    n.nid, got, len(list_value(f.get("audience"))), f.get("policy", "?"), deadline or "?", late))
        elif not f.get("answer"):
            parts.append("%s (owner %s)" % (n.nid, f.get("owner") or "none: blocks commits"))
    if parts:
        return "  %s · author %s · open nodes: %s" % (rf.id, rf.author, ", ".join(parts)), True
    return "  %s · author %s · every node answered; close it after the review (req-check)" % (rf.id, rf.author), False


def status_lines(repo: Path, req_root: str, base: Optional[str], reqs: List[Requirement],
                 today: date) -> List[str]:
    out: List[str] = []
    todo: List[str] = []  # candidates for the Next line, in flow order

    inbox = check_inbox(repo, req_root)
    unmarked = [i.where for i in inbox if "no → marker" in i.message]
    out.append("Inbox: %d item(s) without a marker%s" % (len(unmarked), "".join("\n  " + w for w in unmarked)))
    if unmarked:
        todo.append("req-write: triage the unmarked inbox items")

    try:
        refines, _ = load_refines(repo, req_root)
    except ParseError:
        refines = []
    open_trees = [rf for rf in refines if rf.status == "open"]
    out.append("Question trees: %d open of %d" % (len(open_trees), len(refines)))
    waiting = False
    answered: List[str] = []  # open trees with every node answered: they wait for the review and for closing
    for rf in open_trees:
        line, waits = _tree_line(rf, today.isoformat())
        out.append(line)
        if waits:
            waiting = True
        else:
            answered.append(rf.path)
    if waiting:
        todo.append("req-write: answer the open nodes with their owners")

    counts: Dict[str, int] = {}
    for r in reqs:
        counts[r.status] = counts.get(r.status, 0) + 1
    order = ("draft", "approved", "in-progress", "done", "cancelled", "superseded")
    out.append("Requirements: %s" % (", ".join("%d %s" % (counts[s], s) for s in order if counts.get(s)) or "none"))

    if base:
        todo += _branch_lines(repo, req_root, base, reqs, out, answered)
    elif answered:
        todo.append("req-check: review the requirements and close the answered trees")

    conflicts = Path(repo) / _join(req_root, "decisions")
    votes: List[str] = []
    for d in sorted(conflicts.iterdir()) if conflicts.is_dir() else []:
        if not d.is_dir():
            continue
        try:
            res = read_result(repo, req_root, d.name)
            if res and res.get("status") == "decided":
                continue
            if res:
                votes.append("  %s · %s" % (d.name, res.get("status")))
                continue
            t = tally(repo, req_root, d.name, False, today)
            votes.append("  %s · round %d · %d of %d voted · can close: %s" % (
                d.name, t["round"], len(t["voted"]), len(t["electorate"]), "yes" if t["can_close"] else "no"))
        except (ValueError, ParseError, GitError) as e:
            votes.append("  %s · %s" % (d.name, e))
    out.append("Votes: %d open%s" % (len(votes), "".join("\n" + v for v in votes)))
    if votes:
        todo.append("req-decide: the open votes")

    folder = Path(repo) / _join(req_root, "releases")
    files = sorted(p.stem for p in folder.glob("*.md")) if folder.is_dir() else []
    try:
        tag = latest_baseline_tag(repo)
    except GitError:
        tag = None
    out.append("Releases: latest file %s · latest tag %s" % (files[-1] if files else "none", tag or "none"))
    planned = sorted({r.release for r in reqs if r.status in LIVE and r.release and r.release not in files})
    for x in planned:
        n = sum(1 for r in reqs if r.status in LIVE and r.release == x)
        out.append("  %s: %d approved requirement(s), not compiled" % (x, n))
    if planned:
        todo.append("req-compile: release %s" % planned[0])
    elif files and tag != "req/" + files[-1]:
        todo.append("merge the release file %s, then tag it (req-compile)" % files[-1])
    elif files:
        inc = [r for r in reqs if r.release == files[-1] and r.status in LIVE]
        done = sum(1 for r in inc if r.status == "done")
        out.append("  %s: %d of %d requirement(s) done" % (files[-1], done, len(inc)))
        if done < len(inc):
            todo.append("req-implement, then req-verify: release %s" % files[-1])

    out.append("Next: %s" % (todo[0] if todo else "nothing is waiting; start with req-write"))
    return out


def _branch_lines(repo: Path, req_root: str, base: str, reqs: List[Requirement], out: List[str],
                  answered: List[str]) -> List[str]:
    """Appends the lines about this branch to out and returns what is waiting, in flow order.
    answered: paths of the open trees whose nodes are all answered."""
    todo: List[str] = []
    branch = current_branch(repo)
    if not ref_exists(repo, base):
        out.append("This branch: %s · base %s not found; run git fetch" % (branch, base))
        return todo
    behind, ahead = _text(git(repo, "rev-list", "--left-right", "--count", base + "...HEAD")).split()
    out.append("This branch: %s · %s commit(s) behind %s, %s ahead" % (branch, behind, base, ahead))
    reqs_dir = _join(req_root, "reqs")
    rows = to_review(repo, req_root, base, reqs)
    reviews, _ = load_reviews(repo, req_root)
    undecided = unreviewed = drafts = 0
    for r, h in sorted(rows, key=lambda x: x[0].id):
        fresh = [rv for _, rv in reviews if rv.entries.get(r.id) == h]
        if fresh:
            open_q = min(sum(1 for f in rv.findings if f.rid == r.id and not _KEEP.match(f.decision))
                         for rv in fresh)
            state = "reviewed" + (", %d finding(s) without a decision" % open_q if open_q else "")
            undecided += open_q
            drafts += 1 if r.status == "draft" and not open_q else 0
        else:
            state = "review is stale" if any(r.id in rv.entries for _, rv in reviews) else "not reviewed"
            unreviewed += 1
        out.append("  %s · %s%s · %s" % (r.id, r.status, " " + r.release if r.release else "", state))
    if not rows:
        out.append("  no requirement to review")
    if unreviewed or undecided:
        todo.append("req-check: %d requirement(s) to review, %d review finding(s) without a decision"
                    % (unreviewed, undecided))
    else:
        # the review is done: this branch's answered trees can close, and only then can a requirement be approved
        mine = set(worktree_changes(repo, merge_base(repo, base), _join(req_root, "refine")))
        if any(p in mine for p in answered):
            todo.append("req-check: close the answered tree(s), then name the requirements to approve")
        elif drafts:
            out.append("  %d reviewed draft(s) not approved; a release takes only approved requirements "
                       "(req-check, last step)" % drafts)
    changed, _ = changed_files(repo, base, reqs_dir)
    if dirty(repo, reqs_dir):
        out.append("  comparison: commit the requirement changes first")
        todo.append("commit the requirement changes, then req-compare")
        return todo
    if not changed:
        out.append("  comparison: not needed, no committed requirement change")
        return todo
    rel = _join(req_root, "reports", report_name(branch))
    path = Path(repo) / rel
    if not path.is_file():
        out.append("  comparison: %s missing" % rel)
        todo.append("req-compare")
        return todo
    try:
        rep = parse_report(read_text(path))
    except ParseError as e:
        out.append("  comparison: %s cannot be read: %s" % (rel, e))
        todo.append("req-compare")
        return todo
    fresh = (rep.base_hash, rep.head_hash) == hashes(repo, req_root, base)
    open_f = [f.fid for f in rep.findings if not f.decision]
    out.append("  comparison: %s · %s · %d finding(s), %d without a decision" % (
        rel, "fresh" if fresh else "stale", len(rep.findings), len(open_f)))
    if not fresh:
        todo.append("req-compare: the report is stale")
    elif open_f:
        todo.append("req-decide: %s" % ", ".join(open_f))
    elif not todo:
        todo.append("open the pull request and ask a teammate to approve it")
    return todo
