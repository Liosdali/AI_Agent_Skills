"""The calibration fixture under tests/evals/review must hold exactly the planted defects the graders expect.
This runs without an LLM: it checks the fixture, not the reviewer."""
from __future__ import annotations

import shutil
import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from helpers import TEMPLATE, TOOLS, git, make_repo, write
from test_cli import run_req

EVALS = Path(__file__).resolve().parent / "evals"
SAMPLES = Path(__file__).resolve().parent / "samples"
IDS = ["REQ-pay-refund-limit", "REQ-pay-refund-notice", "REQ-pay-refund-speed", "REQ-pay-refund-window"]


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


class ReviewFixtureTest(unittest.TestCase):
    def setUp(self):
        base = {name: _read(TEMPLATE / name) for name in ("req.config", "glossary.md", "smells-en.txt",
                                                           "absolutes-en.txt")}
        base["team.md"] = _read(SAMPLES / "shop" / "team.md")
        self.repo = make_repo(base)
        shutil.copytree(str(TOOLS), str(self.repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "tools")
        git(self.repo, "checkout", "-b", "reqs/ayse-refund")
        root = EVALS / "review" / "fixture"
        for p in sorted(root.rglob("*")):
            if p.is_file():
                write(self.repo, p.relative_to(root).as_posix(), _read(p))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "refund requirements")

    def test_check_gives_the_planted_warnings_and_no_error(self):
        code, out, err = run_req(self.repo, "check")
        self.assertEqual(code, 0, out + err)
        warnings = sorted(l.split(": ", 1)[1] for l in out.splitlines() if l.startswith("warning: "))
        self.assertEqual(warnings, [
            "reqs/pay/REQ-pay-refund-limit.md: vague word 'fast'",  # in a quoted UI text: the reviewer says invalid
            "reqs/pay/REQ-pay-refund-speed.md: quality requirement states no number; give the target and how it "
            "is measured",
            "reqs/pay/REQ-pay-refund-speed.md: vague word 'quickly'",
            "reqs/pay/REQ-pay-refund-window.md: statement has 2 obligations; one requirement states one behaviour, "
            "split it"])

    def test_review_hash_lists_the_four_requirements(self):
        code, out, err = run_req(self.repo, "review-hash", "--base", "main")
        self.assertEqual(code, 0, out + err)
        self.assertEqual([l.split()[0] for l in out.splitlines()], IDS)

    def test_graders_name_the_report_of_this_branch(self):
        for g in sorted((EVALS / "review" / "graders").glob("*.md")):
            text = _read(g)
            if "path: reports/" in text:
                self.assertIn("path: reports/review/reqs-ayse-refund.md", text, g.name)


if __name__ == "__main__":
    unittest.main()
