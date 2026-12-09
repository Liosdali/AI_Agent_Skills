"""2.6.0: people outside the team. A stakeholder of team.md owns and answers questions and does not vote,
approve or decide; an answer that a teammate passes on names that teammate; the open questions of one person
can be printed as text to send."""
from __future__ import annotations

import shutil
import unittest
from datetime import date
from pathlib import Path

from helpers import TOOLS, base_files, git, make_repo, refine_for, req_text, write
from reqlib.model import Member, config_issues, deciders, load_requirements, load_team, parse_team, team_issues
from reqlib.overview import pr_lines, question_lines
from reqlib.refine import check_refines, load_refines
from reqlib.report import _beyond_light
from reqlib.votes import start
from test_cli import run_req

ID = "REQ-pay-refund-limit"
HEAD = "# Team\n\n| handle | name | email | aliases | role |\n|---|---|---|---|---|\n"
TEAM = (HEAD + "| ayse | Ayse | ayse@x.invalid | | |\n| mehmet | Mehmet | mehmet@x.invalid | m@host.invalid | member |\n"
        "| zeynep | Zeynep | zeynep@x.invalid | | |\n| selin | Selin Kaya | | | stakeholder |\n")
OPTIONS = ("---\nconflict: CONFLICT-refund\noptions: [A, B]\n%s---\n## A\naffects: [REQ-pay-a]\nKeep the limit.\n\n"
           "## B\naffects: [REQ-pay-b]\nLift the limit.\n")
OPEN = ("\n## N2 · Refund window\nquestion: For how many days is a refund open?\n"
        "options: [14 days, 30 days]\nrecommended: [14 days]\nowner: selin\n")


def files(**extra) -> dict:
    out = dict(base_files())
    out["team.md"] = TEAM
    out["reqs/pay/%s.md" % ID] = req_text()
    out.update(extra)
    return out


def refine_errors(repo) -> list:
    refines, issues = load_refines(repo, ".")
    assert not issues, issues
    return [i.message for i in check_refines(refines, load_requirements(repo, ".")[0], load_team(repo, "."), repo, ".")]


class TeamTableTest(unittest.TestCase):
    def test_the_role_column_is_found_by_its_header(self):
        team = parse_team(TEAM)
        self.assertEqual([(m.handle, m.role, m.aliases) for m in team],
                         [("ayse", "", ()), ("mehmet", "member", ("m@host.invalid",)), ("zeynep", "", ()),
                          ("selin", "stakeholder", ())])
        self.assertEqual([m.handle for m in deciders(team)], ["ayse", "mehmet", "zeynep"])
        self.assertEqual(team_issues(team, "."), [])
        # a table with 'role' and without 'aliases': the fourth column is no list of addresses
        short = parse_team("| handle | name | email | role |\n|---|---|---|---|\n| selin | Selin | | Stakeholder |\n")
        self.assertEqual(short, [Member("selin", "Selin", "", (), "stakeholder")])

    def test_a_table_of_an_older_kit_reads_as_before(self):
        old = "| handle | name | email | aliases |\n|---|---|---|---|\n| ayse | Ayse | a@x.invalid | b@x.invalid, c@x.invalid |\n"
        self.assertEqual(parse_team(old), [Member("ayse", "Ayse", "a@x.invalid", ("b@x.invalid", "c@x.invalid"), "")])
        three = "| handle | name | email |\n|---|---|---|\n| ayse | Ayse | a@x.invalid |\n"
        self.assertEqual(parse_team(three), [Member("ayse", "Ayse", "a@x.invalid")])

    def test_another_role_is_an_error(self):
        team = parse_team(HEAD + "| ayse | Ayse | a@x.invalid | | admin |\n")
        self.assertEqual([i.message for i in team_issues(team, ".")],
                         ["role 'admin' of ayse must be member or stakeholder; an empty cell means member"])

    def test_a_stakeholder_is_no_decider(self):
        team = parse_team(TEAM)
        self.assertEqual([i.message for i in config_issues({"decider": "selin"}, ".", team)],
                         ["decider 'selin' is a stakeholder in team.md; a stakeholder answers questions and does not decide"])
        self.assertEqual([i.message for i in config_issues({"decider": "nobody"}, ".", team)],
                         ["decider 'nobody' is not a handle in team.md"])
        self.assertEqual(config_issues({"decider": "zeynep"}, ".", team), [])
        # two members and one stakeholder are a team of two: the decision record is offered next to the vote
        two = [m for m in team if m.handle != "zeynep"]
        self.assertEqual(_beyond_light("team", two), ["vote: CONFLICT-<slug>", "record: DECISION-<slug>"])
        self.assertEqual(_beyond_light("team", team), ["vote: CONFLICT-<slug>"])


class VoteTest(unittest.TestCase):
    def repo(self, electorate: str = ""):
        return make_repo(files(**{"reqs/REQ-pay-a.md": req_text(id="REQ-pay-a", author="ayse"),
                                  "reqs/REQ-pay-b.md": req_text(id="REQ-pay-b", author="ayse"),
                                  "decisions/CONFLICT-refund/options.md": OPTIONS % electorate}))

    def test_a_stakeholder_is_not_in_the_electorate(self):
        repo = self.repo()
        self.assertEqual(start(repo, ".", "CONFLICT-refund", date(2026, 12, 4)), "mehmet")
        text = (Path(repo) / "decisions/CONFLICT-refund/facilitator.md").read_text(encoding="utf-8")
        self.assertIn("electorate: [ayse, mehmet, zeynep]\n", text)

    def test_a_vote_that_names_a_stakeholder_does_not_start(self):
        repo = self.repo("electorate: [ayse, mehmet, selin]\n")
        with self.assertRaises(ValueError) as e:
            start(repo, ".", "CONFLICT-refund", date(2026, 12, 4))
        self.assertEqual(str(e.exception), "options.md electorate: 'selin' is a stakeholder in team.md; a stakeholder "
                                           "answers questions and does not vote. Leave the handle out")
        repo = self.repo("electorate: [ayse, mehmet, nobody]\n")
        with self.assertRaises(ValueError) as e:
            start(repo, ".", "CONFLICT-refund", date(2026, 12, 4))
        self.assertEqual(str(e.exception), "options.md electorate: 'nobody' is not in team.md")


