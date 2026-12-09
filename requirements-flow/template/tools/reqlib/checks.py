from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Sequence

from .model import (TEST_LAYERS, Issue, Member, ParseError, Requirement, _join, fold, list_items,
                    parse_acs, read_text)
from .refine import REFINE_REF

REQUIRED = ("id", "title", "area", "type", "status", "author", "source", "size", "refine")
ENUMS = {
    "type": ("functional", "quality", "constraint"),
    "status": ("draft", "approved", "in-progress", "done", "cancelled", "superseded"),
}
SIZES = ("XS", "S", "M", "L", "XL")
READY_SIZES = ("XS", "S")
SENTENCE_END = re.compile(r"[.!?](?=\s|$)")
MAX_WORDS = 30
ID_RE = re.compile(r"^REQ-[a-z0-9]+(-[a-z0-9]+)+$")
EARS = {"en": re.compile(r"(?i)\bshall\b"), "tr": re.compile(r"(?i)\w+(meli|malı)(dir|dır)?\b")}
# Counting needs a stricter Turkish form than EARS: '-meli' only at the end of a clause, so 'temeli' is no modal.
MODAL = {"en": re.compile(r"(?i)\bshall\b"),
         "tr": re.compile(r"(?i)\w+(?:meli|malı)(?:(?:dir|dır)\b|(?=\s*[.,;:])|(?=\s*$)|(?=\s+ve\s))")}
PLACEHOLDER = re.compile(r"<[A-Za-z][^<>\n]*>|(?<!\S)\.\.\.(?=[\s,.)]|$)")  # left over from the template
CALQUE_TR = re.compile(r"(?i)^\s*ne zaman\b")


def _refs(r: Requirement) -> List[str]:
    return [x.strip() for x in r.supersedes.split(",") if x.strip()]


def has_open_question(r: Requirement) -> bool:
    return any(i.startswith("[ ]") for i in list_items(r.sections.get("Open questions", "")))


def find_cycles(reqs: List[Requirement]) -> List[List[str]]:
    deps: Dict[str, List[str]] = {}
    for r in reqs:
        deps.setdefault(r.id, sorted(set(r.depends_on)))
    deps = {k: [d for d in v if d in deps] for k, v in deps.items()}
    found = set()
    for start in sorted(deps):
        # only walk nodes >= start, so each cycle is found from its smallest ID
        stack = [(start, iter(deps[start]))]
        path = [start]
        while stack:
            node, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                stack.pop()
                path.pop()
            elif nxt == start:
                found.add(tuple(path))
            elif nxt > start and nxt not in path:
                path.append(nxt)
                stack.append((nxt, iter(deps[nxt])))
    return sorted([list(c) for c in found])


def _words(text: str, words: List[str], lang: str) -> List[str]:
    t = fold(text, lang)
    return [w for w in words if re.search(r"(?<!\w)%s(?!\w)" % re.escape(fold(w, lang)), t)]


