from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Iterator, List, Sequence, Tuple

from .model import (RELEASE_RE, RISKS, Issue, Member, ParseError, Requirement, _join, fold, list_items,
                    parse_acs, read_text, release_key)
from .refine import REFINE_REF

REQUIRED = ("id", "title", "area", "type", "status", "author", "source", "size", "refine")
OPTIONAL = ("release", "screen", "depends_on", "supersedes", "review_by", "risk", "carried_from",
            "priority", "stakeholder", "parent")
PRIORITIES = ("must", "should", "could")
KEYS = REQUIRED + OPTIONAL  # a key outside this set is an error: 'dependson:' must not pass as nothing
ENUMS = {
    "type": ("functional", "quality", "constraint"),
    "status": ("draft", "approved", "in-progress", "done", "cancelled", "superseded"),
    "risk": RISKS,  # optional; empty means normal. 'low' is what the small-change lane asks for
    "priority": PRIORITIES,  # optional; a person sets it, and nothing in the flow reads it
}
SIZES = ("XS", "S", "M", "L", "XL")
READY_SIZES = ("XS", "S")
SENTENCE_END = re.compile(r"[.!?](?=\s|$)")
MAX_WORDS = 30
ID_RE = re.compile(r"^REQ-[a-z0-9]+(-[a-z0-9]+)+$")
# The Turkish predicate of a requirement: a verb with '-meli' / '-malı' at the end of its clause, with the copula
# and the plural that may follow it ('vermelidir', 'vermelidirler', 'göstermeli ve ...'). Asking for the place
# keeps 'temeli' (its base) and 'kalemli' from passing as a modal. The EARS test and the count of obligations
# read the same form: before 2.6.0 the EARS test took any word that holds 'meli', and missed 'vermelidirler'.
_MODAL_TR = (r"(?i)\w+(?:meli|malı)"
             r"(?:(?:dir|dır)(?:ler|lar)?\b|(?:ler|lar)\b|(?=\s*[.,;:])|(?=\s*$)|(?=\s+ve\s))")
EARS = {"en": re.compile(r"(?i)\bshall\b"), "tr": re.compile(_MODAL_TR)}
MODAL = {"en": re.compile(r"(?i)\bshall\b"), "tr": re.compile(_MODAL_TR)}
# left over from the template; the first character may be any letter ('<şehir>')
PLACEHOLDER = re.compile(r"<[^\W\d_][^<>\n]*>|(?<!\S)\.\.\.(?=[\s,.)]|$)")
CALQUE_TR = re.compile(r"(?i)^\s*ne zaman\b")
_AC_LABEL = re.compile(r"\[AC\d+\]")
_TEST_TAG = re.compile(r"\(test:[^)]*\)")  # '(test: e2e)' holds a digit that is no target
_PLURAL_EN = r"(?:e?s|'s|\u2019s)?"  # customer also finds customers and customer's
# Turkish: a word of the vague-word and absolute lists is also found with an ending that keeps its sense: the
# copula ('hızlıdır'), the conditional ('uygunsa', 'gerekliyse'), '-ken' and the adverb ending ('basitçe'). A
# derivation is another word and is left alone: 'sağlamalıdır' is no 'sağlam', and 'etkinlik' is no 'etkin'.
_TAIL_TR = r"(?:[dt][ıiuü]r|y?s[ae]|y?ken|[cç][ae])?"
# The three markers req-write appends to an inbox item, at the end of the item's line.
_ID = r"REQ-[a-z0-9]+(?:-[a-z0-9]+)+"
INBOX_MARKER = re.compile(r"(?:\u2192|->)\s*(?:RF-[a-z0-9]+(?:-[a-z0-9]+)*|%s(?:\s*,\s*%s)*|skip:\s*\S.*)\s*$"
                          % (_ID, _ID))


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


