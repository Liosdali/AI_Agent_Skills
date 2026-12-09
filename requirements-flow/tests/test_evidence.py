"""2.5.0: 'done' rests on evidence.

With the test results (JUnit XML) trace counts a criterion as covered only when its marked test ran and passed: a
skipped test, a failed test and a test that is not in the results do not count. trace --all-done reads every
requirement that is done, so a marked test that is deleted later shows up. A manual criterion needs a record of the
person who checked it before its requirement becomes done."""
from __future__ import annotations

import shutil
import unittest

from helpers import TOOLS, base_files, git, make_repo, req_text, write
from reqlib.model import AC, ParseError, load_requirements
from reqlib.report import manual_checks, status_issues, verify_path
from reqlib.results import (Case, cases_for, declared, in_file, judge, marked_tests, parse_junit, read_results,
                            verdict)
from reqlib.trace import ReleaseReq, trace_lines
from test_cli import run_req

X = "2026-S50"
ID = "REQ-pay-refund-limit"
PATH = "reqs/pay/%s.md" % ID
M1, M2 = ID + "#AC1", ID + "#AC2"
TWO = ("- [AC1] Given an order of 10, when a refund of 11 is requested, then it is rejected. (test: unit)\n"
       "- [AC2] Given an order of 10, when a refund of 10 is requested, then it is paid. (test: %s)")


def junit(*cases: str) -> bytes:
    return ('<?xml version="1.0" encoding="utf-8"?>\n<testsuites><testsuite name="pytest" tests="%d">%s'
            '</testsuite></testsuites>\n' % (len(cases), "".join(cases))).encode("utf-8")


def case(name: str, classname: str = "tests.test_refund", inner: str = "", **attrs) -> str:
    more = "".join(' %s="%s"' % kv for kv in attrs.items())
    return '<testcase classname="%s" name="%s" time="0.01"%s>%s</testcase>' % (classname, name, more, inner)


SKIP = '<skipped type="pytest.skip" message="later">later</skipped>'
FAIL = '<failure message="assert 1 == 2">trace</failure>'
PY_TEST = ("import pytest\n\n\n# %s\ndef test_rejects_a_refund_above_the_total():\n    assert refund(10, 11) is None\n\n\n"
           "# %s\n@pytest.mark.skip(reason='later')\ndef test_pays_a_full_refund():\n    assert refund(10, 10) == 10\n"
           % (M1, M2))


class JunitTest(unittest.TestCase):
    def test_outcomes(self):
        cases = parse_junit(junit(case("test_a"), case("test_b", inner=SKIP), case("test_c", inner=FAIL),
                                  case("test_d", inner='<error message="boom"/>'),
                                  case("test_e", status="notrun")), "r.xml")
        self.assertEqual([(c.name, c.outcome) for c in cases],
                         [("test_a", "passed"), ("test_b", "skipped"), ("test_c", "failed"), ("test_d", "failed"),
                          ("test_e", "skipped")])

    def test_a_property_carries_a_marker(self):
        xml = junit(case("test_a", inner='<properties><property name="requirement" value="%s"/></properties>' % M1))
        self.assertIn("req_pay_refund_limit_ac1", parse_junit(xml, "r.xml")[0].norm)

    def test_a_file_that_is_no_result_file_is_refused(self):
        for data, text in ((b"<testsuite><testcase", "not well-formed XML"),
                           (b'<!DOCTYPE x [<!ENTITY a "b">]><testsuite/>', "has a DOCTYPE or an ENTITY")):
            with self.assertRaises(ParseError) as cm:
                parse_junit(data, "r.xml")
            self.assertIn(text, str(cm.exception))

    def test_results_without_a_test_case_are_refused(self):
        repo = make_repo({"r.xml": "<testsuites/>\n"})
        for path, text in ((str(repo / "r.xml"), "no <testcase> found"), (str(repo / "none.xml"), "not found")):
            with self.assertRaises(ParseError) as cm:
                read_results([path])
            self.assertIn(text, str(cm.exception))


