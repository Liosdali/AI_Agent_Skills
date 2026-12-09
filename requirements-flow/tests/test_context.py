"""2.5.0: what a review and a comparison know about their surroundings.

A review finding may be about a set of requirements (coverage). A tree records that the person who asked read the
finished statements. A warning that a person accepted stays accepted (accepted.md). The review of a requirement
covers what it depends on, so a changed dependency asks for a new review. A comparison report that is written
again keeps the decisions that still fit. The candidates of a comparison count the values of the criteria, come
ranked and limited, and name the same ID with another text on another branch."""
from __future__ import annotations

import shutil
import unittest

from helpers import TOOLS, base_files, git, make_repo, refine_for, req_text, write
from reqlib.model import (Accepted, accepted_issues, drop_accepted, load_accepted, load_requirements, load_team,
                          parse_frontmatter, parse_sections)
from reqlib.overview import _values, candidate_lines, pr_lines, remote_work
from reqlib.refine import check_refines, load_refines
from reqlib.report import _with_decisions, keep_decisions, parse_report, settled_lines
from reqlib.review import CRITERIA, check_review, content_hash, parse_review, review_hash, to_review
from test_cli import run_req
from test_review import review_text

X = "2026-S50"
A, B, C = "REQ-pay-a", "REQ-pay-b", "REQ-pay-c"
PA, PB, PC = ("reqs/pay/%s.md" % i for i in (A, B, C))
WINDOW = "When a refund is requested after 30 days, the system shall reject the refund."
NOTE = "When a refund is paid, the system shall store a note with the refund."


def commit(repo, msg: str = "change") -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-m", msg)


def reqs_of(repo):
    return load_requirements(repo, ".")[0]


def with_tools(repo):
    shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    commit(repo, "tools")
    return repo


class CoverageTest(unittest.TestCase):
    """5.4: the requirements of a tree are also judged together."""
    FINDING = ("### Q1 · coverage · ask\nid: [%s, %s]\nmissing: the request asks for a refund note; no requirement "
               "states it\nask: Is the note part of this work?\ndecision: %%s\n" % (A, B))

    def test_coverage_is_a_criterion_and_a_finding_may_name_several_requirements(self):
        self.assertIn("coverage", CRITERIA)
        rv = parse_review(review_text([(A, "0" * 12)], self.FINDING % ""))
        self.assertEqual([(f.criterion, f.kind, f.ids) for f in rv.findings], [("coverage", "ask", [A, B])])

    def gate(self, decision: str):
        files = dict(base_files())
        files.update({"refine/pay.md": refine_for([A, B]), PA: req_text(id=A), PB: req_text(id=B, statement=WINDOW)})
        repo = make_repo(files)
        git(repo, "checkout", "-b", "feat/x")
        approved = {"status": "approved", "release": X}
        write(repo, PA, req_text(id=A, **approved))
        write(repo, PB, req_text(id=B, statement=WINDOW, **approved))
        by_id = {r.id: r for r in reqs_of(repo)}
        write(repo, "reports/review/feat~x.md",
              review_text([(i, review_hash(by_id[i], by_id)) for i in (A, B)], self.FINDING % decision))
        commit(repo)
        return [i.message for i in check_review(repo, ".", "main", reqs_of(repo))]

    def test_a_finding_on_a_set_holds_every_requirement_it_names(self):
        got = self.gate("")
        self.assertEqual(len(got), 2, got)
        self.assertTrue(all("Q1 (coverage) on " in m and "has no decision" in m for m in got), got)
        self.assertEqual(self.gate("keep: the note is the work of the next release"), [])


