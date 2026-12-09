"""2.3.0: one person finishes the flow without a teammate, and a one-line change does not take the full ceremony.
Mode solo, the risk field, the small-change lane, the decision record, the approval record, and the lists of
answers that came from a suggestion."""
from __future__ import annotations

import shutil
import unittest

from helpers import TOOLS, base_files, git, make_repo, refine_for, req_text, write
from reqlib.approval import approval_path, approval_text, check_approval, to_approve
from reqlib.build import compile_release, suggestions
from reqlib.model import config_issues, config_mode, load_requirements, load_team
from reqlib.overview import answer_stats, pr_lines
from reqlib.records import load_records
from reqlib.refine import check_refines, load_refines
from reqlib.report import check_pr, hashes
from test_cli import run_req

X = "2026-S50"
OLD, OLD_PATH = "REQ-pay-refund-limit", "reqs/pay/REQ-pay-refund-limit.md"
ID, PATH = "REQ-pay-button", "reqs/pay/REQ-pay-button.md"
BRANCH = "reqs/ayse-button"
HEAD = "# Team\n\n| handle | name | email |\n|---|---|---|\n"
ONE = HEAD + "| ayse | Ayse | ayse@x.invalid |\n"
TWO = ONE + "| mehmet | Mehmet | mehmet@x.invalid |\n"
NEED = ("## N0 · Need\nquestion: What goes wrong today, for whom, and how will you know that it works?\n"
        "answer: Users with an unpaid order do not see the grey button.\nsource: user\nby: ayse\nchildren: [N1]\n\n")
REVIEW = ("---\nbase_ref: main\nround: 1\nreviewer: subagent\n---\n## Reviewed\n- %s: %s\n\n"
          "## Findings\n\nNone.\n")
REPORT = "---\nbase_ref: main\nbase_hash: %s\nhead_hash: %s\nopen_work: none\n---\n## Compared set\n- changed: %s\n"
FINDING = "\n### F1 · conflict\nids: [%s, %s]\npath: full\ndecision: %s\n"
RECORD = ("---\ndecision: DECISION-refund-cap\ndate: 2026-12-09\noptions: [A, B]\nchosen: %s\n"
          "decided_by: [%s]\n---\n## Context\nF1: two requirements give two limits for the same refund.\n\n"
          "## A\naffects: [REQ-pay-refund-limit]\nThe order total stays the limit.\n\n"
          "## B\naffects: [REQ-pay-refund-cap]\nA fixed limit of 500.00 EUR.\n\n"
          "## Result\nA. The order total is the amount the shop received.\n")


def files(team: str, mode: str = "") -> dict:
    out = base_files()
    del out["refine/pay.md"]
    out["team.md"] = team
    out["req.config"] = "lang: en\n" + ("mode: %s\n" % mode if mode else "")
    return out


def tree(rid: str, lane: bool = False, status: str = "closed") -> str:
    return ("---\nid: RF-button\nsource: inbox/ayse-2026-12-07.md#L1\nauthor: ayse\nstatus: %s\n%s---\n"
            "## Request\nMake the Pay now button blue.\n\n" % (status, "lane: small\n" if lane else "") + NEED +
            "## N1 · Button colour\nparent: N0\nquestion: Which background colour?\n"
            'options: ["#1A73E8", "#174EA6"]\nrecommended: ["#1A73E8"]\nanswer: "#1A73E8"\n'
            "source: suggestion\nby: ayse\nreqs: [%s]\n" % rid)


def button(**kw) -> str:
    f = dict(id=ID, title="Blue Pay now button", size="XS", risk="low", refine="RF-button#N1",
             statement="While an order is unpaid, the system shall show the Pay now button with background "
                       "colour #1A73E8.",
             criterion="[AC1] Given an unpaid order, when the page is shown, then the Pay now button has "
                       "background colour #1A73E8. (test: unit)",
             rationale="Users with an unpaid order do not see the grey button.")
    f.update(kw)
    return req_text(**f)


def commit(repo, msg: str = "change", email: str = "ayse@x.invalid") -> None:
    git(repo, "add", "-A", email=email)
    git(repo, "commit", "-m", msg, email=email)


