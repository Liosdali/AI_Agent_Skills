"""2.5.0: the life of a release.

A requirement that a release did not deliver moves to a later one with its ID and its text: 'release' names the new
release and 'carried_from' the one it left. A release that has its tag takes no more requirements. compile
--current prints everything in force, trace leaves a carried requirement out of the release it left, and status
shows what was carried over and every release that still has work."""
from __future__ import annotations

import shutil
import unittest
from datetime import date

from helpers import TOOLS, base_files, git, make_repo, refine_for, req_text, write
from reqlib.baseline import carry_text, check_baseline
from reqlib.build import compile_current, compile_release
from reqlib.checks import check_requirements
from reqlib.model import AC, load_glossary, load_requirements, load_smells, load_team
from reqlib.overview import status_lines
from reqlib.refine import load_refines
from reqlib.report import status_issues
from reqlib.review import content_hash
from reqlib.trace import ReleaseReq, trace_lines
from test_cli import run_req

X, Y, Z = "2026-S50", "2026-S51", "2026-S52"
A, B, C = "REQ-pay-a", "REQ-pay-b", "REQ-pay-c"
PA, PB, PC = ("reqs/pay/%s.md" % i for i in (A, B, C))
WINDOW = "When a refund is requested after 30 days, the system shall reject the refund."
NOTE = "When a refund is paid, the system shall store a note with the refund."
TODAY = date(2026, 12, 9)


def text_a(**kw):
    return req_text(**dict({"id": A, "status": "approved", "release": X}, **kw))


def text_b(**kw):
    return req_text(**dict({"id": B, "status": "approved", "release": X, "title": "Refund window",
                            "statement": WINDOW}, **kw))


def add_c(repo, **kw) -> None:
    """A third requirement, with a tree of its own: the tree of the baselined ones is frozen."""
    write(repo, "refine/note.md", refine_for([C], slug="note"))
    write(repo, PC, req_text(**dict({"id": C, "title": "Refund note", "refine": "RF-note#N1", "statement": NOTE},
                                    **kw)))


def commit(repo, msg: str = "change") -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-m", msg)


def baseline_repo(tools: bool = False, tag: bool = True, **b):
    """Two requirements approved for release X, and the tag of X."""
    files = dict(base_files())
    files.update({"refine/pay.md": refine_for([A, B]), PA: text_a(), PB: text_b(**b)})
    repo = make_repo(files)
    if tools:
        shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        commit(repo, "tools")
    if tag:
        git(repo, "tag", "req/" + X)
    return repo


def reqs_of(repo):
    return load_requirements(repo, ".")[0]


def baseline(repo):
    return [i.message for i in check_baseline(repo, ".", reqs_of(repo))]


def checked(repo):
    return [i.message for i in check_requirements(reqs_of(repo), load_team(repo, "."), load_glossary(repo, "."),
                                                  load_smells(repo, ".", "en"), "en")]


class CarriedFromFieldTest(unittest.TestCase):
    def messages(self, **kw):
        files = dict(base_files())
        files[PA] = text_a(**kw)
        files["refine/pay.md"] = refine_for([A])
        return checked(make_repo(files))

    def test_releases_in_order_pass(self):
        self.assertEqual(self.messages(release=Y, carried_from="[%s]" % X), [])
        self.assertEqual(self.messages(release=Z, carried_from="[%s, %s]" % (X, Y)), [])
        self.assertEqual(self.messages(carried_from="[]"), [])

    def test_the_release_is_later_than_every_release_it_left(self):
        for release, left in ((X, "[%s]" % X), (X, "[%s]" % Y), (Z, "[%s, %s]" % (Y, X))):
            got = self.messages(release=release, carried_from=left)
            self.assertTrue(any("are not in order" in m for m in got), (release, left, got))

    def test_it_needs_a_release_and_release_names(self):
        got = self.messages(status="draft", release="", carried_from="[%s]" % X)
        self.assertTrue(any("carried_from needs a release" in m for m in got), got)
        got = self.messages(release=Y, carried_from="[last sprint]")
        self.assertTrue(any("bad carried_from 'last sprint'" in m for m in got), got)

    def test_a_carry_over_changes_no_review_hash(self):
        def h(text):
            repo = make_repo({**base_files(), PA: text})
            r = reqs_of(repo)[0]
            return content_hash(r.fields, r.sections)
        self.assertEqual(h(text_a()), h(text_a(release=Y, carried_from="[%s]" % X)))


