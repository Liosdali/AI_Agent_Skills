from __future__ import annotations

import shutil
import unittest
from datetime import date
from pathlib import Path

from helpers import TOOLS, base_files, git, make_repo, req_text, write
from test_cli import run_req
from reqlib.model import load_requirements
from reqlib.report import check_pr, hashes
from reqlib.votes import business_days, next_facilitator, read_result, start, tally

C = "CONFLICT-refund"
DIR = "decisions/" + C
D = date(2026, 12, 4)    # Friday
D3 = date(2026, 12, 9)   # Wednesday, three business days later
HANDLES = ("ayse", "mehmet", "zeynep")
OPTIONS = """---
conflict: CONFLICT-refund
options: [A, B]
---
## A
affects: [REQ-pay-a]
Keep the limit at the order total.

## B
affects: [REQ-pay-b]
Allow refunds above the total with approval.
"""
OBJ = "grade: 1\nconsequence: breaks the export\nevidence: export spec 3\nalternative: option C"


def make_conflict_repo():
    files = dict(base_files())
    files["reqs/REQ-pay-a.md"] = req_text(id="REQ-pay-a", author="ayse")
    files["reqs/REQ-pay-b.md"] = req_text(id="REQ-pay-b", author="ayse")
    files[DIR + "/options.md"] = OPTIONS
    return make_repo(files)


def vote(repo, handle, rnd, email=None, **grades):
    body = "".join("## %s\n%s\n" % (o, g if isinstance(g, str) else "grade: %d" % g)
                   for o, g in sorted(grades.items()))
    write(repo, "%s/r%d/%s.md" % (DIR, rnd, handle), "---\nvoter: %s\nround: %d\n---\n%s" % (handle, rnd, body))
    em = email or handle + "@x.invalid"
    git(repo, "add", "-A", email=em)
    git(repo, "commit", "-m", "vote " + handle, email=em)


def read(repo, rel):
    return (Path(repo) / DIR / rel).read_text(encoding="utf-8")


class PureTest(unittest.TestCase):
    def test_business_days(self):
        self.assertEqual(business_days(date(2026, 12, 4), date(2026, 12, 8)), 2)   # Fri -> Tue
        self.assertEqual(business_days(D, D), 0)

    def test_facilitator_rotation_skips_authors(self):
        self.assertEqual(next_facilitator(["ayse", "mehmet", "zeynep"], "ayse", {"mehmet"}), "zeynep")
        self.assertEqual(next_facilitator(["ayse", "mehmet", "zeynep"], "zeynep", set()), "ayse")
        self.assertEqual(next_facilitator(["ayse"], None, {"ayse"}), "ayse")