def check_requirements(reqs: List[Requirement], team: List[Member], glossary: dict,
                       smells: List[str], lang: str, req_root: str = ".",
                       absolutes: Sequence[str] = ()) -> List[Issue]:
    out: List[Issue] = []
    handles = {m.handle for m in team}
    by_id: Dict[str, Requirement] = {}
    prefix = _join(req_root, "reqs") + "/"

    def err(r, msg):
        out.append(Issue("error", r.path, msg))

    for r in reqs:
        for k in REQUIRED:
            if not r._s(k):
                err(r, "missing required field '%s'" % k)
        for k, allowed in ENUMS.items():
            if r._s(k) and r._s(k) not in allowed:
                err(r, "bad %s '%s' (allowed: %s)" % (k, r._s(k), ", ".join(allowed)))
        if r.size and r.size not in SIZES:
            err(r, "bad size '%s' (allowed: %s)" % (r.size, ", ".join(SIZES)))
        if r.refine and not REFINE_REF.match(r.refine):
            err(r, "bad refine '%s' (expected RF-<slug>#N<k>)" % r.refine)
        for problem in parse_acs(r.sections.get("Acceptance criteria", ""))[1]:
            err(r, problem)
        if r.id:
            if r.id != Path(r.path).stem:
                err(r, "id '%s' does not match file name" % r.id)
            if not ID_RE.match(r.id) or (r.area and not r.id.startswith("REQ-%s-" % r.area)):
                err(r, "id '%s' must look like REQ-<area>-<slug>" % r.id)
            if r.id in by_id:
                err(r, "duplicate id '%s' (also in %s)" % (r.id, by_id[r.id].path))
            else:
                by_id[r.id] = r
        # area = first folder under <req_root>/reqs, wherever the root itself sits
        rest = r.path[len(prefix):].split("/") if r.path.startswith(prefix) else []
        folder = rest[0] if len(rest) >= 2 else ""
        if r.area and folder != r.area:
            err(r, "folder '%s' does not match area '%s'" % (folder, r.area))
        if r.author and r.author not in handles:
            err(r, "author '%s' is not in team.md" % r.author)

    for r in reqs:
        for ref in r.depends_on + _refs(r):
            if ref not in by_id:
                err(r, "unknown requirement id '%s'" % ref)
        for ref in _refs(r):
            if ref in by_id and by_id[ref].status != "superseded":
                err(r, "supersedes %s but its status is '%s', not superseded" % (ref, by_id[ref].status))
        if r.status in ("approved", "in-progress", "done"):
            if not r.release:
                err(r, "status %s requires a release" % r.status)
            if r.size in SIZES and r.size not in READY_SIZES:
                err(r, "size %s is too large for %s; split it" % (r.size, r.status))
            if has_open_question(r):
                err(r, "unanswered open questions (unchecked '- [ ]')")
            if not list_items(r.sections.get("Acceptance criteria", "")):
                err(r, "status %s requires acceptance criteria" % r.status)
            if list_items(r.sections.get("Assumptions", "")) and not r.review_by:
                err(r, "status %s with assumptions requires review_by: the release that revisits them" % r.status)

        stmt = r.sections.get("Statement", "")
        text = stmt + "\n" + r.sections.get("Acceptance criteria", "")
        for preferred, syns in glossary.items():
            for w in _words(text, syns, lang):
                err(r, "forbidden term '%s'; use '%s'" % (w, preferred))
        for w in _words(text, smells, lang):
            out.append(Issue("warning", r.path, "vague word '%s'" % w))
        n_words = len(stmt.split())
        if n_words > MAX_WORDS:
            out.append(Issue("warning", r.path, "statement has %d words (over %d); tighten or split it"
                             % (n_words, MAX_WORDS)))
        if len(SENTENCE_END.findall(stmt.strip())) > 1:
            out.append(Issue("warning", r.path, "statement should be one sentence"))
        if not EARS.get(lang, EARS["en"]).search(stmt):
            out.append(Issue("warning", r.path, "statement does not follow the EARS pattern (%s)" % lang))

        def warn(msg):
            out.append(Issue("warning", r.path, msg))

        for w in _words(text, list(absolutes), lang):
            warn("absolute term '%s'; state the condition or the number it stands for" % w)
        modals = sum(1 for _ in MODAL.get(lang, MODAL["en"]).finditer(stmt))
        if modals > 1:
            warn("statement has %d obligations; one requirement states one behaviour, split it" % modals)
        if r._s("type") == "quality" and not re.search(r"\d", re.sub(r"\[AC\d+\]", "", text)):
            warn("quality requirement states no number; give the target and how it is measured")
        if PLACEHOLDER.search(r._s("title") + "\n" + text):
            warn("template placeholder left in the title, statement or criteria ('<...>' or '...')")
        if lang == "tr" and CALQUE_TR.search(stmt):
            warn("statement starts with 'Ne zaman'; write '... olduğunda, sistem ...'")
        if r.status == "draft" and "Rationale" in r.sections and not r.sections["Rationale"]:
            warn("rationale is empty; say why the requirement exists")

    for cyc in find_cycles(reqs):
        out.append(Issue("error", by_id[cyc[0]].path, "dependency cycle: %s" % " -> ".join(cyc + cyc[:1])))
    return out


def check_inbox(repo: Path, req_root: str, strict: bool = False) -> List[Issue]:
    """Unmarked inbox items warn on commit (stage 1 intake) and fail the PR check (strict)."""
    out: List[Issue] = []
    base = Path(repo) / _join(req_root, "inbox")
    for p in sorted(base.glob("*.md")) if base.is_dir() else []:
        rel = p.relative_to(repo).as_posix()
        try:
            text = read_text(p)
        except ParseError as e:
            out.append(Issue("error", rel, str(e)))
            continue
        for n, line in enumerate(text.split("\n"), start=1):
            if re.match(r"^\s*- ", line) and "→" not in line and "->" not in line:
                out.append(Issue("error" if strict else "warning", "%s:%d" % (rel, n), "inbox item has no → marker"))
    return out
