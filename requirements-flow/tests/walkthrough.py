"""The example of docs/walkthrough.md as a program: one request goes from the inbox to `done`, with the real
tools and the files a session would write. test_walkthrough.py runs it and compares what the tools print with
what the document shows. Run it as a script to print every step:

    python tests/walkthrough.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import List, Tuple

import helpers  # noqa: F401  (sets up sys.path)
from helpers import TEMPLATE, TOOLS, git, make_repo, write
from test_cli import run_req

X = "2026-S51"
BRANCH = "reqs/ayse-refund-period"
NAME = "reqs~ayse-refund-period.md"
REQ = "reqs/pay/REQ-pay-refund-period.md"
TREE = "refine/refund-period.md"
INBOX = "inbox/ayse-2026-12-01.md"
TODAY = "2026-12-12"

TEAM = ("# Team\n\n| handle | name | email |\n|---|---|---|\n| ayse | Ayse | ayse@x.invalid |\n"
        "| mehmet | Mehmet | mehmet@x.invalid |\n")
REQUEST = "Let a user ask for a refund up to 30 days after delivery. Today the limit is 14 days."
TREE_TEXT = """---
id: RF-refund-period
source: inbox/ayse-2026-12-01.md#L1
author: ayse
status: open
---
## Request
%s

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "Users tell support that 14 days are too short: the parcel often arrives late in that time. It works when no refund request is rejected in the first 30 days after delivery."
source: user
by: ayse
children: [N1]

## N1 · Release scope
parent: N0
question: Which orders get the new refund period in this release?
options: [Orders delivered after the change, Orders delivered before the change]
recommended: [Orders delivered after the change]
answer: Orders delivered after the change
source: suggestion
by: ayse
children: [N2]
out_of_scope: [Orders delivered before the change]

## N2 · Refund period
parent: N1
question: How many days does the refund period have, and from which day does it count?
options: [14 days after delivery, 30 days after delivery, 30 days after the order]
answer: 30 days after delivery
source: suggestion
by: ayse
reqs: [REQ-pay-refund-period]
""" % REQUEST
REQ_TEXT = """---
id: REQ-pay-refund-period
title: Refund request up to 30 days after delivery
area: pay
type: functional
status: draft
size: S
risk:
priority: must
author: ayse
stakeholder:
release:
carried_from: []
screen:
refine: RF-refund-period#N2
depends_on: []
parent:
supersedes:
source: inbox/ayse-2026-12-01.md#L1
review_by:
---
## Statement
When a user asks for a refund within 30 days after delivery, the system shall accept the refund request.

## Rationale
Users tell support that 14 days are too short, because the parcel often arrives late in that time.

## Acceptance criteria
- [AC1] Given an order delivered 30 days ago, when the user asks for a refund, then the system accepts the request. (test: unit)
- [AC2] Given an order delivered 31 days ago, when the user asks for a refund, then the system rejects the request. (test: unit)

## Assumptions
"""
REVIEW = """---
base_ref: main
round: 1
reviewer: subagent
---
## Reviewed
- REQ-pay-refund-period: %s

## Findings

None.
"""
REPORT = """---
base_ref: main
base_hash: %s
head_hash: %s
open_work: none
---
## Compared set
- changed: REQ-pay-refund-period
- candidates: none

No findings. The repo holds no other requirement, and no other branch is open.
"""
CODE = '''"""Refund rules."""

REFUND_DAYS = 30


def refund_allowed(days_since_delivery: int) -> bool:
    return days_since_delivery <= REFUND_DAYS
'''
CODE_TEST = '''import unittest

from refund import refund_allowed


class RefundPeriodTest(unittest.TestCase):
    def test_a_refund_on_day_30_is_accepted(self):  # REQ-pay-refund-period#AC1
        self.assertTrue(refund_allowed(30))

    def test_a_refund_on_day_31_is_rejected(self):  # REQ-pay-refund-period#AC2
        self.assertFalse(refund_allowed(31))


if __name__ == "__main__":
    unittest.main()
'''
VERIFY = """# Verify 2026-S51

release: releases/2026-S51.md · code: this repo at <commit> · uncommitted: none · date: 2026-12-11

## Summary

- Aligned 1 · Drift 0 · Gaps 0 · Manual checks 0
- Tests: `python -m unittest discover -s src -p "*_test.py"`: 2 passed, 0 failed, 0 skipped. Failing without a marker of this release: none
- Trace: Trace: 2 of 2 automated criteria covered, 0 manual

## Aligned

