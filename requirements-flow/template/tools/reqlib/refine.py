from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

from .model import (Issue, Member, ParseError, Requirement, _join, _value, parse_frontmatter,  # noqa: F401
                    read_text, split_list)

_NODE_RE = re.compile(r"^## (N\d+) \u00b7 (\S.*)$")
_ANSWER_RE = re.compile(r"^- ([^:\s]+):\s*(.+?)\s+\(source:\s*(suggestion|user)\s*\)\s*$")
# Later tasks extend these sets (team keys, prototype).
REFINE_KEYS = {"id", "source", "author", "status", "continues", "continues_item"}
NODE_KEYS = {"question", "options", "recommended", "answer", "source", "by", "owner", "parent",
             "children", "reqs", "out_of_scope", "no_requirement"}
_APPROVED = ("approved", "in-progress", "done")
_REF_RE = re.compile(r"^(RF-[^#\s]+)#(N\d+)$")


@dataclass
class Answer:
    handle: str
    text: str
    source: str


@dataclass
class Node:
    nid: str
    title: str
    line: int
    fields: dict = field(default_factory=dict)
    answers: List[Answer] = field(default_factory=list)


@dataclass
class Refine:
    path: str
    fields: dict = field(default_factory=dict)
    request: str = ""
    nodes: List[Node] = field(default_factory=list)

    def _s(self, key: str) -> str:
        v = self.fields.get(key, "")
        return v if isinstance(v, str) else ",".join(v)

    id = property(lambda s: s._s("id"))
    status = property(lambda s: s._s("status"))
    author = property(lambda s: s._s("author"))
    source = property(lambda s: s._s("source"))

    @property
    def slug(self) -> str:
        return self.id[3:] if self.id.startswith("RF-") else self.id

    def node(self, nid: str) -> Optional[Node]:
        for n in self.nodes:
            if n.nid == nid:
                return n
        return None


def parse_refine(path: str, text: str) -> Refine:
    fm, body = parse_frontmatter(text)
    offset = text.count("\n") - body.count("\n")  # file line of body line i is offset + i + 1
    refine = Refine(path, fm)
    request: List[str] = []
    section = None  # None (before first heading) | "request" | Node
    for i, line in enumerate(body.split("\n")):
        n = offset + i + 1
        if line.startswith("## "):
            m = _NODE_RE.match(line)
            if line.strip() == "## Request":
                if section is not None or request:
                    raise ParseError("line %d: '## Request' must come first and only once" % n)
                section = "request"
            elif m:
                if refine.node(m.group(1)):
                    raise ParseError("line %d: duplicate node %s" % (n, m.group(1)))
                section = Node(m.group(1), m.group(2).strip(), n)
                refine.nodes.append(section)
            else:
                raise ParseError("line %d: node heading must be '## N<k> \u00b7 <title>'" % n)
            continue
        if section is None:
            if line.strip():
                raise ParseError("line %d: text before the first heading" % n)
        elif section == "request":
            request.append(line)
        elif line.strip():
            if line.startswith("- "):
                m = _ANSWER_RE.match(line)
                if not m:
                    raise ParseError("line %d: answer must look like '- <handle>: <answer> "
                                     "(source: suggestion|user)'" % n)
                section.answers.append(Answer(m.group(1), m.group(2), m.group(3)))
                continue
            key, sep, raw = line.partition(":")
            if not sep or not key.strip():
                raise ParseError("line %d: expected 'key: value'" % n)
            key = key.strip()
            if key in section.fields:
                raise ParseError("line %d: duplicate key '%s' in %s" % (n, key, section.nid))
            section.fields[key] = _value(raw)
    refine.request = "\n".join(request).strip()
    return refine


def load_refines(repo: Path, req_root: str) -> Tuple[List[Refine], List[Issue]]:
    refines: List[Refine] = []
    issues: List[Issue] = []
    repo = Path(repo)
    base = repo / _join(req_root, "refine")
    for p in sorted(base.glob("*.md")) if base.is_dir() else []:
        rel = p.relative_to(repo).as_posix()
        try:
            refines.append(parse_refine(rel, read_text(p)))
        except ParseError as e:
            issues.append(Issue("error", rel, str(e)))
    return refines, issues


def parse_ref(value: str) -> Optional[Tuple[str, str]]:
    m = _REF_RE.match(value.strip())
    return (m.group(1), m.group(2)) if m else None


def list_value(v) -> List[str]:
    if isinstance(v, list):
        return [x for x in v if x]
    return split_list(v) if v else []


def _text(v) -> str:
    return ", ".join(v) if isinstance(v, list) else (v or "")


