"""The quality-review gate: an approved requirement needs a review of its current text, with every finding decided."""
from __future__ import annotations

import shutil
import unittest

from helpers import TOOLS, base_files, git, make_repo, refine_for, req_text, write
from reqlib.model import ParseError, load_requirements, parse_frontmatter, parse_sections
from reqlib.review import check_review, content_hash, parse_review, review_hash, to_review
from test_cli import run_req

ID = "REQ-pay-refund-limit"
PATH = "reqs/pay/%s.md" % ID
APPROVED = {"status": "approved", "release": "2026-S50"}


def h(text: str) -> str:
    fm, body = parse_frontmatter(text)
    return content_hash(fm, parse_sections(body))


def rh(repo, rid: str) -> str:
    """The hash a review of this requirement must name: its text and the texts it depends on."""
    by_id = {r.id: r for r in load_requirements(repo, ".")[0]}
    return review_hash(by_id[rid], by_id)


def review_text(entries, findings: str = "None.\n") -> str:
    return ("---\nbase_ref: main\nround: 1\nreviewer: subagent\n---\n## Reviewed\n"
            + "".join("- %s: %s\n" % e for e in entries) + "\n## Findings\n\n" + findings)


def finding(decision: str = "", qid: str = "Q1", rid: str = ID) -> str:
    return ('### %s · singular · fix\nid: %s\nquote: "reject refunds above the order total"\n'
            "The statement holds two behaviours.\ndecision: %s\n\n" % (qid, rid, decision))


class ReviewParse(unittest.TestCase):
    def test_hash_ignores_status_release_review_by_and_empty_sections(self):
        base = h(req_text())
        self.assertRegex(base, r"^[0-9a-f]{12}$")
        self.assertEqual(h(req_text(review_by="2026-S51", **APPROVED)), base)
        self.assertEqual(h(req_text(rationale="")), base)  # an empty section is not content
        for changed in (req_text(title="Other"), req_text(statement="The system shall refund."),
                        req_text(rationale="Why."), req_text(size="XS")):
            self.assertNotEqual(h(changed), base)

    def test_parse_review(self):
        text = review_text([(ID, "0123456789ab")], finding() + finding("keep: the limit is one rule", "Q2")
                           + "## Warnings\n- %s · vague word 'fast' · invalid: it is a product name\ndecision: x\n" % ID)
        r = parse_review(text)
        self.assertEqual(r.entries, {ID: "0123456789ab"})
        self.assertEqual([(f.qid, f.criterion, f.kind, f.rid, f.decision) for f in r.findings],
                         [("Q1", "singular", "fix", ID, ""), ("Q2", "singular", "fix", ID, "keep: the limit is one rule")])

    def test_parse_review_strict(self):
        for bad in (review_text([(ID, "short")]),
                    review_text([(ID, "0123456789ab")], "### Q1 · pretty · fix\nid: %s\ndecision:\n" % ID),
                    review_text([(ID, "0123456789ab")], "### Q1 · singular · maybe\nid: %s\ndecision:\n" % ID),
                    review_text([(ID, "0123456789ab")], "### Q1 · singular · fix\ndecision:\n")):
            with self.assertRaises(ParseError, msg=bad):
                parse_review(bad)


