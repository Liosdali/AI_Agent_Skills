"""Rules that the documents stated and the scripts did not apply before 2.2.2: opening a closed tree again, the
need node, the status life cycle, the verify record behind 'done' and a comparison that looked at no other branch."""
from __future__ import annotations

import shutil
import unittest

from helpers import TOOLS, base_files, git, make_repo, refine_for, req_text, write
from reqlib.baseline import check_refine_baseline
from reqlib.model import load_requirements, load_team
from reqlib.overview import impact_lines
from reqlib.refine import check_refines, load_refines
from reqlib.report import aligned_ids, check_pr, hashes, status_issues, verify_path
from test_cli import run_req

ID = "REQ-pay-refund-limit"
PATH = "reqs/pay/%s.md" % ID
X = "2026-S50"
APPROVED = {"status": "approved", "release": X}
NEED_TREE = (
    "---\nid: RF-pay\nsource: inbox/ayse-2026-12-07.md#L1\nauthor: ayse\nstatus: closed\n---\n"
    "## Request\nRefunds need a limit.\n\n"
    "## N0 · Need\nquestion: What goes wrong today, for whom, and how will you know that it works?\n"
    "%sanswer: Support refunds more than the order total by mistake.\nsource: user\nby: ayse\nchildren: [N1]\n\n"
    "## N1 · Refund limit\nparent: N0\nquestion: What limits a refund?\nanswer: the order total\n"
    "source: user\nby: ayse\nreqs: [%s]\n"
)


def said(issues, text: str) -> bool:
    return any(text in i.message for i in issues)


def commit(repo, msg: str = "change") -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-m", msg)


def reqs_of(repo):
    return load_requirements(repo, ".")[0]


def refine_issues(repo):
    reqs, a = load_requirements(repo, ".")
    refines, b = load_refines(repo, ".")
    return a + b + check_refines(refines, reqs, load_team(repo, "."), repo, ".")


def frozen_tree_issues(repo):
    return check_refine_baseline(repo, ".", load_refines(repo, ".")[0])


class ClosedTreeTest(unittest.TestCase):
    """One rule: a closed tree is opened again only until a requirement of it is in a baseline."""

    def repo(self, **kw):
        return make_repo({**base_files(), PATH: req_text(**kw)})

    def test_before_a_baseline_the_script_lets_a_closed_tree_change(self):
        repo = self.repo(**APPROVED)
        text = (repo / "refine/pay.md").read_text(encoding="utf-8")
        write(repo, "refine/pay.md", text.replace("What limits", "What caps"))
        commit(repo)
        self.assertEqual(refine_issues(repo), [])
        self.assertEqual(frozen_tree_issues(repo), [])

    def test_an_open_tree_needs_draft_requirements(self):
        repo = self.repo(**APPROVED)
        write(repo, "refine/pay.md", refine_for([ID], status="open"))
        issues = refine_issues(repo)
        self.assertTrue(said(issues, "status approved needs RF-pay to be closed; while the tree is open again, "
                                     "the requirement is draft"), issues)
        write(repo, PATH, req_text(status="draft", release=X))
        self.assertEqual(refine_issues(repo), [])

    def test_after_the_baseline_the_tree_stays_as_it_is(self):
        repo = self.repo(**APPROVED)
        git(repo, "tag", "req/" + X)
        write(repo, "refine/pay.md", refine_for([ID], status="open"))
        issues = frozen_tree_issues(repo)
        self.assertEqual(len(issues), 1, issues)
        self.assertIn("a tree is opened again only before the baseline", issues[0].message)

    def test_a_baselined_requirement_does_not_go_back_to_draft(self):
        repo = self.repo(**APPROVED)
        git(repo, "tag", "req/" + X)
        git(repo, "checkout", "-b", "reqs/ayse-reopen")
        write(repo, PATH, req_text(status="draft", release=X))
        commit(repo)
        issues = status_issues(repo, ".", "main", reqs_of(repo))
        self.assertEqual([i.where for i in issues], [PATH])
        self.assertIn("is in baseline req/%s: it does not go back to draft" % X, issues[0].message)

    def test_impact_says_whether_the_text_is_frozen(self):
        repo = self.repo(**APPROVED)
        self.assertIn("baseline: none; the text and its tree can still change",
                      impact_lines(repo, ".", ID, reqs_of(repo), None))
        git(repo, "tag", "req/" + X)
        self.assertIn("baseline: in req/%s; the text and its tree are frozen, a change needs supersedes" % X,
                      impact_lines(repo, ".", ID, reqs_of(repo), None))


class NeedNodeTest(unittest.TestCase):
    def issues(self, tree: str):
        return refine_issues(make_repo({**base_files(), PATH: req_text(), "refine/pay.md": tree}))

    def test_a_tree_with_the_need_node_passes(self):
        self.assertEqual(self.issues(NEED_TREE % ("", ID)), [])

    def test_a_tree_without_it_still_passes(self):
        self.assertEqual(self.issues(refine_for([ID])), [])

    def test_the_need_node_is_the_root(self):
        self.assertTrue(said(self.issues(NEED_TREE % ("parent: N1\n", ID)), "N0 is the need node, the root"))

    def test_the_need_node_takes_no_recommendation(self):
        issues = self.issues(NEED_TREE % ("options: [a, b]\nrecommended: [a]\n", ID))
        self.assertTrue(said(issues, "a need question takes no recommended"), issues)