class CarryOverTest(unittest.TestCase):
    """The one change of release that a baselined requirement may make."""

    def test_a_recorded_carry_over_passes(self):
        repo = baseline_repo()
        write(repo, PA, text_a(release=Y, carried_from="[%s]" % X))
        self.assertEqual(baseline(repo), [])
        write(repo, PA, text_a(status="in-progress", release=Y, carried_from="[%s]" % X))
        self.assertEqual(baseline(repo), [])

    def test_the_release_it_leaves_must_be_recorded(self):
        repo = baseline_repo()
        write(repo, PA, text_a(release=Y))
        got = baseline(repo)
        self.assertEqual(len(got), 1, got)
        self.assertIn("A carry-over records the release it leaves: carried_from: [%s]" % X, got[0])
        self.assertIn("req.sh carry --to %s %s" % (Y, A), got[0])

    def test_only_to_a_later_release(self):
        repo = baseline_repo()
        write(repo, PA, text_a(release="2026-S49", carried_from="[%s]" % X))
        self.assertIn("a requirement is carried over to a later release only", baseline(repo)[0])

    def test_a_delivered_requirement_is_not_carried_over(self):
        repo = baseline_repo()
        write(repo, PA, text_a(status="done", release=Y, carried_from="[%s]" % X))
        got = baseline(repo)
        self.assertIn("but the requirement is done: only a requirement that is approved or in-progress is carried "
                      "over", got[0])

    def test_not_into_a_release_that_has_its_tag(self):
        repo = baseline_repo()
        git(repo, "tag", "req/" + Y)
        write(repo, PA, text_a(release=Y, carried_from="[%s]" % X))
        self.assertIn("release %s has its tag req/%s and takes no more requirements" % (Y, Y), baseline(repo)[0])

    def test_the_text_stays_as_it_is(self):
        repo = baseline_repo()
        write(repo, PA, text_a(release=Y, carried_from="[%s]" % X, statement=WINDOW))
        self.assertEqual(baseline(repo), ["baselined requirement changed; use supersedes (baseline req/%s)" % X])

    def test_a_second_carry_over_keeps_the_first(self):
        repo = baseline_repo()
        write(repo, PA, text_a(release=Y, carried_from="[%s]" % X))
        commit(repo, "carried to S51")
        git(repo, "tag", "req/" + Y)
        write(repo, PA, text_a(release=Z, carried_from="[%s, %s]" % (X, Y)))
        self.assertEqual(baseline(repo), [])
        write(repo, PA, text_a(release=Z, carried_from="[%s]" % Y))
        self.assertIn("carried_from: [%s, %s]" % (X, Y), baseline(repo)[0])

    def test_the_empty_line_of_the_template_is_no_change(self):
        repo = baseline_repo()
        write(repo, PA, text_a(carried_from="[]"))
        self.assertEqual(baseline(repo), [])


class ClosedReleaseTest(unittest.TestCase):
    """A release that has its tag takes no more requirements."""

    def issues(self, before, after):
        repo = baseline_repo()
        if before is not None:
            add_c(repo, **before)
            commit(repo, "on the base, after the tag")
        git(repo, "checkout", "-b", "reqs/ayse-late")
        add_c(repo, **after)
        commit(repo)
        return [i.message for i in status_issues(repo, ".", "main", reqs_of(repo))]

    def test_a_new_requirement_is_not_approved_for_it(self):
        got = self.issues(None, {"status": "approved", "release": X})
        self.assertEqual(got, ["release %s has its tag req/%s: a tagged release takes no more requirements. Name a "
                               "later release" % (X, X)])

    def test_a_draft_is_not_approved_for_it(self):
        got = self.issues({"status": "draft", "release": X}, {"status": "approved", "release": X})
        self.assertTrue(any("a tagged release takes no more requirements" in m for m in got), got)

    def test_a_requirement_does_not_move_into_it(self):
        got = self.issues({"status": "approved", "release": Y}, {"status": "approved", "release": X})
        self.assertTrue(any("a tagged release takes no more requirements" in m for m in got), got)

    def test_a_later_release_takes_it(self):
        self.assertEqual(self.issues(None, {"status": "approved", "release": Y}), [])

    def test_what_was_there_before_the_rule_is_not_judged(self):
        before = {"status": "approved", "release": X}
        self.assertEqual(self.issues(before, dict(before, title="Refund notes")), [])


