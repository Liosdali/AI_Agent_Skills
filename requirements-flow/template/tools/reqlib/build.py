from __future__ import annotations

import heapq
from pathlib import Path
from typing import List, Sequence

from .checks import find_cycles, has_open_question
from .refine import Refine, list_value, parse_ref
from .model import (Issue, Requirement, _join, list_items, parse_frontmatter, parse_sections, read_text,
                    release_key)
from .votes import _options, read_result

LIVE = ("approved", "in-progress", "done")


def _included(reqs: List[Requirement], release: str) -> List[Requirement]:
    return [r for r in reqs if r.release == release and r.status in LIVE]


def compile_errors(reqs: List[Requirement], release: str, refines: List[Refine]) -> List[Issue]:
    out: List[Issue] = []
    rf_by_id = {f.id: f for f in refines}
    by_id = {r.id: r for r in reqs}
    inc = [r for r in reqs if r.release == release and r.status not in ("superseded",)]
    for r in sorted(inc, key=lambda r: r.id):
        if r.status in ("draft", "cancelled"):
            out.append(Issue("error", r.path, "status %s cannot be in release %s" % (r.status, release)))
            continue
        if has_open_question(r):
            out.append(Issue("error", r.path, "unanswered open questions (unchecked '- [ ]')"))
        ref = parse_ref(r.refine)
        rf = rf_by_id.get(ref[0]) if ref else None
        if ref is None:
            out.append(Issue("error", r.path, "refine '%s' is not a valid RF-<slug>#N<n> link" % r.refine))
        elif rf is None:
            out.append(Issue("error", r.path, "refine %s#%s names no refine file" % ref))
        else:
            if rf.node(ref[1]) is None:
                out.append(Issue("error", r.path, "refine %s#%s names no such node" % ref))
            if rf.status != "closed":
                out.append(Issue("error", r.path, "refine file %s is not closed" % rf.id))
        for d in r.depends_on:
            dep = by_id.get(d)
            if dep is None or dep.status not in LIVE:
                out.append(Issue("error", r.path, "dependency %s is not approved, in-progress or done" % d))
            elif not dep.release:
                out.append(Issue("error", r.path, "dependency %s has no release" % d))
            elif release_key(dep.release) > release_key(release):
                out.append(Issue("error", r.path, "dependency %s is in later release %s" % (d, dep.release)))
    ok = _included(reqs, release)
    for cyc in find_cycles(ok):
        out.append(Issue("error", by_id[cyc[0]].path, "dependency cycle: %s" % " -> ".join(cyc + cyc[:1])))
    return out


def _order(inc: List[Requirement]) -> List[Requirement]:
    by_id = {r.id: r for r in inc}
    deps = {i: {d for d in r.depends_on if d in by_id} for i, r in by_id.items()}
    ready = [i for i, d in deps.items() if not d]
    heapq.heapify(ready)
    out: List[Requirement] = []
    while ready:
        i = heapq.heappop(ready)
        out.append(by_id[i])
        for j, d in deps.items():
            if i in d:
                d.discard(i)
                if not d:
                    heapq.heappush(ready, j)
    return out


def _one(v) -> str:
    return v if isinstance(v, str) else ", ".join(v or [])


def _requirement(r: Requirement, lead: str = "") -> List[str]:
    """The blocks of one requirement in a compiled text. lead: text before the fields of its second line."""
    # the optional fields of 2.6.0 are written only when they are set: a release file of a repo that does not
    # use them stays what it was, byte for byte
    more = "".join(" · %s: %s" % (k, r._s(k)) for k in ("priority", "stakeholder", "parent") if r._s(k))
    blocks = ["### %s · %s" % (r.id, r.fields.get("title", "")),
              "%stype: %s · area: %s · size: %s · screen: %s · status: %s · depends_on: %s%s" % (
                  lead, r._s("type"), r.area, r.size, r.screen or "-", r.status,
                  ", ".join(sorted(r.depends_on)) or "-", more)]
    for name in ("Statement", "Acceptance criteria", "Rationale", "Assumptions"):
        text = r.sections.get(name, "")
        if text or name in ("Statement", "Acceptance criteria"):
            blocks += ["#### " + name, text]
    return blocks