class MarkedTestTest(unittest.TestCase):
    def test_a_declaration_gives_the_name_of_its_test(self):
        for line, name in (
                ("def test_rejects(self):", "test_rejects"),
                ("    async def test_rejects():", "test_rejects"),
                ('it("%s rejects a refund", () => {' % M1, "%s rejects a refund" % M1),
                ("  test('pays a full refund', async () => {", "pays a full refund"),
                ("func TestRefund(t *testing.T) {", "TestRefund"),
                ("    fun `rejects a refund above the total`() {", "rejects a refund above the total"),
                ("    fun rejectsRefund() {", "rejectsRefund"),
                ("    public void rejectsRefund() throws Exception {", "rejectsRefund"),
                ("    public async Task Rejects_refund()", "Rejects_refund"),
                ("    #[test] fn rejects_refund() {", "rejects_refund")):
            self.assertEqual(declared(line), name, line)
        for line in ("    assert refund(10, 11) is None", "    return refund(10)", "    result = service.refund(order)",
                     "    with pytest.raises(ValueError):", "    expect(refund(10)).toBe(10);", "x = 1"):
            self.assertIsNone(declared(line), line)

    def test_a_comment_marks_the_test_under_it(self):
        self.assertEqual(marked_tests(PY_TEST), {M1: ["test_rejects_a_refund_above_the_total"],
                                                 M2: ["test_pays_a_full_refund"]})

    def test_decorators_and_annotations_are_passed_over(self):
        py = ("# %s\n@pytest.mark.parametrize(\n    'amount, paid',\n    [(10, 10), (5, 5)],\n)\n"
              "def test_pays(amount, paid):\n    pass\n" % M1)
        self.assertEqual(marked_tests(py), {M1: ["test_pays"]})
        java = "    // %s\n    @Test\n    @DisplayName(\"rejects\")\n    void rejectsRefund() {\n    }\n" % M1
        self.assertEqual(marked_tests(java), {M1: ["rejectsRefund"]})

    def test_a_marker_in_the_first_lines_of_a_test_marks_it(self):
        py = 'def test_rejects():\n    """%s: a refund above the total is rejected."""\n    assert True\n' % M1
        self.assertEqual(marked_tests(py), {M1: ["test_rejects"]})

    def test_a_marker_that_stands_on_no_test_has_no_name(self):
        py = "def helper():\n    a = 1\n    b = 2\n    c = 3\n    d = 4\n    # %s\n    total = a + b\n" % M1
        self.assertEqual(marked_tests(py), {M1: [None]})


class CasesForTest(unittest.TestCase):
    def cases(self, *xml):
        return parse_junit(junit(*xml), "r.xml")

    def test_a_marker_in_the_result_wins(self):
        cases = self.cases(case("Refunds %s rejects a refund" % M1, classname="Refunds"),
                           case("Refunds %s0 other" % M1, classname="Refunds"), case("test_other"))
        got = cases_for(M1, "web/refund.test.js", [None], cases)
        self.assertEqual([c.name for c in got], ["Refunds %s rejects a refund" % M1])  # AC1 is not AC10

    def test_then_the_name_of_the_marked_test(self):
        cases = self.cases(case("test_rejects"), case("test_rejects[11-10]"), case("test_rejects_more"),
                           case("test_rejects", classname="other.test_orders"))
        got = cases_for(M1, "tests/test_refund.py", ["test_rejects"], cases)
        self.assertEqual([(c.classname, c.name) for c in got],
                         [("tests.test_refund", "test_rejects"), ("tests.test_refund", "test_rejects[11-10]")])

    def test_then_the_results_of_the_file(self):
        cases = self.cases(case("test_a"), case("test_b", classname="tests.test_orders"))
        got = cases_for(M1, "tests/test_refund.py", [None], cases)
        self.assertEqual([c.name for c in got], ["test_a"])
        self.assertEqual(cases_for(M1, "tests/test_gone.py", ["test_gone"], cases), [])

    def test_a_result_is_matched_to_its_file(self):
        def c(classname="", file=""):
            return Case("t", classname, file, "passed", "")
        self.assertTrue(in_file(c("tests.test_refund.TestRefund"), "tests/test_refund.py"))
        self.assertTrue(in_file(c("com.shop.RefundTest"), "src/test/java/com/shop/RefundTest.java"))
        self.assertTrue(in_file(c("com.shop.RefundTest$Limits"), "src/test/java/com/shop/RefundTest.java"))
        self.assertTrue(in_file(c(file="tests/test_refund.py"), "tests/test_refund.py"))
        self.assertTrue(in_file(c(file="/ci/build/tests/test_refund.py"), "tests/test_refund.py"))
        self.assertFalse(in_file(c("tests.test_orders"), "tests/test_refund.py"))
        self.assertFalse(in_file(c("Refunds rejects a refund"), "web/refund.test.js"))
        self.assertFalse(in_file(c(file="tests/test_orders.py"), "tests/test_refund.py"))

    def test_verdicts(self):
        def c(outcome, name="t"):
            return Case(name, "", "", outcome, "")
        self.assertEqual(verdict([]), ("no result", "the marked test is not in the test results"))
        self.assertEqual(verdict([c("passed"), c("skipped")]), ("passed", "1 test(s)"))
        self.assertEqual(verdict([c("skipped", "test_b")]), ("skipped", "test_b"))
        self.assertEqual(verdict([c("passed"), c("failed", "test_c")]), ("failed", "test_c"))