class CompileTest(unittest.TestCase):
    def repo(self):
        repo = baseline_repo(tools=True)
        write(repo, PA, text_a(release=Y, carried_from="[%s]" % X))
        add_c(repo, status="draft")
        commit(repo, "carried over")
        return repo

    def test_the_new_release_names_what_was_carried_over(self):
        repo = self.repo()
        out = compile_release(reqs_of(repo), [], Y, "0" * 12, load_refines(repo, ".")[0])
        self.assertIn("### %s · Refund limit" % A, out)
        self.assertTrue(out.endswith("## Carried over\n\n- %s · from %s\n" % (A, X)), out)
        self.assertNotIn("Carried over", compile_release(reqs_of(repo), [], X, "0" * 12, load_refines(repo, ".")[0]))

    def test_current_is_everything_in_force(self):
        out = compile_current(reqs_of(self.repo()))
        self.assertTrue(out.startswith("# Requirements in force\n\n2 requirement(s) · releases: %s, %s\n" % (X, Y)))
        self.assertIn("### %s · Refund limit\n\nrelease: %s · type: functional" % (A, Y), out)
        self.assertIn("### %s · Refund window\n\nrelease: %s · type: functional" % (B, X), out)
        self.assertNotIn(C, out)  # a draft is not in force

    def test_cli(self):
        repo = self.repo()
        code, out, err = run_req(repo, "compile", "--current")
        self.assertEqual(code, 0, out + err)
        self.assertIn("# Requirements in force", out)
        self.assertEqual(git(repo, "status", "--porcelain", "--", "releases"), "")  # nothing is written
        code, _, err = run_req(repo, "compile")
        self.assertEqual(code, 3)
        self.assertIn("give --release <X>, or --current", err)


class TraceTest(unittest.TestCase):
    def test_a_carried_requirement_is_not_counted_in_the_release_it_left(self):
        acs = [AC(1, "Given a, when b, then c", "unit")]
        reqs = [ReleaseReq(A, acs), ReleaseReq(B, acs)]
        markers = {B + "#AC1": ["tests/test_pay.py"]}
        lines, ok = trace_lines(reqs, markers, None)
        self.assertFalse(ok)
        lines, ok = trace_lines(reqs, markers, None, None, {A: Y})
        self.assertTrue(ok, lines)
        self.assertEqual(lines, ["%s: carried over to release %s; not counted here" % (A, Y),
                                 "%s#AC1: tests/test_pay.py" % B,
                                 "Trace: 1 of 1 automated criteria covered, 0 manual, 1 requirement(s) carried over"])


