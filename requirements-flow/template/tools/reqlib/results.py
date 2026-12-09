"""Test results as evidence. trace finds the marker of a criterion in a test file. This module says whether the
marked test ran and passed, from the JUnit XML file that the test run wrote.

A marker is tied to test results in three steps, the first that finds a test wins:
1. the marker is in the result itself: in the name of the test, its class name or one of its properties;
2. the marker stands on a test that can be named (in its name, on the lines above it, or right under its first
   line), and a result has that name;
3. the results of the file the marker is in.
Step 3 is the weakest: it cannot tell one test of a file from another."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from .model import ParseError
from .trace import MARKER, read_code

PASSED, FAILED, SKIPPED, NONE = "passed", "failed", "skipped", "no result"
_NOT_RUN = ("notrun", "skipped", "disabled", "ignored", "pending")


@dataclass
class Case:
    name: str
    classname: str
    file: str
    outcome: str
    norm: str  # name, class name and property values in one normalised string: where a marker may stand


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower())


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_junit(data: bytes, where: str) -> List[Case]:
    """The test cases of one JUnit XML file. A case with a <failure> or an <error> failed, one with <skipped>
    did not run, every other case passed."""
    if b"<!ENTITY" in data or b"<!DOCTYPE" in data:
        raise ParseError("%s: has a DOCTYPE or an ENTITY; a test result file needs neither, so it is not read" % where)
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        raise ParseError("%s: not well-formed XML (%s)" % (where, e))
    out: List[Case] = []
    for el in root.iter():
        if _local(el.tag) != "testcase":
            continue
        kinds = {_local(c.tag) for c in el}
        status = (el.get("status") or "").lower()
        if kinds & {"failure", "error"}:
            outcome = FAILED
        elif "skipped" in kinds or status in _NOT_RUN:
            outcome = SKIPPED
        else:
            outcome = PASSED
        props = [p.get("value") or "" for c in el if _local(c.tag) == "properties" for p in c]
        name, classname = el.get("name") or "", el.get("classname") or ""
        out.append(Case(name, classname, (el.get("file") or "").replace("\\", "/"), outcome,
                        _norm(" ".join([name, classname] + props))))
    return out


def read_results(paths: Iterable[str]) -> Tuple[List[Case], int]:
    """(test cases, number of files read) of the given JUnit XML files; a folder gives every .xml file in it."""
    files: List[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files += sorted(p.rglob("*.xml"))
        elif p.is_file():
            files.append(p)
        else:
            raise ParseError("%s: not found; give the JUnit XML file that the test run wrote" % raw)
    cases: List[Case] = []
    for f in files:
        try:
            cases += parse_junit(f.read_bytes(), f.as_posix())
        except OSError as e:
            raise ParseError("%s: cannot be read (%s)" % (f.as_posix(), e.strerror or type(e).__name__))
    if not cases:
        raise ParseError("%s: no <testcase> found; give the JUnit XML file that the test run wrote"
                         % ", ".join(str(p) for p in paths))
    return cases, len(files)


# ---------------------------------------------------------------- which test a marker stands on

_NOT_A_TYPE = ("return", "assert", "new", "else", "if", "await", "yield", "throw", "raise", "print", "del", "not",
               "and", "or", "in", "is", "case", "var", "let", "const", "val", "go", "defer", "with", "for", "while", "switch",
               "catch", "except", "elif", "lambda", "function", "class", "import", "from", "using", "package")
_DECLS = (
    # it("title", ...), test('title', ...), it "title" do
    re.compile(r"\b(?:it|test|specify|scenario)(?:\.\w+)*\s*\(?\s*(['\"`])(?P<name>.+?)\1"),
    re.compile(r"^\s*(?:async\s+)?def\s+(?P<name>\w+)"),                # Python, Ruby
    re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?(?P<name>\w+)"),           # Go, Swift
    re.compile(r"\bfun\s+`(?P<name>[^`]+)`\s*\("),                       # Kotlin, a name in backticks
    re.compile(r"\bfun\s+(?P<name>\w+)\s*\("),                           # Kotlin
    re.compile(r"\bfn\s+(?P<name>\w+)"),                                 # Rust
    # Java, C#: [modifiers] <type> <name>(
    re.compile(r"^\s*(?:(?:public|private|protected|internal|static|final|async|virtual|override|abstract)\s+)*"
               r"(?P<type>[A-Za-z_][\w<>\[\]?.,]*)\s+(?P<name>[A-Za-z_]\w*)\s*\([^;=]*$"),
)
_COMMENT = re.compile(r"^\s*(#(?!\[)|//|/\*|\*|--|\"\"\"|''')")
_ATTRIBUTE = re.compile(r"^\s*(@|\[|#\[)")
_AHEAD, _BACK = 12, 3


def _opened(line: str) -> int:
    return line.count("(") + line.count("[") - line.count(")") - line.count("]")


def declared(line: str) -> Optional[str]:
    """The name of the test that this line declares, or None."""
    for rx in _DECLS:
        m = rx.search(line)
        if m and m.groupdict().get("type") not in _NOT_A_TYPE:
            return m.group("name")
    return None


def marked_tests(text: str) -> Dict[str, List[Optional[str]]]:
    """marker -> the tests it stands on in this text, by name; None for a place where no test can be named.
    The test is the one declared on the marker's line, else the next one declared under it (comments, blank
    lines and decorators between them are passed over), else the one declared at most three lines above it (a
    marker in the first lines of the test)."""
    lines = text.split("\n")
    out: Dict[str, List[Optional[str]]] = {}
    for i, line in enumerate(lines):
        found = MARKER.findall(line)
        if not found:
            continue
        name = declared(line)
        if name is None:
            depth = 0  # inside a decorator that runs over several lines
            for nxt in lines[i + 1:i + 1 + _AHEAD]:
                if depth > 0:
                    depth += _opened(nxt)
                elif not nxt.strip() or _COMMENT.match(nxt):
                    continue
                elif _ATTRIBUTE.match(nxt):
                    depth = max(0, _opened(nxt))
                else:
                    name = declared(nxt)
                    break
        if name is None:
            for prev in reversed(lines[max(0, i - _BACK):i]):
                name = declared(prev)
                if name is not None:
                    break
        for mk in found:
            out.setdefault(mk, []).append(name)
    return out


# ---------------------------------------------------------------- which results belong to a marker

def _same_test(name: str, case: str) -> bool:
    """A result belongs to a declared test: the same name, the name with parameters ('test_x[1]', 'name()',
    'TestX/sub'), or a title at the end of a longer one ('Refunds rejects a refund')."""
    return (case == name or case.startswith((name + "[", name + "(", name + "/", name + " "))
            or case.endswith(" " + name) or (" " in name and name in case))


def in_file(case: Case, path: str) -> bool:
    """The result is of a test in this file: by its file attribute, else by its class name
    ('tests.test_refund.TestRefund' and 'com.x.RefundTest' name tests/test_refund.py and com/x/RefundTest.java)."""
    p = path.replace("\\", "/")
    if case.file:
        f = case.file[2:] if case.file.startswith("./") else case.file
        return p == f or p.endswith("/" + f) or f.endswith("/" + p)
    stem = p.rsplit(".", 1)[0] if "." in p.rsplit("/", 1)[-1] else p
    parts = [x for x in re.split(r"[./\\$]", case.classname) if x]
    if not parts or " " in case.classname:
        return False
    for k in range(len(parts), 0, -1):
        tail = "/".join(parts[:k])
        if stem == tail or stem.endswith("/" + tail):
            return True
    return False


def cases_for(marker: str, path: str, names: List[Optional[str]], cases: List[Case]) -> List[Case]:
    """The results that belong to one marker in one file, by the three steps of this module."""
    key = re.compile(r"(?<![a-z0-9])%s(?![0-9])" % re.escape(_norm(marker)))  # ..._ac1 is not ..._ac10
    hit = [c for c in cases if key.search(c.norm)]
    if hit:
        return hit
    local = [c for c in cases if in_file(c, path)]
    named = [n for n in names if n]
    if named:
        hit = [c for c in (local or cases) if any(_same_test(n, c.name) for n in named)]
        if hit:
            return hit
    return local


def verdict(cases: List[Case]) -> Tuple[str, str]:
    """(passed | failed | skipped | no result, detail). A criterion is covered only by 'passed': at least one of
    its tests passed and none failed."""
    if not cases:
        return NONE, "the marked test is not in the test results"
    names = lambda kind: ", ".join(sorted({c.name for c in cases if c.outcome == kind}))  # noqa: E731
    if any(c.outcome == FAILED for c in cases):
        return FAILED, names(FAILED)
    passed = sum(1 for c in cases if c.outcome == PASSED)
    if not passed:
        return SKIPPED, names(SKIPPED)
    return PASSED, "%d test(s)" % passed


def judge(code_dir: Path, markers: Dict[str, List[str]], cases: List[Case]) -> Dict[str, Tuple[str, str]]:
    """marker -> verdict, for every marker that trace found. markers: marker -> the files that hold it."""
    texts: Dict[str, Dict[str, List[Optional[str]]]] = {}
    out: Dict[str, Tuple[str, str]] = {}
    for key, files in markers.items():
        got: Dict[int, Case] = {}
        for f in files:
            if f not in texts:
                texts[f] = marked_tests(read_code(Path(code_dir) / f) or "")
            for c in cases_for(key, f, texts[f].get(key, []), cases):
                got[id(c)] = c
        out[key] = verdict(list(got.values()))
    return out