class TraceWithResultsTest(unittest.TestCase):
    ACS = [AC(1, "Given a, when b, then c", "unit"), AC(2, "Given a, when d, then e", "unit")]

    def test_only_a_test_that_passed_covers_its_criterion(self):
        markers = {M1: ["tests/test_refund.py"], M2: ["tests/test_refund.py"]}
        results = {M1: ("passed", "1 test(s)"), M2: ("skipped", "test_pays_a_full_refund")}
        lines, ok = trace_lines([ReleaseReq(ID, self.ACS)], markers, None, None, None, results)
        self.assertFalse(ok)
        self.assertEqual(lines, ["%s: tests/test_refund.py · passed (1 test(s))" % M1,
                                 "%s: tests/test_refund.py · skipped: test_pays_a_full_refund" % M2,
                                 "Trace: 1 of 2 automated criteria covered, 0 manual"])

    def test_without_results_a_marker_is_enough(self):
        markers = {M1: ["tests/test_refund.py"], M2: ["tests/test_refund.py"]}
        lines, ok = trace_lines([ReleaseReq(ID, self.ACS)], markers, None)
        self.assertTrue(ok)
        self.assertEqual(lines[0], "%s: tests/test_refund.py" % M1)

    def test_judge_reads_the_test_files(self):
        repo = make_repo({"tests/test_refund.py": PY_TEST})
        cases = parse_junit(junit(case("test_rejects_a_refund_above_the_total"),
                                  case("test_pays_a_full_refund", inner=SKIP)), "r.xml")
        got = judge(repo, {M1: ["tests/test_refund.py"], M2: ["tests/test_refund.py"]}, cases)
        self.assertEqual(got, {M1: ("passed", "1 test(s)"), M2: ("skipped", "test_pays_a_full_refund")})