- REQ-pay-refund-period · Refund request up to 30 days after delivery · code: src/refund.py:7 · REQ-pay-refund-period#AC1: src/refund_test.py:7, passed · REQ-pay-refund-period#AC2: src/refund_test.py:10, passed
"""

Step = Tuple[str, str, int, str]  # the stage, the command as the document shows it, the exit code, the output


@contextmanager
def on(day: str):
    """Commits made inside carry this day, so that the figures of `metrics` are the same on every run."""
    keys = ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")
    before = {k: os.environ.get(k) for k in keys}
    for k in keys:
        os.environ[k] = day + "T12:00:00+00:00"
    try:
        yield
    finally:
        for k, v in before.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _set(repo: Path, rel: str, old: str, new: str) -> None:
    text = (repo / rel).read_text(encoding="utf-8")
    assert text.count(old) == 1, (rel, old)
    write(repo, rel, text.replace(old, new))


def _commit(repo: Path, msg: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg)


def walk() -> Tuple[Path, List[Step]]:
    steps: List[Step] = []

    def req(stage: str, *args: str) -> str:
        code, out, err = run_req(repo, *args)
        out, err = out.replace("\r\n", "\n"), err.replace("\r\n", "\n")  # Python on Windows prints CRLF
        steps.append((stage, "sh tools/req.sh " + " ".join(args), code, (out + err).rstrip("\n")))
        return out

    with on("2026-12-01"):
        files = {name: (TEMPLATE / name).read_text(encoding="utf-8")
                 for name in ("req.config", "glossary.md", "smells-en.txt", "absolutes-en.txt", "risk-topics.txt")}
        files["team.md"] = TEAM
        repo = make_repo(files)
        shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        _commit(repo, "tools")

        # 1. req-write: the request, the question tree, the requirement
        git(repo, "checkout", "-q", "-b", BRANCH)
        write(repo, INBOX, "- %s → REQ-pay-refund-period\n" % REQUEST)
        write(repo, TREE, TREE_TEXT)
        write(repo, REQ, REQ_TEXT)
        req("write", "check")
        _commit(repo, "refund period: request, tree, draft")
        req("write", "status", "--base", "main", "--as", "ayse", "--today", "2026-12-01")

    with on("2026-12-02"):
        # 2. req-check: the review, the closed tree, the approval for a release
        out = req("check", "review-hash", "--base", "main")
        write(repo, "reports/review/" + NAME, REVIEW % out.split()[1])
        _set(repo, TREE, "status: open\n", "status: closed\n")
        _set(repo, REQ, "status: draft\n", "status: approved\n")
        _set(repo, REQ, "\nrelease:\n", "\nrelease: %s\n" % X)
        _commit(repo, "refund period: reviewed and approved for " + X)

        # 3. req-compare: the candidates and the report
        req("compare", "candidates", "--base", "main")
        out = req("compare", "compare-hash", "--base", "main")
        h = dict(line.split(": ") for line in out.strip().split("\n"))
        write(repo, "reports/" + NAME, REPORT % (h["base_hash"], h["head_hash"]))
        _commit(repo, "refund period: comparison")

        # 4. req-decide: nothing to settle; the pull request
        req("decide", "check", "--base", "main")
        req("decide", "pr-text", "--base", "main")
        git(repo, "checkout", "-q", "main")
        git(repo, "merge", "-q", "--no-ff", "-m", "Merge " + BRANCH, BRANCH)

    with on("2026-12-03"):
        # 5. req-compile: the release file and its tag
        git(repo, "checkout", "-q", "-b", "release/" + X)
        req("compile", "compile", "--release", X)
        _commit(repo, "release " + X)
        git(repo, "checkout", "-q", "main")
        git(repo, "merge", "-q", "--no-ff", "-m", "Merge release/" + X, "release/" + X)
        git(repo, "tag", "req/" + X)

    with on("2026-12-08"):
        # 6. req-implement: marked tests first, then the code
        git(repo, "checkout", "-q", "-b", "feature/refund-period")
        write(repo, "src/refund_test.py", CODE_TEST)
        req("implement", "trace", "--release", X)
        write(repo, "src/refund.py", CODE)
        _commit(repo, "refund period of 30 days")
        git(repo, "checkout", "-q", "main")
        git(repo, "merge", "-q", "--no-ff", "-m", "Merge feature/refund-period", "feature/refund-period")

    with on("2026-12-11"):
        # 7. req-verify: the tests, the trace, the report, done
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "src", "-p", "*_test.py"],
                           cwd=str(repo), capture_output=True)
        steps.append(("verify", 'python -m unittest discover -s src -p "*_test.py"', r.returncode,
                      r.stderr.decode("utf-8", "replace").replace("\r\n", "\n").strip()))
        git(repo, "checkout", "-q", "-b", "verify/" + X)
        req("verify", "trace", "--release", X)
        write(repo, "reports/verify/%s.md" % X, VERIFY.replace("<commit>", git(repo, "rev-parse", "main").strip()))
        _set(repo, REQ, "status: approved\n", "status: done\n")
        _commit(repo, "verify " + X)
        req("verify", "check", "--base", "main")
        git(repo, "checkout", "-q", "main")
        git(repo, "merge", "-q", "--no-ff", "-m", "Merge verify/" + X, "verify/" + X)

    # 8. afterwards: what the repo can tell
    req("after", "status", "--today", TODAY)
    req("after", "metrics", "--today", TODAY)
    req("after", "export", "--release", X)
    return repo, steps


if __name__ == "__main__":
    made, ran = walk()
    for stage, cmd, code, out in ran:
        print("=== %s · exit %d\n$ %s\n%s\n" % (stage, code, cmd, out))
    print("=== releases/%s.md\n%s" % (X, (made / "releases" / (X + ".md")).read_text(encoding="utf-8")))