class ConfirmedTest(unittest.TestCase):
    """5.4: the person who asked reads the finished statements, and the tree says so."""

    def repo(self, header: str = ""):
        files = dict(base_files())
        files[PA] = req_text(id=A)
        files["refine/pay.md"] = refine_for([A]).replace("inbox/ayse-", "inbox/mehmet-")
        repo = make_repo(files)
        git(repo, "checkout", "-b", "feat/x")
        text = (repo / "refine/pay.md").read_text(encoding="utf-8")
        write(repo, "refine/pay.md", text.replace("status: closed\n", "status: closed\n" + header)
              .replace("the order total", "the order total, per order"))
        commit(repo)
        return repo

    def review(self, repo):
        text = "\n".join(pr_lines(repo, ".", "main", reqs_of(repo)))
        return text.split("## Review\n", 1)[1].split("\n\n", 1)[0]

    def test_the_pull_request_says_who_asked_and_whether_they_confirmed(self):
        self.assertIn("- RF-pay · request of mehmet · not confirmed: ayse wrote the requirements, and mehmet has "
                      "not read the finished statements", self.review(self.repo()))
        self.assertIn("- RF-pay · request of mehmet · the finished statements confirmed by mehmet",
                      self.review(self.repo("confirmed_by: mehmet\n")))

    def test_a_request_of_the_author_needs_no_line(self):
        files = dict(base_files())
        files[PA] = req_text(id=A)
        files["refine/pay.md"] = refine_for([A])
        repo = make_repo(files)
        git(repo, "checkout", "-b", "feat/x")
        write(repo, "refine/pay.md", refine_for([A]).replace("the order total", "the order total, per order"))
        commit(repo)
        self.assertNotIn("request of", self.review(repo))

    def test_the_person_is_in_the_team(self):
        repo = self.repo("confirmed_by: nobody\n")
        refines, _ = load_refines(repo, ".")
        got = [i.message for i in check_refines(refines, reqs_of(repo), load_team(repo, "."), repo, ".")]
        self.assertTrue(any("confirmed_by 'nobody' is not in team.md" in m for m in got), got)


class AcceptedTest(unittest.TestCase):
    """5.5: a warning that a person read and accepted does not come back."""
    FAST = "When a refund is requested, the system shall send a fast reply."
    HEAD = "# Accepted warnings\n\n| what | where | reason | by | date |\n|---|---|---|---|---|\n"
    ROW = "| vague word 'fast' | %s | \"Fast reply\" is the name of the feature | ayse | 2026-12-09 |\n"

    def repo(self, accepted: str = ""):
        files = dict(base_files())
        files.update({"refine/pay.md": refine_for([A, B]), PA: req_text(id=A, statement=self.FAST),
                      PB: req_text(id=B, statement=WINDOW)})
        if accepted:
            files["accepted.md"] = self.HEAD + accepted
        return with_tools(make_repo(files))

    def check(self, accepted: str = ""):
        code, out, err = run_req(self.repo(accepted), "check")
        return code, out.splitlines(), err

    def test_the_check_is_silent_on_an_accepted_warning(self):
        code, lines, _ = self.check()
        self.assertEqual(lines, ["warning: %s: vague word 'fast'" % PA, "Requirements check: 0 error(s), 1 warning(s)"])
        for where in (A, "area: pay", "all"):
            code, lines, err = self.check(self.ROW % where)
            self.assertEqual((code, lines), (0, ["Requirements check: 0 error(s), 0 warning(s), 1 accepted "
                                                 "warning(s) not shown (accepted.md)"]), err)

    def test_a_row_for_another_requirement_accepts_nothing_here(self):
        code, lines, _ = self.check(self.ROW % B)
        self.assertEqual(lines[0], "warning: %s: vague word 'fast'" % PA)

    def test_an_error_is_never_accepted(self):
        repo = make_repo({**base_files(), PA: req_text(id=A, size="")})
        reqs = reqs_of(repo)
        row = Accepted("missing required field", "all", "we do not size", "ayse", "2026-12-09")
        from reqlib.model import Issue
        issues = [Issue("error", PA, "missing required field 'size'"), Issue("warning", PA, "missing required field 'x'")]
        kept, n = drop_accepted(issues, [row], reqs)
        self.assertEqual(([i.level for i in kept], n), (["error"], 1))

    def test_a_row_says_what_where_why_and_who(self):
        rows = ("| vague | %s | a product name | ayse | 2026-12-09 |\n" % A
                + "| vague word 'fast' | REQ-pay-none | a product name | ayse | 2026-12-09 |\n"
                + "| vague word 'fast' | %s | ok | ayse | 2026-12-09 |\n" % A
                + "| vague word 'fast' | %s | a product name | nobody | 2026-12-09 |\n" % A
                + "| review: verifiable | area: pay | checked by hand each release | ayse | yesterday |\n")
        repo = make_repo({**base_files(), PA: req_text(id=A), "accepted.md": self.HEAD + rows})
        got = [i.message for i in accepted_issues(load_accepted(repo, "."), reqs_of(repo), load_team(repo, "."), ".")]
        self.assertEqual(len(got), 5, got)
        for n, text in enumerate(("what 'vague' is too short", "where 'REQ-pay-none' must be a requirement ID",
                                  "reason 'ok': say in words", "by 'nobody' is not in team.md",
                                  "date 'yesterday' must be YYYY-MM-DD"), start=1):
            self.assertIn("row %d: %s" % (n, text), got[n - 1])

    def test_a_review_row_is_for_the_reviewer_and_drops_no_warning(self):
        row = "| review: unambiguous | %s | the word is a quoted product name | ayse | 2026-12-09 |\n" % A
        code, lines, err = self.check(row)
        self.assertEqual((code, lines[0]), (0, "warning: %s: vague word 'fast'" % PA), err)


