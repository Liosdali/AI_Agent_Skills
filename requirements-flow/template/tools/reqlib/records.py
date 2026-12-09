"""Decision records: <req-root>/decisions/DECISION-<slug>.md.

One file in place of a vote, for the cases in which a vote has nobody to count: mode solo, a team of two, and a
vote of a larger team that ended without a winner because too few people used their voice ('after:').
The record names the context, the options, the one chosen, the reason and who decided. The script checks that
the record is complete and committed, and in a team of two that each of the two committed it. It cannot check
that a person really decided; AGENTS.md forbids an agent to write the choice on its own."""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from .gitutil import git
from .model import (Member, ParseError, _join, _value, load_config, parse_frontmatter, parse_sections,
                    read_text)
from .refine import SLUG, _valid_date
from .votes import NO_WINNER, _CONFLICT, as_list, merged_result, read_result, verify_result

RECORD = re.compile(r"^record:\s*(DECISION-%s)$" % SLUG.pattern)


def decision_path(req_root: str, name: str) -> str:
    return _join(req_root, "decisions", name + ".md")


def _one(v) -> str:
    return v if isinstance(v, str) else ", ".join(v or [])


def _read(repo: Path, rel: str) -> Tuple[dict, dict]:
    fm, body = parse_frontmatter(read_text(Path(repo) / rel))
    return fm, parse_sections(body, strict=True)


def _affects(section: str) -> List[str]:
    for line in section.split("\n"):
        if line.startswith("affects:"):
            return as_list(_value(line[len("affects:"):]))
    return []


def decider_of(repo: Path, req_root: str, conflict: str) -> str:
    """The handle who settles a vote that ended without a winner: decider: of req.config, else the facilitator of
    that vote."""
    p = Path(repo) / _join(req_root, "decisions", conflict, "facilitator.md")
    fac = parse_frontmatter(read_text(p))[0] if p.is_file() else {}
    return load_config(repo, req_root).get("decider") or _one(fac.get("facilitator"))


def _after(repo: Path, req_root: str, rel: str, conflict: str, base: Optional[str],
           handles: List[str]) -> Tuple[Optional[str], str]:
    """(error, the handle who decides) for a record that settles a vote without a winner."""
    if not _CONFLICT.match(conflict):
        return "%s: after: must name the vote it settles (CONFLICT-<slug>)" % rel, ""
    try:
        res = read_result(repo, req_root, conflict)
        if not res or res.get("status") not in NO_WINNER:
            return ("%s: after: %s, but that vote did not end without a winner (%s). A decision record settles a "
                    "vote that closed as no-quorum or undecided" % (rel, conflict, (res or {}).get("status")
                                                                    or "no result.md")), ""
        if not (base and merged_result(repo, req_root, conflict, base)):
            msg = verify_result(repo, req_root, conflict, res, base)
            if msg:
                return "%s: %s result.md does not match the votes: %s" % (rel, conflict, msg), ""
        decider = decider_of(repo, req_root, conflict)
    except (ValueError, ParseError) as e:
        return "%s: %s: %s" % (rel, conflict, e), ""
    if decider not in handles:
        return "%s: the one who decides after %s (%s) is not in team.md" % (rel, conflict, decider or "nobody"), ""
    return None, decider


def record_error(repo: Path, req_root: str, name: str, mode: str, team: Sequence[Member],
                 base: Optional[str] = None) -> Optional[str]:
    """Error message unless the decision record is one this repo may use, complete and committed."""
    rel = decision_path(req_root, name)
    handles = [m.handle for m in team if m.role != "stakeholder"]  # the people who decide
    small = mode == "solo" or len(handles) == 2
    fm, secs = {}, {}
    if (Path(repo) / rel).is_file():
        try:
            fm, secs = _read(repo, rel)
        except ParseError as e:
            return "%s: %s" % (rel, e)
    decider = ""
    if not small:
        if not _one(fm.get("after")):
            return ("a decision record is for mode solo or a team of two; team.md lists %d members, so this "
                    "finding needs a vote (vote: CONFLICT-<slug>). The one exception is a vote that ended without "
                    "a winner: its facilitator settles it with a record that has 'after: CONFLICT-<slug>'"
                    % len(handles))
        problem, decider = _after(repo, req_root, rel, _one(fm.get("after")), base, handles)
        if problem:
            return problem
    if not (Path(repo) / rel).is_file():
        return "%s not found; write the decision record (req-decide)" % rel
    problems: List[str] = []
    if _one(fm.get("decision")) != name:
        problems.append("decision: must be %s" % name)
    if not _valid_date(_one(fm.get("date"))):
        problems.append("date: must be YYYY-MM-DD")
    opts = as_list(fm.get("options"))
    if len(opts) < 2:
        problems.append("options: a decision is between two or more options")
    if _one(fm.get("chosen")) not in opts:
        problems.append("chosen: must be one of the options (%s); the person who decides names it"
                        % (", ".join(opts) or "none listed"))
    by = as_list(fm.get("decided_by"))
    if not by:
        problems.append("decided_by: names nobody")
    elif [h for h in by if h not in [m.handle for m in team]]:
        problems.append("decided_by: %s not in team.md"
                        % ", ".join(h for h in by if h not in [m.handle for m in team]))
    elif [h for h in by if h not in handles]:
        problems.append("decided_by: %s is a stakeholder in team.md; a stakeholder answers questions and does "
                        "not decide" % ", ".join(h for h in by if h not in handles))
    elif decider and by != [decider]:
        problems.append("decided_by: after a vote without a winner its facilitator decides, or the decider: of "
                        "req.config (%s)" % decider)
    elif not decider and mode != "solo" and set(by) != set(handles):
        problems.append("decided_by: in a team of two both decide (%s)" % ", ".join(handles))
    for s in ["Context"] + opts + ["Result"]:
        if not secs.get(s):
            problems.append("section '## %s' is missing or empty" % s)
    if problems:
        return "%s: %s" % (rel, "; ".join(problems))
    if git(repo, "status", "--porcelain", "--", rel).strip():
        return "%s has uncommitted changes; commit the decision record" % rel
    if mode != "solo":
        emails = {m.handle: m.emails() for m in team}
        authors = {e.strip().lower() for e in git(repo, "log", "--format=%ae", "--", rel)
                   .decode("utf-8", "replace").split("\n") if e.strip()}
        missing = [h for h in by if not authors.intersection(emails.get(h) or [])]
        if missing:
            return ("%s: no commit of this file carries the team.md email of %s; %s"
                    % (rel, ", ".join(missing), "the one who decides commits the record" if decider
                       else "each of the two commits the record once"))
    return None


def load_records(repo: Path, req_root: str) -> List[dict]:
    """Every readable decision record: its name, the option chosen, who decided and the requirements that the
    chosen option affects."""
    base = Path(repo) / _join(req_root, "decisions")
    out: List[dict] = []
    for p in sorted(base.glob("DECISION-*.md")) if base.is_dir() else []:
        try:
            fm, secs = _read(repo, decision_path(req_root, p.stem))
        except ParseError:
            continue  # the PR check reports a record that a finding names
        chosen = _one(fm.get("chosen"))
        out.append({"name": p.stem, "chosen": chosen, "decided_by": as_list(fm.get("decided_by")),
                    "affects": _affects(secs.get(chosen, "")), "after": _one(fm.get("after"))})
    return out
