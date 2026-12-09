from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from .gitutil import git
from .model import AC, ParseError, parse_acs

_ID = r"REQ-[a-z0-9]+(?:-[a-z0-9]+)+"
_REQ = re.compile(r"^### (%s) \u00b7 " % _ID)  # only a requirement ID opens a requirement, not any '### x · y' line
MARKER = re.compile(r"(?<![A-Za-z0-9-])(%s#AC\d+)(?![0-9])" % _ID)
DATA_DIRS = ("decisions", "inbox", "refine", "releases", "reports", "reqs", "templates")
DOC_SUFFIXES = (".md", ".markdown", ".mdx", ".rst", ".adoc")  # prose: a marker there is a mention, not a test
_SNIFF = 8000  # bytes read to tell a binary file, as Git does


@dataclass
class ReleaseReq:
    id: str
    acs: List[AC]


def parse_release(text: str) -> List[ReleaseReq]:
    """Read requirement IDs and criteria back from a compiled release file.
    A requirement starts at '### <REQ-id> · <title>' and ends at the next one or at a '## ' heading. Its criteria
    are the lines of its first '#### Acceptance criteria' block. Any other '###' line, for example one inside a
    Rationale, starts no requirement."""
    out: List[ReleaseReq] = []
    cur = None          # requirement being read
    buf: List[str] = []  # criteria lines of the current requirement
    inside = False       # currently inside its criteria block
    seen = False         # its criteria block was read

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
            cur, buf, inside, seen = (m.group(1) if m else None), [], False, False
        elif line.startswith("### "):
            inside = False
        elif cur is not None and line.startswith("#### "):
            inside = line.strip() == "#### Acceptance criteria" and not seen
            seen = seen or inside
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


def read_code(path: Path) -> Optional[str]:
    """Text of a code file, or None for a file that cannot be read or is binary (a NUL byte near its start)."""
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data[:_SNIFF]:
        return None
    return data.decode("utf-8", "replace")  # markers are ASCII


def find_markers(code_dir: Path, files: List[str]) -> Dict[str, List[str]]:
    """marker -> files that hold it. Documents (README.md, a design note) and binary files are not searched: a
    marker in prose is a mention, and it must not count as a test."""
    found: Dict[str, List[str]] = {}
    for f in files:
        if f.lower().endswith(DOC_SUFFIXES):
            continue
        text = read_code(code_dir / f)
        if text is None:
            continue
        for mk in set(MARKER.findall(text)):
            found.setdefault(mk, []).append(f)
    return {k: sorted(v) for k, v in found.items()}


def orphan_lines(reqs: List[ReleaseReq], markers: Dict[str, List[str]], only: Optional[str],
                 known: Optional[Set[str]]) -> List[str]:
    """Markers that point at nothing: a criterion its requirement does not have, or an ID no requirement has
    (known: every requirement ID of the repo; None when it was not read). Usually a typing error."""
    acs = {r.id: {ac.n for ac in r.acs} for r in reqs}
    out: List[str] = []
    for key in sorted(markers):
        rid, _, n = key.partition("#AC")
        if only and rid != only:
            continue
        if rid in acs:
            if int(n) not in acs[rid]:
                out.append("orphan: %s: %s has no AC%s (%s)" % (key, rid, n, ", ".join(markers[key])))
        elif known is not None and rid not in known:
            out.append("orphan: %s: no requirement has this ID (%s)" % (key, ", ".join(markers[key])))
    return out


def trace_data(reqs: List[ReleaseReq], markers: Dict[str, List[str]], only: Optional[str],
               known: Optional[Set[str]] = None, moved: Optional[Dict[str, str]] = None,
               results: Optional[Dict[str, Tuple[str, str]]] = None) -> dict:
    """What trace found, as data: one row per criterion (or per requirement that has none, or that was carried
    over), the orphan lines and the counts. trace_lines writes the same facts as text.
    moved: requirement ID -> the release it was carried over to. Such a requirement is in the release file,
    which does not change after its tag, but it is work of the other release now and is not counted here.
    results: marker -> (verdict, detail) from the test results (results.judge). With it a criterion is covered
    only when its marked test ran and passed; without it a marker in a code file is enough.
    state of a row: carried | no-criteria | manual | missing | marked | passed, or the verdict of a test that did
    not pass (failed, skipped, no result, ...)."""
    rows: List[dict] = []
    covered = auto = manual = gone = 0
    ok = True
    moved = moved or {}
    for r in reqs:
        if only and r.id != only:
            continue
        if r.id in moved:
            gone += 1
            rows.append({"requirement": r.id, "state": "carried", "release": moved[r.id]})
            continue
        if not r.acs:
            rows.append({"requirement": r.id, "state": "no-criteria"})
            ok = False
        for ac in r.acs:
            key = "%s#AC%d" % (r.id, ac.n)
            row = {"requirement": r.id, "criterion": key, "layer": ac.layer, "files": list(markers.get(key) or [])}
            rows.append(row)
            if ac.layer == "manual":
                manual += 1
                row["state"] = "manual"
                continue
            auto += 1
            if not markers.get(key):
                ok = False
                row["state"] = "missing"
            elif results is None:
                covered += 1
                row["state"] = "marked"
            else:
                what, detail = results.get(key, ("no result", "the marked test is not in the test results"))
                row["state"], row["detail"] = what, detail
                if what == "passed":
                    covered += 1
                else:
                    ok = False
    return {"ok": ok, "covered": covered, "automated": auto, "manual": manual, "carried": gone,
            "orphans": orphan_lines(reqs, markers, only, known), "rows": rows}


def trace_lines(reqs: List[ReleaseReq], markers: Dict[str, List[str]], only: Optional[str],
                known: Optional[Set[str]] = None, moved: Optional[Dict[str, str]] = None,
                results: Optional[Dict[str, Tuple[str, str]]] = None) -> Tuple[List[str], bool]:
    """The lines that `trace` prints, and whether every automated criterion is covered. See trace_data."""
    return _trace_text(trace_data(reqs, markers, only, known, moved, results))


def _trace_text(data: dict) -> Tuple[List[str], bool]:
    lines: List[str] = []
    for row in data["rows"]:
        state, key, files = row["state"], row.get("criterion", ""), ", ".join(row.get("files", []))
        if state == "carried":
            lines.append("%s: carried over to release %s; not counted here" % (row["requirement"], row["release"]))
        elif state == "no-criteria":
            lines.append("%s: no acceptance criteria" % row["requirement"])
        elif state == "manual":
            lines.append("%s: manual, needs a person" % key)
        elif state == "missing":
            lines.append("%s: missing" % key)
        elif state == "marked":
            lines.append("%s: %s" % (key, files))
        elif state == "passed":
            lines.append("%s: %s \u00b7 passed (%s)" % (key, files, row["detail"]))
        else:
            lines.append("%s: %s \u00b7 %s: %s" % (key, files, state, row["detail"]))
    orphans = data["orphans"]
    lines += orphans
    lines.append("Trace: %d of %d automated criteria covered, %d manual%s%s" % (
        data["covered"], data["automated"], data["manual"],
        ", %d orphan marker(s)" % len(orphans) if orphans else "",
        ", %d requirement(s) carried over" % data["carried"] if data["carried"] else ""))
    return lines, data["ok"]
