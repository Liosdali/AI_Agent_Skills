"""Views for programs: the requirement set as data, the measures of a repo, and the chain of a requirement.

Like the overviews they list facts with the same result on every machine; they judge nothing. `req.py` prints
them as JSON (`export`, `metrics --json`, `status --json`) or as text (`metrics`, `history`)."""
from __future__ import annotations

import difflib
import re
from datetime import date
from pathlib import Path
from statistics import median
from typing import Dict, List, Sequence

from .gitutil import GitError, _text, git
from .model import Requirement, _join, list_items, parse_acs
from .overview import answer_stats
from .refine import Refine, list_value

SIZES = ("XS", "S", "M", "L", "XL")
_FILE = re.compile(r"^diff --git a/.*?(REQ-[a-z0-9]+(?:-[a-z0-9]+)+)\.md b/")
_STATUS = re.compile(r"^\+status:\s*([a-z-]+)")
_DAY = re.compile(r"^@(\d{4}-\d{2}-\d{2})$")
_PARTS = ("Statement", "Acceptance criteria", "Rationale", "Assumptions")


def supersedes(r: Requirement) -> List[str]:
    return [x.strip() for x in r.supersedes.split(",") if x.strip()]


def requirement_row(r: Requirement) -> dict:
    """One requirement as data: every field of its frontmatter under its own name, and its sections."""
    acs, _ = parse_acs(r.sections.get("Acceptance criteria", ""))
    return {
        "id": r.id, "title": r._s("title"), "area": r.area, "type": r._s("type"), "status": r.status,
        "size": r.size, "risk": r.risk or "normal", "priority": r._s("priority"), "author": r.author,
        "stakeholder": r._s("stakeholder"), "release": r.release, "carried_from": list(r.carried_from),
        "screen": r.screen, "refine": r.refine, "parent": r._s("parent"), "depends_on": sorted(r.depends_on),
        "supersedes": supersedes(r), "source": r._s("source"), "review_by": r.review_by,
        "statement": r.sections.get("Statement", ""), "rationale": r.sections.get("Rationale", ""),
        "criteria": [{"n": a.n, "text": a.text, "layer": a.layer} for a in acs],
        "assumptions": list_items(r.sections.get("Assumptions", "")),
        "path": r.path,
    }


def export_data(reqs: Sequence[Requirement], kit: str, release: str = "", status: str = "") -> dict:
    rows = [requirement_row(r) for r in sorted(reqs, key=lambda r: r.id)
            if (not release or r.release == release) and (not status or r.status == status)]
    return {"kit": kit, "count": len(rows), "requirements": rows}


def open_nodes(refines: Sequence[Refine]) -> List[dict]:
    """The nodes of open trees that still wait for an answer, and the people each one waits for."""
    out: List[dict] = []
    for rf in refines:
        if rf.status != "open":
            continue
        for n in rf.nodes:
            f = n.fields
            if f.get("answer") or "closed_with_missing" in f:
                continue
            if "audience" in f:
                got = {a.handle for a in n.answers if a.norm}
                who = [h.strip() for h in list_value(f.get("audience")) if h.strip() not in got]
            else:
                who = [str(f.get("owner"))] if f.get("owner") else []
            out.append({"tree": rf.id, "node": n.nid, "title": n.title, "question": str(f.get("question") or ""),
                        "waits_for": who, "deadline": str(f.get("deadline") or ""), "path": rf.path})
    return out


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def node_ages(repo: Path, refines: Sequence[Refine], today: date) -> List[dict]:
    """open_nodes with 'since' (the day of the commit that added the node) and 'age_days'. A node that no commit
    holds yet has since '' and age 0. One git call per open node; open nodes are few."""
    rows = open_nodes(refines)
    for row in rows:
        try:
            # the heading '## N<k> ·' is written once, when the node is added; a changed title keeps the start
            days = _text(git(repo, "log", "--reverse", "--format=%cs", "-S## %s " % row["node"], "--",
                             row["path"])).split()
        except GitError:
            days = []
        row["since"] = days[0] if days else ""
        row["age_days"] = max(0, _days(days[0], today.isoformat())) if days else 0
    return sorted(rows, key=lambda r: (-r["age_days"], r["tree"], r["node"]))


def cycle_times(repo: Path, req_root: str, reqs: Sequence[Requirement]) -> List[dict]:
    """For each requirement that is done: the day of its first commit, the day of the commit that set
    'status: done', and the days between them. One walk through the history of the reqs folder; a file that moved
    to another folder keeps its start, because a requirement is known by its ID."""
    try:
        log = _text(git(repo, "log", "--reverse", "--format=@%cs", "-p", "--unified=0", "--no-color",
                        "--no-renames", "--", _join(req_root, "reqs")))
    except GitError:
        return []
    first: Dict[str, str] = {}
    state: Dict[str, tuple] = {}  # ID -> (status, the day it got that status)
    day, rid = "", ""
    for line in log.split("\n"):
        m = _DAY.match(line)
        if m:
            day, rid = m.group(1), ""
            continue
        m = _FILE.match(line)
        if m:
            rid = m.group(1)
            first.setdefault(rid, day)
            continue
        if line.startswith("diff --git "):
            rid = ""  # another file of the folder
            continue
        m = _STATUS.match(line) if rid else None
        if m and state.get(rid, ("",))[0] != m.group(1):
            state[rid] = (m.group(1), day)
    out: List[dict] = []
    for r in sorted(reqs, key=lambda r: r.id):
        if r.status == "done" and state.get(r.id, ("",))[0] == "done" and first.get(r.id):
            out.append({"id": r.id, "size": r.size, "first_commit": first[r.id], "done": state[r.id][1],
                        "days": max(0, _days(first[r.id], state[r.id][1]))})
    return out