def _words(text: str, words: List[str], lang: str, inflected: bool = False) -> List[str]:
    """The listed words that occur in the text as whole words. inflected: in English also the plural and the
    possessive of a word (the forbidden-term rule is an error, so a plain plural must not slip through). In
    Turkish a word of the warning lists is found with the endings of _TAIL_TR; a forbidden term is matched as it
    is written, because an error must not rest on a guess about an ending."""
    t = fold(text, lang)
    if lang == "en":
        tail = _PLURAL_EN if inflected else ""
    else:
        tail = _TAIL_TR if lang == "tr" and not inflected else ""
    spans = {w: {m.span() for m in re.finditer(r"(?<!\w)%s%s(?!\w)" % (re.escape(fold(w, lang)), tail), t)}
             for w in words}
    if tail:
        # 'hızlıca' is in the list and is also 'hızlı' with an ending: report the place once, under the longer word
        for w in words:
            for other in words:
                if other != w and len(other) > len(w):
                    spans[w] -= spans[other]
    return [w for w in words if spans[w]]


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
        for k in sorted(set(r.fields) - set(KEYS)):
            err(r, "unknown key '%s' (allowed: %s)" % (k, ", ".join(KEYS)))
        if r.release and not RELEASE_RE.match(r.release):
            err(r, "bad release '%s': a release name holds only letters, digits, '.', '_' and '-' and starts "
                   "with a letter or digit" % r.release)
        left = r.carried_from
        if [c for c in left if not RELEASE_RE.match(c)]:
            err(r, "bad carried_from '%s': it lists release names" % ", ".join(left))
        elif left and not r.release:
            err(r, "carried_from needs a release: the release the requirement was carried over to")
        elif left and RELEASE_RE.match(r.release):
            keys = [release_key(c) for c in left + [r.release]]
            if any(a >= b for a, b in zip(keys, keys[1:])):
                err(r, "carried_from [%s] and release %s are not in order: carried_from lists each release the "
                       "requirement left, the earliest first, and release is later than all of them"
                    % (", ".join(left), r.release))
        for k, allowed in ENUMS.items():
            if r._s(k) and r._s(k) not in allowed:
                err(r, "bad %s '%s' (allowed: %s)" % (k, r._s(k), ", ".join(allowed)))
        if r.size and r.size not in SIZES:
            err(r, "bad size '%s' (allowed: %s)" % (r.size, ", ".join(SIZES)))
        if r.refine and not REFINE_REF.match(r.refine):
            err(r, "bad refine '%s' (expected RF-<slug>#N<k>)" % r.refine)
        if r._s("stakeholder") and r._s("stakeholder") not in handles:
            err(r, "stakeholder '%s' is not a handle in team.md" % r._s("stakeholder"))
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
        if not stmt:
            err(r, "'## Statement' is empty" if "Statement" in r.sections else "missing '## Statement'")
        text = stmt + "\n" + r.sections.get("Acceptance criteria", "")
        for preferred, syns in glossary.items():
            for w in _words(text, syns, lang, inflected=True):
                err(r, "forbidden term '%s'; use '%s'" % (w, preferred))
        for w in _words(text, smells, lang):
            out.append(Issue("warning", r.path, "vague word '%s'" % w))
        n_words = len(stmt.split())
        if n_words > MAX_WORDS:
            out.append(Issue("warning", r.path, "statement has %d words (over %d); tighten or split it"
                             % (n_words, MAX_WORDS)))
        if len(SENTENCE_END.findall(stmt.strip())) > 1:
            out.append(Issue("warning", r.path, "statement should be one sentence"))
        if stmt and not EARS.get(lang, EARS["en"]).search(stmt):
            out.append(Issue("warning", r.path, "statement does not follow the EARS pattern (%s)" % lang))

        def warn(msg):
            out.append(Issue("warning", r.path, msg))

        for w in _words(text, list(absolutes), lang):
            warn("absolute term '%s'; state the condition or the number it stands for" % w)
        modals = sum(1 for _ in MODAL.get(lang, MODAL["en"]).finditer(stmt))
        if modals > 1:
            warn("statement has %d obligations; one requirement states one behaviour, split it" % modals)
        if r._s("type") == "quality" and not re.search(r"\d", _TEST_TAG.sub("", _AC_LABEL.sub("", text))):
            warn("quality requirement states no number; give the target and how it is measured")
        if PLACEHOLDER.search(r._s("title") + "\n" + text):
            warn("template placeholder left in the title, statement or criteria ('<...>' or '...')")
        if lang == "tr" and CALQUE_TR.search(stmt):
            warn("statement starts with 'Ne zaman'; write '... olduğunda, sistem ...'")
        if r.status == "draft" and "Rationale" in r.sections and not r.sections["Rationale"]:
            warn("rationale is empty; say why the requirement exists")

    for cyc in find_cycles(reqs):
        out.append(Issue("error", by_id[cyc[0]].path, "dependency cycle: %s" % " -> ".join(cyc + cyc[:1])))
    for r in reqs:
        # parent: the requirement that this one details. It says where the requirement belongs; it is no dependency
        up = r._s("parent")
        if not up:
            continue
        if up == r.id:
            err(r, "parent names the requirement itself")
        elif up not in by_id:
            err(r, "parent '%s' is not a requirement of this repo" % up)
        else:
            seen, at = [r.id], up
            while at and at in by_id and at not in seen:
                seen.append(at)
                at = by_id[at]._s("parent")
            if at == r.id:
                err(r, "parent cycle: %s" % " -> ".join(seen + [r.id]))
            elif by_id[up].status in ("cancelled", "superseded") and r.status not in ("cancelled", "superseded"):
                out.append(Issue("warning", r.path, "parent %s is %s; name the requirement that took its place, "
                                 "or delete the line" % (up, by_id[up].status)))
    return out


