from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import base_files, make_repo, req_text
from reqlib.model import (AC, ParseError, parse_acs, fold, load_glossary, load_requirements,
                          load_team, parse_frontmatter, parse_sections, read_text,
                          split_list, _value)


class ModelTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_frontmatter_lists_and_comments(self):
        fm, body = parse_frontmatter("---\nid: REQ-a-b\ndepends_on: [REQ-a-c, REQ-a-d]\nstatus: draft  # note\nsource: inbox/x.md#L3\nempty:\n---\n## Statement\nx\n")
        self.assertEqual(fm["depends_on"], ["REQ-a-c", "REQ-a-d"])
        self.assertEqual(fm["status"], "draft")
        self.assertEqual(fm["source"], "inbox/x.md#L3")
        self.assertEqual(fm["empty"], "")
        self.assertEqual(parse_sections(body)["Statement"], "x")

    def test_frontmatter_errors(self):
        for bad in ["id: x\n", "---\nid: x\n", "---\nno colon\n---\n", "---\na: 1\na: 2\n---\n"]:
            with self.assertRaises(ParseError):
                parse_frontmatter(bad)

    def test_read_text_bom_and_crlf(self):
        p = self.tmp / "f.md"
        p.write_bytes("\ufeff---\r\nid: x\r\n---\r\n".encode("utf-8"))
        self.assertEqual(read_text(p), "---\nid: x\n---\n")

    def test_load_requirements_reports_parse_errors(self):
        repo = make_repo({**base_files(), "reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a"), "reqs/pay/REQ-pay-bad.md": "no frontmatter"})
        self.addCleanup(shutil.rmtree, repo, True)
        reqs, issues = load_requirements(repo, ".")
        self.assertEqual([r.id for r in reqs], ["REQ-pay-a"])
        self.assertEqual([(i.level, i.where) for i in issues], [("error", "reqs/pay/REQ-pay-bad.md")])

    def test_team_and_glossary(self):
        repo = make_repo(base_files())
        self.addCleanup(shutil.rmtree, repo, True)
        self.assertEqual([m.handle for m in load_team(repo, ".")], ["ayse", "mehmet", "zeynep"])
        self.assertEqual(load_glossary(repo, "."), {"user": ["customer", "client"]})

    def test_fold_turkish(self):
        self.assertEqual(fold("HIZLI İade", "tr"), "hızlı iade")
        self.assertEqual(fold("FAST", "en"), "fast")

    def test_quoted_scalar_keeps_hash(self):
        self.assertEqual(_value(' "#1A73E8"'), "#1A73E8")

    def test_quoted_list_items_keep_commas_and_hash(self):
        self.assertEqual(_value(' ["Pay, then ship", "#000000", card]  # note'),
                         ["Pay, then ship", "#000000", "card"])

    def test_unquoted_values_parse_as_v1(self):
        self.assertEqual(_value(" a b # comment"), "a b")
        self.assertEqual(_value(" [a, b]"), ["a", "b"])
        self.assertEqual(_value(" x#y"), "x#y")

    def test_stray_quote_is_ordinary_text(self):
        self.assertEqual(_value(' Resize 5" pipe  # note'), 'Resize 5" pipe')
        self.assertEqual(_value(' [5" a, b]'), ['5" a', "b"])
        self.assertEqual(_value(' "a # b"  # c'), "a # b")
        self.assertEqual(_value(' ""'), "")

    def test_first_list_item_may_be_quoted(self):
        self.assertEqual(_value(' ["a # b", c]'), ["a # b", "c"])
        self.assertEqual(_value(' [ "x, y" , z]  # c'), ["x, y", "z"])

    def test_split_list(self):
        self.assertEqual(split_list('card, "bank, transfer" ,'), ["card", "bank, transfer"])

    def test_parse_acs(self):
        self.assertEqual(parse_acs("- [AC1] a (test: unit)\n- [AC2] b (test: manual)")[0],
                         [AC(1, "a", "unit"), AC(2, "b", "manual")])

    def test_ac_labels_number_from_1_without_leading_zero(self):
        # trace looks markers up as <ID>#AC<n>, so AC01 or AC0 could never be covered
        for bad in ("- [AC0] a (test: unit)", "- [AC01] a (test: unit)", "- [AC2] a (test: unit)"):
            acs, problems = parse_acs(bad)
            self.assertEqual((acs, len(problems)), ([], 1), bad)
        acs, problems = parse_acs("- [AC1] a (test: unit)\n- [AC010] b (test: unit)")
        self.assertEqual(([a.n for a in acs], len(problems)), ([1], 1))
        self.assertEqual(parse_acs("- [AC1] a (test: unit)\n- [AC3] b (test: unit)")[1], [])  # gaps stay allowed


if __name__ == "__main__":
    unittest.main()