class TallyTest(unittest.TestCase):
    def setUp(self):
        self.repo = make_conflict_repo()

    def start(self):
        self.assertEqual(start(self.repo, ".", C, D), "mehmet")

    def test_start_writes_facilitator_once(self):
        self.start()           # ayse skipped as author of both options' requirements
        text = read(self.repo, "facilitator.md")
        self.assertIn("facilitator: mehmet\n", text)
        self.assertIn("electorate: [ayse, mehmet, zeynep]\n", text)
        self.assertIn("started: 2026-12-04\n", text)
        self.assertIn("rejected: []\n", text)
        with self.assertRaises(ValueError):
            start(self.repo, ".", C, D)

    def test_start_rotates_after_previous_conflict(self):
        write(self.repo, "decisions/CONFLICT-old/facilitator.md",
              "---\nfacilitator: mehmet\nelectorate: [ayse, mehmet, zeynep]\nstarted: 2026-11-02\nrejected: []\n---\n")
        write(self.repo, "decisions/CONFLICT-older/facilitator.md",
              "---\nfacilitator: zeynep\nelectorate: [ayse, mehmet, zeynep]\nstarted: 2026-11-01\nrejected: []\n---\n")
        self.assertEqual(start(self.repo, ".", C, D), "zeynep")

    def test_start_uses_options_electorate(self):
        team = "# Team\n\n| handle | name | email |\n|---|---|---|\n" + "".join(
            "| %s | %s | %s@x.invalid |\n" % (h, h, h) for h in ("ayse", "mehmet", "zeynep", "can", "dilek"))
        files = dict(base_files())
        files["team.md"] = team
        files["reqs/REQ-pay-a.md"] = req_text(id="REQ-pay-a", author="ayse")
        files["reqs/REQ-pay-b.md"] = req_text(id="REQ-pay-b", author="ayse")
        files[DIR + "/options.md"] = OPTIONS.replace("options: [A, B]", "options: [A, B]\nelectorate: [can, dilek, zeynep]")
        repo = make_repo(files)
        self.assertEqual(start(repo, ".", C, D), "zeynep")  # team.md order within the electorate
        self.assertIn("facilitator: zeynep\n", read(repo, "facilitator.md"))
        self.assertIn("electorate: [can, dilek, zeynep]\n", read(repo, "facilitator.md"))
        vote(repo, "can", 1, A=5, B=3)
        vote(repo, "dilek", 1, A=5, B=3)
        r = tally(repo, ".", C, False, D3)
        self.assertEqual((r["quorum_met"], r["electorate"]), (True, ["can", "dilek", "zeynep"]))

    def test_start_rejects_unknown_electorate_handle(self):
        write(self.repo, DIR + "/options.md",
              OPTIONS.replace("options: [A, B]", "options: [A, B]\nelectorate: [ayse, bob]"))
        with self.assertRaises(ValueError) as cm:
            start(self.repo, ".", C, D)
        self.assertIn("bob", str(cm.exception))

    def electorate_start(self, value):
        write(self.repo, DIR + "/options.md", OPTIONS.replace("options: [A, B]", "options: [A, B]\nelectorate: " + value))
        return start(self.repo, ".", C, D)

    def test_start_electorate_dedupes_and_accepts_scalar(self):
        self.electorate_start("[zeynep, mehmet, zeynep]")
        self.assertIn("electorate: [zeynep, mehmet]\n", read(self.repo, "facilitator.md"))
        (Path(self.repo) / DIR / "facilitator.md").unlink()
        self.assertEqual(self.electorate_start("mehmet"), "mehmet")
        self.assertIn("electorate: [mehmet]\n", read(self.repo, "facilitator.md"))

    def test_start_rejects_empty_electorate(self):
        with self.assertRaises(ValueError):
            self.electorate_start("[]")

    def test_start_needs_options(self):
        with self.assertRaises(ValueError):
            start(self.repo, ".", "CONFLICT-none", D)

    def test_close_needs_quorum(self):
        self.start()
        vote(self.repo, "ayse", 1, A=5, B=3)
        r = tally(self.repo, ".", C, True, D3)
        self.assertTrue(r["errors"])
        self.assertFalse((Path(self.repo) / DIR / "result.md").exists())

    def test_status_without_close(self):
        self.start()
        vote(self.repo, "ayse", 1, A=5, B=3)
        r = tally(self.repo, ".", C, False, D3)
        self.assertEqual((r["round"], r["voted"], r["quorum_met"], r["can_close"], r["errors"]),
                         (1, ["ayse"], False, False, []))

    def test_close_waits_two_business_days(self):
        self.start()
        vote(self.repo, "ayse", 1, A=5, B=3)
        vote(self.repo, "mehmet", 1, A=5, B=3)
        self.assertTrue(tally(self.repo, ".", C, True, D)["errors"])
        self.assertTrue(tally(self.repo, ".", C, False, D)["quorum_met"])
        vote(self.repo, "zeynep", 1, A=5, B=3)
        r = tally(self.repo, ".", C, True, D)
        self.assertEqual((r["errors"], r["status"], r["winner"]), ([], "decided", "A"))

    def test_round1_winner_without_objection(self):
        self.start()
        vote(self.repo, "ayse", 1, A=5, B=4)
        vote(self.repo, "mehmet", 1, A=5, B=4)
        vote(self.repo, "zeynep", 1, A=OBJ, B=3)
        r = tally(self.repo, ".", C, True, D)
        self.assertEqual(r["errors"], [])
        res = read_result(self.repo, ".", C)
        self.assertEqual((res["status"], res["round"], res["winner"], res["review_required"]),
                         ("decided", "1", "B", []))
        text = read(self.repo, "result.md")
        self.assertIn("| B | 4 | 4, 4, 3 |", text)
        self.assertIn("## Objections kept", text)

    def test_all_objected_opens_round2(self):
        self.start()
        vote(self.repo, "ayse", 1, A=5, B=OBJ)
        vote(self.repo, "mehmet", 1, A=4, B="grade: 2\nreason: unclear approval owner")
        vote(self.repo, "zeynep", 1, A=OBJ, B=5)
        r = tally(self.repo, ".", C, True, D3)
        self.assertEqual((r["errors"], r["status"]), ([], "round2-open"))
        text = read(self.repo, "summary-r1.md")
        self.assertIn("started: 2026-12-09", text)
        self.assertIn("breaks the export", text)
        self.assertIn("unclear approval owner", text)
        for h in HANDLES:
            self.assertNotIn(h, text)
        self.assertIn("rejected_r1: []\n", read(self.repo, "facilitator.md"))
        self.assertIsNone(read_result(self.repo, ".", C))
        self.assertEqual(tally(self.repo, ".", C, False, D3)["round"], 2)

    def test_round2_keeps_objection_and_requires_review(self):
        self.test_all_objected_opens_round2()
        vote(self.repo, "ayse", 2, A=5, B=3)
        vote(self.repo, "mehmet", 2, A=4, B=3)
        vote(self.repo, "zeynep", 2, A=OBJ, B=3)
        r = tally(self.repo, ".", C, True, D3)
        self.assertEqual((r["errors"], r["status"], r["winner"]), ([], "decided", "A"))
        res = read_result(self.repo, ".", C)
        self.assertEqual((res["round"], res["winner"], res["review_required"]), ("2", "A", ["REQ-pay-a"]))
        self.assertIn("zeynep · A · breaks the export / export spec 3 / option C", read(self.repo, "result.md"))

    def test_rejected_objection_downgraded(self):
        self.start()
        write(self.repo, DIR + "/facilitator.md",
              read(self.repo, "facilitator.md").replace("rejected: []", "rejected: [zeynep:A]"))
        vote(self.repo, "ayse", 1, A=5, B=3)
        vote(self.repo, "mehmet", 1, A=5, B=3)
        vote(self.repo, "zeynep", 1, A=OBJ, B=3)
        r = tally(self.repo, ".", C, True, D)
        self.assertEqual((r["errors"], r["status"], r["winner"]), ([], "decided", "A"))
        res = read_result(self.repo, ".", C)
        self.assertEqual(res["review_required"], [])
        text = read(self.repo, "result.md")
        self.assertIn("| A | 5 | 5, 5, 2 |", text)
        self.assertIn("zeynep · A", text.split("## Rejected objections")[1])

    def test_vote_by_wrong_email_rejected_on_close(self):
        self.start()
        vote(self.repo, "ayse", 1, A=5, B=3)
        vote(self.repo, "zeynep", 1, A=5, B=3)
        vote(self.repo, "mehmet", 1, email="ayse@x.invalid", A=5, B=3)
        self.assertEqual(tally(self.repo, ".", C, False, D3)["errors"], [])
        r = tally(self.repo, ".", C, True, D3)
        self.assertTrue(any("mehmet" in e for e in r["errors"]), r["errors"])
        self.assertIsNone(read_result(self.repo, ".", C))

    def test_vote_email_case_insensitive(self):
        self.start()
        vote(self.repo, "ayse", 1, A=5, B=3)
        vote(self.repo, "zeynep", 1, A=5, B=3)
        vote(self.repo, "mehmet", 1, email="Mehmet@X.Invalid", A=5, B=3)
        self.assertEqual(tally(self.repo, ".", C, True, D3)["errors"], [])

    def test_uncommitted_vote_rejected_on_close(self):
        self.start()
        vote(self.repo, "ayse", 1, A=5, B=3)
        vote(self.repo, "zeynep", 1, A=5, B=3)
        write(self.repo, DIR + "/r1/mehmet.md", "---\nvoter: mehmet\nround: 1\n---\n## A\ngrade: 5\n## B\ngrade: 3\n")
        self.assertTrue(any("mehmet" in e for e in tally(self.repo, ".", C, True, D3)["errors"]))

    def test_locally_edited_vote_rejected_on_close(self):
        self.start()
        for h in HANDLES:
            vote(self.repo, h, 1, A=5, B=3)
        write(self.repo, DIR + "/r1/mehmet.md", "---\nvoter: mehmet\nround: 1\n---\n## A\ngrade: 3\n## B\ngrade: 5\n")
        r = tally(self.repo, ".", C, True, D3)
        self.assertTrue(any("mehmet" in e and "uncommitted" in e for e in r["errors"]), r["errors"])
        self.assertIsNone(read_result(self.repo, ".", C))

    def test_tied_result(self):
        self.start()
        for h in HANDLES:
            vote(self.repo, h, 1, A=4, B=4)
        r = tally(self.repo, ".", C, True, D)
        self.assertEqual((r["errors"], r["status"]), ([], "tied"))
        res = read_result(self.repo, ".", C)
        self.assertEqual((res["status"], res["winner"], res["review_required"]), ("tied", "", []))

    def test_close_twice_refused(self):
        self.start()
        for h in HANDLES:
            vote(self.repo, h, 1, A=5, B=3)
        self.assertEqual(tally(self.repo, ".", C, True, D)["errors"], [])
        self.assertTrue(tally(self.repo, ".", C, True, D)["errors"])


