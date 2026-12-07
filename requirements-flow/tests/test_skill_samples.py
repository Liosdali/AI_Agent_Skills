"""The fenced samples in the skills must parse with the real parsers, so skill text cannot drift from code."""
from __future__ import annotations

import re
import tempfile
import textwrap
import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from reqlib.report import parse_report
from reqlib.votes import _options, parse_vote, validate_vote

SKILLS = Path(__file__).resolve().parent.parent / "skills"
FILL = {"ID": "REQ-pay-a", "slug": "refund", "handle": "ayse"}


def samples(skill: str):
    text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
    return [textwrap.dedent(b) for b in re.findall(r"```markdown\n(.*?)```", text, re.S)]


def fill(text: str) -> str:
    text = re.sub(r"(\w[\w-]*)(?: \| [\w-]+)+", r"\1", text)  # "light | full" -> "light"
    return re.sub(r"<([^>]+)>", lambda m: FILL.get(m.group(1), "x"), text)


class SkillSampleTest(unittest.TestCase):
    def test_req_compare_report_parses(self):
        rep = parse_report(fill(samples("req-compare")[0]))
        self.assertEqual([(f.fid, f.kind, f.ids, f.path, f.decision) for f in rep.findings],
                         [("F1", "duplicate", ["REQ-pay-a", "REQ-pay-a"], "light", "")])
        self.assertEqual(rep.base_ref, "origin/main")

    def test_req_decide_options_and_vote_parse(self):
        options, vote = samples("req-decide")
        folder = Path(tempfile.mkdtemp(prefix="reqflow-skill-"))
        (folder / "options.md").write_text(fill(options), encoding="utf-8")
        self.assertEqual(_options(folder), (["A", "B"], {"A": ["REQ-x"], "B": ["REQ-y"]}))
        v = parse_vote(fill(vote))
        self.assertEqual(validate_vote(v, "ayse", 1, ["A", "B"], ["ayse"]), [])
        self.assertEqual({o: g.value for o, g in v.grades.items()}, {"A": 4, "B": 1})


if __name__ == "__main__":
    unittest.main()
