from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from .model import ParseError, parse_frontmatter, parse_sections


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
        out.append("voter '%s' is not in team.md" % vote.voter)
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
