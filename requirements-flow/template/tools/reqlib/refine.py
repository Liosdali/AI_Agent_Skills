from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from .model import (Issue, Member, ParseError, Requirement, _join, _value, list_items,  # noqa: F401
                    parse_frontmatter, read_text, split_list)
from .votes import option_answers, read_result


_NODE_RE = re.compile(r"^## (N\d+) \u00b7 (\S.*)$")
_ANSWER_RE = re.compile(r"^- ([^:\s]+):\s*(.+?)\s+\(source:\s*(suggestion|user)\s*\)\s*$")
REFINE_KEYS = {"id", "source", "author", "status", "continues", "continues_item", "lane", "confirmed_by"}
_INBOX_OF = re.compile(r"^inbox/([A-Za-z0-9][A-Za-z0-9_.-]*?)-\d{4}-\d{2}-\d{2}\.md(?:#|$)")
LANE = "small"  # lane: small, the small-change lane: one requirement, size XS, risk low
NODE_KEYS = {"question", "options", "recommended", "answer", "source", "by", "owner", "parent",
             "children", "reqs", "out_of_scope", "no_requirement",
             "audience", "policy", "deadline", "closed_with_missing", "decision", "prototype", "via"}
_APPROVED = ("approved", "in-progress", "done")
SOURCES = ("suggestion", "user", "assumption")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
NEED = "N0"  # '## N0 · Need': the answer the Rationale of every requirement of the tree comes from
REFINE_REF = re.compile(r"^(RF-%s)#(N\d+)$" % SLUG.pattern)
_VOTE = re.compile(r"^vote:\s*(CONFLICT-%s)$" % SLUG.pattern)
_QUORUM = re.compile(r"^quorum-(\d+)$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass
class Answer:
    handle: str
    text: str
    source: str

    @property
    def items(self) -> List[str]:
        """The chosen values, read like a node's answer: quotes stripped, a [list] kept as items."""
        v = _value(self.text)
        return [x.strip() for x in v] if isinstance(v, list) else split_list(v)

    @property
    def norm(self) -> str:
        v = _value(self.text)
        return (", ".join(v) if isinstance(v, list) else v).strip()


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
    lane = property(lambda s: s._s("lane"))
    confirmed_by = property(lambda s: s._s("confirmed_by"))

    @property
    def requester(self) -> str:
        """The person whose request this tree answers: the handle in the name of its inbox file."""
        m = _INBOX_OF.match(self.source)
        return m.group(1) if m else ""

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
    m = REFINE_REF.match(value.strip())
    return (m.group(1), m.group(2)) if m else None


def list_value(v) -> List[str]:
    if isinstance(v, list):
        return [x for x in v if x]
    return split_list(v) if v else []


def _text(v) -> str:
    return ", ".join(v) if isinstance(v, list) else (v or "")


def answer_values(ans, options: Sequence[str] = ()) -> List[str]:
    """The values of an answer. A [list] is taken as it is. A single value that is one of the options as a
    whole is one value, also with a comma in it ('1.500,00 TL', 'Ankara, Istanbul only'); any other text is
    read as before, split at its commas."""
    if isinstance(ans, list):
        return [x.strip() for x in ans]
    whole = (ans or "").strip()
    if whole and whole in options:
        return [whole]
    return [x.strip() for x in split_list(ans or "")]


def _got(node: Node, audience: List[str]) -> set:
    return {a.handle for a in node.answers if a.handle in audience and a.norm}  # an empty answer is no answer


def _closed_missing(node: Node, audience: List[str], got: set) -> bool:
    """A valid closed_with_missing: the audience minus the answerers, and a deadline."""
    missing = list_value(node.fields.get("closed_with_missing"))
    return bool(missing) and set(missing) == set(audience) - got and bool(_text(node.fields.get("deadline")))


def _valid_policy(policy: str, audience: List[str]) -> bool:
    m = _QUORUM.match(policy)
    return policy in ("first", "all") or bool(m and 1 <= int(m.group(1)) <= len(set(audience)))


def _policy_met(node: Node, audience: List[str], policy: str) -> bool:
    if not _valid_policy(policy, audience):
        return False
    got = _got(node, audience)
    if _closed_missing(node, audience, got):
        return True
    m = _QUORUM.match(policy)
    if policy == "first":
        return len(got) >= 1
    if m:
        return 1 <= int(m.group(1)) <= len(set(audience)) and len(got) >= int(m.group(1))
    if policy == "all":
        return got >= set(audience)
    return False


def node_status(node: Node) -> str:
    """unanswered | waiting | agreed | disagreed, for a node with audience."""
    audience = list_value(node.fields.get("audience"))
    got = _got(node, audience)
    if not got:
        return "unanswered"
    if not _policy_met(node, audience, _text(node.fields.get("policy"))):
        return "waiting"
    return "agreed" if len({a.norm for a in node.answers if a.handle in got}) == 1 else "disagreed"


def _valid_date(v: str) -> bool:
    if not _DATE.match(v):
        return False
    try:
        date(int(v[:4]), int(v[5:7]), int(v[8:]))
    except ValueError:
        return False
    return True


def _check_team_node(n: Node, handles: set, repo: Path, req_root: str, nerr) -> Tuple[bool, bool]:
    """Check a node with audience. Returns (settled, nobody_answered): settled means answer: is set or
    the whole audience is closed_with_missing."""
    f = n.fields
    audience = [a.strip() for a in list_value(f.get("audience"))]
    policy = _text(f.get("policy"))
    if "team" in audience:
        nerr("audience 'team' is not allowed; write the handles (team is expanded when the node is written)")
    if not audience:
        nerr("audience must list at least one handle from team.md")
    if len(set(audience)) != len(audience):
        nerr("audience lists a handle more than once")
    for h in audience:
        if h != "team" and h not in handles:
            nerr("audience '%s' is not in team.md" % h)
    for k in ("owner", "by", "source", "via"):
        if k in f:
            nerr("%s is not used with audience" % k)
    if not policy:
        nerr("policy is required with audience")
    else:
        if not _valid_policy(policy, audience):
            nerr("policy '%s' must be first, quorum-<n> with 1 <= n <= audience size, or all" % policy)
    deadline = _text(f.get("deadline"))
    if not deadline:
        nerr("deadline is required with audience")
    elif not _valid_date(deadline):
        nerr("deadline '%s' must be YYYY-MM-DD" % deadline)
    options = [o.strip() for o in list_value(f.get("options"))]
    seen = set()
    for a in n.answers:
        if a.handle not in audience:
            nerr("%s is not in the audience" % a.handle)
        elif a.handle in seen:
            nerr("more than one answer from %s" % a.handle)
        seen.add(a.handle)
        if not a.norm:
            nerr("answer from %s is empty; quote a value with # or ," % a.handle)
        elif a.source == "suggestion":
            for v in answer_values(_value(a.text), options):
                if v.strip() not in options:
                    nerr("source is suggestion but answer '%s' from %s is not in options" % (v, a.handle))
    got = _got(n, audience)
    if "closed_with_missing" in f and not _closed_missing(n, audience, got):
        want = set(audience) - got
        if not want:
            nerr("everyone answered; delete closed_with_missing")
        elif set(list_value(f.get("closed_with_missing"))) != want:
            nerr("closed_with_missing must be exactly the audience members who did not answer: %s"
                 % ", ".join(sorted(want)))
        else:
            nerr("closed_with_missing needs a deadline")
    decision = _text(f.get("decision"))
    if decision and not _VOTE.match(decision):
        nerr("decision '%s' must look like vote: CONFLICT-<slug>" % decision)
    answer = _text(f.get("answer"))
    if not got and policy and _policy_met(n, audience, policy):
        if answer:
            nerr("answer is not allowed when nobody answered; cut the branch with out_of_scope or no_requirement")
        return True, True
    if not answer:
        return False, False
    if not policy or not _policy_met(n, audience, policy):
        nerr("answer is set but the policy is not met (node is %s)" % node_status(n))
        return True, False
    texts = sorted({a.norm for a in n.answers if a.handle in got})
    if len(texts) == 1:
        if answer.strip() != texts[0]:
            nerr("answer '%s' must equal the agreed answer '%s'" % (answer, texts[0]))
        return True, False
    m = _VOTE.match(_text(f.get("decision")))
    if not m:
        nerr("answers differ; the node needs decision: vote: CONFLICT-<slug>")
        return True, False
    conflict = m.group(1)
    try:
        res = read_result(repo, req_root, conflict)
        if res is None:
            nerr("%s has no result yet" % conflict)
            return True, False
        if res.get("status") != "decided":
            nerr("%s is not decided (status %s)" % (conflict, res.get("status")))
            return True, False
        winner = str(res.get("winner", ""))
        text = option_answers(Path(repo) / _join(req_root, "decisions", conflict)).get(winner)
    except (ParseError, ValueError) as e:
        nerr("%s cannot be read: %s" % (conflict, e))
        return True, False
    if text is None:
        nerr("winner %s of %s has no answer: line in options.md" % (winner, conflict))
    elif answer.strip() != text:
        nerr("answer '%s' must equal the answer of winner %s of %s: '%s'" % (answer, winner, conflict, text))
    return True, False


def assumption_nodes(refine: Refine, node: Optional[Node]) -> List[str]:
    """IDs of the node and its ancestors that were answered with source: assumption, root first."""
    out: List[str] = []
    seen = set()
    while node is not None and node.nid not in seen:
        seen.add(node.nid)
        if _text(node.fields.get("source")) == "assumption":
            out.append(node.nid)
        parent = _text(node.fields.get("parent"))
        node = refine.node(parent) if parent else None
    return out[::-1]


def check_refines(refines: List[Refine], reqs: List[Requirement], team: List[Member],
                  repo: Path, req_root: str) -> List[Issue]:
    issues: List[Issue] = []
    handles = {m.handle for m in team}
    members = {m.handle for m in team if m.role != "stakeholder"}
    by_id = {r.id: r for r in refines}
    req_by_id = {q.id: q for q in reqs}

    for r in refines:
        def err(msg: str, where: str = r.path) -> None:
            issues.append(Issue("error", where, msg))

        stem = r.path.rsplit("/", 1)[-1][:-3] if r.path.endswith(".md") else r.path
        if not SLUG.fullmatch(stem):
            err("file name '%s' must be a slug: lowercase letters, digits and single hyphens" % stem)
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
        if "lane" in r.fields and r.lane != LANE:
            err("lane '%s' must be %s; without the line the tree takes the full question rounds" % (r.lane, LANE))
        if r.confirmed_by and r.confirmed_by not in handles:
            err("confirmed_by '%s' is not in team.md: it names the person who read the finished statements "
                "against the request" % r.confirmed_by)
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
            if n.nid == NEED:  # why the request exists: the root, and a question about the person's own work
                if _text(f.get("parent")):
                    nerr("%s is the need node, the root of the tree; it takes no parent" % NEED)
                if list_value(f.get("recommended")):
                    nerr("%s is the need node; a need question takes no recommended" % NEED)
            if not _text(f.get("question")):
                nerr("question is missing")
            proto = _text(f.get("prototype"))
            if proto:
                want = "refine/%s/%s.html" % (r.slug, n.nid)
                if proto != want:
                    nerr("prototype must be %s" % want)
                else:
                    p = Path(repo) / _join(req_root, proto)
                    # exact case of folder and file, also on case-insensitive file systems (Git is not)
                    if not (p.is_file() and p.name in os.listdir(str(p.parent))
                            and p.parent.name in os.listdir(str(p.parent.parent))):
                        nerr("prototype file %s does not exist" % proto)
            answered = bool(_text(f.get("answer")))
            audience = "audience" in f
            settled, nobody = answered, False
            if audience:
                settled, nobody = _check_team_node(n, handles, repo, req_root, nerr)
            else:
                for k in ("policy", "deadline", "closed_with_missing", "decision"):
                    if k in f:
                        nerr("%s is used only with audience" % k)
            if not settled:
                unanswered.append(n.nid)
            if not settled and not audience and _text(f.get("owner")) not in handles:
                nerr("unanswered node needs owner: <handle from team.md>")
            if answered and not audience:
                src = _text(f.get("source"))
                if src not in SOURCES:
                    nerr("answered node needs source: suggestion, user or assumption")
                if _text(f.get("by")) not in handles:
                    nerr("answered node needs by: <handle from team.md>")
            if "via" in f and not audience:
                # the person in 'by' gave the answer outside the repo, and 'via' wrote it down
                via = _text(f.get("via"))
                if not answered:
                    nerr("via is used only with an answer: it names who passed the answer on")
                elif via not in members:
                    nerr("via '%s' must be a member of team.md: the teammate who passed the answer on" % via)
                elif via == _text(f.get("by")):
                    nerr("via and by are both '%s': via is for an answer that another person gave; delete "
                         "the via line" % via)
            if settled:
                if nobody and any(list_value(f.get(k)) for k in ("children", "reqs")):
                    nerr("nobody answered; the node must not list children or reqs")
                keys = ("out_of_scope",) if nobody else ("children", "reqs", "out_of_scope")
                if not any(list_value(f.get(k)) for k in keys) and not _text(f.get("no_requirement")):
                    nerr("%s node needs %s or no_requirement" % (
                        "closed-with-nobody" if nobody else "answered", ", ".join(keys)))
            options = [o.strip() for o in list_value(f.get("options"))]
            for v in list_value(f.get("recommended")):
                if v.strip() not in options:
                    nerr("recommended '%s' is not in options" % v)
            if answered and _text(f.get("source")) == "suggestion":
                for v in answer_values(f.get("answer"), options):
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
        if r.lane == LANE:
            live = [req_by_id[i] for n in r.nodes for i in list_value(n.fields.get("reqs"))
                    if i in req_by_id and req_by_id[i].status not in ("cancelled", "superseded")]
            leave = "Delete 'lane: small' and ask the scope question (req-write)"
            if len(live) > 1:
                err("lane: small takes one requirement; this tree has %d (%s). %s"
                    % (len(live), ", ".join(q.id for q in live), leave))
            for q in live:
                if q.size != "XS" or q.risk != "low":
                    err("lane: small takes a requirement with size XS and risk: low; %s has size %s and risk %s. %s"
                        % (q.id, q.size or "-", q.risk or "normal", leave))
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
        assumed = assumption_nodes(target, node)
        if assumed and not list_items(q.sections.get("Assumptions", "")):
            issues.append(Issue("error", q.path, "rests on an assumption (%s %s); list it under '## Assumptions'"
                                % (target.id, ", ".join(assumed))))
        if q.status in _APPROVED and target.status != "closed":
            issues.append(Issue("error", q.path, "status %s needs %s to be closed; while the tree is open "
                                "again, the requirement is draft" % (q.status, target.id)))
    return issues