class TraceCommandTest(unittest.TestCase):
    def repo(self, status="approved"):
        files = dict(base_files())
        files[PATH] = req_text(status=status, release=X, criteria=TWO % "unit")
        files["tests/test_refund.py"] = PY_TEST
        repo = make_repo(files)
        shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        code, out, err = run_req(repo, "compile", "--release", X)
        self.assertEqual(code, 0, out + err)
        return repo

    def results(self, repo, second: str = "") -> str:
        with open(str(repo / "junit.xml"), "wb") as fh:
            fh.write(junit(case("test_rejects_a_refund_above_the_total"), case("test_pays_a_full_refund", inner=second)))
        return "junit.xml"

    def test_a_skipped_test_does_not_cover_its_criterion(self):
        repo = self.repo()
        code, out, err = run_req(repo, "trace", "--release", X)
        self.assertEqual(code, 0, out + err)  # the markers are there
        code, out, err = run_req(repo, "trace", "--release", X, "--results", self.results(repo, SKIP))
        self.assertEqual(code, 1, out + err)
        self.assertIn("%s: tests/test_refund.py · passed (1 test(s))" % M1, out)
        self.assertIn("%s: tests/test_refund.py · skipped: test_pays_a_full_refund" % M2, out)
        self.assertIn("Trace: 1 of 2 automated criteria covered, 0 manual", out)
        self.assertIn("Results: 2 test(s) read from 1 file(s)", out)
        code, out, err = run_req(repo, "trace", "--release", X, "--results", self.results(repo))
        self.assertEqual(code, 0, out + err)

    def test_a_test_that_did_not_run_does_not_cover_its_criterion(self):
        repo = self.repo()
        with open(str(repo / "junit.xml"), "wb") as fh:
            fh.write(junit(case("test_orders", classname="tests.test_orders")))
        code, out, err = run_req(repo, "trace", "--release", X, "--results", "junit.xml")
        self.assertEqual(code, 1, out + err)
        self.assertIn("%s: tests/test_refund.py · no result: the marked test is not in the test results" % M1, out)

    def test_results_that_cannot_be_read_stop_the_command(self):
        repo = self.repo()
        code, out, err = run_req(repo, "trace", "--release", X, "--results", "none.xml")
        self.assertEqual(code, 3, out + err)
        self.assertIn("none.xml: not found", err)

    def test_all_done_shows_a_marked_test_that_was_deleted(self):
        repo = self.repo(status="done")
        code, out, err = run_req(repo, "trace", "--all-done", "--results", self.results(repo))
        self.assertEqual(code, 0, out + err)
        self.assertIn("Trace: 2 of 2 automated criteria covered, 0 manual", out)
        text = (repo / "tests/test_refund.py").read_text(encoding="utf-8")
        write(repo, "tests/test_refund.py", text.split("# " + M2)[0])
        code, out, err = run_req(repo, "trace", "--all-done", "--results", self.results(repo))
        self.assertEqual(code, 1, out + err)
        self.assertIn("%s: missing" % M2, out)

    def test_all_done_reads_only_what_is_done(self):
        repo = self.repo()
        code, out, err = run_req(repo, "trace", "--all-done")
        self.assertEqual((code, out.strip()), (0, "Trace: no requirement has status done"), err)
        code, _, err = run_req(repo, "trace")
        self.assertEqual(code, 3)
        self.assertIn("give --release <X>, or --all-done", err)


class ManualCheckTest(unittest.TestCase):
    """A 'yes' in a conversation closes no manual criterion: the verify report names who checked it and when."""
    LINE = '- %s · "Given an order of 10, ..." · where: refund screen · do: refund 10 · expect: paid' % M2

    def issues(self, manual: str, layer: str = "manual"):
        files = dict(base_files())
        files[PATH] = req_text(status="in-progress", release=X, criteria=TWO % layer)
        repo = make_repo(files)
        git(repo, "checkout", "-b", "verify/" + X)
        write(repo, PATH, req_text(status="done", release=X, criteria=TWO % layer))
        write(repo, verify_path(".", X), "# Verify %s\n\n## Aligned\n\n- %s · Refund limit\n\n## Manual checks\n\n%s\n"
              % (X, ID, manual))
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "done")
        return [i.message for i in status_issues(repo, ".", "main", load_requirements(repo, ".")[0])]

    def test_done_needs_the_record(self):
        for manual in ("None", self.LINE, self.LINE + " · checked: yes", self.LINE + " · checked: ayse pass"):
            got = self.issues(manual)
            self.assertEqual(len(got), 1, (manual, got))
            self.assertIn("status done needs a record of each manual check", got[0])
            self.assertIn("for %s that ends with 'checked: <handle> <YYYY-MM-DD> pass'" % M2, got[0])

    def test_a_recorded_check_that_passed_is_enough(self):
        self.assertEqual(self.issues(self.LINE + " · checked: mehmet 2026-12-08 pass"), [])

    def test_a_failed_check_and_an_unknown_person_do_not_count(self):
        got = self.issues(self.LINE + " · checked: mehmet 2026-12-08 fail")
        self.assertEqual(len(got), 1, got)
        self.assertIn("says the manual check of %s failed (mehmet, 2026-12-08)" % M2, got[0])
        got = self.issues(self.LINE + " · checked: someone 2026-12-08 pass")
        self.assertIn("names 'someone', who is not in team.md", got[0])

    def test_a_requirement_without_manual_criteria_needs_none(self):
        self.assertEqual(self.issues("None", layer="unit"), [])

    def test_the_records_are_read_from_their_section_only(self):
        text = ("## Aligned\n\n- %s · x · checked: ayse 2026-12-08 pass\n\n## Manual checks\n\n"
                "- %s · a · checked: ayse 2026-12-08 pass\n- %s0 · b\n" % (M1, M2, M2))
        self.assertEqual(manual_checks(text), {M2: ("ayse", "2026-12-08", "pass"), M2 + "0": None})


if __name__ == "__main__":
    unittest.main()
