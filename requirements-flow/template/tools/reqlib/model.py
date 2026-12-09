from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence, Tuple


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
    except OSError as e:  # a missing or unreadable file is a finding, not a crash (the hook must not fail open)
        raise ParseError("cannot be read (%s)" % (e.strerror or type(e).__name__))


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
    """Drop a trailing comment. A comment is '#' with white space on both sides (or at the end of the line),
    outside quotes. A '#' right before a character is data: 'bug #12', 'blue #1A73E8', 'x.md#L3'."""
    raw = " " + raw
    in_list = raw.strip().startswith("[")
    for i, ch in _unquoted_positions(raw, in_list):
        if ch == "#" and raw[i - 1].isspace() and (i + 1 == len(raw) or raw[i + 1].isspace()):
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


def parse_sections(body: str, strict: bool = False) -> Dict[str, str]:
    """The '## <name>' sections of a body. strict: a name used twice is a ParseError. Without it the last one
    wins; text read from git history is parsed that way, it was checked when it was written."""
    out: Dict[str, List[str]] = {}
    cur = None
    for line in body.split("\n"):
        if line.startswith("## "):
            cur = line[3:].strip()
            if strict and cur in out:
                raise ParseError("section '## %s' is there twice; keep one" % cur)
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def list_items(section: str) -> List[str]:
    return [l[2:].strip() for l in section.split("\n") if l.startswith("- ")]


RELEASE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")  # also keeps the output path inside releases/
_DIGITS = re.compile(r"(\d+)")


def release_key(name: str):
    """Sort key for release names. Digit runs compare as numbers, so v9 comes before v10 and 2026-S9 before
    2026-S10; letters compare without case. Every place that orders releases uses this key."""
    parts = [p for p in _DIGITS.split(name.casefold()) if p]
    return [(0, int(p), "") if p.isdigit() else (1, 0, p) for p in parts], name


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
    risk = property(lambda s: s._s("risk"))
    refine = property(lambda s: s._s("refine"))
    screen = property(lambda s: s._s("screen"))

    @property
    def depends_on(self) -> List[str]:
        v = self.fields.get("depends_on", [])
        return v if isinstance(v, list) else ([v] if v else [])

    @property
    def carried_from(self) -> List[str]:
        """The releases this requirement left without being delivered, the earliest first."""
        v = self.fields.get("carried_from", [])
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
            sections = parse_sections(body, strict=True)
        except ParseError as e:
            issues.append(Issue("error", rel, str(e)))
            continue
        reqs.append(Requirement(rel, fm, sections))
    return reqs, issues


@dataclass
class Member:
    handle: str
    name: str
    email: str
    aliases: Tuple[str, ...] = ()  # other e-mail addresses of the same person, such as a host's noreply address
    role: str = ""  # '' or 'member': votes, approves, decides. 'stakeholder': owns and answers questions only

    def emails(self) -> List[str]:
        """Every e-mail address that counts as this person's, lower-cased."""
        return [e.lower() for e in (self.email,) + tuple(self.aliases) if e]


def parse_table(text: str) -> List[List[str]]:
    """Body rows of the first Markdown table. A later table in the same file is not read: a second table in
    team.md must not add members."""
    rows: List[List[str]] = []
    seen = False
    for line in text.split("\n"):
        s = line.strip()
        if not s.startswith("|"):
            if seen:
                break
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


ROLES = ("", "member", "stakeholder")


def parse_team(text: str) -> List[Member]:
    """The rows of team.md: handle, name, email, and two optional columns that are found by their header:
    'aliases' (further e-mail addresses of the person, separated by spaces or commas) and 'role'. A table
    without a 'role' header keeps the old reading: the fourth column is 'aliases'."""
    head = _table_header(text)
    ai = head.index("aliases") if "aliases" in head else (None if "role" in head else 3)
    ri = head.index("role") if "role" in head else None
    out: List[Member] = []
    for r in parse_table(text):
        if len(r) < 3:
            continue
        aliases = tuple(a for a in re.split(r"[\s,;]+", r[ai]) if a) if ai is not None and len(r) > ai else ()
        role = r[ri].strip().lower() if ri is not None and len(r) > ri else ""
        out.append(Member(r[0], r[1], r[2], aliases, role))
    return out


def deciders(team: Sequence[Member]) -> List[Member]:
    """The members who vote, approve and decide: everyone in team.md but the stakeholders. A stakeholder is
    asked and answers; the team decides."""
    return [m for m in team if m.role != "stakeholder"]


def load_team(repo: Path, req_root: str) -> List[Member]:
    return parse_team(_read(repo, req_root, "team.md"))


def team_issues(team: List[Member], req_root: str) -> List[Issue]:
    """A vote, a decision record and an approval are tied to a person by an e-mail address, so one address
    belongs to one handle."""
    owner: Dict[str, str] = {}
    issues: List[Issue] = []
    for m in team:
        if m.role not in ROLES:
            issues.append(Issue("error", _join(req_root, "team.md"), "role '%s' of %s must be member or "
                                "stakeholder; an empty cell means member" % (m.role, m.handle)))
        for e in m.emails():
            if owner.setdefault(e, m.handle) != m.handle:
                issues.append(Issue("error", _join(req_root, "team.md"), "%s and %s share the e-mail address %s; "
                                    "one address belongs to one person" % (owner[e], m.handle, e)))
    return issues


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


def parse_config(text: str) -> dict:
    out = {}
    for line in text.split("\n"):
        k, sep, v = line.partition(":")
        if sep and k.strip() and not k.strip().startswith("#"):
            out[k.strip()] = _cut_comment(v)  # 'lang: tr  # Turkish' is 'tr'
    return out