class SuspectLinkTest(unittest.TestCase):
    """5.6: the review of a requirement rests on what it depends on."""

    def by_id(self, repo):
        return {r.id: r for r in reqs_of(repo)}

    def test_the_review_hash_covers_the_dependencies(self):
        files = dict(base_files())
        files.update({PA: req_text(id=A), PB: req_text(id=B, statement=WINDOW, depends_on="[%s]" % A)})
        repo = make_repo(files)
        by_id = self.by_id(repo)
        a, b = by_id[A], by_id[B]
        self.assertEqual(review_hash(a, by_id), content_hash(a.fields, a.sections))
        self.assertNotEqual(review_hash(b, by_id), content_hash(b.fields, b.sections))
        before = review_hash(b, by_id)
        write(repo, PA, req_text(id=A, status="approved", release=X))
        self.assertEqual(review_hash(self.by_id(repo)[B], self.by_id(repo)), before)  # a status is no text
        write(repo, PA, req_text(id=A, statement=NOTE))
        self.assertNotEqual(review_hash(self.by_id(repo)[B], self.by_id(repo)), before)

    def repo(self):
        """On the base: A is a draft, B is approved, depends on A and has its review. The branch changes A."""
        files = dict(base_files())
        files.update({"refine/pay.md": refine_for([A, B]), PA: req_text(id=A),
                      PB: req_text(id=B, statement=WINDOW, depends_on="[%s]" % A, status="approved", release=X)})
        repo = with_tools(make_repo(files))
        by_id = self.by_id(repo)
        write(repo, "reports/review/reqs~ayse-window.md", review_text([(B, review_hash(by_id[B], by_id))]))
        commit(repo, "the review of B")
        git(repo, "checkout", "-b", "feat/x")
        write(repo, PA, req_text(id=A, statement=NOTE))
        commit(repo, "A says something else")
        return repo

    def test_a_changed_dependency_asks_for_a_new_review_of_the_dependent(self):
        repo = self.repo()
        self.assertEqual([r.id for r, _ in to_review(repo, ".", "main", reqs_of(repo))], [A, B])
        got = [i.message for i in check_review(repo, ".", "main", reqs_of(repo))]
        self.assertEqual(got, ["review of %s is stale: %s, which it depends on, changed on this branch. Review %s "
                               "again (req-check)" % (B, A, B)])
        by_id = self.by_id(repo)
        write(repo, "reports/review/feat~x.md", review_text([(B, review_hash(by_id[B], by_id))]))
        commit(repo, "B reviewed again")
        self.assertEqual(check_review(repo, ".", "main", reqs_of(repo)), [])

    def test_review_hash_prints_the_hash_that_the_gate_reads(self):
        repo = self.repo()
        by_id = self.by_id(repo)
        code, out, err = run_req(repo, "review-hash", "--base", "main")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(out.split(), [A, review_hash(by_id[A], by_id), B, review_hash(by_id[B], by_id)])
        code, out, err = run_req(repo, "review-hash", B)
        self.assertEqual(out.split(), [B, review_hash(by_id[B], by_id)], err)


def report(findings: str, open_work: str = "none", hashes_: tuple = ("aaa", "bbb")) -> str:
    return "---\nbase_ref: main\nbase_hash: %s\nhead_hash: %s\nopen_work: %s\n---\n# Comparison\n\n%s" % (
        hashes_[0], hashes_[1], open_work, findings)


