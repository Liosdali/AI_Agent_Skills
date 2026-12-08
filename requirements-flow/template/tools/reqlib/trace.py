from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

from .model import AC, ParseError, parse_acs

_REQ = re.compile(r"^### (\S+) · ")


@dataclass
class ReleaseReq:
    id: str
    acs: List[AC]


def parse_release(text: str) -> List[ReleaseReq]:
    """Read requirement IDs and criteria back from a compiled release file."""
    out: List[ReleaseReq] = []
    cur = None          # requirement being read
    buf: List[str] = []  # criteria lines of the current requirement
    inside = False       # currently inside its criteria section

    def close() -> None:
        if cur is not None:
            acs, problems = parse_acs("\n".join(buf or []))
            if problems:
                raise ParseError("%s: %s" % (cur, "; ".join(problems)))
            out.append(ReleaseReq(cur, acs))

    for line in text.splitlines():
        m = _REQ.match(line)
        if m or line.startswith("## "):
            close()
            cur, buf, inside = (m.group(1) if m else None), [], False
        elif cur is not None and line.startswith("#### "):
            inside = line.strip() == "#### Acceptance criteria"
        elif inside:
            buf.append(line)
    close()
    return out