def load_config(repo: Path, req_root: str) -> dict:
    return parse_config(_read(repo, req_root, "req.config"))


MODES = ("team", "solo")
RISKS = ("low", "normal", "high")


def config_mode(cfg: dict) -> str:
    """'solo' or 'team'. A repo installed before 2.3.0 has no mode: line; it is a team repo."""
    return "solo" if cfg.get("mode") == "solo" else "team"


VOTE_IDENTITIES = ("email", "committer", "signed")


def config_issues(cfg: dict, req_root: str, team: Sequence[Member] = ()) -> List[Issue]:
    where = _join(req_root, "req.config")
    out: List[Issue] = []
    mode = cfg.get("mode")
    if mode is not None and mode not in MODES:
        out.append(Issue("error", where, "mode '%s' must be team or solo" % mode))
    identity = cfg.get("vote_identity")
    if identity is not None and identity not in VOTE_IDENTITIES:
        out.append(Issue("error", where, "vote_identity '%s' must be email, committer or signed" % identity))
    days = cfg.get("vote_days")
    if days is not None and not (days.isdigit() and int(days) > 0):
        out.append(Issue("error", where, "vote_days '%s' must be a number of business days, 1 or more" % days))
    decider = cfg.get("decider")
    if decider and team and decider not in [m.handle for m in team]:
        out.append(Issue("error", where, "decider '%s' is not a handle in team.md" % decider))
    elif decider and team and decider not in [m.handle for m in deciders(team)]:
        out.append(Issue("error", where, "decider '%s' is a stakeholder in team.md; a stakeholder answers "
                         "questions and does not decide" % decider))
    return out


def load_smells(repo: Path, req_root: str, lang: str) -> List[str]:
    name = "smells-%s.txt" % lang
    if not re.match(r"^[a-z]{2,8}$", lang) or not (Path(repo) / _join(req_root, name)).is_file():
        raise ParseError("%s: lang '%s' has no word list %s" % (_join(req_root, "req.config"), lang,
                                                              _join(req_root, name)))
    return [l.strip() for l in _read(repo, req_root, name).split("\n")
            if l.strip() and not l.strip().startswith("#")]


def load_absolutes(repo: Path, req_root: str, lang: str) -> List[str]:
    """Absolute terms such as 'always'. The list is optional: a repo installed before it existed has none."""
    name = "absolutes-%s.txt" % lang
    if not (Path(repo) / _join(req_root, name)).is_file():
        return []
    return [l.strip() for l in _read(repo, req_root, name).split("\n") if l.strip() and not l.strip().startswith("#")]


ACCEPTED = "accepted.md"
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass
class Accepted:
    """A row of accepted.md: a warning of the check, or a finding of the review ('review: <criterion>'), that a
    person read and accepted for one requirement, one area or everything."""
    what: str
    where: str
    reason: str
    by: str
    date: str

    def fits(self, r: "Requirement") -> bool:
        return self.where == "all" or self.where == r.id or self.where == "area: " + r.area


def load_accepted(repo: Path, req_root: str) -> List[Accepted]:
    """The rows of <req-root>/accepted.md; the file is optional."""
    if not (Path(repo) / _join(req_root, ACCEPTED)).is_file():
        return []
    return [Accepted(*(c.strip() for c in (r + [""] * 5)[:5])) for r in parse_table(_read(repo, req_root, ACCEPTED))]


def accepted_issues(rows: List[Accepted], reqs: List["Requirement"], team: Sequence[Member],
                    req_root: str) -> List[Issue]:
    """A row silences a warning, so it says exactly which one, where, why, and who decided it."""
    rel = _join(req_root, ACCEPTED)
    ids, areas, handles = {r.id for r in reqs}, {r.area for r in reqs}, {m.handle for m in team}
    out: List[Issue] = []
    for n, a in enumerate(rows, start=1):
        def err(msg: str) -> None:
            out.append(Issue("error", rel, "row %d: %s" % (n, msg)))
        if len(a.what) < 8:
            err("what '%s' is too short: copy the warning text, at least up to the word it names "
                "(vague word 'fast'), or write 'review: <criterion>'" % a.what)
        if not (a.where == "all" or a.where in ids or (a.where.startswith("area: ") and a.where[6:] in areas)):
            err("where '%s' must be a requirement ID, 'area: <area>' or 'all'" % a.where)
        if len(a.reason.split()) < 2:
            err("reason '%s': say in words why the warning does not apply" % a.reason)
        if a.by not in handles:
            err("by '%s' is not in team.md" % a.by)
        if not _ISO.match(a.date):
            err("date '%s' must be YYYY-MM-DD" % a.date)
    return out


def drop_accepted(issues: List[Issue], rows: List[Accepted],
                  reqs: List["Requirement"]) -> Tuple[List[Issue], int]:
    """(the issues without the warnings that a row of accepted.md accepts, how many were dropped). Only warnings
    on a requirement file are dropped, never an error: a row accepts a warning whose text starts with its 'what'."""
    if not rows:
        return issues, 0
    by_path = {r.path: r for r in reqs}
    kept: List[Issue] = []
    for i in issues:
        r = by_path.get(i.where)
        if i.level == "warning" and r is not None and any(
                not a.what.startswith("review:") and len(a.what) >= 8 and i.message.startswith(a.what) and a.fits(r)
                for a in rows):
            continue
        kept.append(i)
    return kept, len(issues) - len(kept)


def fold(text: str, lang: str) -> str:
    if lang == "tr":
        return text.replace("İ", "i").replace("I", "ı").lower()
    return text.casefold()