def found(fid: str, kind: str, ids, decision: str = "", elsewhere: str = "") -> str:
    return "### %s · %s\nids: [%s]\n%spath: light\ndecision: %s\n\n" % (
        fid, kind, ", ".join(ids), "elsewhere: [%s]\n" % elsewhere if elsewhere else "", decision)


class KeepDecisionsTest(unittest.TestCase):
    """5.7: a report that is written again keeps the decisions that still fit."""
    REL = "reports/feat~x.md"

    def repo(self, first: str, open_work: str = "none"):
        repo = with_tools(make_repo(dict(base_files())))
        git(repo, "checkout", "-b", "feat/x")
        for path, text in ((PA, req_text(id=A)), (PB, req_text(id=B, statement=WINDOW)),
                           (PC, req_text(id=C, statement=NOTE))):
            write(repo, path, text)
        write(repo, self.REL, report(first, open_work))
        commit(repo, "requirements and the first report")
        return repo

    def test_a_decision_stays_while_the_texts_it_names_stay(self):
        repo = self.repo(found("F1", "overlap", [A, B], "accepted-difference") + found("F2", "conflict", [A, C], "cancel"))
        write(repo, PC, req_text(id=C, statement=NOTE.replace("a note", "a signed note")))
        commit(repo, "C changed")
        # the second run numbers its findings anew and has no decisions
        write(repo, self.REL, report(found("F1", "conflict", [C, A]) + found("F2", "overlap", [B, A])
                                     + found("F3", "term", [B, C])))
        lines, text = keep_decisions(repo, ".", reqs_of(repo))
        sha = git(repo, "log", "-1", "--format=%h", "--", self.REL).strip()[:7]
        self.assertEqual(lines, [
            "not kept: F1 · conflict · %s, %s · the text of %s changed since the decision 'cancel'" % (C, A, C),
            "kept: F2 · overlap · %s, %s · accepted-difference (F1 of the report at %s)" % (B, A, sha)])
        self.assertEqual(text, report(found("F1", "conflict", [C, A])
                                      + found("F2", "overlap", [B, A], "accepted-difference")
                                      + found("F3", "term", [B, C])))

    def test_the_command_writes_the_report(self):
        repo = self.repo(found("F1", "overlap", [A, B], "accepted-difference"))
        write(repo, self.REL, report(found("F1", "overlap", [A, B]), hashes_=("ccc", "ddd")))
        code, out, err = run_req(repo, "keep-decisions")
        self.assertEqual(code, 0, out + err)
        self.assertIn("kept: F1 · overlap", out)
        self.assertIn("wrote " + self.REL, out)
        self.assertIn("decision: accepted-difference\n", (repo / self.REL).read_text(encoding="utf-8"))
        code, out, err = run_req(repo, "keep-decisions")
        self.assertIn("nothing to keep", out)

    def test_a_decision_that_was_carried_out_stays_on_record(self):
        """After 'cancel' the comparison no longer finds the pair. The finding left the report, and its decision
        with it; now one line under '## Settled' keeps it, from report to report."""
        repo = self.repo(found("F1", "duplicate", [A, B], "cancel") + found("F2", "overlap", [A, C], "accepted-difference"))
        sha1 = git(repo, "log", "-1", "--format=%h", "--", self.REL).strip()[:7]
        write(repo, PB, req_text(id=B, statement=WINDOW, status="cancelled"))
        commit(repo, "B cancelled, as decided")
        second = report(found("F1", "overlap", [A, C]), hashes_=("ccc", "ddd"))
        write(repo, self.REL, second)
        lines, text = keep_decisions(repo, ".", reqs_of(repo))
        record = "- duplicate · %s, %s · cancel · report at %s" % (A, B, sha1)
        self.assertEqual(lines, [
            "kept: F1 · overlap · %s, %s · accepted-difference (F2 of the report at %s)" % (A, C, sha1),
            "settled: F1 · duplicate · %s, %s · cancel (no finding of this run; on record under '## Settled')" % (A, B)])
        self.assertEqual(text, report(found("F1", "overlap", [A, C], "accepted-difference"), hashes_=("ccc", "ddd"))
                         .rstrip("\n") + "\n\n## Settled\n%s\n" % record)
        self.assertEqual(settled_lines(text), [record])
        self.assertEqual([(f.fid, f.decision) for f in parse_report(text).findings], [("F1", "accepted-difference")])
        write(repo, self.REL, text)
        commit(repo, "second report")
        self.assertIn("- settled earlier: duplicate · %s, %s · cancel · report at %s" % (A, B, sha1),
                      pr_lines(repo, ".", "main", reqs_of(repo)))
        # a third run writes the report from nothing: the record of the first run is still carried
        third = report(found("F1", "overlap", [A, C], "accepted-difference"), hashes_=("eee", "fff"))
        write(repo, self.REL, third)
        lines, text = keep_decisions(repo, ".", reqs_of(repo))
        self.assertEqual(lines, ["kept the '## Settled' record of the committed report (1 line(s))"])
        self.assertEqual(text, third.rstrip("\n") + "\n\n## Settled\n%s\n" % record)
        write(repo, self.REL, text)
        self.assertEqual(keep_decisions(repo, ".", reqs_of(repo))[1], None)  # nothing more to add

    def test_a_finding_that_left_without_a_decision_leaves_no_record(self):
        repo = self.repo(found("F1", "duplicate", [A, B]) + found("F2", "overlap", [A, C], "accepted-difference"))
        write(repo, self.REL, report(found("F1", "overlap", [A, C], "accepted-difference"), hashes_=("ccc", "ddd")))
        self.assertEqual(keep_decisions(repo, ".", reqs_of(repo)),
                         (["nothing to keep: no finding without a decision has an earlier decision"], None))

    def test_a_decision_goes_before_the_settled_section(self):
        text = "---\nbase_ref: main\n---\n### F1 · overlap\nids: [%s, %s]\npath: light\n\n## Settled\n- term · x\n" % (A, B)
        self.assertEqual(_with_decisions(text, {"F1": "merge"}),
                         "---\nbase_ref: main\n---\n### F1 · overlap\nids: [%s, %s]\npath: light\ndecision: merge\n\n"
                         "## Settled\n- term · x\n" % (A, B))

    def test_a_decision_on_another_branch_stays_while_that_branch_stays(self):
        other = "origin/reqs/mehmet-fee:REQ-pay-fee"
        first = found("F1", "overlap", [A], "accepted-difference", other)
        repo = self.repo(first, "[origin/reqs/mehmet-fee@1111111]")
        write(repo, self.REL, report(found("F1", "overlap", [A], "", other), "[origin/reqs/mehmet-fee@1111111]",
                                     ("ccc", "ddd")))
        self.assertIn("kept: F1", keep_decisions(repo, ".", reqs_of(repo))[0][0])
        write(repo, self.REL, report(found("F1", "overlap", [A], "", other), "[origin/reqs/mehmet-fee@2222222]"))
        lines, text = keep_decisions(repo, ".", reqs_of(repo))
        self.assertEqual((lines, text), (["not kept: F1 · overlap · %s, %s · the branch origin/reqs/mehmet-fee moved "
                                          "since the decision 'accepted-difference'" % (A, other)], None))

    def test_without_an_earlier_report_there_is_nothing_to_keep(self):
        repo = self.repo(found("F1", "overlap", [A, B], "accepted-difference"))
        self.assertEqual(keep_decisions(repo, ".", reqs_of(repo)),
                         (["nothing to keep: %s is the committed report" % self.REL], None))
        git(repo, "checkout", "-b", "feat/y")
        self.assertEqual(keep_decisions(repo, ".", reqs_of(repo))[0], ["reports/feat~y.md not found; req-compare "
                                                                      "writes it"])

    def test_a_finding_without_a_decision_line_gets_one(self):
        text = "---\nbase_ref: main\n---\n### F1 · overlap\nids: [%s, %s]\npath: light\n\n### F2 · term\nids: [%s]\n" % (
            A, B, C)
        self.assertEqual(_with_decisions(text, {"F1": "merge", "F2": "depend"}),
                         "---\nbase_ref: main\n---\n### F1 · overlap\nids: [%s, %s]\npath: light\ndecision: merge\n\n"
                         "### F2 · term\nids: [%s]\ndecision: depend\n" % (A, B, C))


