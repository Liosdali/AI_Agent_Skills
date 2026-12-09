from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .gitutil import GitError, _text, git, show
from .model import (Member, ParseError, _join, _value, deciders, load_config, load_requirements, load_team,
                    parse_frontmatter,
                    parse_sections, parse_team, read_text)

MIN_MEDIAN = 3  # "can accept": the median grade a winner needs
VOTE_DAYS = 5  # business days from the start of a round to its deadline; req.config vote_days changes it
# How a vote file is tied to its voter: the author e-mail of its last commit; the author and the committer
# e-mail (git commit --author no longer passes); or both and a signature that git verifies.
IDENTITIES = ("email", "committer", "signed")
# A closed vote without a winner because the team did not use its voice. The facilitator (or req.config
# decider:) settles it with a decision record. 'tied' is not in this list: a tie goes to a new vote.
NO_WINNER = ("no-quorum", "undecided")


@dataclass
class Grade:
    value: int
    fields: dict = field(default_factory=dict)


@dataclass
class Vote:
    voter: str
    round: int
    grades: Dict[str, Grade] = field(default_factory=dict)


def parse_vote(text: str) -> Vote:
    fm, body = parse_frontmatter(text)
    for key in ("voter", "round"):
        if not isinstance(fm.get(key), str) or not fm[key]:
            raise ParseError("missing frontmatter key '%s'" % key)
    try:
        rnd = int(fm["round"])
    except ValueError:
        raise ParseError("round is not an integer: %s" % fm["round"])
    grades: Dict[str, Grade] = {}
    for option, sec in parse_sections(body).items():
        kv = {}
        for line in sec.split("\n"):
            k, sep, v = line.partition(": ")
            if sep and k.strip():
                kv[k.strip()] = v.strip()
        try:
            value = int(kv.pop("grade"))
        except KeyError:
            raise ParseError("option %s: missing grade" % option)
        except ValueError:
            raise ParseError("option %s: grade is not an integer" % option)
        grades[option] = Grade(value, kv)
    return Vote(fm["voter"], rnd, grades)


def validate_vote(vote: Vote, stem: str, round_no: int, options: List[str],
                  electorate: List[str]) -> List[str]:
    out: List[str] = []
    if vote.voter != stem:
        out.append("voter '%s' does not match file name '%s'" % (vote.voter, stem))
    if vote.voter not in electorate:
        out.append("voter '%s' is not in the electorate of this vote (facilitator.md)" % vote.voter)
    if vote.round != round_no:
        out.append("round is %d, expected %d" % (vote.round, round_no))
    for o in options:
        if o not in vote.grades:
            out.append("option %s has no grade" % o)
    for o, g in vote.grades.items():
        if o not in options:
            out.append("unknown option %s" % o)
        if not 0 <= g.value <= 5:
            out.append("option %s: grade %d outside 0-5" % (o, g.value))
        elif g.value == 2 and not g.fields.get("reason"):
            out.append("option %s: grade 2 needs a reason" % o)
    return out


def is_objection(g: Grade) -> bool:
    return g.value == 1 and all(g.fields.get(k) for k in ("consequence", "evidence", "alternative"))


def effective(g: Grade, rejected: bool) -> int:
    return 2 if g.value == 1 and (rejected or not is_objection(g)) else g.value


