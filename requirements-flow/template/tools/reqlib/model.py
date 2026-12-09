from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple


class ParseError(Exception):
    pass


@dataclass
class Issue:
    level: str  # "error" | "warning"
    where: str
    message: str


def read_text(path: Path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError as e:
        raise ParseError("not valid UTF-8 (byte %d); save the file as UTF-8" % e.start)


def _unquote(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == '"' and s.find('"', 1) == len(s) - 1:
        return s[1:-1]
    return s


def _unquoted_positions(raw: str, in_list: bool):
    """Yield (index, char) for chars outside quotes. A quote opens only as the
    first non-space char of the value (or of a list item); elsewhere '"' is
    an ordinary character."""
    # shortcut: no escape for '"' inside quotes; add one if a team needs it
    quoted = False
    at_start = True
    first = True  # no non-space char seen yet; a leading '[' opens the first item
    for i, ch in enumerate(raw):
        if quoted:
            quoted = ch != '"'
            continue
        if ch == '"' and at_start:
            quoted = True
            at_start = False
            first = False
            continue
        if in_list and (ch == "," or (ch == "[" and first)):
            at_start = True
        elif not ch.isspace():
            at_start = False
        if not ch.isspace():
            first = False
        yield i, ch


def split_list(raw: str) -> List[str]:
    items: List[str] = []
    last = 0
    for i, ch in _unquoted_positions(raw, True):
        if ch == ",":
            items.append(raw[last:i])
            last = i + 1
    items.append(raw[last:])
    return [u for u in (_unquote(i) for i in items) if u]


def _cut_comment(raw: str) -> str:
    raw = " " + raw
    in_list = raw.strip().startswith("[")
    for i, ch in _unquoted_positions(raw, in_list):
        if ch == "#" and raw[i - 1].isspace():
            return raw[:i].strip()
    return raw.strip()


def _value(raw: str):
    raw = _cut_comment(raw)
    if raw.startswith("[") and raw.endswith("]"):
        return split_list(raw[1:-1])
    return _unquote(raw)


def parse_frontmatter(text: str) -> Tuple[dict, str]:
    lines = text.split("\n")
    if lines[0].strip() != "---":
        raise ParseError("missing opening --- fence")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise ParseError("missing closing --- fence")
    fm: dict = {}
    for n, line in enumerate(lines[1:end], start=2):
        if not line.strip():
            continue
        key, sep, raw = line.partition(":")
        if not sep or not key.strip():
            raise ParseError("line %d: expected 'key: value'" % n)
        key = key.strip()
        if key in fm:
            raise ParseError("line %d: duplicate key '%s'" % (n, key))
        fm[key] = _value(raw)
    return fm, "\n".join(lines[end + 1:])


def parse_sections(body: str) -> Dict[str, str]:
    out: Dict[str, List[str]] = {}
    cur = None
    for line in body.split("\n"):
        if line.startswith("## "):
            cur = line[3:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def list_items(section: str) -> List[str]:
    return [l[2:].strip() for l in section.split("\n") if l.startswith("- ")]


TEST_LAYERS = ("unit", "integration", "e2e", "manual")
_AC_RE = re.compile(r"^\[AC([1-9]\d*)\]\s+(.+?)\s+\(test:\s*([^)]*?)\s*\)$")  # no AC0, no leading zero


@dataclass
class AC:
    n: int
    text: str
    layer: str


def parse_acs(section: str) -> Tuple[List[AC], List[str]]:
    acs: List[AC] = []
    problems: List[str] = []
    for i, item in enumerate(list_items(section)):
        m = _AC_RE.match(item)
        if not m:
            problems.append("acceptance criterion '%s' must look like '[AC<n>] <text> (test: %s)', "
                            "n from 1 without leading zeros" % (item, "|".join(TEST_LAYERS)))
        elif m.group(3) not in TEST_LAYERS:
            problems.append("acceptance criterion AC%s has unknown test layer '%s' (allowed: %s)"
                            % (m.group(1), m.group(3), ", ".join(TEST_LAYERS)))
        elif i == 0 and m.group(1) != "1":
            problems.append("acceptance criterion AC%s comes first; number from AC1" % m.group(1))
        elif acs and int(m.group(1)) <= acs[-1].n:
            problems.append("acceptance criterion AC%s is not in ascending order after AC%d"
                            % (m.group(1), acs[-1].n))
        else:
            acs.append(AC(int(m.group(1)), m.group(2), m.group(3)))
    return acs, problems


@dataclass
class Requirement:
    path: str
    fields: dict = field(default_factory=dict)
    sections: dict = field(default_factory=dict)

    def _s(self, key: str) -> str:
        v = self.fields.get(key, "")
        return v if isinstance(v, str) else ",".join(v)

    id = property(lambda s: s._s("id"))
    status = property(lambda s: s._s("status"))
    area = property(lambda s: s._s("area"))
    author = property(lambda s: s._s("author"))
    release = property(lambda s: s._s("release"))
    supersedes = property(lambda s: s._s("supersedes"))
    review_by = property(lambda s: s._s("review_by"))
    size = property(lambda s: s._s("size"))
    refine = property(lambda s: s._s("refine"))
    screen = property(lambda s: s._s("screen"))

    @property
    def depends_on(self) -> List[str]:
        v = self.fields.get("depends_on", [])
        return v if isinstance(v, list) else ([v] if v else [])


def _join(req_root: str, *parts: str) -> str:
    root = "" if req_root in (".", "") else req_root.strip("/")
    return "/".join(p for p in (root,) + parts if p)


def load_requirements(repo: Path, req_root: str) -> Tuple[List[Requirement], List[Issue]]:
    reqs: List[Requirement] = []
    issues: List[Issue] = []
    repo = Path(repo)
    base = repo / _join(req_root, "reqs")
    for p in sorted(base.rglob("*.md")) if base.is_dir() else []:
        rel = p.relative_to(repo).as_posix()
        try:
            fm, body = parse_frontmatter(read_text(p))
        except ParseError as e:
            issues.append(Issue("error", rel, str(e)))
            continue
        reqs.append(Requirement(rel, fm, parse_sections(body)))
    return reqs, issues


@dataclass
class Member:
    handle: str
    name: str
    email: str


def parse_table(text: str) -> List[List[str]]:
    rows: List[List[str]] = []
    seen = False
    for line in text.split("\n"):
        s = line.strip()
        if not s.startswith("|"):
            continue
        if re.match(r"^\|[\s:|-]+\|?$", s) and "-" in s:
            seen = True
            continue
        if seen:
            rows.append([c.strip() for c in s.strip("|").split("|")])
    return rows


def _read(repo: Path, req_root: str, name: str) -> str:
    rel = _join(req_root, name)
    try:
        return read_text(Path(repo) / rel)
    except ParseError as e:
        raise ParseError("%s: %s" % (rel, e))


def load_team(repo: Path, req_root: str) -> List[Member]:
    return [Member(r[0], r[1], r[2]) for r in parse_table(_read(repo, req_root, "team.md")) if len(r) >= 3]


def _table_header(text: str) -> List[str]:
    """Lower-cased header cells of the first Markdown table: the '|' line right above the '|---|' line."""
    prev = ""
    for line in text.split("\n"):
        s = line.strip()
        if re.match(r"^\|[\s:|-]+\|?$", s) and "-" in s:
            return [c.strip().lower() for c in prev.strip("|").split("|")] if prev.startswith("|") else []
        prev = s
    return []


def _glossary_rows(repo: Path, req_root: str) -> Tuple[List[str], List[List[str]]]:
    text = _read(repo, req_root, "glossary.md")
    return _table_header(text), parse_table(text)


def load_glossary(repo: Path, req_root: str) -> Dict[str, List[str]]:
    """term -> forbidden words. The forbidden column is found by its header, so a 'definition' column may sit
    between; a table without such a header keeps the old layout (term, forbidden)."""
    header, rows = _glossary_rows(repo, req_root)
    col = next((i for i, h in enumerate(header) if h.startswith("forbidden")), 1)
    return {r[0]: [w.strip() for w in r[col].split(",") if w.strip()] for r in rows if len(r) > col and r[0]}


def load_terms(repo: Path, req_root: str) -> Dict[str, str]:
    """term -> definition ('' when the glossary has no definition column or the cell is empty)."""
    header, rows = _glossary_rows(repo, req_root)
    col = next((i for i, h in enumerate(header) if h.startswith("definition")), None)
    return {r[0]: (r[col] if col is not None and len(r) > col else "") for r in rows if r and r[0]}


def load_config(repo: Path, req_root: str) -> dict:
    out = {}
    for line in _read(repo, req_root, "req.config").split("\n"):
        k, sep, v = line.partition(":")
        if sep and k.strip() and not k.strip().startswith("#"):
            out[k.strip()] = v.strip()
    return out


def load_smells(repo: Path, req_root: str, lang: str) -> List[str]:
    return [l.strip() for l in _read(repo, req_root, "smells-%s.txt" % lang).split("\n")
            if l.strip() and not l.strip().startswith("#")]


def load_absolutes(repo: Path, req_root: str, lang: str) -> List[str]:
    """Absolute terms such as 'always'. The list is optional: a repo installed before it existed has none."""
    name = "absolutes-%s.txt" % lang
    if not (Path(repo) / _join(req_root, name)).is_file():
        return []
    return [l.strip() for l in _read(repo, req_root, name).split("\n") if l.strip() and not l.strip().startswith("#")]


def fold(text: str, lang: str) -> str:
    if lang == "tr":
        return text.replace("İ", "i").replace("I", "ı").lower()
    return text.casefold()
