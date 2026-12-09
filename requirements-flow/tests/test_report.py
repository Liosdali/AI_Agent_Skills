from __future__ import annotations

import unittest

from helpers import base_files, git, make_repo, req_text, write
from reqlib.model import ParseError, Requirement, load_requirements
from reqlib.report import check_pr, finding_path, hashes, parse_report, report_name, set_hash

REPORT_TWO_FINDINGS = """---
base_ref: main
base_hash: aaa
head_hash: bbb
open_prs: none
---
# Comparison

### F1 · overlap
ids: [REQ-pay-a, REQ-pay-c]
path: light
decision: merge

### F2 · conflict
ids: [REQ-pay-d]
path: full
decision: vote: CONFLICT-refund
"""


def report_text(base_hash, head_hash, findings=""):
    return "---\nbase_ref: main\nbase_hash: %s\nhead_hash: %s\nopen_prs: none\n---\n%s" % (
        base_hash, head_hash, findings)


def finding(ids, path, decision, fid="F1", kind="overlap"):
    return "### %s · %s\nids: [%s]\npath: %s\ndecision: %s\n" % (fid, kind, ", ".join(ids), path, decision)


def req(id_, **kw):
    return req_text(id=id_, **kw)


class PureTests(unittest.TestCase):
    def test_hash_ignores_crlf_and_order(self):
        self.assertEqual(set_hash({"b": b"x\r\n", "a": b"y\n"}), set_hash({"a": b"y\n", "b": b"x\n"}))

    def test_hash_changes_with_path(self):
        self.assertNotEqual(set_hash({"a": b"x"}), set_hash({"b": b"x"}))

    def test_report_name(self):
        self.assertEqual(report_name("feat/pay-refund"), "feat-pay-refund.md")

    def test_parse_report_findings(self):
        r = parse_report(REPORT_TWO_FINDINGS)
        self.assertEqual([(f.fid, f.kind, f.decision) for f in r.findings],
                         [("F1", "overlap", "merge"), ("F2", "conflict", "vote: CONFLICT-refund")])
        self.assertEqual(r.findings[0].ids, ["REQ-pay-a", "REQ-pay-c"])
        self.assertEqual((r.base_ref, r.base_hash, r.head_hash), ("main", "aaa", "bbb"))
        self.assertEqual(r.findings[0].elsewhere, [])
        r = parse_report(report_text("a", "b", "### F1 · term\nids: [REQ-pay-a]\n"
                                               "elsewhere: [origin/feat-y:REQ-pay-b]\npath: light\ndecision:\n"))
        self.assertEqual((r.findings[0].kind, r.findings[0].elsewhere), ("term", ["origin/feat-y:REQ-pay-b"]))

    def test_parse_report_strict(self):
        for bad in ("### F1 - conflict\nids: [REQ-pay-a]\npath: light\ndecision:\n",
                    "### F1 · conflict\nids:\npath: light\ndecision:\n",
                    "### F1 · conflict\nids: []\npath: light\ndecision:\n",
                    "### F1 · conflict\nids: REQ-pay-a, REQ-pay-b\npath: light\ndecision:\n",
                    "### F1 · conflict\npath: light\ndecision:\n"):
            with self.assertRaises(ParseError, msg=bad):
                parse_report(report_text("a", "b", bad))

    def test_finding_path(self):
        reqs = [Requirement("a", {"id": "REQ-pay-a", "status": "draft"}),
                Requirement("b", {"id": "REQ-pay-b", "status": "draft", "depends_on": ["REQ-pay-a"]}),
                Requirement("c", {"id": "REQ-pay-c", "status": "draft"}),
                Requirement("e", {"id": "REQ-pay-e", "status": "in-progress"})]
        self.assertEqual(finding_path(["REQ-pay-a"], reqs, set()), "full")
        self.assertEqual(finding_path(["REQ-pay-d"], reqs, {"REQ-pay-d"}), "full")
        self.assertEqual(finding_path(["REQ-pay-e"], reqs, set()), "full")
        self.assertEqual(finding_path(["REQ-pay-c"], reqs, set()), "light")