def with_tools(repo):
    shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    commit(repo, "tools")
    return repo


def reqs_of(repo):
    return load_requirements(repo, ".")[0]


def errors(out: str) -> list:
    return [l[len("error: "):] for l in out.splitlines() if l.startswith("error: ")]


def next_line(repo) -> str:
    code, out, err = run_req(repo, "status", "--base", "main", "--today", "2026-12-09")
    assert code == 0, out + err
    return out.splitlines()[-1]


def approved_branch(mode: str, team: str = ONE, lane: bool = False, release: str = X):
    """A branch that approves one reviewed and compared requirement: everything the PR check asks for in mode
    team. In mode solo only the author's approval is still missing."""
    repo = with_tools(make_repo(files(team, mode)))
    git(repo, "checkout", "-b", BRANCH)
    write(repo, PATH, button(status="approved", release=release))
    write(repo, "refine/button.md", tree(ID, lane))
    commit(repo, "requirement")
    code, out, err = run_req(repo, "review-hash", "--base", "main")
    assert code == 0 and out.startswith(ID + " "), out + err
    write(repo, "reports/review/reqs~ayse-button.md", REVIEW % (ID, out.split()[1]))
    write(repo, "reports/reqs~ayse-button.md", REPORT % (hashes(repo, ".", "main") + (ID,)))
    commit(repo, "reports")
    return repo


def conflict_branch(mode: str, team: str, decision: str):
    """main holds a baselined requirement. The branch adds a draft that conflicts with it, and a comparison
    report whose one finding takes the full path."""
    f = files(team, mode)
    f[OLD_PATH] = req_text(status="approved", release=X)
    f["refine/pay.md"] = refine_for([OLD])
    repo = with_tools(make_repo(f))
    git(repo, "tag", "req/" + X)
    git(repo, "checkout", "-b", "reqs/ayse-cap")
    cap = "REQ-pay-refund-cap"
    write(repo, "reqs/pay/%s.md" % cap, req_text(
        id=cap, title="Refund cap", refine="RF-cap#N1",
        statement="When a refund is requested, the system shall reject a refund above 500.00 EUR."))
    write(repo, "refine/cap.md", refine_for([cap], slug="cap", status="open"))
    commit(repo, "a second limit")
    write(repo, "reports/reqs~ayse-cap.md",
          REPORT % (hashes(repo, ".", "main") + (cap,)) + FINDING % (cap, OLD, decision))
    commit(repo, "report")
    return repo


class ConfigTest(unittest.TestCase):
    def test_a_repo_without_a_mode_line_is_a_team_repo(self):
        self.assertEqual(config_mode({"lang": "en"}), "team")
        self.assertEqual(config_mode({"mode": "solo"}), "solo")
        self.assertEqual(config_issues({"lang": "en"}, "."), [])

    def test_an_unknown_mode_is_an_error(self):
        repo = with_tools(make_repo(files(ONE, "duo")))
        code, out, err = run_req(repo, "check")
        self.assertEqual((code, errors(out)), (1, ["req.config: mode 'duo' must be team or solo"]), out + err)

    def test_the_template_names_the_mode_and_the_risk_field(self):
        self.assertIn("\nmode: team\n", (TOOLS.parent / "req.config").read_text(encoding="utf-8"))
        self.assertIn("\nrisk:", (TOOLS.parent / "templates" / "requirement.md").read_text(encoding="utf-8"))
        topics = [l for l in (TOOLS.parent / "risk-topics.txt").read_text(encoding="utf-8").splitlines()
                  if l.strip() and not l.startswith("#")]
        self.assertEqual(len(topics), 5, topics)