def suggestions(inc: List[Requirement], refines: List[Refine]) -> List[str]:
    """One line per answer that the included requirements rest on and that the person took from an offered
    option (source: suggestion): the leaf of each requirement and the nodes above it."""
    by_id = {f.id: f for f in refines}
    out = set()
    for r in inc:
        ref = parse_ref(r.refine)
        rf = by_id.get(ref[0]) if ref else None
        node = rf.node(ref[1]) if rf else None
        seen = set()
        while node is not None and node.nid not in seen:
            seen.add(node.nid)
            if _one(node.fields.get("source")) == "suggestion" and node.fields.get("answer"):
                out.add("- %s#%s · %s · %s" % (rf.id, node.nid, node.title, _one(node.fields.get("answer"))))
            parent = _one(node.fields.get("parent"))
            node = rf.node(parent) if parent else None
    return sorted(out)


def compile_release(reqs: List[Requirement], results: List[dict], release: str, base_hash: str,
                    refines: List[Refine], records: Sequence[dict] = ()) -> str:
    """records: the decision records of the repo (records.load_records)."""
    inc = _included(reqs, release)
    ids = {r.id for r in inc}
    blocks = ["# Release %s" % release, "base_hash: %s" % base_hash, "## Requirements"]
    for r in _order(inc):
        blocks += _requirement(r)
    linked = set()
    for r in inc:
        ref = parse_ref(r.refine)
        if ref:
            linked.add(ref[0])
    oos = sorted({"- %s (%s#%s)" % (item, f.id, n.nid)
                  for f in refines if f.id in linked for n in f.nodes
                  for item in list_value(n.fields.get("out_of_scope"))})
    if oos:
        blocks += ["## Out of scope", "\n".join(oos)]
    asm = ["- %s · %s" % (r.id, item) for r in sorted(inc, key=lambda r: r.id)
           for item in list_items(r.sections.get("Assumptions", ""))]
    if asm:
        blocks += ["## Assumptions", "\n".join(asm)]
    sug = suggestions(inc, refines)
    if sug:
        blocks += ["## Taken from suggestions", "\n".join(sug)]
    dec = ["- %s · winner %s · objections kept: %d" % (x["conflict"], x["winner"], x["objections_kept"])
           for x in sorted(results, key=lambda x: x["conflict"])
           if x["status"] == "decided" and ids & set(x["affects"])]
    dec += ["- %s · chosen %s · decided by %s" % (x["name"], x["chosen"], ", ".join(x["decided_by"]))
            for x in sorted(records, key=lambda x: x["name"]) if ids & set(x["affects"])]
    rev = ["- %s · %s" % (r.id, r.fields.get("title", "")) for r in sorted(reqs, key=lambda r: r.id)
           if r.review_by == release and r.status != "cancelled"]
    chg = ["- %s → %s" % (o.strip(), r.id) for r in sorted(inc, key=lambda r: r.id)
           for o in r.supersedes.split(",") if o.strip()]
    # requirements that an earlier release did not deliver: the same ID and text, in this release now
    carried = ["- %s · from %s" % (r.id, ", ".join(r.carried_from)) for r in sorted(inc, key=lambda r: r.id)
               if r.carried_from]
    for title, items in (("Decisions", dec), ("Revisit", rev), ("Changes", chg), ("Carried over", carried)):
        if items:
            blocks += ["## " + title, "\n".join(items)]
    return "\n\n".join(blocks) + "\n"


def compile_current(reqs: List[Requirement]) -> str:
    """Everything in force as one text: each requirement that is approved, in work or done, whatever its
    release, in the order of its dependencies. It is a view of the files as they are now, not a baseline:
    nothing is written or tagged, and the next change makes it old."""
    inc = [r for r in reqs if r.status in LIVE]
    releases = sorted({r.release for r in inc if r.release}, key=release_key)
    blocks = ["# Requirements in force",
              "%d requirement(s) · releases: %s" % (len(inc), ", ".join(releases) or "none"), "## Requirements"]
    for r in _order(inc):
        blocks += _requirement(r, "release: %s · " % (r.release or "-"))
    return "\n\n".join(blocks) + "\n"


def load_results(repo: Path, req_root: str) -> List[dict]:
    base = Path(repo) / _join(req_root, "decisions")
    out: List[dict] = []
    for d in sorted(base.iterdir()) if base.is_dir() else []:
        res = read_result(repo, req_root, d.name) if d.is_dir() else None
        if not res:
            continue
        winner = res.get("winner", "")
        body = parse_frontmatter(read_text(d / "result.md"))[1]
        kept = list_items(parse_sections(body).get("Objections kept", ""))
        out.append({"conflict": d.name, "status": res.get("status", ""), "winner": winner,
                    "affects": _options(d)[1].get(winner, []) if winner else [],
                    "objections_kept": len(kept)})
    return out