class CandidatesTest(unittest.TestCase):
    """5.8: fewer candidates, the closest first."""
    LIMIT = "REQ-pay-refund-limit"

    def test_the_values_of_a_requirement(self):
        fm, body = parse_frontmatter(req_text(
            statement='The system shall show "Refund sent" in #1a73e8 within 30 days.',
            criteria="- [AC1] Given an order of 10, when 500 TRY and %10 of 11 is paid, then 2 and 3 show. (test: unit)"))
        from reqlib.model import Requirement
        r = Requirement("reqs/pay/x.md", fm, parse_sections(body))
        self.assertEqual(_values(r, "en"), {'"refund sent"', "#1A73E8", "30 days", "500 TRY", "10 %"})

    def repo(self, others: dict):
        files = dict(base_files())
        files.update(others)
        repo = make_repo(files)
        git(repo, "checkout", "-b", "feat/x")
        write(repo, "reqs/pay/%s.md" % self.LIMIT, req_text(screen="orders/detail#summary", statement=WINDOW))
        commit(repo, "the changed requirement")
        return repo

    def lines(self, repo, limit=None, remote=()):
        args = (repo, ".", "main", reqs_of(repo), [], "en", list(remote))
        return candidate_lines(*args) if limit is None else candidate_lines(*args, limit)

    def test_a_shared_value_makes_a_candidate_in_another_area(self):
        repo = self.repo({"reqs/ship/REQ-ship-return.md": req_text(
            id="REQ-ship-return", area="ship", title="Return label",
            statement="The system shall print a return label within 30 days.")})
        self.assertEqual(self.lines(repo), [self.LIMIT, "  REQ-ship-return · values: 30 days"])

    def test_the_closest_come_first_and_the_area_alone_gives_five(self):
        others = {"reqs/pay/REQ-pay-n%02d.md" % n: req_text(
            id="REQ-pay-n%02d" % n, title="Entry %s" % w, statement="The system shall keep the %s ledger." % w)
            for n, w in enumerate("alpha bravo delta gamma kappa lambda omega sigma theta zeta".split(), start=1)}
        others["reqs/pay/REQ-pay-zz-screen.md"] = req_text(
            id="REQ-pay-zz-screen", title="Totals", screen="orders/detail#totals",
            statement="The system shall keep the totals visible.")
        others["reqs/pay/REQ-pay-zz-words.md"] = req_text(id="REQ-pay-zz-words", title="Refund reject notice")
        repo = self.repo(others)
        lines = self.lines(repo)
        self.assertEqual(lines[0], self.LIMIT)
        self.assertEqual(lines[1], "  REQ-pay-zz-screen · area; screen orders/detail")          # 5 points
        self.assertTrue(lines[2].startswith("  REQ-pay-zz-words · area; words: "), lines[2])      # 3 points
        self.assertEqual([l.split(" · ")[0].strip() for l in lines[3:8]], ["REQ-pay-n%02d" % n for n in range(1, 6)])
        self.assertEqual(lines[8:], ["  (left out: 5 that share only the area; candidates --limit <n> lists more)"])
        self.assertEqual(self.lines(repo, 1)[1:], ["  REQ-pay-zz-screen · area; screen orders/detail",
                                                   "  (left out: 1 below the limit of 1, 10 that share only the "
                                                   "area; candidates --limit <n> lists more)"])

    def test_the_same_id_with_another_text_on_another_branch_is_named(self):
        repo = make_repo(dict(base_files()))
        git(repo, "checkout", "-b", "other")
        write(repo, "reqs/pay/%s.md" % self.LIMIT, req_text(statement=NOTE))
        commit(repo, "their text")
        git(repo, "update-ref", "refs/remotes/origin/feat-y", "HEAD")
        git(repo, "update-ref", "refs/remotes/origin/main", "main")
        git(repo, "checkout", "main")
        git(repo, "branch", "-D", "other")
        git(repo, "checkout", "-b", "feat/x")
        write(repo, "reqs/pay/%s.md" % self.LIMIT, req_text(statement=WINDOW))
        commit(repo, "our text")
        lines = self.lines(repo, remote=remote_work(repo, ".", "main"))
        self.assertEqual(lines, [self.LIMIT, "  origin/feat-y:%s · same ID, another text on that branch" % self.LIMIT])


if __name__ == "__main__":
    unittest.main()