class RiskAndLaneTest(unittest.TestCase):
    def issues(self, req: str, lane: bool = True, more: dict = None):
        f = files(ONE)
        f.update({PATH: req, "refine/button.md": tree(ID, lane)})
        f.update(more or {})
        repo = make_repo(f)
        reqs, a = load_requirements(repo, ".")
        refines, b = load_refines(repo, ".")
        from reqlib.checks import check_requirements
        return [i.message for i in a + b + check_requirements(reqs, load_team(repo, "."), {}, [], "en")
                + check_refines(refines, reqs, load_team(repo, "."), repo, ".")]

    def test_risk_takes_three_values(self):
        self.assertEqual(self.issues(button(risk="urgent"), lane=False),
                         ["bad risk 'urgent' (allowed: low, normal, high)"])
        for value in ("low", "normal", "high", ""):
            self.assertEqual(self.issues(button(risk=value), lane=False), [], value)

    def test_the_lane_takes_one_small_low_risk_requirement(self):
        self.assertEqual(self.issues(button()), [])

    def test_the_lane_refuses_a_larger_or_riskier_requirement(self):
        for kw, said in (({"size": "S"}, "has size S and risk low"), ({"risk": "normal"}, "has size XS and risk normal"),
                         ({"risk": ""}, "has size XS and risk normal")):
            got = self.issues(button(**kw))
            self.assertEqual(len(got), 1, got)
            self.assertIn("lane: small takes a requirement with size XS and risk: low; %s %s" % (ID, said), got[0])
            self.assertIn("Delete 'lane: small' and ask the scope question", got[0])

    def test_the_lane_refuses_a_second_requirement(self):
        second = "REQ-pay-button-label"
        two = tree(ID, True).replace("reqs: [%s]" % ID, "reqs: [%s, %s]" % (ID, second))
        got = self.issues(button(), more={"reqs/pay/%s.md" % second: button(id=second), "refine/button.md": two})
        self.assertEqual(len(got), 1, got)
        self.assertIn("lane: small takes one requirement; this tree has 2", got[0])

    def test_a_cancelled_requirement_does_not_count(self):
        second = "REQ-pay-button-label"
        two = tree(ID, True).replace("reqs: [%s]" % ID, "reqs: [%s, %s]" % (ID, second))
        self.assertEqual(self.issues(button(), more={"reqs/pay/%s.md" % second: button(id=second, status="cancelled"),
                                                     "refine/button.md": two}), [])

    def test_only_one_lane_exists(self):
        got = self.issues(button(), more={"refine/button.md": tree(ID, True).replace("lane: small", "lane: fast")})
        self.assertEqual(got, ["lane 'fast' must be small; without the line the tree takes the full question rounds"])