def majority_judgment(grades: Dict[str, List[int]]) -> List[str]:
    pool = {o: sorted(g) for o, g in grades.items()}
    alive = sorted(pool)
    while True:
        med = {o: (pool[o][(len(pool[o]) - 1) // 2] if pool[o] else None) for o in alive}
        valued = [o for o in alive if med[o] is not None]
        if not valued:
            return alive
        top = max(med[o] for o in valued)
        alive = [o for o in valued if med[o] == top]
        if len(alive) == 1:
            return alive
        for o in alive:
            pool[o].remove(top)


# Part 2: facilitator, tally and result. A script decides, never an AI.

_CONFLICT = re.compile(r"^CONFLICT-[a-z0-9]+(-[a-z0-9]+)*$")


def as_list(v) -> List[str]:
    return v if isinstance(v, list) else ([v] if v else [])


def business_days(start: date, end: date) -> int:
    return sum(1 for n in range(1, (end - start).days + 1) if (start + timedelta(n)).weekday() < 5)


def add_business_days(start: date, n: int) -> date:
    d = start
    while n > 0:
        d += timedelta(1)
        n -= d.weekday() < 5
    return d


def next_facilitator(order: List[str], previous: Optional[str], skip: set) -> str:
    i = order.index(previous) + 1 if previous in order else 0
    ring = order[i:] + order[:i]
    return next((h for h in ring if h not in skip), ring[0])


def _folder(repo: Path, req_root: str, conflict: str) -> Tuple[str, Path]:
    if not _CONFLICT.match(conflict):
        raise ValueError("conflict name must look like CONFLICT-<slug>: %s" % conflict)
    rel = _join(req_root, "decisions", conflict)
    return rel, Path(repo) / rel


def _frontmatter(path: Path, hint: str) -> Tuple[dict, str]:
    if not path.is_file():
        raise ValueError("%s missing; %s" % (path.name, hint))
    try:
        return parse_frontmatter(read_text(path))
    except ParseError as e:
        raise ParseError("%s: %s" % (path.name, e))


def _options(folder: Path) -> Tuple[List[str], Dict[str, List[str]]]:
    fm, body = _frontmatter(folder / "options.md", "write the options first (req-decide)")
    opts = sorted(as_list(fm.get("options")))
    if not opts:
        raise ValueError("options.md lists no options")
    secs = parse_sections(body)
    affects = {o: next((as_list(_value(l[len("affects:"):])) for l in secs.get(o, "").split("\n")
                        if l.startswith("affects:")), []) for o in opts}
    return opts, affects


def options_frontmatter(folder: Path) -> dict:
    return _frontmatter(folder / "options.md", "write the options first (req-decide)")[0]


def option_answers(folder: Path) -> Dict[str, str]:
    """The `answer:` line of each option section in options.md (options without one are left out)."""
    _, body = _frontmatter(folder / "options.md", "write the options first (req-decide)")
    out: Dict[str, str] = {}
    for option, sec in parse_sections(body).items():
        for line in sec.split("\n"):
            if line.startswith("answer:"):
                v = _value(line[len("answer:"):])
                out[option] = ", ".join(v) if isinstance(v, list) else v
                break
    return out


def _write(path: Path, text: str) -> None:
    with open(str(path), "w", encoding="utf-8", newline="\n") as fh:  # write_text(newline=) is 3.10+
        fh.write(text)


def electorate_of(folder: Path, order: List[str], outside: Sequence[str] = ()) -> List[str]:
    """Who votes: the audience that options.md names (the vote of a team node), else every member of team.md.
    order: the handles of the members who vote. outside: the handles of the stakeholders of team.md, who answer
    questions and do not vote."""
    fm = options_frontmatter(folder)
    if "electorate" not in fm:
        return list(order)
    out = list(dict.fromkeys(as_list(fm["electorate"])))
    if not out:
        raise ValueError("options.md electorate lists no handles")
    for h in out:
        if h not in order:
            if h in outside:
                raise ValueError("options.md electorate: '%s' is a stakeholder in team.md; a stakeholder answers "
                                 "questions and does not vote. Leave the handle out" % h)
            raise ValueError("options.md electorate: '%s' is not in team.md" % h)
    return out


def vote_settings(repo: Path, req_root: str) -> Tuple[str, int]:
    """(vote_identity, vote_days) of req.config. A value that the check rejects gives the default here."""
    try:
        cfg = load_config(repo, req_root)
    except ParseError:
        cfg = {}
    identity = cfg.get("vote_identity", IDENTITIES[0])
    days = cfg.get("vote_days", "")
    return (identity if identity in IDENTITIES else IDENTITIES[0],
            int(days) if days.isdigit() and int(days) > 0 else VOTE_DAYS)


def start(repo: Path, req_root: str, conflict: str, today: date) -> str:
    rel, folder = _folder(repo, req_root, conflict)
    if (folder / "facilitator.md").exists():
        raise ValueError("%s/facilitator.md already exists" % rel)
    _, affects = _options(folder)
    past = []
    for f in folder.parent.glob("*/facilitator.md"):
        fm = parse_frontmatter(read_text(f))[0]
        past.append((str(fm.get("started", "")), f.parent.name, str(fm.get("facilitator", ""))))
    ids = {i for a in affects.values() for i in a}
    reqs, _ = load_requirements(repo, req_root)
    everyone = load_team(repo, req_root)
    order = [m.handle for m in deciders(everyone)]
    outside = [m.handle for m in everyone if m.handle not in order]
    if not order:
        raise ValueError("team.md lists no members")
    skip = {r.author for r in reqs if r.id in ids}
    electorate = electorate_of(folder, order, outside)
    ring = [h for h in order if h in electorate]
    who = next_facilitator(ring, max(past)[2] if past else None, skip)
    if who in skip and any(h not in skip for h in order):
        who = next_facilitator(order, max(past)[2] if past else None, skip)  # every elector wrote an option
    deadline = add_business_days(today, vote_settings(repo, req_root)[1])
    _write(folder / "facilitator.md",
           "---\nfacilitator: %s\nelectorate: [%s]\nstarted: %s\ndeadline: %s\nrejected: []\n---\n# Facilitator\n\n"
           "Record objections you reject as `<handle>:<option>` in `rejected:`; they count as grade 2.\n"
           "`rejected_r1:` is written by tally when round 1 closes into round 2; do not edit it.\n"
           "`electorate:` and `deadline:` are written by tally --start. The PR check works out the electorate "
           "again from team.md, so a change here changes no result.\n"
           "After the deadline a round closes without quorum: with the votes of half the electorate, or as "
           "`no-quorum`, which the facilitator settles with a decision record.\n"
           % (who, ", ".join(electorate), today.isoformat(), deadline.isoformat()))
    return who


def _median_of(gs: List[int]) -> int:
    nz = sorted(g for g in gs if g)
    return nz[(len(nz) - 1) // 2] if nz else 0


def _median(gs: List[int]) -> str:
    return str(_median_of(gs) or "-")


def _says(g: Grade) -> str:
    return " / ".join(g.fields[k] for k in ("consequence", "evidence", "alternative") if g.fields.get(k))


def _bullets(items: List[str]) -> str:
    return "".join("- %s\n" % i for i in items) if items else "None.\n"


def _summary(conflict: str, opts: List[str], votes: List[Vote], eff, today: date, deadline: date,
             why: str) -> str:
    out = ["---\nstarted: %s\ndeadline: %s\n---\n# Round 1 summary: %s\n\n%s, so round 2 is "
           "open. Grade again in `r2/<handle>.md` with `round: 2`; objections no longer block.\n"
           % (today, deadline, conflict, why)]
    for o in opts:
        gs = [eff(v, o) for v in votes]
        objections = sorted(_says(v.grades[o]) for v in votes if eff(v, o) == 1)
        concerns = sorted(t for t in (v.grades[o].fields.get("reason") or _says(v.grades[o])
                                      for v in votes if eff(v, o) == 2) if t)
        out.append("\n## %s\n\n| 5 | 4 | 3 | 2 | 1 | 0 |\n|---|---|---|---|---|---|\n| %s |\n\n"
                   "### Objections\n\n%s\n### Concerns\n\n%s"
                   % (o, " | ".join(str(gs.count(n)) for n in range(5, -1, -1)),
                      _bullets(objections), _bullets(concerns)))
    return "".join(out)


def identity_error(repo: Path, path: str, voter: str, emails: List[str], identity: str) -> Optional[str]:
    """Error message unless the last commit of the vote file ties it to the voter, as vote_identity asks."""
    fmt = "%ae%x09%ce" + ("%x09%G?" if identity == "signed" else "")
    try:
        parts = (_text(git(repo, "log", "-1", "--format=" + fmt, "--", path)).strip().split("\t") + ["", "", ""])[:3]
    except GitError:
        parts = ["", "", ""]
    author, committer, signature = (p.strip().lower() for p in parts)
    if not emails or author not in emails:
        return "vote is not committed with %s's team.md email" % voter
    if identity != "email" and committer not in emails:
        return ("vote of %s was committed by %s (vote_identity: %s): each person commits their own vote"
                % (voter, committer or "an unknown committer", identity))
    if identity == "signed" and signature not in ("g", "u"):
        return "vote of %s is not in a signed commit that git can verify (vote_identity: signed)" % voter
    return None


def _ballots(repo: Path, rel: str, folder: Path, rnd: int, opts: List[str], electorate: List[str],
             emails: Dict[str, List[str]], committed: bool,
             identity: str = "email") -> Tuple[Dict[str, Vote], List[str]]:
    """Valid votes of one round by voter, and the errors of the invalid ones."""
    votes: Dict[str, Vote] = {}
    errors: List[str] = []
    for f in sorted((folder / ("r%d" % rnd)).glob("*.md")):
        where = "%s/r%d/%s" % (rel, rnd, f.name)
        try:
            v = parse_vote(read_text(f))
            errs = validate_vote(v, f.stem, rnd, opts, electorate)
        except ParseError as e:
            errs = [str(e)]
        if committed and not errs:
            if git(repo, "status", "--porcelain", "--", where).strip():
                errs.append("%s's vote has uncommitted changes; commit or discard them" % v.voter)
            else:
                msg = identity_error(repo, where, v.voter, emails.get(v.voter) or [], identity)
                if msg:
                    errs.append(msg)
        errors += ["%s: %s" % (where, m) for m in errs]
        if not errs:
            votes[v.voter] = v
    return votes, errors


def _quorum(electorate: List[str]) -> int:
    return math.ceil(2 * len(electorate) / 3)


def _reduced(electorate: List[str]) -> int:
    """The votes a round needs to give a result after its deadline: half the electorate, and never one alone."""
    return max(2, math.ceil(len(electorate) / 2))


def decide(opts: List[str], affects: Dict[str, List[str]], ballots: List[Vote], rejected: set, rnd: int) -> dict:
    """Pure result of one closed round: status (round2-open, decided, tied, undecided), winner and
    review_required. An option wins only with the team behind it: most voters graded it (an option on which most
    abstain is out), and its median is 3 (can accept) or higher. Without such an option round 1 opens round 2,
    and round 2 ends 'undecided'."""
    def eff(v: Vote, o: str) -> int:
        return effective(v.grades[o], "%s:%s" % (v.voter, o) in rejected)

    grades = {o: sorted((eff(v, o) for v in ballots), reverse=True) for o in opts}
    eligible = [o for o in opts if 1 not in grades[o]] if rnd == 1 else list(opts)
    out = {"eff": eff, "grades": grades, "eligible": eligible, "winner": "", "kept": [], "review_required": [],
           "why": ""}
    if not eligible:
        out.update(status="round2-open", why="Every option had an objection")
        return out
    heard = [o for o in eligible if 2 * grades[o].count(0) <= len(ballots)]
    best = majority_judgment({o: [g for g in grades[o] if g] for o in heard}) if heard else []
    if not best or _median_of(grades[best[0]]) < MIN_MEDIAN:
        out.update(status="round2-open" if rnd == 1 else "undecided",
                   why=("No option was graded by most voters" if not heard else
                        "No option reached the median grade %d (can accept)" % MIN_MEDIAN))
        return out
    winner = best[0] if len(best) == 1 else ""
    kept = [v for v in ballots if winner and eff(v, winner) == 1]
    out.update(status="decided" if winner else "tied", winner=winner, kept=kept,
               review_required=list(affects[winner]) if kept else [])
    return out


def _outcome(opts: List[str], affects: Dict[str, List[str]], votes: Dict[str, Vote], electorate: List[str],
             rejected: set, rnd: int, late: bool) -> Optional[Tuple[dict, str]]:
    """What closing this round gives: (decide() result, 'full' | 'reduced' | 'none' quorum). None when the round
    has no quorum and its deadline has not passed: it stays open."""
    ballots = [votes[h] for h in sorted(votes)]
    d = decide(opts, affects, ballots, rejected, rnd)
    if len(votes) >= _quorum(electorate):
        return d, "full"
    if not late:
        return None
    if len(votes) >= _reduced(electorate):
        return d, "reduced"
    d.update(status="no-quorum", winner="", kept=[], review_required=[],
             why="%d of %d voted by the deadline" % (len(votes), len(electorate)))
    return d, "none"


def _record_r1(path: Path, rejected: set) -> None:
    """Freeze the rejections in force when round 1 closes, so later ones apply to round 2 only."""
    lines = read_text(path).split("\n")
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    keep = [l for l in lines[1:end] if l.partition(":")[0].strip() != "rejected_r1"]
    _write(path, "\n".join(lines[:1] + keep + ["rejected_r1: [%s]" % ", ".join(sorted(rejected))] + lines[end:]))


def _team(repo: Path, req_root: str, base: Optional[str]) -> List[Member]:
    """The team that a vote is measured against: team.md on the base ref when the PR check gives one, so that
    a branch cannot change who may vote or whose e-mail counts. Otherwise the file of the working tree."""
    if base:
        blob = show(repo, base, _join(req_root, "team.md"))
        if blob is not None:
            try:
                return parse_team(blob.decode("utf-8-sig").replace("\r\n", "\n"))
            except (ParseError, UnicodeDecodeError):
                pass
    return load_team(repo, req_root)


def _setup(repo: Path, req_root: str, conflict: str, base: Optional[str] = None):
    rel, folder = _folder(repo, req_root, conflict)
    fac, _ = _frontmatter(folder / "facilitator.md", "run tally --start first")
    opts, affects = _options(folder)
    team = _team(repo, req_root, base)
    emails = {m.handle: m.emails() for m in team}
    want = electorate_of(folder, [m.handle for m in deciders(team)],
                         [m.handle for m in team if m.role == "stakeholder"])
    return rel, folder, fac, as_list(fac.get("electorate")), want, set(as_list(fac.get("rejected"))), opts, affects, emails


def _electorate_error(rel: str, electorate: List[str], want: List[str]) -> Optional[str]:
    if sorted(electorate) == sorted(want):
        return None
    return ("%s/facilitator.md: electorate is [%s], but the electorate of this vote is [%s] (options.md, else "
            "team.md). tally --start writes the line and nobody edits it. If the team changed after the vote "
            "started, merge that change first and start the vote again in a new folder"
            % (rel, ", ".join(electorate), ", ".join(want)))


def _date(v) -> Optional[date]:
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        return None


def _deadline(head: dict, started: date, days: int) -> date:
    """The deadline of a round: the line that tally wrote, or, for a vote started by an older kit, the default
    number of business days after its start."""
    return _date(head.get("deadline", "")) or add_business_days(started, days)


def _round_head(folder: Path, fac: dict, rnd: int) -> dict:
    summary = folder / "summary-r1.md"
    return parse_frontmatter(read_text(summary))[0] if rnd == 2 and summary.is_file() else fac


def verify_result(repo: Path, req_root: str, conflict: str, res: dict, base: Optional[str] = None) -> Optional[str]:
    """Recompute a closed conflict from its committed votes, writing nothing. None if result.md matches.
    base: the ref whose team.md names the electorate and the e-mail of each voter."""
    rel, folder, fac, electorate, want, rejected, opts, affects, emails = _setup(repo, req_root, conflict, base)
    problem = _electorate_error(rel, electorate, want)
    if problem:
        return problem
    identity, days = vote_settings(repo, req_root)
    final = _date(res.get("closed", ""))
    d, kind, rnd = {}, "", 1
    for rnd in (1, 2):
        votes, errors = _ballots(repo, rel, folder, rnd, opts, electorate, emails, True, identity)
        if errors:
            return "; ".join(errors)
        head = _round_head(folder, fac, rnd)
        started = _date(head.get("started", ""))
        # round 1 closed on the day round 2 started; the last round closed on the day result.md names
        closed = _date(_round_head(folder, fac, 2).get("started", "")) if (
            rnd == 1 and (folder / "summary-r1.md").is_file()) else final
        late = bool(started and closed and closed > _deadline(head, started, days))
        in_force = set(as_list(fac["rejected_r1"])) if rnd == 1 and "rejected_r1" in fac else rejected
        got = _outcome(opts, affects, votes, electorate, in_force, rnd, late)
        if got is None:
            return "round %d has %d of %d needed votes" % (rnd, len(votes), _quorum(electorate))
        d, kind = got
        if d["status"] != "round2-open":
            break
    got = (str(res.get("round", "")), str(res.get("status", "")), str(res.get("winner", "")),
           as_list(res.get("review_required")))
    want_res = (str(rnd), d["status"], d["winner"], d["review_required"])
    if got != want_res:
        return ("result.md has round %s, status %s, winner '%s', review_required %s; "
                "the votes give round %s, %s, '%s', %s" % (got + want_res))
    if kind != "full":
        if str(res.get("quorum", "")) != kind:
            return "result.md has quorum '%s'; the votes give '%s'" % (res.get("quorum", ""), kind)
        # a close without quorum rests on the date: the file cannot say a later day than its own commit
        try:
            stamp = _date(_text(git(repo, "log", "-1", "--format=%cs", "--", rel + "/result.md")).strip())
        except GitError:
            stamp = None
        if final and stamp and final > stamp:
            return ("result.md says the round closed on %s, after its deadline, but the file was committed on %s"
                    % (final, stamp))
    return None


def tally(repo: Path, req_root: str, conflict: str, close: bool, today: date) -> dict:
    rel, folder, fac, electorate, want, rejected, opts, affects, emails = _setup(repo, req_root, conflict)
    identity, days = vote_settings(repo, req_root)
    summary = folder / "summary-r1.md"
    rnd = 2 if summary.is_file() else 1
    head = _round_head(folder, fac, rnd)
    started = date.fromisoformat(str(head.get("started", "")))
    deadline = _deadline(head, started, days)
    late = today > deadline
    votes, errors = _ballots(repo, rel, folder, rnd, opts, electorate, emails, close, identity)
    problem = _electorate_error(rel, electorate, want)
    if problem:
        errors.append(problem)
    voted = sorted(votes)
    quorum = _quorum(electorate)
    refusal = None
    if (folder / "result.md").exists():
        refusal = "result.md already exists"
    elif len(voted) >= quorum:
        if business_days(started, today) < 2 and not set(electorate) <= set(voted):
            refusal = "round %d started %s; close after two business days or once everyone voted" % (rnd, started)
    elif not late:
        refusal = ("no quorum: %d of %d needed votes. After the deadline %s the round closes with the votes "
                   "it has" % (len(voted), quorum, deadline))
    out = {"round": rnd, "voted": voted, "electorate": electorate, "quorum_met": len(voted) >= quorum,
           "can_close": not errors and refusal is None, "errors": errors, "deadline": deadline, "late": late,
           "facilitator": str(fac.get("facilitator", ""))}
    if not close or not out["can_close"]:
        if close and refusal:
            errors.append("%s: %s" % (rel, refusal))
        return out

    d, kind = _outcome(opts, affects, votes, electorate, rejected, rnd, late)
    ballots = [votes[h] for h in voted]
    eff, grades, eligible, winner = d["eff"], d["grades"], d["eligible"], d["winner"]
    out.update(status=d["status"], quorum=kind)
    if d["status"] == "round2-open":
        _write(summary, _summary(conflict, opts, ballots, eff, today, add_business_days(
            today, max(1, business_days(started, deadline))), d["why"]))
        _record_r1(folder / "facilitator.md", rejected)
        return out
    kept = ["%s · %s · %s" % (v.voter, winner, _says(v.grades[winner])) for v in d["kept"]]
    dropped = ["%s · %s · %s" % (v.voter, o, _says(v.grades[o])) for v in ballots for o in opts
               if is_objection(v.grades[o]) and "%s:%s" % (v.voter, o) in rejected]
    out["winner"] = winner
    table = "".join("| %s | %s | %s |\n" % (o, _median(grades[o]), ", ".join(map(str, grades[o]))) for o in opts)
    note = ("\nRound 1: options with an objection were not eligible: %s.\n"
            % ", ".join(o for o in opts if o not in eligible)) if len(eligible) < len(opts) else ""
    if kind == "reduced":
        note += ("\nClosed after the deadline %s with %d of %d votes: fewer than the quorum of %d, and at least "
                 "half of the electorate.\n" % (deadline, len(voted), len(electorate), quorum))
    if d["status"] in NO_WINNER:
        note += ("\nNo winner: %s. The facilitator %s settles the finding with a decision record "
                 "(`after: %s`), or the team votes again in a new folder with other options.\n"
                 % (d["why"], out["facilitator"] or "of this vote", conflict))
    _write(folder / "result.md",
           "---\nconflict: %s\nstatus: %s\nround: %d\nwinner:%s\nreview_required: [%s]\nquorum: %s\nclosed: %s\n"
           "---\n# Result: %s\n\n"
           "| option | median | grades |\n|---|---|---|\n%s%s\n## Objections kept\n\n%s\n## Rejected objections\n\n%s"
           % (conflict, d["status"], rnd, " " + winner if winner else "",
              ", ".join(d["review_required"]), kind, today.isoformat(), conflict, table, note, _bullets(kept),
              _bullets(dropped)))
    return out


def read_result(repo: Path, req_root: str, conflict: str) -> Optional[dict]:
    rel, folder = _folder(repo, req_root, conflict)
    p = folder / "result.md"
    try:
        return parse_frontmatter(read_text(p))[0] if p.is_file() else None
    except ParseError as e:
        raise ParseError("%s/result.md: %s" % (rel, e))


def merged_result(repo: Path, req_root: str, conflict: str, base: str) -> bool:
    """True when result.md is the file that the base ref already holds. Its votes were checked when it was
    merged; after a squash merge the vote files no longer carry their voters' commits."""
    rel, folder = _folder(repo, req_root, conflict)
    blob = show(repo, base, rel + "/result.md")
    p = folder / "result.md"
    return blob is not None and p.is_file() and blob.replace(b"\r\n", b"\n") == p.read_bytes().replace(b"\r\n", b"\n")
