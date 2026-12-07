from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

from .model import Issue, ParseError, _join, _value, parse_frontmatter, read_text

_NODE_RE = re.compile(r"^## (N\d+) \u00b7 (\S.*)$")
_ANSWER_RE = re.compile(r"^- ([^:\s]+):\s*(.+?)\s+\(source:\s*(suggestion|user)\s*\)\s*$")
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