class DecisionRecordTest(unittest.TestCase):
    """A full-path finding without four vote files: one record, for one person or for a team of two."""
    REC = "decisions/DECISION-refund-cap.md"
    USE = "record: DECISION-refund-cap"

    def f1(self, repo, mode, team) -> list:
        return [i.message for i in check_pr(repo, ".", "main", reqs_of(repo), None, mode, load_team(repo, "."))
                if i.message.startswith("F1")]

    def test_solo_closes_a_full_finding_with_one_file(self):
        repo = conflict_branch("solo", ONE, self.USE)
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual(errors(out), ["reports/reqs~ayse-cap.md: F1: %s not found; write the decision record "
                                       "(req-decide)" % self.REC], out + err)
        write(repo, self.REC, RECORD % ("A", "ayse"))
        self.assertIn("has uncommitted changes; commit the decision record", self.f1(repo, "solo", ONE)[0])
        commit(repo, "decide")
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual((code, errors(out)), (0, []), out + err)  # a draft needs no approval, also in mode solo
        self.assertEqual(sorted(p.name for p in (repo / "decisions").iterdir()), ["DECISION-refund-cap.md"])

    def test_solo_is_told_which_decision_a_full_finding_takes(self):
        repo = conflict_branch("solo", ONE, "merge")
        self.assertEqual(self.f1(repo, "solo", ONE), ["F1: full-path finding needs 'record: DECISION-<slug>'"])

    def test_the_person_names_the_option(self):
        repo = conflict_branch("solo", ONE, self.USE)
        write(repo, self.REC, (RECORD % ("", "ayse")).replace("## Result\nA. The order total is the amount the "
                                                               "shop received.\n", "## Result\n"))
        commit(repo, "empty record")
        (msg,) = self.f1(repo, "solo", ONE)
        self.assertIn("chosen: must be one of the options (A, B); the person who decides names it", msg)
        self.assertIn("section '## Result' is missing or empty", msg)

    def test_decided_by_is_a_member(self):
        repo = conflict_branch("solo", ONE, self.USE)
        write(repo, self.REC, RECORD % ("A", "claude"))
        commit(repo, "decide")
        self.assertIn("decided_by: claude not in team.md", self.f1(repo, "solo", ONE)[0])

    def test_a_team_of_three_votes(self):
        team = base_files()["team.md"]
        repo = conflict_branch("team", team, self.USE)
        write(repo, self.REC, RECORD % ("A", "ayse"))
        commit(repo, "decide")
        self.assertEqual(self.f1(repo, "team", team), [
            "F1: a decision record is for mode solo or a team of two; team.md lists 3 members, so this finding "
            "needs a vote (vote: CONFLICT-<slug>). The one exception is a vote that ended without a winner: its "
            "facilitator settles it with a record that has 'after: CONFLICT-<slug>'"])
        repo = conflict_branch("team", team, "merge")
        self.assertEqual(self.f1(repo, "team", team), ["F1: full-path finding needs 'vote: CONFLICT-<slug>'"])

    def test_a_team_of_two_decides_together(self):
        repo = conflict_branch("team", TWO, self.USE)
        write(repo, self.REC, RECORD % ("A", "ayse"))
        commit(repo, "ayse decides")
        self.assertIn("decided_by: in a team of two both decide (ayse, mehmet)", self.f1(repo, "team", TWO)[0])
        write(repo, self.REC, RECORD % ("A", "ayse, mehmet"))
        commit(repo, "ayse names both")
        self.assertIn("no commit of this file carries the team.md email of mehmet", self.f1(repo, "team", TWO)[0])
        write(repo, self.REC, (RECORD % ("A", "ayse, mehmet")) + "Mehmet: agreed, the cap goes into a later release.\n")
        commit(repo, "mehmet agrees", email="mehmet@x.invalid")
        self.assertEqual(self.f1(repo, "team", TWO), [])
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual((code, errors(out)), (0, []), out + err)

    def test_a_team_of_two_may_also_vote(self):
        repo = conflict_branch("team", TWO, "merge")
        self.assertEqual(self.f1(repo, "team", TWO),
                         ["F1: full-path finding needs 'vote: CONFLICT-<slug>' or 'record: DECISION-<slug>'"])

    def test_the_release_file_names_the_record(self):
        repo = conflict_branch("solo", ONE, self.USE)
        write(repo, self.REC, RECORD % ("A", "ayse"))
        recs = load_records(repo, ".")
        self.assertEqual(recs, [{"name": "DECISION-refund-cap", "chosen": "A", "decided_by": ["ayse"],
                                 "affects": [OLD], "after": ""}])
        text = compile_release(reqs_of(repo), [], X, "h", load_refines(repo, ".")[0], recs)
        self.assertIn("## Decisions\n\n- DECISION-refund-cap · chosen A · decided by ayse\n", text)