class ReviewGate(unittest.TestCase):
    def setUp(self):
        files = base_files()
        files[PATH] = req_text()  # a draft on main
        self.repo = make_repo(files)
        git(self.repo, "checkout", "-b", "feat/x")

    def commit(self, files):
        for k, v in files.items():
            write(self.repo, k, v)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "c")

    def gate(self):
        reqs, _ = load_requirements(self.repo, ".")
        return [i.message for i in check_review(self.repo, ".", "main", reqs)]

    def ids(self):
        reqs, _ = load_requirements(self.repo, ".")
        return [r.id for r, _ in to_review(self.repo, ".", "main", reqs)]

    def test_drafts_are_listed_but_not_gated(self):
        self.commit({"reqs/pay/REQ-pay-new.md": req_text(id="REQ-pay-new")})
        self.assertEqual(self.ids(), ["REQ-pay-new"])
        self.assertEqual(self.gate(), [])

    def test_uncommitted_and_untracked_files_are_listed(self):
        write(self.repo, "reqs/pay/REQ-pay-new.md", req_text(id="REQ-pay-new"))  # untracked
        write(self.repo, PATH, req_text(title="Other"))  # changed, not committed
        self.assertEqual(sorted(self.ids()), ["REQ-pay-new", ID])

    def test_becoming_approved_needs_a_review(self):
        self.commit({PATH: req_text(**APPROVED)})  # same text, now approved
        self.assertEqual(self.ids(), [ID])
        m = self.gate()
        self.assertEqual(len(m), 1, m)
        self.assertIn("status approved needs a review; no report in reports/review lists %s" % ID, m[0])

    def test_fresh_review_passes_and_a_text_change_makes_it_stale(self):
        text = req_text(**APPROVED)
        self.commit({PATH: text, "reports/review/feat-x.md": review_text([(ID, h(text))])})
        self.assertEqual(self.gate(), [])
        self.commit({PATH: req_text(review_by="2026-S51", **APPROVED)})  # not reviewed content
        self.assertEqual(self.gate(), [])
        self.commit({PATH: req_text(title="Other", **APPROVED)})
        self.assertTrue(any("review of %s is stale" % ID in x for x in self.gate()), self.gate())

    def test_every_finding_needs_a_decision(self):
        text = req_text(**APPROVED)
        entry = [(ID, h(text))]
        self.commit({PATH: text, "reports/review/feat-x.md": review_text(entry, finding())})
        self.assertTrue(any("Q1 (singular) on %s has no decision" % ID in x for x in self.gate()), self.gate())
        self.commit({"reports/review/feat-x.md": review_text(entry, finding("fixed"))})
        self.assertTrue(any("invalid decision 'fixed'" in x for x in self.gate()), self.gate())
        self.commit({"reports/review/feat-x.md": review_text(entry, finding("keep: one rule, agreed with mehmet"))})
        self.assertEqual(self.gate(), [])
        # a finding on another requirement does not block this one
        self.commit({"reports/review/feat-x.md": review_text(entry, finding(rid="REQ-pay-other"))})
        self.assertEqual(self.gate(), [])

    def test_a_review_from_an_earlier_branch_counts(self):
        text = req_text(**APPROVED)
        self.commit({"reports/review/feat-old.md": review_text([(ID, h(text))], finding()),
                     "reports/review/feat-x.md": review_text([(ID, h(text))]), PATH: text})
        self.assertEqual(self.gate(), [])  # one report with every finding decided is enough

    def test_approved_on_the_base_needs_no_new_review(self):
        git(self.repo, "checkout", "main")
        self.commit({PATH: req_text(**APPROVED)})
        git(self.repo, "checkout", "-b", "feat/done")
        self.commit({PATH: req_text(status="done", release="2026-S50")})
        self.assertEqual(self.ids(), [])
        self.assertEqual(self.gate(), [])
        self.commit({PATH: req_text(status="done", release="2026-S50", title="Other")})
        self.assertEqual(len(self.gate()), 1)

    def test_cancelled_and_superseded_are_skipped(self):
        self.commit({PATH: req_text(status="superseded", title="Other")})
        self.assertEqual((self.ids(), self.gate()), ([], []))

    def test_unreadable_report_is_an_error(self):
        self.commit({PATH: req_text(**APPROVED), "reports/review/feat-x.md": "no frontmatter\n"})
        m = self.gate()
        self.assertTrue(any("missing opening --- fence" in x for x in m), m)

    def test_missing_base_is_left_to_the_pr_check(self):
        reqs, _ = load_requirements(self.repo, ".")
        self.assertEqual(check_review(self.repo, ".", "origin/nope", reqs), [])


class ReviewCli(unittest.TestCase):
    def test_review_hash_and_check_base(self):
        files = base_files()
        files[PATH] = req_text()
        repo = make_repo(files)
        shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "tools")
        git(repo, "checkout", "-b", "feat/x")
        text = req_text(**APPROVED)
        write(repo, PATH, text)
        write(repo, "refine/pay.md", refine_for([ID]))
        code, out, err = run_req(repo, "review-hash", "--base", "main")
        self.assertEqual((code, out.strip()), (0, "%s %s" % (ID, h(text))), err)
        code, out, _ = run_req(repo, "review-hash", ID)
        self.assertEqual((code, out.strip()), (0, "%s %s" % (ID, h(text))))
        self.assertEqual(run_req(repo, "review-hash", "REQ-nope")[0], 3)
        self.assertEqual(run_req(repo, "review-hash")[0], 3)
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "approve")
        code, out, _ = run_req(repo, "check", "--base", "main")
        self.assertEqual(code, 1, out)
        self.assertIn("error: %s: status approved needs a review" % PATH, out)
        code, out, _ = run_req(repo, "check")  # the plain check does not know the base
        self.assertEqual(code, 0, out)
        git(repo, "checkout", "main")
        code, out, _ = run_req(repo, "review-hash", "--base", "main")
        self.assertEqual((code, out.strip()), (0, "nothing to review"))


if __name__ == "__main__":
    unittest.main()