class PrTests(unittest.TestCase):
    def setUp(self):
        files = dict(base_files())
        files["reqs/REQ-pay-d.md"] = req("REQ-pay-d", status="approved", release="2026-S50")
        self.repo = make_repo(files)
        git(self.repo, "checkout", "-b", "feat/x")

    def commit(self, files):
        for k, v in files.items():
            write(self.repo, k, v)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "c")

    def pr(self, base="main"):
        reqs, _ = load_requirements(self.repo, ".")
        return check_pr(self.repo, ".", base, reqs)

    def good_report(self, findings=""):
        b, h = hashes(self.repo, ".", "main")
        return {"reports/feat-x.md": report_text(b, h, findings)}

    def test_pr_requires_report(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.assertTrue(any("reports/" in i.message for i in self.pr()))

    def test_pr_stale_report(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.commit(self.good_report())
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a", title="Other")})
        self.assertTrue(any("stale" in i.message for i in self.pr()))

    def test_pr_fresh_report_with_light_decision(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.commit(self.good_report(finding(["REQ-pay-a"], "light", "merge")))
        self.assertEqual(self.pr(), [])

    def test_pr_wrong_path_reported(self):
        git(self.repo, "tag", "req/2026-S50", "main")
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.commit(self.good_report(finding(["REQ-pay-d"], "light", "merge")))
        self.assertTrue(any("expected 'full'" in i.message for i in self.pr()))

    def test_pr_full_finding_needs_vote(self):
        git(self.repo, "tag", "req/2026-S50", "main")
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.commit(self.good_report(finding(["REQ-pay-d"], "full", "merge")))
        self.assertTrue(any("vote" in i.message for i in self.pr()))

    def test_pr_unknown_id(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.commit(self.good_report(finding(["REQ-pay-a", "REQ-pay-zzz"], "light", "merge")))
        self.assertTrue(any("REQ-pay-zzz" in i.message for i in self.pr()), self.pr())

    def test_pr_hand_written_result_rejected(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.commit(self.good_report(finding(["REQ-pay-a"], "light", "vote: CONFLICT-refund")))
        self.commit({"decisions/CONFLICT-refund/result.md": "---\nconflict: CONFLICT-refund\nstatus: decided\n"
                                                             "round: 1\nwinner: A\nreview_required: []\n---\n"})
        self.assertTrue(any("does not match the votes" in i.message for i in self.pr()), self.pr())

    def test_pr_checks_votes_of_changed_refine_nodes(self):
        node = ("---\nid: RF-pay\nsource: inbox/x.md#L1\nauthor: ayse\nstatus: open\n---\n## Request\nr\n\n"
                "## N1 \u00b7 A\nquestion: q?\noptions: [a, b]\naudience: [ayse, mehmet]\npolicy: all\n"
                "deadline: 2026-12-20\ndecision: vote: CONFLICT-refund\n- ayse: a (source: user)\n"
                "- mehmet: b (source: user)\n")
        self.commit({"refine/pay.md": node, "decisions/CONFLICT-refund/result.md":
                     "---\nconflict: CONFLICT-refund\nstatus: decided\nround: 1\nwinner: A\nreview_required: []\n---\n"})
        self.assertTrue(any("does not match the votes" in i.message for i in self.pr()), self.pr())

    def test_pr_empty_decision(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.commit(self.good_report(finding(["REQ-pay-a"], "light", "")))
        self.assertTrue(any("decision" in i.message for i in self.pr()))

    def test_pr_bogus_light_decision(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.commit(self.good_report(finding(["REQ-pay-a"], "light", "banana")))
        self.assertTrue(any("allowed: merge" in i.message for i in self.pr()))

    def test_pr_conflict_needs_merge_cancel_or_vote(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        for d in ("accepted-difference", "depend"):
            self.commit(self.good_report(finding(["REQ-pay-a"], "light", d, kind="conflict")))
            self.assertTrue(any("a conflict cannot be settled with '%s'; allowed: merge, cancel, vote" % d
                                in i.message for i in self.pr()), self.pr())
        for d in ("merge", "cancel"):
            self.commit(self.good_report(finding(["REQ-pay-a"], "light", d, kind="conflict")))
            self.assertEqual(self.pr(), [], d)
        self.commit(self.good_report(finding(["REQ-pay-a"], "light", "accepted-difference", kind="duplicate")))
        self.assertEqual(self.pr(), [])  # only a conflict is restricted

    def test_pr_term_finding(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        self.commit(self.good_report(finding(["REQ-pay-a"], "light", "accepted-difference", kind="term")))
        self.assertEqual(self.pr(), [])

    def test_pr_elsewhere_names_a_requirement_on_another_branch(self):
        self.commit({"reqs/REQ-pay-a.md": req("REQ-pay-a")})
        f = finding(["REQ-pay-a"], "light", "merge")
        self.commit(self.good_report(f + "elsewhere: [origin/feat-y:REQ-pay-other]\n"))
        self.assertEqual(self.pr(), [])  # not looked up: it is on neither this branch nor the base
        self.commit(self.good_report(f + "elsewhere: [REQ-pay-other]\n"))
        self.assertTrue(any("elsewhere must look like <branch>:<REQ-id>" in i.message for i in self.pr()), self.pr())
        with self.assertRaises(ParseError):
            parse_report(report_text("a", "b", f + "elsewhere: origin/feat-y:REQ-pay-other\n"))

    def test_pr_missing_base_ref(self):
        self.assertIn("fetch-depth: 0", self.pr("origin/nope")[0].message)

    def test_pr_deleted_requirement(self):
        git(self.repo, "rm", "-q", "reqs/REQ-pay-d.md")
        git(self.repo, "commit", "-m", "rm")
        self.assertTrue(any("never deleted" in i.message for i in self.pr()))

    def test_pr_deleted_refine_file(self):
        git(self.repo, "rm", "-q", "refine/pay.md")
        git(self.repo, "commit", "-m", "rm")
        issues = self.pr()
        self.assertTrue(any(i.where == "refine/pay.md" and "refine files are never deleted" in i.message
                            for i in issues), issues)

    def test_pr_no_req_changes_no_report_needed(self):
        self.commit({"inbox/ayse-2026-12-07.md": "note\n"})
        self.assertEqual(self.pr(), [])


if __name__ == "__main__":
    unittest.main()