class ApprovalTest(unittest.TestCase):
    """Mode solo: the author's approval record stands where a teammate's approval stands in a team."""
    REL = "reports/approval/reqs~ayse-button.md"

    def test_team_mode_asks_for_a_teammate_and_for_no_record(self):
        repo = approved_branch("team", base_files()["team.md"])
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual((code, errors(out)), (0, []), out + err)
        self.assertEqual(next_line(repo), "Next: open the pull request and ask a teammate to approve it")
        code, out, err = run_req(repo, "approve", "--base", "main", "--by", "ayse")
        self.assertEqual(code, 3, out + err)
        self.assertIn("approve is for mode: solo", err)
        self.assertNotIn("## Approval", "\n".join(pr_lines(repo, ".", "main", reqs_of(repo))))

    def test_solo_from_approval_to_merge_without_a_teammate(self):
        repo = approved_branch("solo")
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual(code, 1, out + err)
        (only,) = errors(out)
        self.assertTrue(only.startswith(self.REL + ": mode solo: this branch approves 1 requirement(s) and has no "
                                        "approval record."), only)
        self.assertEqual(next_line(repo), "Next: req-decide: read the pull-request text and record your approval")
        text = "\n".join(run_req(repo, "pr-text", "--base", "main")[1].splitlines())
        self.assertIn("## Approval\nMode solo: nobody else approves this pull request. The author approves: " + ID, text)

        code, out, err = run_req(repo, "approve", "--base", "main", "--by", "ayse", "--today", "2026-12-09")
        self.assertEqual(code, 0, out + err)
        self.assertIn("wrote %s: %s" % (self.REL, ID), out)
        self.assertEqual(approval_path(repo, "."), self.REL)
        record = (repo / self.REL).read_text(encoding="utf-8")
        self.assertTrue(record.startswith("---\napproved_by: ayse\ndate: 2026-12-09\nbase_ref: main\n---\n"), record)
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual(errors(out), [self.REL + ": the approval record has uncommitted changes; commit it"])
        commit(repo, "approve")
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual((code, errors(out)), (0, []), out + err)
        status = "\n".join(run_req(repo, "status", "--base", "main")[1].splitlines())
        self.assertIn("  approval: recorded\n", status)
        self.assertNotIn("teammate", status)
        self.assertEqual(status.splitlines()[-1], "Next: merge the branch into main: your approval is recorded")

    def test_an_approval_goes_stale_with_the_text(self):
        repo = approved_branch("solo")
        team = load_team(repo, ".")
        rows = to_approve(repo, ".", "main", reqs_of(repo))
        self.assertEqual([r.id for r, _ in rows], [ID])
        from datetime import date
        write(repo, self.REL, approval_text(BRANCH, "main", "ayse", date(2026, 12, 9), rows))
        commit(repo, "approve")
        self.assertEqual(check_approval(repo, ".", "main", reqs_of(repo), team), [])
        write(repo, PATH, button(status="approved", release=X, title="Blue button"))
        commit(repo, "new title")
        (issue,) = check_approval(repo, ".", "main", reqs_of(repo), team)
        self.assertIn("the approval of %s is stale: its text changed after the approval" % ID, issue.message)

    def test_a_release_or_a_review_by_does_not_make_it_stale(self):
        repo = approved_branch("solo")
        run_req(repo, "approve", "--base", "main", "--by", "ayse")
        commit(repo, "approve")
        write(repo, PATH, button(status="approved", release="2026-S51", review_by="2026-S52"))
        commit(repo, "another release")
        self.assertEqual(check_approval(repo, ".", "main", reqs_of(repo), load_team(repo, ".")), [])

    def test_approve_refuses_a_branch_that_fails_the_check(self):
        repo = approved_branch("solo")
        (repo / "reports/review/reqs~ayse-button.md").unlink()
        commit(repo, "no review")
        code, out, err = run_req(repo, "approve", "--base", "main", "--by", "ayse")
        self.assertEqual(code, 1, out + err)
        self.assertIn("Not approved: the check has 1 error(s)", out)
        self.assertFalse((repo / self.REL).exists())

    def test_approve_takes_a_handle_of_the_team(self):
        repo = approved_branch("solo")
        code, out, err = run_req(repo, "approve", "--base", "main", "--by", "claude")
        self.assertEqual(code, 3, out + err)
        self.assertIn("--by claude: not a handle in team.md", err)

    def test_a_branch_of_drafts_needs_no_approval(self):
        repo = with_tools(make_repo(files(ONE, "solo")))
        git(repo, "checkout", "-b", BRANCH)
        write(repo, PATH, button())
        write(repo, "refine/button.md", tree(ID))  # reviewed and closed; the author approves it on a later branch
        commit(repo, "draft")
        write(repo, "reports/review/reqs~ayse-button.md",
              REVIEW % (ID, run_req(repo, "review-hash", "--base", "main")[1].split()[1]))
        write(repo, "reports/reqs~ayse-button.md", REPORT % (hashes(repo, ".", "main") + (ID,)))
        commit(repo, "reports")
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual((code, errors(out)), (0, []), out + err)
        self.assertEqual(run_req(repo, "approve", "--base", "main", "--by", "ayse")[1].strip(),
                         "nothing to approve: this branch approves no requirement")
        self.assertEqual(next_line(repo), "Next: merge the branch into main")