class PrGateTest(unittest.TestCase):
    def setUp(self):
        self.repo = make_conflict_repo()
        git(self.repo, "checkout", "-b", "feat/x")
        # REQ-pay-c depends on REQ-pay-a, so a finding on REQ-pay-a takes the full path
        write(self.repo, "reqs/REQ-pay-c.md", req_text(id="REQ-pay-c", depends_on="[REQ-pay-a]"))
        self.commit_report()

    def commit_report(self):
        git(self.repo, "add", "reqs")
        git(self.repo, "commit", "-m", "reqs")
        b, h = hashes(self.repo, ".", "main")
        write(self.repo, "reports/feat-x.md",
              "---\nbase_ref: main\nbase_hash: %s\nhead_hash: %s\nopen_prs: none\n---\n"
              "### F1 · conflict\nids: [REQ-pay-a]\npath: full\ndecision: vote: %s\n" % (b, h, C))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "report")

    def pr(self):
        reqs, _ = load_requirements(self.repo, ".")
        return [i.message for i in check_pr(self.repo, ".", "main", reqs)]

    def set_review_by(self, *ids):
        for i in ids:
            write(self.repo, "reqs/%s.md" % i,
                  req_text(id=i, author="ayse").replace("source:", "review_by: 2026-S51\nsource:"))
        self.commit_report()

    def round2(self):
        self.assertEqual(start(self.repo, ".", C, D), "mehmet")
        vote(self.repo, "ayse", 1, A=5, B=OBJ)
        vote(self.repo, "mehmet", 1, A=4, B="grade: 2\nreason: unclear approval owner")
        vote(self.repo, "zeynep", 1, A=OBJ, B=5)
        self.assertEqual(tally(self.repo, ".", C, True, D3)["status"], "round2-open")
        vote(self.repo, "ayse", 2, A=5, B=3)
        vote(self.repo, "mehmet", 2, A=4, B=3)
        vote(self.repo, "zeynep", 2, A=OBJ, B=3)
        self.assertEqual(tally(self.repo, ".", C, True, D3)["winner"], "A")

    def round2_with_late_rejection(self):
        """Round 1 opens round 2; the facilitator rejects zeynep:A only before closing round 2."""
        self.assertEqual(start(self.repo, ".", C, D), "mehmet")
        vote(self.repo, "ayse", 1, A=5, B=OBJ)
        vote(self.repo, "mehmet", 1, A=4, B="grade: 2\nreason: unclear approval owner")
        vote(self.repo, "zeynep", 1, A=OBJ, B=5)
        self.assertEqual(tally(self.repo, ".", C, True, D3)["status"], "round2-open")
        fac = (Path(self.repo) / DIR / "facilitator.md").read_text(encoding="utf-8")
        write(self.repo, DIR + "/facilitator.md", fac.replace("rejected: []", "rejected: [zeynep:A]"))
        vote(self.repo, "ayse", 2, A=3, B=OBJ)
        vote(self.repo, "mehmet", 2, A=3, B=5)
        vote(self.repo, "zeynep", 2, A=OBJ, B=5)
        r = tally(self.repo, ".", C, True, D3)
        self.assertEqual((r["errors"], r["status"], r["winner"]), ([], "decided", "B"))
        self.assertEqual(read_result(self.repo, ".", C)["review_required"], ["REQ-pay-b"])
        self.set_review_by("REQ-pay-b")

    def test_round2_rejection_not_applied_to_round1(self):
        self.round2_with_late_rejection()
        self.assertEqual(self.pr(), [])

    def test_edited_rejected_r1_rejected(self):
        self.round2_with_late_rejection()
        fac = (Path(self.repo) / DIR / "facilitator.md").read_text(encoding="utf-8")
        self.assertIn("rejected_r1: []", fac)
        write(self.repo, DIR + "/facilitator.md", fac.replace("rejected_r1: []", "rejected_r1: [zeynep:A]"))
        self.assertTrue(any("does not match the votes" in m for m in self.pr()), self.pr())

    def test_no_result(self):
        self.assertTrue(any("result.md" in m for m in self.pr()), self.pr())

    def test_tied_result_rejected(self):
        write(self.repo, DIR + "/result.md", "---\nconflict: %s\nstatus: tied\nround: 1\nwinner:\n"
                                             "review_required: []\n---\n" % C)
        self.assertTrue(any("result.md" in m for m in self.pr()), self.pr())

    def test_hand_written_result_without_votes_rejected(self):
        start(self.repo, ".", C, D)
        write(self.repo, DIR + "/result.md", "---\nconflict: %s\nstatus: decided\nround: 1\nwinner: A\n"
                                             "review_required: []\n---\n" % C)
        self.assertTrue(any("does not match the votes" in m for m in self.pr()), self.pr())

    def test_genuine_result_needs_review_by(self):
        self.round2()
        self.assertTrue(any("review_by" in m and "REQ-pay-a" in m for m in self.pr()), self.pr())
        self.set_review_by("REQ-pay-a")
        self.assertEqual(self.pr(), [])

    def test_edited_winner_rejected(self):
        self.round2()
        self.set_review_by("REQ-pay-a", "REQ-pay-b")
        text = (Path(self.repo) / DIR / "result.md").read_text(encoding="utf-8")
        write(self.repo, DIR + "/result.md", text.replace("winner: A", "winner: B").replace("[REQ-pay-a]", "[REQ-pay-b]"))
        self.assertTrue(any("does not match the votes" in m for m in self.pr()), self.pr())

    def test_vote_changed_after_close_rejected(self):
        self.round2()
        self.set_review_by("REQ-pay-a")
        vote(self.repo, "zeynep", 2, A=5, B=3)  # objection withdrawn after result.md was written
        self.assertTrue(any("does not match the votes" in m for m in self.pr()), self.pr())


def _tools(repo):
    shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    return repo


class CliTest(unittest.TestCase):
    def test_missing_options_hint_names_req_decide(self):
        code, out, _ = run_req(_tools(make_conflict_repo()), "tally", "CONFLICT-none", "--start")
        self.assertEqual(code, 1)
        self.assertIn("(req-decide)", out)

    def test_tally_cli(self):
        repo = _tools(make_conflict_repo())
        code, out, _ = run_req(repo, "tally", C, "--start", "--today", "2026-12-04")
        self.assertEqual((code, out.strip()), (0, "facilitator: mehmet"))
        code, out, _ = run_req(repo, "tally", C, "--start", "--today", "2026-12-04")
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("error: "), out)
        vote(repo, "ayse", 1, A=5, B=3)
        code, out, _ = run_req(repo, "tally", C, "--status", "--today", "2026-12-09")
        self.assertEqual(code, 0, out)
        self.assertIn("1 of 3 voted", out)
        code, out, _ = run_req(repo, "tally", C, "--close", "--today", "2026-12-09")
        self.assertEqual(code, 1)
        self.assertIn("error: decisions/CONFLICT-refund: ", out)


if __name__ == "__main__":
    unittest.main()
