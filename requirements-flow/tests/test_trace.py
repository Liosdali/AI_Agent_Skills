from __future__ import annotations

import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from reqlib.model import ParseError
from reqlib.trace import parse_release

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


if __name__ == "__main__":
    unittest.main()
