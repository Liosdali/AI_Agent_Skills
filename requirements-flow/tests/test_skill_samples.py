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
from reqlib.model import (accepted_issues, load_accepted, load_glossary, load_requirements, load_smells, load_team,
                          parse_frontmatter)
from reqlib.records import load_records, record_error
from reqlib.refine import check_refines, load_refines, node_status
from reqlib.report import aligned_ids, manual_checks, parse_report, report_name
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
        self.assertEqual(len(blocks), 4)  # options, team options, vote, decision record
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

    def test_req_decide_record_sample_is_a_valid_decision_record(self):
        record = fill(next(b for b in samples("req-decide") if "decided_by:" in b))
        files = base_files()
        files["team.md"] = "# Team\n\n| handle | name | email |\n|---|---|---|\n| ayse | Ayse | ayse@x.invalid |\n"
        files["reqs/pay/REQ-pay-refund-limit.md"] = req_text()
        files["decisions/DECISION-refund.md"] = record
        repo = make_repo(files)
        self.assertIsNone(record_error(repo, ".", "DECISION-refund", "solo", load_team(repo, ".")))
        self.assertEqual(load_records(repo, "."), [{"name": "DECISION-refund", "chosen": "A", "decided_by": ["ayse"],
                                                    "affects": ["REQ-x"], "after": ""}])

    def test_refine_format_lane_sample_passes_with_its_requirement(self):
        text = (SKILLS / "req-write" / "refine-format.md").read_text(encoding="utf-8")
        tree = next(b for b in re.findall(r"```text\n(.*?)```", text, re.S) if "lane: small" in b)
        rid = "REQ-orders-pay-button-3"

        def issues(**kw):
            files = base_files()
            del files["refine/pay.md"]
            files["refine/pay-button-label.md"] = tree
            files["reqs/orders/%s.md" % rid] = req_text(id=rid, area="orders", refine="RF-pay-button-label#N1", **kw)
            repo = make_repo(files)
            reqs, a = load_requirements(repo, ".")
            refines, b = load_refines(repo, ".")
            return [i.message for i in a + b + check_refines(refines, reqs, load_team(repo, "."), repo, ".")]

        self.assertEqual(issues(size="XS", risk="low"), [])
        self.assertEqual(len(issues(size="S", risk="low")), 1)
        self.assertEqual(len(issues(size="XS")), 1)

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
        # the sample keeps what it teaches: a closed tree of the need and two questions, a quoted colour, a change
        tree = next(r for r in refines if r.id == "RF-pay-button-colour")
        self.assertEqual((tree.status, [n.nid for n in tree.nodes]), ("closed", ["N0", "N1", "N2"]))
        for r in refines:  # every sample tree starts with the need node, and the scope question is its child
            if r.id != "RF-pay":  # the fixture tree of base_files()
                self.assertEqual((r.node("N0").title, r.node("N1").fields.get("parent")), ("Need", "N0"), r.id)
        self.assertEqual(tree.node("N2").fields["answer"], "#1A73E8")
        team_tree = next(r for r in refines if r.id == "RF-button-label")
        n1 = team_tree.node("N1")
        self.assertEqual(n1.fields["audience"], ["ayse", "mehmet", "zeynep"])
        self.assertEqual((n1.fields["policy"], len(n1.answers)), ("quorum-2", 2))
        self.assertEqual(node_status(n1), "agreed")
        new = next(q for q in reqs if q.supersedes)
        self.assertEqual(new.refine, "RF-pay-button-colour#N2")
        self.assertEqual(new.id, new.supersedes + "-2")  # the old slug with the next number, no value in the ID
        self.assertEqual(next(q for q in reqs if q.id == new.supersedes).status, "superseded")

    def test_req_flow_table_covers_every_next_line_of_status(self):
        """req-flow picks its stage from the 'Next:' line of status: each line the script can print needs a row."""
        text = (SKILLS / "req-flow" / "SKILL.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| `Next: ([^`]+)`", text, re.M)
        prefixes = [re.split(r" \.\.\.|<", row)[0].strip() for row in rows]
        self.assertEqual(len(prefixes), len(set(prefixes)), prefixes)
        src = (TOOLS / "reqlib" / "overview.py").read_text(encoding="utf-8")
        nexts = re.findall(r'todo\.append\(\s*"([^"]+)"', src)
        last = re.search(r"def _last_step\(.*?\n\n\n", src, re.S).group(0)  # the step after the gates, by mode
        nexts += re.findall(r'^\s+return "([^"]+)"', last, re.M)
        self.assertIn("open the pull request and ask a teammate to approve it", nexts)
        self.assertIn("merge the branch into %s: your approval is recorded", nexts)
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
        self.assertNotIn("print the report", text)  # one place in both layouts: the PR check reads the file
        self.assertNotIn("/", report_name("verify/2026-S50"))  # no branch's comparison report lands in reports/verify/
        (report,) = samples("req-verify")
        self.assertEqual(re.findall(r"^## (.+)$", report, re.M),
                         ["Summary", "Decisions needed", "Drift", "Gaps", "Aligned", "Manual checks"])
        # the '## Aligned' line of the shape is what the check reads behind 'status: done'
        self.assertEqual(aligned_ids(fill(report)), {FILL["ID"]})
        # the manual check of the shape is open; the record the skill names closes it
        key = FILL["ID"] + "#AC1"
        shape = fill(report).replace("#ACx", "#AC1")
        self.assertEqual(manual_checks(shape), {key: None})
        closed = re.search(r"`(· checked: <handle> <YYYY-MM-DD> pass)`", text).group(1)
        self.assertEqual(manual_checks(shape.replace("· checked: not yet", closed.replace("<handle>", "ayse")
                                                     .replace("<YYYY-MM-DD>", "2026-12-09"))),
                         {key: ("ayse", "2026-12-09", "pass")})

    def test_every_question_bank_is_named_and_asks_something(self):
        """A bank that the skill does not name is never read, and a bank named there must exist. Each one holds
        questions in the shape the skill turns into nodes: a question, then its options."""
        skill = (SKILLS / "req-write" / "SKILL.md").read_text(encoding="utf-8")
        named = set(re.findall(r"^   - `questions/([a-z]+\.md)`:", skill, re.M))
        files = {p.name for p in (SKILLS / "req-write" / "questions").glob("*.md")}
        self.assertEqual(named, files)
        for area in ("security", "privacy", "operations", "notifications", "migration", "bug"):
            self.assertIn(area + ".md", files)
        for name in sorted(files):
            text = (SKILLS / "req-write" / "questions" / name).read_text(encoding="utf-8")
            self.assertTrue(text.startswith("# "), name)
            self.assertRegex(text, r"(?m)^Read (when|for) ", name)  # when to open it
            asked = re.findall(r"^- .+\?", text, re.M)  # examples.md gives its questions as sample sentences
            self.assertGreaterEqual(len(asked) if name != "examples.md" else text.count("?"), 3, name)
            self.assertEqual(MARKER.findall(text), [], name)  # a copy in a code repo must not count as coverage
        # the three parts that the bug bank exists for
        bug = (SKILLS / "req-write" / "questions" / "bug.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## (.+)$", bug, re.M),
                         ["Current behaviour", "Expected behaviour", "Unchanged behaviour"])
        # the coverage question offers the new areas, and req-gaps looks for them
        for word in ("(security)", "(privacy)", "messages the system sends", "run and watched", "migration and rollout"):
            self.assertIn(word, skill)
        gaps = (SKILLS / "req-gaps" / "SKILL.md").read_text(encoding="utf-8")
        for row in ("Input from outside", "Data about a person", "Message", "Unseen failure", "Records that exist"):
            self.assertIn("   | %s | " % row, gaps)

    def test_req_check_accepted_sample_is_a_valid_list(self):
        (table,) = [b for b in samples("req-check") if b.startswith("# Accepted warnings")]
        files = dict(base_files())
        files["accepted.md"] = table
        files["reqs/pay/REQ-pay-fast-reply.md"] = req_text(id="REQ-pay-fast-reply")
        repo = make_repo(files)
        reqs, rows = load_requirements(repo, ".")[0], load_accepted(repo, ".")
        self.assertEqual([(a.what, a.where, a.by) for a in rows],
                         [("vague word 'fast'", "REQ-pay-fast-reply", "ayse"), ("review: verifiable", "area: pay", "mehmet")])
        self.assertEqual(accepted_issues(rows, reqs, load_team(repo, "."), "."), [])
        self.assertTrue(all(a.fits(reqs[0]) for a in rows))

    def test_req_implement_log_sample_is_what_the_eval_graders_read(self):
        (log,) = [b for b in samples("req-implement") if b.startswith("# Implement")]
        self.assertEqual(re.findall(r"^## (.+)$", log, re.M),
                         ["Requirements", "Stopped", "Changed tests", "Failed before the start"])
        self.assertIn("started at: <full commit hash of the code repo before the first change>", log)
        verify = (SKILLS / "req-verify" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`<req-root>/reports/implement/<X>.md`", verify)  # the reader of the log names the same file
        self.assertIn("`started at:`", verify)

    def test_every_skill_and_agent_names_the_language_rule(self):
        """2.6.0: the language of the requirement text is req.config's, in every skill and for both reviewers,
        and each of them points at the Turkish guide."""
        from reqlib import __version__
        kit = SKILLS.parent
        texts = sorted(SKILLS.glob("*/SKILL.md")) + sorted((kit / "agents").glob("*.md"))
        self.assertEqual(len(texts), 12, texts)
        for f in texts:
            text = f.read_text(encoding="utf-8")
            self.assertIn("`lang:`", text, f)
            self.assertIn("writing-tr.md", text, f)
        for f in sorted(SKILLS.glob("req-*/SKILL.md")):  # a skill and the tools it asks for are one version
            self.assertIn("version --need %s`" % __version__, f.read_text(encoding="utf-8"), f)
        guide = (SKILLS / "req-write" / "writing-tr.md").read_text(encoding="utf-8")
        for part in ("## Tutar, sayı ve tarih", "## Kimlik ve dosya adı", "## İnceleme ve öneri",
                     '`answer: "1.500,00 TL"`', "`REQ-odeme-iade-suresi`", "`Given`, `when`, `then` sözcüklerini kullanma"):
            self.assertIn(part, guide)
        check = (SKILLS / "req-check" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("give it the path of `writing-tr.md`", check)  # the reviewer reads the guide before a suggest:

    def test_the_skills_name_the_commands_and_keys_of_this_version(self):
        write = (SKILLS / "req-write" / "SKILL.md").read_text(encoding="utf-8")
        for part in ("### 2a. A document as the source", "`<req-root>/inbox/docs/<handle>-<YYYY-MM-DD>-<slug>.md`",
                     "### 6b. A question for a person outside the session", "`sh tools/req.sh questions --owner <handle>`",
                     "`via:`", "`sh tools/req.sh history <old ID>`", "`priority:`", "`stakeholder:`", "`parent:`"):
            self.assertIn(part, write)
        fmt = (SKILLS / "req-write" / "refine-format.md").read_text(encoding="utf-8")
        self.assertIn("| `via` |", fmt)
        self.assertIn('`answer: "1.500,00 TL"`', fmt)
        template = (TOOLS.parent / "templates" / "requirement.md").read_text(encoding="utf-8")
        fm, _ = parse_frontmatter(template.replace("<area>", "pay").replace("<slug>", "x").replace("<handle>", "ayse")
                                  .replace("<short title>", "t").replace("<k>", "1").replace("<YYYY-MM-DD>", "2026-12-09")
                                  .replace("<n>", "1"))
        from reqlib.checks import KEYS
        self.assertEqual(sorted(set(fm) - set(KEYS)), [])       # the template writes no key that the check rejects
        for key in ("priority", "stakeholder", "parent"):
            self.assertIn(key, fm)


if __name__ == "__main__":
    unittest.main()
