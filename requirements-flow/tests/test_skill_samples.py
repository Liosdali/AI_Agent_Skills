"""The fenced samples in the skills must parse with the real parsers, so skill text cannot drift from code."""
from __future__ import annotations

import re
import tempfile
import textwrap
import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from helpers import TOOLS, base_files, make_repo, req_text
from reqlib.checks import check_requirements
from reqlib.model import load_glossary, load_requirements, load_smells, load_team, parse_frontmatter
from reqlib.refine import check_refines, load_refines, node_status
from reqlib.report import parse_report, report_name
from reqlib.trace import MARKER
from reqlib.votes import _options, option_answers, options_frontmatter, parse_vote, validate_vote

SKILLS = Path(__file__).resolve().parent.parent / "skills"
FILL = {"ID": "REQ-pay-a", "slug": "refund", "handle": "ayse"}


def samples(skill: str, name: str = "SKILL.md"):
    text = (SKILLS / skill / name).read_text(encoding="utf-8")
    return [textwrap.dedent(b) for b in re.findall(r"```markdown\n(.*?)```", text, re.S)]


def sample_path(text: str) -> str:
    """Each refine-format.md sample is a whole file; its path follows from its frontmatter:
    RF-<slug> -> refine/<slug>.md, REQ-<area>-<slug> -> reqs/<area>/<id>.md."""
    fm, _ = parse_frontmatter(text)
    rid = fm["id"]
    return "refine/%s.md" % rid[3:] if rid.startswith("RF-") else "reqs/%s/%s.md" % (fm["area"], rid)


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
        blocks = samples("req-decide")
        team = next(b for b in blocks if "electorate:" in b)
        options = next(b for b in blocks if "conflict:" in b and b is not team)
        vote = next(b for b in blocks if "voter:" in b)
        self.assertEqual(len(blocks), 3)
        folder = Path(tempfile.mkdtemp(prefix="reqflow-skill-"))
        (folder / "options.md").write_text(fill(options), encoding="utf-8")
        self.assertEqual(_options(folder), (["A", "B"], {"A": ["REQ-x"], "B": ["REQ-y"]}))
        v = parse_vote(fill(vote))
        self.assertEqual(validate_vote(v, "ayse", 1, ["A", "B"], ["ayse"]), [])
        self.assertEqual({o: g.value for o, g in v.grades.items()}, {"A": 4, "B": 1})

    def test_req_decide_team_options_parse(self):
        team = next(b for b in samples("req-decide") if "electorate:" in b)
        self.assertEqual(fill(team), team)  # a concrete file
        folder = Path(tempfile.mkdtemp(prefix="reqflow-skill-"))
        (folder / "options.md").write_text(team, encoding="utf-8")
        self.assertEqual(_options(folder), (["A", "B"], {"A": [], "B": []}))
        self.assertEqual(option_answers(folder), {"A": "card", "B": "bank transfer, cash"})
        self.assertEqual(options_frontmatter(folder)["electorate"], ["ayse", "mehmet", "zeynep"])

    def test_req_write_refine_sample_is_valid(self):
        blocks = samples("req-write", "refine-format.md")
        for b in blocks:  # samples are concrete files: no <placeholder>, no "a | b"
            self.assertEqual(fill(b), b)
        files = base_files()
        files["reqs/pay/REQ-pay-refund-limit.md"] = req_text()  # base_files' refine/pay.md links to it
        paths = [sample_path(fill(b)) for b in blocks]
        self.assertEqual(len(set(paths)), len(paths), paths)
        files.update(zip(paths, (fill(b) for b in blocks)))
        repo = make_repo(files)
        reqs, load_issues = load_requirements(repo, ".")
        refines, refine_load_issues = load_refines(repo, ".")
        team = load_team(repo, ".")
        issues = load_issues + refine_load_issues + check_refines(refines, reqs, team, repo, ".") + check_requirements(
            reqs, team, load_glossary(repo, "."), load_smells(repo, ".", "en"), "en")
        self.assertEqual(["%s: %s: %s" % (i.level, i.where, i.message) for i in issues], [])
        # the sample keeps what it teaches: a closed two-node tree, a quoted colour, a change
        tree = next(r for r in refines if r.id == "RF-pay-button-colour")
        self.assertEqual((tree.status, len(tree.nodes)), ("closed", 2))
        self.assertEqual(tree.node("N2").fields["answer"], "#1A73E8")
        team_tree = next(r for r in refines if r.id == "RF-button-label")
        n1 = team_tree.node("N1")
        self.assertEqual(n1.fields["audience"], ["ayse", "mehmet", "zeynep"])
        self.assertEqual((n1.fields["policy"], len(n1.answers)), ("quorum-2", 2))
        self.assertEqual(node_status(n1), "agreed")
        new = next(q for q in reqs if q.supersedes)
        self.assertEqual(new.refine, "RF-pay-button-colour#N2")
        self.assertEqual(next(q for q in reqs if q.id == new.supersedes).status, "superseded")

    def test_req_flow_table_covers_every_next_line_of_status(self):
        """req-flow picks its stage from the 'Next:' line of status: each line the script can print needs a row."""
        text = (SKILLS / "req-flow" / "SKILL.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| `Next: ([^`]+)`", text, re.M)
        prefixes = [re.split(r" \.\.\.|<", row)[0].strip() for row in rows]
        self.assertEqual(len(prefixes), len(set(prefixes)), prefixes)
        src = (TOOLS / "reqlib" / "overview.py").read_text(encoding="utf-8")
        nexts = re.findall(r'todo\.append\(\s*"([^"]+)"', src)
        nexts += re.findall(r'else "([^"]+)"\)\)\s*\n\s*return out', src)  # the line when nothing is waiting
        self.assertGreaterEqual(len(nexts), 14, nexts)
        self.assertIn("nothing is waiting; start with req-write", nexts)
        for line in nexts:
            self.assertTrue(any(line.startswith(p) for p in prefixes), "no row in req-flow for 'Next: %s'" % line)
        for name in re.findall(r"`(req-[a-z]+)`", text):  # every skill the conductor names exists
            self.assertTrue((SKILLS / name / "SKILL.md").is_file(), name)

    def test_req_implement_marker_examples_match_trace(self):
        text = (SKILLS / "req-implement" / "SKILL.md").read_text(encoding="utf-8")
        block = next(b for b in re.findall(r"```text\n(.*?)```", text, re.S) if "#AC1" in b)
        lines = block.strip().splitlines()
        self.assertEqual(len(lines), 3)
        for line in lines:
            self.assertEqual(MARKER.findall(line), ["REQ-example-refund#AC1"], line)

    def test_req_verify_report_shape_and_no_live_markers(self):
        text = (SKILLS / "req-verify" / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(MARKER.findall(text), [])  # a copy in .agents/skills of a code repo must not count as coverage
        self.assertIn("`<req-root>/reports/verify/<X>.md`", text)
        self.assertNotIn("/", report_name("verify/2026-S50"))  # no branch's comparison report lands in reports/verify/
        (report,) = samples("req-verify")
        self.assertEqual(re.findall(r"^## (.+)$", report, re.M),
                         ["Summary", "Decisions needed", "Drift", "Gaps", "Aligned", "Manual checks"])


if __name__ == "__main__":
    unittest.main()