class StatusTest(unittest.TestCase):
    """What the branch does to 'status', read against the base."""

    def branch(self, before, after, report=None):
        files = dict(base_files())
        if before is not None:
            files[PATH] = req_text(**before)
        else:
            files["refine/pay.md"] = refine_for([])
        repo = make_repo(files)
        git(repo, "checkout", "-b", "reqs/ayse-x")
        if before is None:
            write(repo, "refine/pay.md", refine_for([ID]))
        write(repo, PATH, req_text(**after))
        if report is not None:
            write(repo, verify_path(".", X), report)
        commit(repo)
        return repo

    def issues(self, before, after, report=None):
        repo = self.branch(before, after, report)
        return status_issues(repo, ".", "main", reqs_of(repo))

    def test_work_starts_on_an_approved_requirement(self):
        for before, word in (({"status": "draft"}, "draft"), (None, "not there"),
                             ({"status": "cancelled"}, "cancelled")):
            for status in ("in-progress", "done"):
                issues = self.issues(before, {"status": status, "release": X})
                self.assertTrue(said(issues, "status %s, but the requirement is %s on the base" % (status, word)),
                                (before, status, issues))

    def test_started_work_does_not_go_back_to_draft(self):
        for status in ("in-progress", "done"):
            issues = self.issues({"status": status, "release": X}, {"status": "draft", "release": X})
            self.assertTrue(said(issues, "the requirement was %s: it does not go back to draft" % status), issues)

    def test_the_other_changes_pass(self):
        ok = (({"status": "draft"}, APPROVED), (APPROVED, {"status": "draft", "release": X}),
              (APPROVED, {"status": "in-progress", "release": X}), (APPROVED, {"status": "cancelled", "release": X}),
              ({"status": "superseded", "release": X}, APPROVED), ({"status": "cancelled"}, APPROVED),
              (None, APPROVED), (None, {"status": "draft"}))
        for before, after in ok:
            self.assertEqual(self.issues(before, after), [], (before, after))

    def test_done_needs_a_verify_record(self):
        done = {"status": "done", "release": X}
        issues = self.issues(APPROVED, done)
        self.assertEqual([i.message for i in issues],
                         ["status done needs a verify record: reports/verify/%s.md not found; req-verify "
                          "writes it" % X])
        other = "# Verify %s\n\n## Aligned\n\n- REQ-pay-other · T · code: a.py:1\n" % X
        issues = self.issues(APPROVED, done, other)
        self.assertEqual([i.message for i in issues],
                         ["status done needs a verify record: reports/verify/%s.md does not list %s under "
                          "'## Aligned'" % (X, ID)])
        drift = "# Verify %s\n\n## Drift\n\n### %s · T\n\n## Aligned\n\nNone\n" % (X, ID)
        self.assertTrue(said(self.issues(APPROVED, done, drift), "does not list"))
        good = "# Verify %s\n\n## Aligned\n\n- %s · Refund limit · code: pay.py:3\n\n## Manual checks\n\nNone\n" % (X, ID)
        self.assertEqual(self.issues({"status": "in-progress", "release": X}, done, good), [])

    def test_a_status_that_did_not_change_is_not_judged(self):
        # 'done' from before this rule, with no report file: another edit of the file must not fail on it
        self.assertEqual(self.issues({"status": "done", "release": X},
                                     {"status": "done", "release": X, "review_by": "2026-S51"}), [])

    def test_aligned_ids_reads_only_its_section(self):
        text = ("## Gaps\n\n- REQ-pay-gap#AC1: missing\n\n## Aligned\n\n- REQ-pay-a · T\n- REQ-pay-ab\n"
                "not a line\n\n## Manual checks\n\n- REQ-pay-c#AC2 · x\n")
        self.assertEqual(aligned_ids(text), {"REQ-pay-a", "REQ-pay-ab"})

    def test_the_pr_check_applies_it_to_a_status_only_change(self):
        repo = self.branch(APPROVED, {"status": "done", "release": X})
        issues = check_pr(repo, ".", "main", reqs_of(repo))
        self.assertTrue(said(issues, "status done needs a verify record"), issues)
        self.assertFalse(said(issues, "comparison report missing"), issues)  # a status needs no comparison

    def test_cli(self):
        repo = self.branch(APPROVED, {"status": "done", "release": X})
        shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual(code, 1, out + err)
        self.assertIn("error: %s: status done needs a verify record" % PATH, out)
        write(repo, verify_path(".", X), "## Aligned\n\n- %s · Refund limit\n" % ID)
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertNotIn("verify record", out + err)


class OpenWorkTest(unittest.TestCase):
    def issues(self, open_work: str):
        repo = make_repo(base_files())
        git(repo, "checkout", "-b", "feat-x")
        write(repo, "refine/pay.md", refine_for([ID]))
        write(repo, PATH, req_text())
        commit(repo)
        write(repo, "reports/feat-x.md", "---\nbase_ref: main\nbase_hash: %s\nhead_hash: %s\nopen_work: %s\n---\n"
              "# Comparison\n" % (hashes(repo, ".", "main") + (open_work,)))
        return check_pr(repo, ".", "main", reqs_of(repo))

    def test_a_comparison_that_saw_no_other_branch_warns(self):
        issues = self.issues("not checked")
        self.assertEqual([(i.level, i.where) for i in issues], [("warning", "reports/feat-x.md")])
        self.assertIn("other people's unmerged branches were not compared", issues[0].message)

    def test_a_comparison_that_looked_does_not(self):
        self.assertEqual(self.issues("none"), [])
        self.assertEqual(self.issues("[origin/feat-y]"), [])


if __name__ == "__main__":
    unittest.main()