class AnswerTest(unittest.TestCase):
    """A stakeholder owns a question, and the answer names who gave it and who wrote it down."""

    def repo(self, node: str, status: str = "open"):
        return make_repo(files(**{"refine/pay.md": refine_for([ID], status=status) + node}))

    def test_a_stakeholder_owns_a_question(self):
        self.assertEqual(refine_errors(self.repo(OPEN)), [])

    def test_an_answer_that_was_passed_on_names_both_people(self):
        answered = OPEN.replace("owner: selin\n", "answer: 30 days\nsource: suggestion\nby: selin\nvia: ayse\n"
                                                    "no_requirement: the window stays as it is\n")
        self.assertEqual(refine_errors(self.repo(answered)), [])

    def test_via_names_a_member_and_another_person_than_by(self):
        base = OPEN.replace("owner: selin\n", "answer: 30 days\nsource: suggestion\nby: %s\nvia: %s\n"
                                                "no_requirement: the window stays as it is\n")
        self.assertEqual(refine_errors(self.repo(base % ("ayse", "selin"))),
                         ["N2: via 'selin' must be a member of team.md: the teammate who passed the answer on"])
        self.assertEqual(refine_errors(self.repo(base % ("ayse", "ayse"))),
                         ["N2: via and by are both 'ayse': via is for an answer that another person gave; delete "
                          "the via line"])
        self.assertEqual(refine_errors(self.repo(OPEN + "via: ayse\n")),
                         ["N2: via is used only with an answer: it names who passed the answer on"])

    def test_via_is_not_for_a_team_node(self):
        node = ("\n## N2 · Refund window\nquestion: For how many days?\noptions: [14 days, 30 days]\n"
                "audience: [ayse, selin]\npolicy: all\ndeadline: 2026-12-20\nvia: ayse\n")
        self.assertEqual(refine_errors(self.repo(node)), ["N2: via is not used with audience"])

    def test_the_pull_request_text_names_the_answer_that_was_passed_on(self):
        repo = self.repo("")
        git(repo, "checkout", "-b", "feat/x")
        answered = OPEN.replace("owner: selin\n", "answer: 30 days\nsource: suggestion\nby: selin\nvia: ayse\n"
                                                    "no_requirement: the window stays as it is\n")
        write(repo, "refine/pay.md", refine_for([ID], status="open") + answered)
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "an answer of selin")
        text = "\n".join(pr_lines(repo, ".", "main", load_requirements(repo, ".")[0]))
        self.assertIn("## Answers passed on\n- RF-pay#N2 · Refund window · answer of selin, passed on by ayse", text)


class QuestionsTest(unittest.TestCase):
    TEAM_NODE = ("\n## N3 · Refund fee\nquestion: Who pays the fee of a refund?\noptions: [the shop, the customer]\n"
                 "audience: [ayse, selin]\npolicy: all\ndeadline: 2026-12-20\n- ayse: the shop (source: suggestion)\n")

    def setUp(self):
        self.repo = make_repo(files(**{"refine/pay.md": refine_for([ID], status="open") + OPEN + self.TEAM_NODE,
                                       "refine/old.md": refine_for([], slug="old").replace("reqs: []", "no_requirement: none")}))
        shutil.copytree(str(TOOLS), str(self.repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))

    def test_the_questions_of_one_person_as_text_to_send(self):
        refines, _ = load_refines(self.repo, ".")
        self.assertEqual(question_lines(refines, load_team(self.repo, "."), "selin"), [
            "# Open questions for Selin Kaya", "",
            "## RF-pay#N2 · Refund window", "", "For how many days is a refund open?", "",
            "- 14 days (recommended)", "- 30 days", "- or your own answer", "", "Answer:", "",
            "## RF-pay#N3 · Refund fee", "", "Who pays the fee of a refund?", "",
            "- the shop", "- the customer", "- or your own answer", "", "Answer by: 2026-12-20", "", "Answer:", ""])
        # ayse answered the team node: nothing waits for her
        self.assertEqual(question_lines(refines, load_team(self.repo, "."), "ayse"), ["No open question for ayse."])

    def test_the_command(self):
        code, out, err = run_req(self.repo, "questions", "--owner", "selin")
        self.assertEqual(code, 0, out + err)
        self.assertIn("# Open questions for Selin Kaya", out)
        self.assertIn("## RF-pay#N3 · Refund fee", out)
        code, out, err = run_req(self.repo, "questions")
        self.assertEqual((code, out.count("# Open questions for ")), (0, 1), out + err)
        code, out, err = run_req(self.repo, "questions", "--owner", "nobody")
        self.assertEqual(code, 3)
        self.assertIn("--owner nobody: not a handle in team.md", err)

    def test_approve_is_not_for_a_stakeholder(self):
        write(self.repo, "req.config", "lang: en\nmode: solo\n")
        code, out, err = run_req(self.repo, "approve", "--base", "main", "--by", "selin")
        self.assertEqual(code, 3)
        self.assertIn("--by selin: a stakeholder of team.md answers questions and does not approve", err)


if __name__ == "__main__":
    unittest.main()
