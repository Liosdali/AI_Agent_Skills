from __future__ import annotations

import unittest

import helpers  # noqa: F401  (sets up sys.path)
from reqlib.model import ParseError
from reqlib.votes import (Grade, effective, is_objection, majority_judgment,
                          parse_vote, validate_vote)

SPEC_EXAMPLE = """---
voter: ayse
round: 1
---
## A
grade: 4
## B
grade: 1
consequence: refunds above the total break the accounting export
evidence: export spec section 3
alternative: option C with a manual approval step
## C
grade: 0
"""

BAD = """---
voter: bob
round: 1
---
## A
grade: 7
## B
grade: 2
"""

FULL = {"consequence": "x", "evidence": "y", "alternative": "z"}


class VotesTest(unittest.TestCase):
    def test_parse_vote(self):
        v = parse_vote(SPEC_EXAMPLE)
        self.assertEqual({o: g.value for o, g in v.grades.items()}, {"A": 4, "B": 1, "C": 0})
        self.assertTrue(is_objection(v.grades["B"]))
        self.assertFalse(is_objection(v.grades["A"]))

    def test_colon_in_value(self):
        v = parse_vote(SPEC_EXAMPLE.replace("export spec section 3", "see spec: section 3"))
        self.assertEqual(v.grades["B"].fields["evidence"], "see spec: section 3")

    def test_parse_errors(self):
        with self.assertRaises(ParseError):
            parse_vote(SPEC_EXAMPLE.replace("grade: 4", "grade: four"))
        with self.assertRaises(ParseError):
            parse_vote(SPEC_EXAMPLE.replace("grade: 0", "reason: none"))
        with self.assertRaises(ParseError):
            parse_vote(SPEC_EXAMPLE.replace("voter: ayse\n", ""))

    def test_validate_vote_messages(self):
        v = parse_vote(BAD)
        self.assertEqual(len(validate_vote(v, "bob", 1, ["A", "B", "C"], ["ayse", "mehmet"])), 4)

    def test_validate_ok_and_stem_round_unknown(self):
        v = parse_vote(SPEC_EXAMPLE)
        self.assertEqual(validate_vote(v, "ayse", 1, ["A", "B", "C"], ["ayse"]), [])
        self.assertEqual(len(validate_vote(v, "x", 2, ["A", "B"], ["ayse"])), 3)

    def test_incomplete_or_rejected_objection_counts_as_2(self):
        self.assertEqual(effective(Grade(1, {"consequence": "x"}), False), 2)
        self.assertEqual(effective(Grade(1, FULL), True), 2)
        self.assertEqual(effective(Grade(1, FULL), False), 1)
        self.assertEqual(effective(Grade(4, {}), True), 4)

    def test_mj_highest_median(self):
        self.assertEqual(majority_judgment({"A": [4, 4, 5], "B": [3, 5, 5]}), ["B"])

    def test_mj_even_count_lower_median(self):
        self.assertEqual(majority_judgment({"A": [3, 5], "B": [4, 4]}), ["B"])

    def test_mj_tie_break(self):
        self.assertEqual(majority_judgment({"A": [3, 4, 4, 5], "B": [2, 4, 4, 4]}), ["A"])

    def test_mj_exhausted_tie(self):
        self.assertEqual(majority_judgment({"A": [4, 4], "B": [4, 4]}), ["A", "B"])

    def test_mj_option_without_grades_loses(self):
        self.assertEqual(majority_judgment({"A": [], "B": [2]}), ["B"])


if __name__ == "__main__":
    unittest.main()
