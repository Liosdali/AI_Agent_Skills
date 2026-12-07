from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import base_files, make_repo, req_text
from reqlib.model import (ParseError, fold, load_glossary, load_requirements,
                          load_team, parse_frontmatter, parse_sections, read_text)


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


if __name__ == "__main__":
    unittest.main()
