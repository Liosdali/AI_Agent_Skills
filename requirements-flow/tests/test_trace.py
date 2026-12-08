from __future__ import annotations

import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from reqlib.model import ParseError
from reqlib.model import AC
from reqlib.trace import (MARKER, ReleaseReq, code_files, excluded, find_markers, parse_release,
                          trace_lines)

GOLDEN = Path(__file__).parent / "golden" / "2026-S50.md"


class ParseReleaseTest(unittest.TestCase):
    def test_parse_release_reads_golden(self):
        reqs = parse_release(GOLDEN.read_text(encoding="utf-8"))
        self.assertEqual([r.id for r in reqs],
                         ["REQ-pay-a", "REQ-pay-b", "REQ-pay-c", "REQ-pay-d"])
        self.assertEqual(reqs[0].acs[0].n, 1)
        self.assertEqual(reqs[0].acs[0].layer, "unit")

    def test_parse_release_names_requirement_on_bad_criterion(self):
        text = ("### REQ-x-a · T\n\n#### Acceptance criteria\n\n- not a criterion\n\n"
                "## Out of scope\n")
        with self.assertRaises(ParseError) as cm:
            parse_release(text)
        self.assertIn("REQ-x-a", str(cm.exception))

    def test_heading_closes_requirement_and_out_of_scope_is_ignored(self):
        text = ("### REQ-x-a · T\n\n#### Acceptance criteria\n\n"
                "- [AC1] Given a, when b, then c (test: unit)\n\n### Notes\n\n- not a criterion\n\n"
                "## Out of scope\n\n- [AC9] Given a, when b, then c (test: unit)\n- junk\n")
        reqs = parse_release(text)
        self.assertEqual([(r.id, [a.n for a in r.acs]) for r in reqs], [("REQ-x-a", [1])])


class MarkerTest(unittest.TestCase):
    def test_marker_boundaries(self):
        found = set(MARKER.findall("REQ-pay-ab#AC1 REQ-pay-a#AC10"))
        self.assertEqual(found, {"REQ-pay-ab#AC1", "REQ-pay-a#AC10"})

    def test_untracked_counts_ignored_does_not(self):
        repo = helpers.make_repo({".gitignore": "ign.py\n", "t1.py": "# REQ-pay-a#AC1\n"})
        helpers.write(repo, "t2.py", "# REQ-pay-a#AC2\n")
        helpers.write(repo, "ign.py", "# REQ-pay-a#AC3\n")
        (repo / "bad.txt").write_bytes(b"\xff\xfe REQ-pay-a#AC4")  # not UTF-8: still searched, markers are ASCII
        files = code_files(repo)
        self.assertEqual(files, sorted(files))
        self.assertNotIn("ign.py", files)
        self.assertEqual(find_markers(repo, files),
                         {"REQ-pay-a#AC1": ["t1.py"], "REQ-pay-a#AC2": ["t2.py"], "REQ-pay-a#AC4": ["bad.txt"]})

    def test_requirement_data_is_excluded(self):
        self.assertTrue(excluded("reports/verify-X.md", ".", True))
        self.assertFalse(excluded("reports/verify-X.md", ".", False))
        self.assertFalse(excluded("tests/a.py", ".", True))
        self.assertTrue(excluded("docs/req/reqs/a.md", "docs/req", True))
        self.assertFalse(excluded("src/a.py", "docs/req", True))


class TraceLinesTest(unittest.TestCase):
    REQS = [ReleaseReq("REQ-a-x", [AC(1, "t", "unit"), AC(2, "t", "manual")]),
            ReleaseReq("REQ-a-y", [AC(1, "t", "e2e")])]

    def test_manual_listed_not_searched(self):
        lines, ok = trace_lines(self.REQS, {"REQ-a-x#AC1": ["t.py"], "REQ-a-x#AC2": ["t.py"]}, None)
        self.assertEqual(lines, ["REQ-a-x#AC1: t.py", "REQ-a-x#AC2: manual, needs a person",
                                 "REQ-a-y#AC1: missing",
                                 "Trace: 1 of 2 automated criteria covered, 1 manual"])
        self.assertFalse(ok)

    def test_only_filters_one_requirement(self):
        lines, ok = trace_lines(self.REQS, {"REQ-a-x#AC1": ["a.py", "b.py"]}, "REQ-a-x")
        self.assertEqual(lines, ["REQ-a-x#AC1: a.py, b.py", "REQ-a-x#AC2: manual, needs a person",
                                 "Trace: 1 of 1 automated criteria covered, 1 manual"])
        self.assertTrue(ok)

    def test_requirement_without_criteria_is_missing(self):
        lines, ok = trace_lines([ReleaseReq("REQ-a-z", [])], {}, None)
        self.assertEqual(lines[0], "REQ-a-z: no acceptance criteria")
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
