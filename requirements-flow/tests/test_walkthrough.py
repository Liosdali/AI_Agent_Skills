"""docs/walkthrough.md shows one request on its way from the inbox to `done`. Every command in it, every output
and every file is the one of the example in walkthrough.py: this test runs the example and compares, so the
document cannot drift from the tools."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from reqlib import __version__
from walkthrough import CODE, CODE_TEST, REPORT, REQ_TEXT, REQUEST, REVIEW, TEAM, TREE_TEXT, VERIFY, X, walk

DOCS = Path(__file__).resolve().parent.parent / "docs"


def norm(text: str) -> str:
    return re.sub(r"Ran (\d+) tests in [0-9.]+s", r"Ran \1 tests in 0.001s", text)


class WalkthroughTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo, cls.steps = walk()
        cls.doc = (DOCS / "walkthrough.md").read_text(encoding="utf-8")

    def test_1_every_command_of_the_example_passes(self):
        self.assertEqual([(cmd, code) for _stage, cmd, code, _out in self.steps if code != 0], [])
        self.assertEqual([stage for stage, _c, _x, _o in self.steps],
                         ["write"] * 2 + ["check"] + ["compare"] * 2 + ["decide"] * 2 + ["compile", "implement"]
                         + ["verify"] * 3 + ["after"] * 3)

    def test_2_the_document_shows_what_the_tools_print(self):
        for _stage, cmd, _code, out in self.steps:
            self.assertIn("```text\n$ %s\n%s\n```" % (cmd, norm(out)), self.doc, cmd)
        shown = re.findall(r"(?m)^\$ (.+)$", self.doc)  # and it shows no command that the example did not run
        self.assertEqual(shown, [cmd for _stage, cmd, _code, _out in self.steps])

    def test_3_the_document_shows_the_files_of_the_example(self):
        out = {cmd.split()[2]: text for _stage, cmd, _code, text in self.steps if cmd.startswith("sh tools/req.sh")}
        h = dict(line.split(": ") for line in out["compare-hash"].split("\n"))
        release = (self.repo / "releases" / (X + ".md")).read_text(encoding="utf-8")
        for name, text in (("team.md", TEAM), ("the tree", TREE_TEXT), ("the requirement", REQ_TEXT),
                           ("the review", REVIEW % out["review-hash"].split()[1]),
                           ("the comparison", REPORT % (h["base_hash"], h["head_hash"])),
                           ("the release", release), ("the verify report", VERIFY)):
            self.assertIn("```markdown\n%s```" % text, self.doc, name)
        for name, text in (("the test", CODE_TEST), ("the code", CODE)):
            self.assertIn("```python\n%s```" % text, self.doc, name)
        self.assertIn("> %s\n" % REQUEST, self.doc)
        self.assertIn("```markdown\n- %s → REQ-pay-refund-period\n```" % REQUEST, self.doc)

    def test_4_the_end_state_is_what_the_document_says(self):
        req = (self.repo / "reqs" / "pay" / "REQ-pay-refund-period.md").read_text(encoding="utf-8")
        self.assertIn("\nstatus: done\n", req)
        self.assertIn("\nrelease: %s\n" % X, req)
        self.assertIn("\nstatus: closed\n", (self.repo / "refine" / "refund-period.md").read_text(encoding="utf-8"))
        data = json.loads(self.steps[-1][3])
        self.assertEqual((data["kit"], data["count"], data["requirements"][0]["status"]), (__version__, 1, "done"))
        self.assertIn("median 10 day(s)", self.steps[-2][3])  # 1 December to 11 December

    def test_5_the_pages_next_to_it_are_there(self):
        for name in ("states.md", "glossary.md"):
            self.assertTrue((DOCS / name).is_file(), name)
            self.assertIn("(%s)" % name, self.doc)
        states = (DOCS / "states.md").read_text(encoding="utf-8")
        from reqlib.checks import ENUMS
        for status in ENUMS["status"]:  # every status of the tools is a state of the diagram
            self.assertRegex(states, r"(?m)^\s+(\S+ --> )?%s\b|--> %s\b" % (re.escape(status.replace("-", "_")),
                                                                         re.escape(status.replace("-", "_"))), status)


    def test_6_the_two_guides_for_people_say_the_same(self):
        """docs/guide-en.md and docs/guide-tr.md are one guide in two languages: the same sections, tables and
        commands. install.sh copies the one of the repo's language as GUIDE.md."""
        en = (DOCS / "guide-en.md").read_text(encoding="utf-8")
        tr = (DOCS / "guide-tr.md").read_text(encoding="utf-8")
        code = re.compile(r"`([^`]+)`")

        def shape(text):
            lines = text.split("\n")
            return (sum(l.startswith("## ") for l in lines), sum(l.startswith("| ") for l in lines),
                    sum(l.startswith("- ") for l in lines))

        self.assertEqual(shape(en), shape(tr))
        def commands(text):  # a placeholder is written in the language of the guide
            return [re.sub(r"<[^>]+>", "<x>", c) for c in code.findall(text)
                    if c.startswith(("sh tools/req.sh", "/req-"))]

        self.assertGreaterEqual(len(commands(en)), 12)
        self.assertEqual(commands(en), commands(tr))
        from reqlib.checks import ENUMS
        for status in ENUMS["status"]:  # both name every status
            self.assertIn("| `%s` |" % status, en)
            self.assertIn("| `%s` |" % status, tr)
        self.assertIn("a guide for people", en)       # the two lines that the install test looks for
        self.assertIn("insanlar için kılavuz", tr)
        for text in (en, tr):  # every command of the guide is one the tools have
            for c in code.findall(text):
                if c.startswith("sh tools/req.sh "):
                    self.assertIn(c.split()[2], ("status", "questions", "history", "check"), c)


if __name__ == "__main__":
    unittest.main()
