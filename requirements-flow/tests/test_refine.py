from __future__ import annotations

import unittest

from helpers import make_repo  # noqa: F401  (sets sys.path)
from reqlib.model import ParseError
from reqlib.refine import Answer, load_refines, parse_ref, parse_refine

SHOP = """---
id: RF-shop
source: inbox/ayse-2026-12-08.md#L1
author: ayse
status: open                # open | closed
---
## Request
I want to build an e-commerce site.

## N1 \u00b7 Release scope
question: Which flows are in the first release?
options: [catalogue, cart, checkout, accounts, shipment tracking]
recommended: [catalogue, cart, checkout]
answer: catalogue, cart, checkout, accounts
source: user                # suggestion | user
by: ayse
children: [N2, N3, N4, N5]
out_of_scope: [shipment tracking]

## N3 \u00b7 Payment methods
parent: N1
question: Which payment methods does checkout accept?
options: [card, bank transfer, cash on delivery]
recommended: [card]
answer: card, bank transfer
source: suggestion
by: ayse
reqs: [REQ-checkout-card, REQ-checkout-transfer]

## N4 \u00b7 Accounts
parent: N1
question: Can a customer check out without an account?
owner: mehmet               # open node: who must answer
"""


class RefineParse(unittest.TestCase):
    def test_parses_example(self):
        r = parse_refine("refine/shop.md", SHOP)
        self.assertEqual((r.id, r.slug, r.status, r.author), ("RF-shop", "shop", "open", "ayse"))
        self.assertEqual(r.source, "inbox/ayse-2026-12-08.md#L1")
        self.assertEqual(r.request, "I want to build an e-commerce site.")
        self.assertEqual([n.nid for n in r.nodes], ["N1", "N3", "N4"])
        self.assertEqual(r.node("N3").title, "Payment methods")
        self.assertEqual(r.node("N3").fields["reqs"], ["REQ-checkout-card", "REQ-checkout-transfer"])
        self.assertEqual(r.node("N1").fields["out_of_scope"], ["shipment tracking"])
        self.assertIsNone(r.node("N9"))

    def test_crlf_and_bom_parse_the_same(self):
        repo = make_repo({"refine/shop.md": "x"})
        with open(str(repo / "refine" / "shop.md"), "wb") as fh:
            fh.write(("\ufeff" + SHOP.replace("\n", "\r\n")).encode("utf-8"))
        refines, issues = load_refines(repo, ".")
        self.assertEqual(issues, [])
        a, b = refines[0], parse_refine("refine/shop.md", SHOP)
        self.assertEqual(a.fields, b.fields)
        self.assertEqual(a.request, b.request)
        self.assertEqual([(n.nid, n.title, n.fields) for n in a.nodes],
                         [(n.nid, n.title, n.fields) for n in b.nodes])

    def test_bad_headings_are_errors(self):
        for bad in ("## N3 - Payment", "## n3 \u00b7 Payment", "## Notes"):
            text = SHOP + "\n" + bad + "\nquestion: q\n"
            with self.assertRaises(ParseError) as cm:
                parse_refine("refine/shop.md", text)
            self.assertIn("line ", str(cm.exception))
            self.assertIn("node heading must be", str(cm.exception))

    def test_duplicate_node_and_key(self):
        head = "---\nid: RF-x\n---\n"
        with self.assertRaises(ParseError):
            parse_refine("refine/x.md", head + "## N1 \u00b7 x\nquestion: a\n\n## N1 \u00b7 x\nquestion: b\n")
        with self.assertRaises(ParseError):
            parse_refine("refine/x.md", head + "## N1 \u00b7 x\nanswer: a\nanswer: b\n")

    def test_text_before_first_heading_is_error(self):
        with self.assertRaises(ParseError):
            parse_refine("refine/x.md", "---\nid: RF-x\n---\nstray\n## Request\nhi\n")

    def test_answer_lines(self):
        head = "---\nid: RF-x\n---\n## N1 \u00b7 x\nquestion: q\n"
        r = parse_refine("refine/x.md", head + "- ayse: card, bank transfer (source: user)\n")
        self.assertEqual(r.node("N1").answers, [Answer("ayse", "card, bank transfer", "user")])
        with self.assertRaises(ParseError):
            parse_refine("refine/x.md", head + "- ayse: card\n")

    def test_parse_ref(self):
        self.assertEqual(parse_ref("RF-shop#N3"), ("RF-shop", "N3"))
        self.assertIsNone(parse_ref("RF-shop"))
        self.assertIsNone(parse_ref("shop#N3"))

    def test_load_refines_reports_parse_errors(self):
        repo = make_repo({"refine/good.md": SHOP, "refine/bad.md": "no frontmatter\n"})
        refines, issues = load_refines(repo, ".")
        self.assertEqual(len(refines), 1)
        self.assertEqual([(i.level, i.where) for i in issues], [("error", "refine/bad.md")])


if __name__ == "__main__":
    unittest.main()