def check_refines(refines: List[Refine], reqs: List[Requirement], team: List[Member]) -> List[Issue]:
    issues: List[Issue] = []
    handles = {m.handle for m in team}
    by_id = {r.id: r for r in refines}
    req_by_id = {q.id: q for q in reqs}

    for r in refines:
        def err(msg: str, where: str = r.path) -> None:
            issues.append(Issue("error", where, msg))

        stem = r.path.rsplit("/", 1)[-1][:-3] if r.path.endswith(".md") else r.path
        if r.id != "RF-" + stem:
            err("id '%s' must be 'RF-%s' (the file name)" % (r.id, stem))
        for k in sorted(set(r.fields) - REFINE_KEYS):
            err("unknown key '%s'" % k)
        if r.status not in ("open", "closed"):
            err("status '%s' must be open or closed" % r.status)
        if r.author not in handles:
            err("author '%s' is not in team.md" % r.author)
        if not r.source:
            err("source is missing")
        if not r.request:
            err("'## Request' must be present and not empty")
        cont = r.fields.get("continues")
        if cont is not None or r.fields.get("continues_item") is not None:
            ref = parse_ref(_text(cont)) if cont else None
            item = _text(r.fields.get("continues_item"))
            target = by_id.get(ref[0]) if ref else None
            tnode = target.node(ref[1]) if target else None
            if ref is None:
                err("continues must look like RF-<slug>#N<k>")
            elif tnode is None:
                err("continues %s names no existing node" % _text(cont))
            elif not item:
                err("continues_item is required with continues")
            elif item not in list_value(tnode.fields.get("out_of_scope")):
                err("continues_item '%s' is not in out_of_scope of %s" % (item, _text(cont)))

        unanswered = []
        for n in r.nodes:
            f = n.fields

            def nerr(msg: str) -> None:
                issues.append(Issue("error", r.path, "%s: %s" % (n.nid, msg)))

            for k in sorted(set(f) - NODE_KEYS):
                nerr("unknown key '%s'" % k)
            if not _text(f.get("question")):
                nerr("question is missing")
            answered = bool(_text(f.get("answer")))
            audience = "audience" in f
            if not answered:
                unanswered.append(n.nid)
            if not answered and not audience and _text(f.get("owner")) not in handles:
                nerr("unanswered node needs owner: <handle from team.md>")
            if answered and not audience:
                src = _text(f.get("source"))
                if src not in ("suggestion", "user"):
                    nerr("answered node needs source: suggestion or user")
                if _text(f.get("by")) not in handles:
                    nerr("answered node needs by: <handle from team.md>")
                if not any(list_value(f.get(k)) for k in ("children", "reqs", "out_of_scope")) \
                        and not _text(f.get("no_requirement")):
                    nerr("answered node needs children, reqs, out_of_scope or no_requirement")
            options = [o.strip() for o in list_value(f.get("options"))]
            for v in list_value(f.get("recommended")):
                if v.strip() not in options:
                    nerr("recommended '%s' is not in options" % v)
            if answered and _text(f.get("source")) == "suggestion":
                ans = f.get("answer")
                for v in (ans if isinstance(ans, list) else split_list(ans)):
                    if v.strip() not in options:
                        nerr("source is suggestion but answer '%s' is not in options" % v)
            parent = _text(f.get("parent"))
            if parent and r.node(parent) is None:
                nerr("parent %s does not exist" % parent)
            elif parent:
                seen, cur = {n.nid}, parent
                while cur:
                    if cur in seen:
                        nerr("parent chain has a cycle")
                        break
                    seen.add(cur)
                    pn = r.node(cur)
                    cur = _text(pn.fields.get("parent")) if pn else ""
            for c in list_value(f.get("children")):
                cn = r.node(c)
                if cn is None:
                    nerr("child %s does not exist" % c)
                elif _text(cn.fields.get("parent")) != n.nid:
                    nerr("child %s must have parent: %s" % (c, n.nid))
            for rid in list_value(f.get("reqs")):
                q = req_by_id.get(rid)
                if q is None:
                    nerr("requirement %s does not exist" % rid)
                elif q.refine != "%s#%s" % (r.id, n.nid):
                    nerr("requirement %s has refine '%s', expected '%s#%s'" % (rid, q.refine, r.id, n.nid))
        if r.status == "closed":
            for nid in unanswered:
                err("status is closed but %s is not answered" % nid)

    for q in reqs:
        ref = parse_ref(q.refine) if q.refine else None
        if ref is None:
            continue  # the requirement checks report a missing or malformed refine
        target = by_id.get(ref[0])
        node = target.node(ref[1]) if target else None
        if target is None:
            issues.append(Issue("error", q.path, "refine %s names no refine file" % q.refine))
            continue
        if node is None:
            issues.append(Issue("error", q.path, "refine %s names no such node" % q.refine))
        elif q.id not in list_value(node.fields.get("reqs")):
            issues.append(Issue("error", q.path, "node %s does not list %s in reqs" % (q.refine, q.id)))
        if q.status in _APPROVED and target.status != "closed":
            issues.append(Issue("error", q.path, "status %s needs %s to be closed" % (q.status, target.id)))
    return issues
