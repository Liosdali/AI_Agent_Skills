from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .gitutil import git
from .model import AC, ParseError, parse_acs

_REQ = re.compile(r"^### (\S+) · ")
MARKER = re.compile(r"(?<![A-Za-z0-9-])(REQ-[a-z0-9]+(?:-[a-z0-9]+)+#AC\d+)(?![0-9])")
DATA_DIRS = ("decisions", "inbox", "refine", "releases", "reports", "reqs", "templates")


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
        if m or line.startswith("## ") or line.startswith("### "):
            close()
            cur, buf, inside = (m.group(1) if m else None), [], False
        elif cur is not None and line.startswith("#### "):
            inside = line.strip() == "#### Acceptance criteria"
        elif inside:
            buf.append(line)
    close()
    return out


def code_files(code_dir: Path) -> List[str]:
    out = git(code_dir, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return sorted({n for n in out.decode("utf-8", "replace").split("\0") if n})


def excluded(path: str, req_root: str, same_repo: bool) -> bool:
    """Requirement data of this repo is not code, so its markers do not count."""
    if not same_repo:
        return False
    root = req_root.strip("/")
    if root in ("", "."):
        return path.split("/", 1)[0] in DATA_DIRS and "/" in path
    return path.startswith(root + "/")


def find_markers(code_dir: Path, files: List[str]) -> Dict[str, List[str]]:
    found: Dict[str, List[str]] = {}
    for f in files:
        try:
            text = (code_dir / f).read_bytes().decode("utf-8", "replace")  # markers are ASCII
        except OSError:
            continue
        for mk in set(MARKER.findall(text)):
            found.setdefault(mk, []).append(f)
    return {k: sorted(v) for k, v in found.items()}


def trace_lines(reqs: List[ReleaseReq], markers: Dict[str, List[str]],
                only: Optional[str]) -> Tuple[List[str], bool]:
    lines: List[str] = []
    covered = auto = manual = 0
    ok = True
    for r in reqs:
        if only and r.id != only:
            continue
        if not r.acs:
            lines.append("%s: no acceptance criteria" % r.id)
            ok = False
        for ac in r.acs:
            key = "%s#AC%d" % (r.id, ac.n)
            if ac.layer == "manual":
                manual += 1
                lines.append("%s: manual, needs a person" % key)
                continue
            auto += 1
            if markers.get(key):
                covered += 1
                lines.append("%s: %s" % (key, ", ".join(markers[key])))
            else:
                ok = False
                lines.append("%s: missing" % key)
    lines.append("Trace: %d of %d automated criteria covered, %d manual" % (covered, auto, manual))
    return lines, ok
