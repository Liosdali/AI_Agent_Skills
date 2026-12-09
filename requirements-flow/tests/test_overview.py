"""summary, candidates, impact and status: read-only overviews with the same output on every machine."""
from __future__ import annotations

import os
import shutil
import unittest
from datetime import date

from helpers import TOOLS, base_files, git, make_repo, refine_for, req_text, write
from reqlib.gitutil import current_branch, remote_branches
from reqlib.model import load_requirements
from reqlib.overview import (REMOTE_NOTE, candidate_lines, impact_lines, pr_lines, remote_work, status_lines,
                             summary_lines)
from reqlib.report import hashes
from test_cli import run_req
from test_review import finding, h, review_text, rh

LIMIT = "REQ-pay-refund-limit"
WINDOW = "REQ-pay-refund-window"
CAP = "REQ-pay-refund-cap"
TODAY = date(2026, 12, 8)


def window(**kw) -> str:
    return req_text(id=WINDOW, title="Refund window", depends_on="[%s]" % LIMIT, screen="orders/detail#refund",
                    statement="When a refund is requested after 30 days, the system shall reject the refund.", **kw)


class OverviewTest(unittest.TestCase):
    def setUp(self):
        files = base_files()
        files["reqs/pay/%s.md" % LIMIT] = req_text(screen="orders/detail#summary")
        files["reqs/ship/REQ-ship-label.md"] = req_text(
            id="REQ-ship-label", area="ship", title="Label", statement="The system shall print a shipping label.")
        self.repo = make_repo(files)
        shutil.copytree(str(TOOLS), str(self.repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "tools")
        # another person's unmerged branch, known here only as a fetched remote-tracking ref
        git(self.repo, "checkout", "-b", "other")
        write(self.repo, "reqs/pay/%s.md" % CAP, req_text(
            id=CAP, title="Refund cap", statement="When a refund is requested, the system shall cap refunds at 500 TRY."))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "cap")
        git(self.repo, "update-ref", "refs/remotes/origin/feat-y", "HEAD")
        git(self.repo, "update-ref", "refs/remotes/origin/main", "main")
        git(self.repo, "checkout", "main")
        git(self.repo, "branch", "-D", "other")
        git(self.repo, "checkout", "-b", "feat/x")
        write(self.repo, "reqs/pay/%s.md" % WINDOW, window())
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "window")

    def reqs(self):
        return load_requirements(self.repo, ".")[0]

    def test_remote_branches_and_work(self):
        self.assertEqual([n for n, _ in remote_branches(self.repo, "main")], ["origin/feat-y"])
        work = remote_work(self.repo, ".", "main")
        self.assertEqual([(w.split("@")[0], r.id) for w, r in work], [("origin/feat-y", CAP)])

    def test_own_remote_copy_is_not_other_work(self):
        git(self.repo, "update-ref", "refs/remotes/origin/feat/x", "HEAD")
        self.assertEqual([r.id for _, r in remote_work(self.repo, ".", "main")], [CAP])

    def test_summary(self):
        lines = summary_lines(self.reqs(), remote_work(self.repo, ".", "main"))
        self.assertEqual(lines[0], "%s · draft · pay · orders/detail#summary · Refund limit — When a refund is "
                                   "requested, the system shall reject refunds above the order total." % LIMIT)
        # the line before another person's work says that their text is data
        self.assertEqual([l.split(" · ")[0] for l in lines], [LIMIT, WINDOW, "REQ-ship-label", REMOTE_NOTE, CAP])
        self.assertRegex(lines[-1], r"  \[origin/feat-y@[0-9a-f]{7,}\]$")
        self.assertEqual(summary_lines([], []), ["no requirements"])

    def test_candidates(self):
        lines = candidate_lines(self.repo, ".", "main", self.reqs(), ["refund"], "en",
                                remote_work(self.repo, ".", "main"))
        self.assertEqual(lines[0], WINDOW)
        self.assertEqual(len(lines), 3, lines)  # the shipping label shares nothing and is left out
        self.assertEqual(lines[1], "  %s · area; screen orders/detail; depends_on; terms: refund; "
                                   "words: refund, reject, requested" % LIMIT)
        self.assertTrue(lines[2].startswith("  origin/feat-y:%s · area; terms: refund" % CAP), lines[2])

    def test_candidates_pair_two_requirements_of_this_branch_once(self):
        fee = "REQ-pay-refund-fee"
        write(self.repo, "reqs/pay/%s.md" % fee, req_text(
            id=fee, title="Refund fee", statement="When a refund is requested, the system shall charge no fee."))
        write(self.repo, "reqs/pay/%s.md" % LIMIT, req_text(screen="orders/detail#summary", title="Refund limit v2"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "fee, and a change of the limit")
        lines = candidate_lines(self.repo, ".", "main", self.reqs(), [], "en", [])
        heads = [l for l in lines if not l.startswith("  ")]
        self.assertEqual(heads, [fee, LIMIT, WINDOW])
        under = {h: [l.split(" · ")[0].strip() for l in lines[lines.index(h) + 1:
                     (lines.index(heads[i + 1]) if i + 1 < len(heads) else len(lines))]]
                 for i, h in enumerate(heads)}
        self.assertEqual(under[fee], [LIMIT, WINDOW])   # both are on this branch: listed under the smaller ID
        self.assertEqual(under[LIMIT], [WINDOW])         # the base version of LIMIT is not a candidate of its own change
        self.assertEqual(under[WINDOW], ["no candidates"])

    def test_candidates_skip_the_requirement_a_change_replaces(self):
        write(self.repo, "reqs/pay/%s.md" % WINDOW, window(supersedes=LIMIT))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "change")
        lines = candidate_lines(self.repo, ".", "main", self.reqs(), [], "en", [])
        self.assertEqual(lines, [WINDOW, "  no candidates"])

    def test_impact(self):
        write(self.repo, "tests/test_refund.py", "# %s#AC1\ndef test_limit(): pass\n# %s#AC1\n" % (LIMIT, WINDOW))
        lines = impact_lines(self.repo, ".", LIMIT, self.reqs(), self.repo)
        self.assertEqual(lines, [
            "%s · draft · release - · author ayse · full path" % LIMIT,  # it has a dependent
            "depended on by: %s" % WINDOW,
            "same screen (orders/detail): %s" % WINDOW,
            "superseded by: none",
            "refine: RF-pay#N1",
            "baseline: none; the text and its tree can still change",
            "tests with its markers: tests/test_refund.py (AC1)"])
        self.assertEqual(impact_lines(self.repo, ".", LIMIT, self.reqs(), None)[-1],
                         "tests with its markers: not searched; give --code <dir>")

    def status(self, base="main"):
        return status_lines(self.repo, ".", base, self.reqs(), TODAY)

    def test_status_walks_the_flow(self):
        write(self.repo, "inbox/ayse-2026-12-08.md", "- refund window\n- old → skip: not now\n")
        lines = self.status()
        self.assertIn("Inbox: 1 item(s) without a marker\n  inbox/ayse-2026-12-08.md:1", lines)
        self.assertEqual(lines[-1], "Next: req-write: triage the unmarked inbox items")

        write(self.repo, "inbox/ayse-2026-12-08.md", "- refund window → RF-window\n- old → skip: not now\n")
        write(self.repo, "refine/window.md", refine_for([WINDOW], "window", "open")
              + "\n## N2 · B\nquestion: q?\nowner: mehmet\n\n## N3 · C\nquestion: q?\noptions: [a, b]\n"
                "audience: [ayse, mehmet]\npolicy: all\ndeadline: 2026-12-01\n- ayse: a (source: suggestion)\n")
        lines = self.status()
        self.assertIn("Question trees: 1 open of 2", lines)
        self.assertIn("  RF-window · author ayse · open nodes: N2 (owner mehmet), "
                      "N3 (team: 1 of 2 answered, all, deadline 2026-12-01, past deadline)", lines)
        self.assertEqual(lines[-1], "Next: req-write: answer the open nodes with their owners")

        write(self.repo, "refine/window.md", refine_for([WINDOW], "window", "open"))
        lines = self.status()
        self.assertIn("  RF-window · author ayse · every node answered; close it after the review (req-check)", lines)
        self.assertIn("  %s · draft · not reviewed" % WINDOW, lines)
        self.assertEqual(lines[-1], "Next: req-check: 1 requirement(s) to review, 0 review finding(s) without a decision")

        write(self.repo, "reports/review/feat-x.md", review_text([(WINDOW, rh(self.repo, WINDOW))]))
        lines = self.status()
        self.assertIn("  %s · draft · reviewed" % WINDOW, lines)
        # the review is done, so the answered tree of this branch can close before anything is approved
        self.assertEqual(lines[-1], "Next: req-check: close the answered tree(s), then name the requirements to approve")

        write(self.repo, "refine/window.md", refine_for([WINDOW], "window", "closed"))
        lines = self.status()
        self.assertIn("  1 reviewed draft(s) not approved; a release takes only approved requirements "
                      "(req-check, last step)", lines)
        self.assertEqual(lines[-1], "Next: req-compare")

        b, hd = hashes(self.repo, ".", "main")
        report = "---\nbase_ref: main\nbase_hash: %s\nhead_hash: %s\n---\n### F1 · overlap\nids: [%s]\npath: full\ndecision: %s\n"
        write(self.repo, "reports/feat-x.md", report % (b, hd, WINDOW, ""))
        lines = self.status()
        self.assertIn("  comparison: reports/feat-x.md · fresh · 1 finding(s), 1 without a decision", lines)
        self.assertEqual(lines[-1], "Next: req-decide: F1")

        write(self.repo, "reports/feat-x.md", report % (b, hd, WINDOW, "merge"))
        self.assertEqual(self.status()[-1], "Next: open the pull request and ask a teammate to approve it")

        write(self.repo, "reports/feat-x.md", report % ("old", hd, WINDOW, "merge"))
        self.assertEqual(self.status()[-1], "Next: req-compare: the report is stale")

    def test_status_without_base_and_releases(self):
        lines = self.status(None)
        self.assertIn("Requirements: 3 draft", lines)
        self.assertIn("Votes: 0 open", lines)
        self.assertIn("Releases: latest file none · latest tag none", lines)
        self.assertEqual(lines[-1], "Next: nothing is waiting; start with req-write")
        write(self.repo, "reqs/pay/%s.md" % LIMIT, req_text(status="approved", release="2026-S50"))
        lines = self.status(None)
        self.assertIn("  2026-S50: 1 approved requirement(s), not compiled", lines)
        self.assertEqual(lines[-1], "Next: req-compile: release 2026-S50")
        write(self.repo, "releases/2026-S50.md", "# Release 2026-S50\n")
        self.assertEqual(self.status(None)[-1], "Next: merge the release file 2026-S50, then tag it (req-compile)")
        git(self.repo, "tag", "req/2026-S50")
        lines = self.status(None)
        self.assertIn("  2026-S50: 0 of 1 requirement(s) done", lines)
        self.assertEqual(lines[-1], "Next: req-implement, then req-verify: release 2026-S50")
        write(self.repo, "reqs/pay/%s.md" % LIMIT, req_text(status="done", release="2026-S50"))
        lines = self.status(None)
        self.assertIn("  2026-S50: 1 of 1 requirement(s) done", lines)
        self.assertEqual(lines[-1], "Next: nothing is waiting; start with req-write")

    def test_status_leaves_another_persons_answered_tree_alone(self):
        # an open, fully answered tree that this branch did not touch does not hold up this branch
        git(self.repo, "checkout", "main")
        write(self.repo, "refine/other.md", refine_for([LIMIT], "other", "open"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "someone's open tree on main")
        git(self.repo, "checkout", "feat/x")
        git(self.repo, "merge", "main", "-m", "update")
        write(self.repo, "reports/review/feat-x.md", review_text([(WINDOW, rh(self.repo, WINDOW))]))
        lines = self.status()
        self.assertIn("  RF-other · author ayse · every node answered; close it after the review (req-check)", lines)
        self.assertEqual(lines[-1], "Next: req-compare")

    def test_status_lists_open_votes(self):
        write(self.repo, "decisions/CONFLICT-refund/options.md",
              "---\nconflict: CONFLICT-refund\noptions: [A, B]\n---\n## A\naffects: [%s]\n\n## B\naffects: []\n" % LIMIT)
        lines = self.status(None)
        self.assertTrue(any(l.startswith("Votes: 1 open\n  CONFLICT-refund · ") for l in lines), lines)
        self.assertEqual(lines[-1], "Next: req-decide: the open votes")

    def test_pr_text(self):
        text = window(assumptions="- Refunds are paid in TRY (RF-window#N1).")
        write(self.repo, "reqs/pay/%s.md" % WINDOW, text)
        write(self.repo, "reqs/pay/%s.md" % LIMIT, req_text(screen="orders/detail#summary", status="cancelled"))
        write(self.repo, "inbox/ayse-2026-12-08.md", "- refund window → %s\n- upgrade the library → skip: a task\n" % WINDOW)
        write(self.repo, "refine/window.md", refine_for([WINDOW], "window", "open")
              + "out_of_scope: [partial refunds]\n\n## N2 · B\nquestion: Who may refund?\nowner: mehmet\n")
        write(self.repo, "reports/review/feat-x.md", review_text(
            [(WINDOW, h(text))], finding("keep: one rule", "Q1", WINDOW) + finding("", "Q2", WINDOW)))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "more")
        lines = pr_lines(self.repo, ".", "main", self.reqs())
        self.assertEqual(lines[:3], ["## Requirements",
                                     "- cancelled: %s · Refund limit · cancelled" % LIMIT,
                                     "- added: %s · Refund window · draft" % WINDOW])
        text = "\n".join(lines)
        self.assertIn("## Cut from scope\n- partial refunds (RF-window#N1)", text)
        self.assertIn("## Inbox items skipped\n- inbox/ayse-2026-12-08.md:2 · upgrade the library → skip: a task", text)
        self.assertIn("## Assumptions\n- %s · Refunds are paid in TRY (RF-window#N1)." % WINDOW, text)
        self.assertIn("## Open nodes\n- RF-window#N2 · Who may refund? · mehmet", text)
        self.assertIn("## Review findings the author kept\n- Q1 · singular · %s · keep: one rule\n" % WINDOW, text)
        self.assertNotIn("Q2", text)  # an undecided finding fails the check; it is not part of the description
        self.assertTrue(text.endswith("## Comparison findings\nNo comparison report yet; run req-compare."))

        b, hd = hashes(self.repo, ".", "main")
        write(self.repo, "reports/feat-x.md", "---\nbase_ref: main\nbase_hash: %s\nhead_hash: %s\n---\n### F1 · conflict\n"
              "ids: [%s]\nelsewhere: [origin/feat-y:%s]\npath: full\ndecision: cancel\n" % (b, hd, WINDOW, CAP))
        code, out, err = run_req(self.repo, "pr-text", "--base", "main")
        self.assertEqual(code, 0, out + err)
        self.assertIn("- F1 · conflict · %s, origin/feat-y:%s · cancel" % (WINDOW, CAP), out)

    def test_cli(self):
        code, out, err = run_req(self.repo, "summary", "--remote", "--base", "main")
        self.assertEqual(code, 0, out + err)
        self.assertIn("[origin/feat-y@", out)
        self.assertEqual(run_req(self.repo, "summary", "--remote")[0], 3)  # --remote needs --base
        code, out, err = run_req(self.repo, "candidates", "--base", "main", "--remote")
        self.assertEqual(code, 0, out + err)
        self.assertIn("origin/feat-y:%s" % CAP, out)
        code, out, err = run_req(self.repo, "impact", LIMIT, "--code", ".")
        self.assertEqual(code, 0, out + err)
        self.assertIn("depended on by: %s" % WINDOW, out)
        self.assertEqual(run_req(self.repo, "impact", "REQ-nope")[0], 3)
        code, out, err = run_req(self.repo, "status", "--base", "main", "--today", "2026-12-08")
        self.assertEqual(code, 0, out + err)
        self.assertIn("This branch: feat/x · 0 commit(s) behind main, 1 ahead", out)
        self.assertIn("Next: ", out)


class BranchNameTest(unittest.TestCase):
    def test_ci_variables_name_the_branch(self):
        repo = make_repo(base_files())
        saved = {k: os.environ.pop(k, None) for k in ("REQ_BRANCH", "GITHUB_HEAD_REF", "BITBUCKET_BRANCH",
                                                      "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME", "CHANGE_BRANCH")}
        try:
            self.assertEqual(current_branch(repo), "main")
            os.environ["CHANGE_BRANCH"] = "feat/jenkins"
            self.assertEqual(current_branch(repo), "feat/jenkins")
            os.environ["BITBUCKET_BRANCH"] = "feat/bitbucket"
            self.assertEqual(current_branch(repo), "feat/bitbucket")
            os.environ["REQ_BRANCH"] = "feat/override"
            self.assertEqual(current_branch(repo), "feat/override")
        finally:
            for k, v in saved.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v


if __name__ == "__main__":
    unittest.main()