def _summary(days: List[int]) -> dict:
    return {"count": len(days), "median_days": median(days) if days else None,
            "longest_days": max(days) if days else None}


def metrics_data(repo: Path, req_root: str, reqs: Sequence[Requirement], refines: Sequence[Refine],
                 today: date) -> dict:
    nodes = node_ages(repo, refines, today)
    cycles = cycle_times(repo, req_root, reqs)
    by_size = {s: _summary([c["days"] for c in cycles if c["size"] == s]) for s in SIZES
               if any(c["size"] == s for c in cycles)}
    cycle = _summary([c["days"] for c in cycles])
    cycle.update(by_size=by_size, requirements=cycles)
    return {"today": today.isoformat(),
            "open_nodes": dict(_summary([n["age_days"] for n in nodes]), nodes=nodes),
            "cycle_time": cycle, "answers": answer_stats(list(refines))}


def _num(v) -> str:
    return "%g" % v


def metrics_lines(data: dict) -> List[str]:
    out: List[str] = []
    nodes = data["open_nodes"]
    if nodes["count"]:
        out.append("Open nodes: %d · median age %s day(s) · oldest %s day(s)" % (
            nodes["count"], _num(nodes["median_days"]), _num(nodes["longest_days"])))
        out += ["  %s#%s · %s · %d day(s)%s" % (
            n["tree"], n["node"], ", ".join(n["waits_for"]) or "no owner", n["age_days"],
            " · since %s" % n["since"] if n["since"] else " · not committed yet") for n in nodes["nodes"]]
    else:
        out.append("Open nodes: none")
    cycle = data["cycle_time"]
    if cycle["count"]:
        out.append("Cycle time, first commit to status done: %d requirement(s) · median %s day(s) · "
                   "longest %s day(s)" % (cycle["count"], _num(cycle["median_days"]), _num(cycle["longest_days"])))
        out.append("  by size: %s" % " · ".join(
            "%s median %s day(s) (%d)" % (s, _num(v["median_days"]), v["count"])
            for s, v in cycle["by_size"].items()))
    else:
        out.append("Cycle time, first commit to status done: no requirement is done")
    a = data["answers"]
    total = a["user"] + a["suggestion"] + a["assumption"]
    out.append("Answers: %d · own words %d · a suggestion %d · an assumption %d · the "
               "recommended option taken %d of %d" % (total, a["user"], a["suggestion"], a["assumption"],
                                                      a["taken"], a["recommended"]))
    return out


def _changes(old: Requirement, new: Requirement) -> List[str]:
    """The lines that differ between two requirements: the title and each section, old lines with '-', new
    lines with '+'."""
    out: List[str] = []
    pairs = [("Title", old._s("title"), new._s("title"))]
    pairs += [(name, old.sections.get(name, ""), new.sections.get(name, "")) for name in _PARTS]
    for name, a, b in pairs:
        if a.strip() == b.strip():
            continue
        out.append("%s:" % name)
        out += [line[0] + " " + line[2:] for line in difflib.ndiff(a.strip().split("\n"), b.strip().split("\n"))
                if line[:1] in ("-", "+") and line[2:].strip()]
    return out or ["the same title and text"]


def history_lines(rid: str, reqs: Sequence[Requirement]) -> List[str]:
    """The chain of a requirement: what it replaced and what replaced it, the earliest first, with the change of
    the text at each step. A chain may branch: one requirement can replace two, and two can replace one."""
    by_id = {r.id: r for r in reqs}
    older = {r.id: [s for s in supersedes(r) if s in by_id] for r in reqs}
    newer: Dict[str, List[str]] = {}
    for r in reqs:
        for s in older[r.id]:
            newer.setdefault(s, []).append(r.id)
    chain, todo = set(), [rid]
    while todo:
        x = todo.pop()
        if x not in chain:
            chain.add(x)
            todo += older.get(x, []) + newer.get(x, [])
    order: List[str] = []

    def visit(x: str, above: tuple = ()) -> None:
        if x in order or x in above:  # a cycle of supersedes is an error of the check; it must not hang here
            return
        for s in sorted(older.get(x, [])):
            visit(s, above + (x,))
        order.append(x)

    for x in sorted(chain):
        visit(x)
    out: List[str] = []
    for x in order:
        r = by_id[x]
        out.append("%s · %s · release %s · %s" % (x, r.status, r.release or "-", r._s("title")))
        for s in supersedes(r):
            if s not in by_id:
                out.append("  replaces %s: no such requirement in this repo" % s)
                continue
            out.append("  replaces %s:" % s)
            out += ["    " + line for line in _changes(by_id[s], r)]
    if len(order) == 1 and not supersedes(by_id[rid]):
        out.append("  it replaces no requirement, and no requirement replaces it")
    return out