def inbox_items(text: str) -> Iterator[Tuple[int, str]]:
    """(line number, line) of each inbox item: a '- ' line at the start of a line, outside a fenced code block.
    An indented '- ' line is part of the item above it."""
    fenced = False
    for n, line in enumerate(text.split("\n"), start=1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and line.startswith("- "):
            yield n, line


# An inbox item may quote a document that was saved under inbox/docs/: '- "<words>" (inbox/docs/<file>#L<n>)'.
DOC_REF = re.compile(r"\((inbox/docs/[^\s()#]+)(?:#(L|p)(\d+))?\)")
_DOC_QUOTE = re.compile(r'^- "(.+)"\s*\((inbox/docs/[^\s()#]+)#L(\d+)\)')
DOC_REACH = 10  # a quote may run on over this many lines of the document


def doc_problems(repo: Path, req_root: str, line: str) -> List[str]:
    """What is wrong with the documents that an inbox item names: the file is missing, the line is missing, or
    the quoted words do not stand at that line. A quote is evidence only when it can be found."""
    out: List[str] = []
    for m in DOC_REF.finditer(line):
        rel, kind, num = m.group(1), m.group(2), m.group(3)
        path = Path(repo) / _join(req_root, rel)
        if ".." in rel.split("/") or not path.is_file():
            out.append("inbox item names %s, and there is no such file; save the document under inbox/docs/ "
                       "before you write its items" % rel)
            continue
        if kind != "L":
            continue  # a page of a file that is not text: nothing to read here
        try:
            doc = read_text(path).split("\n")
        except ParseError:
            out.append("inbox item names line %s of %s, which is not a text file; name a page with #p<n>"
                       % (num, rel))
            continue
        n = int(num)
        if not 1 <= n <= len(doc):
            out.append("inbox item names %s#L%d; the file has %d line(s)" % (rel, n, len(doc)))
            continue
        q = _DOC_QUOTE.match(line)
        if q and q.group(2) == rel and int(q.group(3)) == n:
            want = " ".join(q.group(1).split())
            got = " ".join(" ".join(doc[n - 1:n - 1 + DOC_REACH]).split())
            if want not in got:
                out.append("the quoted words of the inbox item do not stand at %s#L%d; quote the document as "
                           "it is written" % (rel, n))
    return out


def check_inbox(repo: Path, req_root: str, strict: bool = False) -> List[Issue]:
    """Unmarked inbox items warn on commit (stage 1 intake) and fail the PR check (strict). An item is marked
    when its line ends with '→ RF-<slug>', '→ REQ-a, REQ-b' or '→ skip: <reason>'; an arrow inside the text of
    the item is not a marker. An item that quotes a saved document must quote it truly (doc_problems)."""
    out: List[Issue] = []
    base = Path(repo) / _join(req_root, "inbox")
    for p in sorted(base.glob("*.md")) if base.is_dir() else []:
        rel = p.relative_to(repo).as_posix()
        try:
            text = read_text(p)
        except ParseError as e:
            out.append(Issue("error", rel, str(e)))
            continue
        for n, line in inbox_items(text):
            if not INBOX_MARKER.search(line):
                out.append(Issue("error" if strict else "warning", "%s:%d" % (rel, n), "inbox item has no → marker"))
            out += [Issue("error", "%s:%d" % (rel, n), problem) for problem in doc_problems(repo, req_root, line)]
    return out