class LaneFlowTest(unittest.TestCase):
    """The small-change lane ends in one pull request: the release file is compiled on the same branch."""

    def test_a_release_of_its_own_is_compiled_on_the_branch(self):
        repo = approved_branch("team", base_files()["team.md"], lane=True, release="2026-S50.1")
        self.assertEqual(next_line(repo), "Next: req-compile on this branch: release 2026-S50.1 (small-change "
                                          "lane), then the pull request")
        code, out, err = run_req(repo, "compile", "--release", "2026-S50.1")
        self.assertEqual(code, 0, out + err)
        commit(repo, "release file")
        self.assertEqual(next_line(repo), "Next: open the pull request and ask a teammate to approve it")
        release = (repo / "releases/2026-S50.1.md").read_text(encoding="utf-8")
        self.assertIn("## Taken from suggestions\n\n- RF-button#N1 · Button colour · #1A73E8\n", release)
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual((code, errors(out)), (0, []), out + err)
        self.assertEqual(run_req(repo, "compile", "--check")[0], 0)

    def test_a_shared_release_is_compiled_later(self):
        f = files(base_files()["team.md"], "team")
        f[OLD_PATH] = req_text(status="approved", release=X)
        f["refine/pay.md"] = refine_for([OLD])
        repo = with_tools(make_repo(f))
        git(repo, "checkout", "-b", BRANCH)
        write(repo, PATH, button(status="approved", release=X))
        write(repo, "refine/button.md", tree(ID, True))
        commit(repo, "requirement")
        write(repo, "reports/review/reqs~ayse-button.md",
              REVIEW % (ID, run_req(repo, "review-hash", "--base", "main")[1].split()[1]))
        write(repo, "reports/reqs~ayse-button.md", REPORT % (hashes(repo, ".", "main") + (ID,)))
        commit(repo, "reports")
        self.assertEqual(next_line(repo), "Next: open the pull request and ask a teammate to approve it")

    def test_the_pull_request_text_names_the_lane_and_the_suggestions(self):
        repo = approved_branch("team", base_files()["team.md"], lane=True)
        text = "\n".join(pr_lines(repo, ".", "main", reqs_of(repo)))
        self.assertIn("## Small-change lane\n- RF-button · %s · one question round, no scope question" % ID, text)
        self.assertIn("## Taken from suggestions\n- RF-button#N1 · Button colour · #1A73E8 → %s" % ID, text)


class SuggestionShareTest(unittest.TestCase):
    def test_status_counts_where_the_answers_came_from(self):
        repo = approved_branch("team", base_files()["team.md"])
        refines = load_refines(repo, ".")[0]
        self.assertEqual(answer_stats(refines), {"user": 1, "suggestion": 1, "assumption": 0, "recommended": 1,
                                                 "taken": 1})
        self.assertIn("Answers: 2 · 1 in the person's words, 1 from a suggestion, 0 assumed · recommended "
                      "option taken in 1 of 1", run_req(repo, "status")[1].splitlines())

    def test_an_answer_in_the_person_s_words_is_not_a_taken_recommendation(self):
        own = tree(ID).replace('answer: "#1A73E8"\nsource: suggestion', 'answer: "#0B57D0"\nsource: user')
        repo = make_repo({**files(ONE), PATH: button(), "refine/button.md": own})
        refines = load_refines(repo, ".")[0]
        self.assertEqual(answer_stats(refines)["taken"], 0)
        self.assertEqual(suggestions(reqs_of(repo), refines), [])

    def test_no_tree_no_share(self):
        repo = with_tools(make_repo(files(ONE)))
        self.assertIn("Answers: none yet", run_req(repo, "status")[1].splitlines())


if __name__ == "__main__":
    unittest.main()