class StatusTest(unittest.TestCase):
    def repo(self):
        """X: A is carried over to Y, B is in work. Both release files are there and tagged."""
        repo = baseline_repo(tools=True, tag=False)
        self.assertEqual(run_req(repo, "compile", "--release", X)[0], 0)
        commit(repo, "release file")
        git(repo, "tag", "req/" + X)
        write(repo, PA, text_a(release=Y, carried_from="[%s]" % X))
        write(repo, PB, text_b(status="in-progress"))
        commit(repo, "carried over")
        code, out, err = run_req(repo, "compile", "--release", Y)
        self.assertEqual(code, 0, out + err)
        commit(repo, "release file of S51")
        git(repo, "tag", "req/" + Y)
        return repo

    def test_status_shows_the_carry_over_and_each_release_with_work(self):
        repo = self.repo()
        out = "\n".join(status_lines(repo, ".", None, reqs_of(repo), TODAY))
        self.assertIn("  %s: 0 of 1 requirement(s) done, 1 carried over to a later release\n"
                      "  %s: 0 of 1 requirement(s) done\n" % (X, Y), out)
        self.assertIn("Carried over: 1 requirement(s) not delivered in the release they were approved for\n"
                      "  %s · %s → %s · approved\n" % (A, X, Y), out)
        self.assertTrue(out.endswith("Next: req-implement, then req-verify: release %s" % X), out)

    def test_a_delivered_requirement_leaves_the_list(self):
        repo = self.repo()
        write(repo, PA, text_a(status="done", release=Y, carried_from="[%s]" % X))
        out = "\n".join(status_lines(repo, ".", None, reqs_of(repo), TODAY))
        self.assertNotIn("Carried over:", out)

    def test_a_hotfix_tagged_after_a_later_release_asks_for_no_tag(self):
        repo = self.repo()
        hot = "2026-S50.1"
        add_c(repo, status="approved", release=hot)
        commit(repo, "hotfix requirement")
        code, out, err = run_req(repo, "compile", "--release", hot)
        self.assertEqual(code, 0, out + err)
        commit(repo, "hotfix release file")
        git(repo, "tag", "req/" + hot)
        out = "\n".join(status_lines(repo, ".", None, reqs_of(repo), TODAY))
        self.assertIn("latest file %s · latest tag req/%s" % (Y, hot), out)
        self.assertNotIn("then tag it", out)
        self.assertIn("  %s: 0 of 1 requirement(s) done" % hot, out)


class CarryCommandTest(unittest.TestCase):
    def test_carry_writes_both_lines_and_the_check_passes(self):
        repo = baseline_repo(tools=True)
        code, out, err = run_req(repo, "carry", "--to", Y, A)
        self.assertEqual(code, 0, out + err)
        self.assertIn("%s: release %s -> %s" % (A, X, Y), out)
        r = {x.id: x for x in reqs_of(repo)}[A]
        self.assertEqual((r.release, r.carried_from, r.status), (Y, [X], "approved"))
        code, out, err = run_req(repo, "check")
        self.assertEqual(code, 0, out + err)

    def test_carry_refuses_what_the_check_would_refuse(self):
        repo = baseline_repo(tools=True, status="done")
        git(repo, "tag", "req/" + Y)
        for args, text in ((("--to", Y, A), "has its tag req/%s" % Y),
                           (("--to", Z, B), "%s is done: only a requirement that is approved or in-progress" % B),
                           (("--to", "2026-S49", A), "is carried over to a later release only"),
                           (("--to", Z, "REQ-pay-none"), "unknown requirement id(s): REQ-pay-none")):
            code, out, err = run_req(repo, "carry", *args)
            self.assertEqual(code, 3, (args, out, err))
            self.assertIn(text, err)
        self.assertEqual(git(repo, "status", "--porcelain", "--", "reqs"), "")

    def test_carry_names_a_requirement_that_depends_on_what_moved(self):
        repo = baseline_repo(tools=True, depends_on="[%s]" % A)
        code, out, err = run_req(repo, "carry", "--to", Y, A)
        self.assertEqual(code, 0, out + err)
        self.assertIn("note: %s (release %s) depends on %s; carry it over too" % (B, X, A), out)

    def test_the_comments_of_the_template_stay(self):
        text = ("---\nid: REQ-pay-a\nrelease: 2026-S50      # required from approved on\n"
                "carried_from: []            # releases it left\nrefine: RF-pay#N1\n---\n## Statement\nx\n")
        self.assertEqual(carry_text(text, Y),
                         "---\nid: REQ-pay-a\nrelease: 2026-S51  # required from approved on\n"
                         "carried_from: [2026-S50]  # releases it left\nrefine: RF-pay#N1\n---\n## Statement\nx\n")
        again = carry_text(carry_text(text_a(), Y), Z)
        self.assertIn("release: %s\ncarried_from: [%s, %s]\n" % (Z, X, Y), again)


if __name__ == "__main__":
    unittest.main()
