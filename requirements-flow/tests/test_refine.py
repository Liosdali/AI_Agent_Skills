from __future__ import annotations

import unittest

from helpers import base_files, make_repo, refine_for, req_text, write  # noqa: F401  (sets sys.path)
from reqlib.model import ParseError, load_requirements, load_team
from reqlib.refine import Answer, check_refines, load_refines, parse_ref, parse_refine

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
        self.assertIsNone(parse_ref("RF-Pay_Button#N3"))  # the same slug form the requirement check asks for

    def test_load_refines_reports_parse_errors(self):
        repo = make_repo({"refine/good.md": SHOP, "refine/bad.md": "no frontmatter\n"})
        refines, issues = load_refines(repo, ".")
        self.assertEqual(len(refines), 1)
        self.assertEqual([(i.level, i.where) for i in issues], [("error", "refine/bad.md")])


HEAD = "---\nid: RF-pay\nsource: inbox/a.md#L1\nauthor: ayse\nstatus: %s\n---\n## Request\nNeed refunds.\n\n"
OK_NODE = ("## N1 \u00b7 A\nquestion: q?\nanswer: x\nsource: user\nby: ayse\n"
           "reqs: [REQ-pay-refund-limit]\n")


def tree(nodes, status="closed"):
    return HEAD % status + nodes


def issues(files):
    f = base_files()
    f["reqs/pay/REQ-pay-refund-limit.md"] = req_text()
    f.update(files)
    repo = make_repo(f)
    reqs, _ = load_requirements(repo, ".")
    refines, _ = load_refines(repo, ".")
    return [i.where + ": " + i.message
            for i in check_refines(refines, reqs, load_team(repo, "."), repo, ".")]


def has(msgs, text):
    return any(text in m for m in msgs)


class RefineChecks(unittest.TestCase):
    def test_base_files_are_clean(self):
        self.assertEqual(issues({}), [])

    def test_closed_tree_with_open_node_fails(self):
        m = issues({"refine/pay.md": tree(OK_NODE + "\n## N2 \u00b7 B\nquestion: q?\nowner: mehmet\n")})
        self.assertTrue(has(m, "N2 is not answered"), m)

    def test_empty_answer_counts_as_unanswered(self):
        m = issues({"refine/pay.md": tree("## N1 \u00b7 A\nquestion: q?\nanswer:\nowner: ayse\n")})
        self.assertTrue(has(m, "not answered"), m)

    def test_unanswered_node_needs_owner(self):
        m = issues({"refine/pay.md": tree(OK_NODE + "\n## N2 \u00b7 B\nquestion: q?\n", "open")})
        self.assertTrue(has(m, "needs owner"), m)
        m = issues({"refine/pay.md": tree(OK_NODE + "\n## N2 \u00b7 B\nquestion: q?\nowner: bob\n", "open")})
        self.assertTrue(has(m, "needs owner"), m)

    def test_answered_node_needs_source_by_and_resolution(self):
        m = issues({"refine/pay.md": tree("## N1 \u00b7 A\nquestion: q?\nanswer: x\n")})
        self.assertTrue(has(m, "needs source") and has(m, "needs by") and has(m, "needs children"), m)

    def test_assumption_node_must_show_in_the_requirement(self):
        node = OK_NODE.replace("source: user", "source: assumption")
        m = issues({"refine/pay.md": tree(node)})
        self.assertTrue(has(m, "rests on an assumption (RF-pay N1); list it under '## Assumptions'"), m)
        m = issues({"refine/pay.md": tree(node),
                    "reqs/pay/REQ-pay-refund-limit.md": req_text(assumptions="- Refunds are in TRY only.")})
        self.assertEqual(m, [])

    def test_assumption_in_an_ancestor_counts(self):
        nodes = ("## N1 · A\nquestion: q?\nanswer: x\nsource: assumption\nby: ayse\nchildren: [N2]\n\n"
                 "## N2 · B\nparent: N1\nquestion: q?\nanswer: y\nsource: user\nby: ayse\n"
                 "reqs: [REQ-pay-refund-limit]\n")
        m = issues({"refine/pay.md": tree(nodes), "reqs/pay/REQ-pay-refund-limit.md": req_text(refine="RF-pay#N2")})
        self.assertTrue(has(m, "rests on an assumption (RF-pay N1)"), m)

    def test_unknown_source_rejected(self):
        m = issues({"refine/pay.md": tree(OK_NODE.replace("source: user", "source: guess"))})
        self.assertTrue(has(m, "needs source: suggestion, user or assumption"), m)

    def test_suggestion_must_come_from_options(self):
        node = "## N1 \u00b7 A\nquestion: q?\noptions: %s\nanswer: %s\nsource: suggestion\nby: ayse\nreqs: [REQ-pay-refund-limit]\n"
        m = issues({"refine/pay.md": tree(node % ("[card]", "cash"))})
        self.assertTrue(has(m, "not in options"), m)
        m = issues({"refine/pay.md": tree(node % ("[kredi kart\u0131, havale]", "kredi kart\u0131"))})
        self.assertEqual(m, [])

    def test_recommended_subset_of_options(self):
        m = issues({"refine/pay.md": tree(OK_NODE + "options: [a]\nrecommended: [b]\n")})
        self.assertTrue(has(m, "recommended 'b'"), m)

    def test_links_both_ways(self):
        m = issues({"reqs/pay/REQ-pay-refund-limit.md": req_text(refine="RF-pay#N2")})
        self.assertTrue(has(m, "no such node"), m)
        two = OK_NODE + "\n## N2 \u00b7 B\nquestion: q?\nanswer: y\nsource: user\nby: ayse\nno_requirement: none\n"
        m = issues({"reqs/pay/REQ-pay-refund-limit.md": req_text(refine="RF-pay#N2"), "refine/pay.md": tree(two)})
        self.assertTrue(has(m, "does not list") and has(m, "expected 'RF-pay#N1'"), m)

    def test_approved_requires_closed_tree(self):
        files = {"reqs/pay/REQ-pay-refund-limit.md": req_text(status="approved", release="2026-S50"),
                 "refine/pay.md": refine_for(["REQ-pay-refund-limit"], status="open")}
        self.assertTrue(has(issues(files), "to be closed"))

    def test_children_parent_consistency_and_cycle(self):
        n2 = "\n## N2 \u00b7 B\nquestion: q?\nowner: ayse\n"
        m = issues({"refine/pay.md": tree(OK_NODE + "children: [N2, N9]\n" + n2, "open")})
        self.assertTrue(has(m, "child N2 must have parent: N1") and has(m, "child N9 does not exist"), m)
        cyc = ("## N1 \u00b7 A\nquestion: q?\nparent: N2\nowner: ayse\n\n"
               "## N2 \u00b7 B\nquestion: q?\nparent: N1\nowner: ayse\n")
        self.assertTrue(has(issues({"refine/pay.md": tree(cyc, "open")}), "cycle"))
        self.assertTrue(has(issues({"refine/pay.md": tree("## N1 \u00b7 A\nquestion: q?\nparent: N7\nowner: ayse\n", "open")}),
                            "parent N7 does not exist"))

    def test_continues_must_name_a_cut_item(self):
        cut = OK_NODE + "out_of_scope: [tracking]\n"
        new = ("---\nid: RF-more\nsource: inbox/a.md#L2\nauthor: ayse\nstatus: open\n%s---\n## Request\nMore.\n\n"
               "## N1 \u00b7 T\nquestion: q?\nowner: ayse\n")
        base = {"refine/pay.md": tree(cut)}
        ok = dict(base, **{"refine/more.md": new % "continues: RF-pay#N1\ncontinues_item: tracking\n"})
        self.assertEqual(issues(ok), [])
        bad = dict(base, **{"refine/more.md": new % "continues: RF-pay#N1\ncontinues_item: other\n"})
        self.assertTrue(has(issues(bad), "not in out_of_scope"))
        miss = dict(base, **{"refine/more.md": new % "continues: RF-pay#N1\n"})
        self.assertTrue(has(issues(miss), "continues_item is required"))
        gone = dict(base, **{"refine/more.md": new % "continues: RF-nope#N1\ncontinues_item: x\n"})
        self.assertTrue(has(issues(gone), "no existing node"))

    def test_frontmatter_rules(self):
        m = issues({"refine/pay.md": refine_for(["REQ-pay-refund-limit"]).replace("RF-pay", "RF-other")})
        self.assertTrue(has(m, "must be 'RF-pay'"), m)
        m = issues({"refine/pay.md": refine_for(["REQ-pay-refund-limit"]).replace("status: closed", "status: done")})
        self.assertTrue(has(m, "open or closed"), m)
        m = issues({"refine/pay.md": refine_for(["REQ-pay-refund-limit"]).replace("author: ayse", "author: bob")})
        self.assertTrue(has(m, "author 'bob'"), m)

    def test_unknown_keys_and_empty_request(self):
        m = issues({"refine/pay.md": refine_for(["REQ-pay-refund-limit"]).replace("by: ayse", "by: ayse\nout_of_scop: [x]")})
        self.assertTrue(has(m, "unknown key 'out_of_scop'"), m)
        m = issues({"refine/pay.md": refine_for(["REQ-pay-refund-limit"]).replace("author: ayse", "author: ayse\ncolour: red")})
        self.assertTrue(has(m, "unknown key 'colour'"), m)
        m = issues({"refine/pay.md": refine_for(["REQ-pay-refund-limit"]).replace("Refunds need a limit.", "")})
        self.assertTrue(has(m, "Request"), m)

    def test_file_name_must_be_a_slug(self):
        bad = ("---\nid: RF-Pay_Button\nsource: inbox/a.md#L1\nauthor: ayse\nstatus: open\n---\n"
               "## Request\nr\n\n## N1 · A\nquestion: q?\nowner: ayse\n")
        m = issues({"refine/Pay_Button.md": bad})
        self.assertTrue(has(m, "refine/Pay_Button.md: file name 'Pay_Button' must be"), m)

    def test_prototype_path_and_existence(self):
        base = refine_for(["REQ-pay-refund-limit"])

        def run(value, files=None):
            f = {"refine/pay.md": base.replace("by: ayse", "by: ayse\nprototype: " + value)}
            f.update(files or {})
            return issues(f)

        m = run("refine/other/N1.html", {"refine/other/N1.html": "<html></html>"})
        self.assertTrue(has(m, "prototype must be refine/pay/N1.html"), m)
        m = run("refine/pay/N1.html")
        self.assertTrue(has(m, "prototype file refine/pay/N1.html does not exist"), m)
        self.assertEqual(run("refine/pay/N1.html", {"refine/pay/N1.html": "<html></html>"}), [])
        for wrong in ("refine/pay/n1.html", "refine/PAY/N1.html"):  # exact case, also on Windows and macOS
            m = run("refine/pay/N1.html", {wrong: "<html></html>"})
            self.assertTrue(has(m, "prototype file refine/pay/N1.html does not exist"), (wrong, m))
        for bad in ("refine/x/../../secret.html", "refine\\pay\\N1.html"):
            m = run(bad, {"secret.html": "x"})
            self.assertTrue(has(m, "prototype must be"), m)
        f = {"sub/" + k: v for k, v in base_files().items()}
        f["sub/reqs/pay/REQ-pay-refund-limit.md"] = req_text()
        f["sub/refine/pay.md"] = base.replace("by: ayse", "by: ayse\nprototype: refine/pay/N1.html")

        def run_sub(extra):
            repo = make_repo({**f, **extra})
            reqs, _ = load_requirements(repo, "sub")
            refines, _ = load_refines(repo, "sub")
            return [i.message for i in check_refines(refines, reqs, load_team(repo, "sub"), repo, "sub")]

        self.assertTrue(has(run_sub({}), "does not exist"))
        self.assertEqual(run_sub({"sub/refine/pay/N1.html": "<html></html>"}), [])


def team_node(audience="[ayse, mehmet]", policy="first", deadline="2026-12-20", answer=None, answers=(),
              extra="", options="[a, b]", reqs=True):
    lines = ["## N1 \u00b7 A", "question: q?", "options: " + options]
    if audience is not None:
        lines.append("audience: " + audience)
    if policy is not None:
        lines.append("policy: " + policy)
    if deadline is not None:
        lines.append("deadline: " + deadline)
    if answer is not None:
        lines.append("answer: " + answer)
    if extra:
        lines.append(extra)
    if reqs:
        lines.append("reqs: [REQ-pay-refund-limit]")
    lines += ["- %s: %s (source: %s)" % (h, t, s) for h, t, s in answers]
    return "\n".join(lines) + "\n"


def team_issues(node, extra_files=None, status="open"):
    f = {"refine/pay.md": tree(node, status)}
    f.update(extra_files or {})
    # the base requirement points at N1; nodes written without reqs: legitimately leave it dangling
    out = issues(f)
    if "\nreqs:" not in node:
        out = [m for m in out if "does not list REQ-pay-refund-limit" not in m]
    return out


class TeamNodes(unittest.TestCase):
    def test_audience_must_be_handles(self):
        self.assertEqual(team_issues(team_node()), [])
        m = team_issues(team_node(audience="[team]"))
        self.assertTrue(has(m, "team is expanded when the node is written"), m)
        m = team_issues(team_node(audience="[ayse, bob]"))
        self.assertTrue(has(m, "'bob' is not in team.md"), m)
        m = team_issues(team_node(audience="[]"))
        self.assertTrue(has(m, "audience must list"), m)
        m = team_issues(team_node(extra="owner: ayse\nby: ayse\nsource: user"))
        self.assertTrue(has(m, "not used with audience"), m)

    def test_policy_and_deadline_formats(self):
        for bad in ("some", "quorum-0", "quorum-3", "quorum-x"):
            m = team_issues(team_node(policy=bad))
            self.assertTrue(has(m, "policy"), (bad, m))
        for good in ("first", "quorum-1", "quorum-2", "all"):
            self.assertEqual(team_issues(team_node(policy=good)), [], good)
        self.assertTrue(has(team_issues(team_node(policy=None)), "policy is required"))
        self.assertTrue(has(team_issues(team_node(deadline=None)), "deadline is required"))
        for bad in ("20-12-2026", "2026-13-40", "soon"):
            self.assertTrue(has(team_issues(team_node(deadline=bad)), "deadline"), bad)
        self.assertEqual(team_issues(team_node(deadline="2020-01-01")), [])  # never compared with today

    def test_first_quorum_all_resolution(self):
        a, m_, z = ("ayse", "a", "suggestion"), ("mehmet", "a", "suggestion"), ("zeynep", "a", "suggestion")
        cases = [  # (audience, policy, answers, answer, error text or None)
            ("[ayse, mehmet]", "first", [], "a", "policy is not met"),
            ("[ayse, mehmet]", "first", [a], "a", None),
            ("[ayse, mehmet]", "first", [a], None, None),
            ("[ayse, mehmet, zeynep]", "quorum-2", [a], "a", "policy is not met"),
            ("[ayse, mehmet, zeynep]", "quorum-2", [a, m_], "a", None),
            ("[ayse, mehmet]", "all", [a], "a", "policy is not met"),
            ("[ayse, mehmet]", "all", [a, m_], "a", None),
            ("[ayse, mehmet, zeynep]", "all", [a, m_, z], "a", None),
        ]
        for aud, pol, ans, final, want in cases:
            m = team_issues(team_node(audience=aud, policy=pol, answers=ans, answer=final))
            if want:
                self.assertTrue(has(m, want), (aud, pol, m))
            else:
                self.assertEqual(m, [], (aud, pol))

    def test_answer_lines(self):
        m = team_issues(team_node(answers=[("zeynep", "a", "user")]))
        self.assertTrue(has(m, "zeynep is not in the audience"), m)
        m = team_issues(team_node(answers=[("ayse", "a", "user"), ("ayse", "b", "user")]))
        self.assertTrue(has(m, "more than one answer from ayse"), m)
        m = team_issues(team_node(answers=[("ayse", "c", "suggestion")]))
        self.assertTrue(has(m, "answer 'c' from ayse is not in options"), m)
        self.assertEqual(team_issues(team_node(answers=[("ayse", "c", "user")])), [])

    def test_closed_with_missing_must_match(self):
        a = ("ayse", "a", "user")
        ok = team_node(policy="all", answers=[a], answer="a", extra="closed_with_missing: [mehmet]")
        self.assertEqual(team_issues(ok), [])
        for wrong in ("[zeynep]", "[ayse, mehmet]", "[]"):
            m = team_issues(team_node(policy="all", answers=[a], answer="a",
                                      extra="closed_with_missing: " + wrong))
            self.assertTrue(has(m, "closed_with_missing"), (wrong, m))
        # any policy may close with fewer answers after the deadline
        for pol in ("first", "quorum-2", "all"):
            self.assertEqual(team_issues(team_node(policy=pol, answers=[a], answer="a",
                                                   extra="closed_with_missing: [mehmet]")), [], pol)
        m = team_issues(team_node(policy="all", answers=[a], answer="a", deadline=None,
                                  extra="closed_with_missing: [mehmet]"))
        self.assertTrue(has(m, "closed_with_missing needs a deadline"), m)
        m = team_issues(team_node(policy="all", answers=[a, ("mehmet", "a", "user")], answer="a",
                                  extra="closed_with_missing: []"))
        self.assertTrue(has(m, "delete closed_with_missing"), m)

    def test_nobody_answered(self):
        def node(more="", **kw):
            return team_node(policy="first", reqs=False,
                             extra="closed_with_missing: [ayse, mehmet]\n" + more, **kw)

        self.assertEqual(team_issues(node(more="out_of_scope: [a]")), [])
        self.assertEqual(team_issues(node(more="no_requirement: nobody needs it")), [])
        m = team_issues(node())
        self.assertTrue(has(m, "needs out_of_scope or no_requirement"), m)
        for key in ("reqs: [REQ-pay-refund-limit]", "children: [N2]"):
            m = team_issues(node(more="out_of_scope: [a]\n" + key))
            self.assertTrue(has(m, "must not list children or reqs"), (key, m))
        m = team_issues(node(more="out_of_scope: [a]", answer="a"))
        self.assertTrue(has(m, "answer is not allowed when nobody answered"), m)
        self.assertEqual(team_issues(node(more="out_of_scope: [a]"), status="closed"), [])

    def test_answered_team_node_needs_resolution(self):
        a = [("ayse", "a", "user")]
        m = team_issues(team_node(answers=a, answer="a", reqs=False))
        self.assertTrue(has(m, "answered node needs"), m)
        self.assertEqual(team_issues(team_node(answers=a, answer="a", reqs=False, extra="no_requirement: x")), [])
        m = team_issues(team_node(answers=a, reqs=False), status="closed")
        self.assertTrue(has(m, "N1 is not answered"), m)
        self.assertEqual(team_issues(team_node(answers=a, answer="a"), status="closed"), [])

    def test_small_rules(self):
        m = team_issues(team_node(audience="[ayse, ayse]"))
        self.assertTrue(has(m, "more than once"), m)
        m = team_issues(team_node(policy="quorum-0", answers=[("ayse", "a", "user"), ("mehmet", "b", "user")],
                                  answer="a"))
        self.assertTrue(has(m, "policy 'quorum-0'") and not has(m, "answers differ"), m)
        m = team_issues(team_node(answers=[("ayse", "a", "user"), ("zeynep", "b", "user")], answer="a"))
        self.assertTrue(has(m, "zeynep is not in the audience") and not has(m, "answers differ"), m)
        for key in ("policy: first", "deadline: 2026-12-20", "closed_with_missing: [a]", "decision: merge"):
            m = issues({"refine/pay.md": tree(OK_NODE.replace("by: ayse\n", "by: ayse\n" + key + "\n"))})
            self.assertTrue(has(m, "used only with audience"), (key, m))
        m = team_issues(team_node(extra="decision: merge"))
        self.assertTrue(has(m, "decision 'merge' must look like"), m)

    def test_node_status(self):
        from reqlib.refine import node_status
        r = parse_refine("refine/pay.md", tree(team_node(
            audience="[ayse, mehmet]", policy="all", answers=[("ayse", "a", "user")])))
        n = r.node("N1")
        self.assertEqual(node_status(n), "waiting")
        n.answers.append(Answer("mehmet", "a", "user"))
        self.assertEqual(node_status(n), "agreed")
        n.answers[1] = Answer("mehmet", "b", "user")
        self.assertEqual(node_status(n), "disagreed")
        n.answers[:] = []
        self.assertEqual(node_status(n), "unanswered")

    def test_empty_answer_line_is_an_error(self):
        from reqlib.refine import node_status
        both = [("ayse", "# later", "user"), ("mehmet", '""', "user")]  # a comment only, and an empty text
        n = parse_refine("refine/pay.md", tree(team_node(answers=both))).node("N1")
        self.assertEqual(node_status(n), "unanswered")
        m = team_issues(team_node(answers=both))
        self.assertTrue(has(m, "answer from ayse is empty") and has(m, "answer from mehmet is empty"), m)
        m = team_issues(team_node(answers=[("ayse", "# later", "suggestion")]))
        self.assertTrue(has(m, "answer from ayse is empty"), m)
        m = team_issues(team_node(policy="all", answer="a",
                                  answers=[("ayse", "a", "user"), ("mehmet", '""', "user")]))
        self.assertTrue(has(m, "policy is not met") and not has(m, "answers differ"), m)

    def test_a_colour_code_needs_no_quotes(self):
        """'#' right before a character is data: the two answers are read in full, and they differ."""
        from reqlib.refine import node_status
        both = [("ayse", "#1A73E8", "user"), ("mehmet", "#FF0000", "user")]
        n = parse_refine("refine/pay.md", tree(team_node(answers=both))).node("N1")
        self.assertEqual([a.norm for a in n.answers], ["#1A73E8", "#FF0000"])
        self.assertEqual(node_status(n), "disagreed")

    def test_agreed_answer_must_match(self):
        two = [("ayse", "a, b", "user"), ("mehmet", " a, b ", "user")]
        self.assertEqual(team_issues(team_node(answers=two, answer="a, b")), [])
        m = team_issues(team_node(answers=two, answer="a"))
        self.assertTrue(has(m, "agreed answer 'a, b'"), m)

    def test_comma_option_settles_a_team_node(self):
        opts = '["Pay, then ship", "Ship first"]'
        for line, ans in (('["Pay, then ship"]', '["Pay, then ship"]'), ('"Pay, then ship"', '"Pay, then ship"')):
            two = [("ayse", line, "user"), ("mehmet", line, "user")]
            self.assertEqual(team_issues(team_node(options=opts, answers=two, answer=ans)), [], line)
        both = [("ayse", '["Pay, then ship"]', "suggestion"), ("mehmet", '["Pay, then ship"]', "suggestion")]
        self.assertEqual(team_issues(team_node(options=opts, answers=both, answer='["Pay, then ship"]')), [])
        m = team_issues(team_node(options=opts, answers=both, answer='["Ship first"]'))
        self.assertTrue(has(m, "must equal the agreed answer"), m)

    def test_disagreement_needs_vote(self):
        diff = [("ayse", "a", "user"), ("mehmet", "b", "user")]
        self.assertEqual(team_issues(team_node(answers=diff, policy="all")), [])
        m = team_issues(team_node(answers=diff, policy="all", answer="a"))
        self.assertTrue(has(m, "decision: vote: CONFLICT-<slug>"), m)
        m = team_issues(team_node(answers=diff, policy="all", answer="a", extra="decision: merge"))
        self.assertTrue(has(m, "decision: vote: CONFLICT-<slug>"), m)

    def test_answer_follows_vote_winner(self):
        diff = [("ayse", "a", "user"), ("mehmet", "b", "user")]
        opts = "---\noptions: [A, B]\n---\n# Options\n\n## A\naffects: []\nanswer: a\n\n## B\naffects: []\nanswer: b\n"

        def res(status, winner):
            return "---\nconflict: CONFLICT-x\nstatus: %s\nround: 1\nwinner: %s\nreview_required: []\n---\n# R\n" % (
                status, winner)

        def files(status="decided", winner="B"):
            return {"decisions/CONFLICT-x/options.md": opts, "decisions/CONFLICT-x/result.md": res(status, winner)}

        def node(answer):
            return team_node(answers=diff, policy="all", answer=answer, extra="decision: vote: CONFLICT-x")

        self.assertEqual(team_issues(node("b"), files()), [])
        m = team_issues(node("a"), files())
        self.assertTrue(has(m, "winner B"), m)
        m = team_issues(node("b"), files("tied", ""))
        self.assertTrue(has(m, "not decided"), m)
        m = team_issues(node("b"), {"decisions/CONFLICT-x/options.md": opts})
        self.assertTrue(has(m, "no result"), m)
        m = team_issues(node("b"))
        self.assertTrue(has(m, "CONFLICT-x"), m)
        noans = opts.replace("answer: b", "note: none")
        m = team_issues(node("b"), {**files(), "decisions/CONFLICT-x/options.md": noans})
        self.assertTrue(has(m, "winner B of CONFLICT-x has no answer"), m)
        m = team_issues(node("b"), {"decisions/CONFLICT-x/result.md": res("decided", "B")})
        self.assertTrue(has(m, "cannot be read"), m)
        quoted = opts.replace("answer: b", 'answer: "#1A73E8"  # note')
        self.assertEqual(team_issues(node('"#1A73E8"'), {**files(), "decisions/CONFLICT-x/options.md": quoted}), [])
        m = team_issues(node("b").replace("CONFLICT-x", "nonsense"))
        self.assertTrue(has(m, "decision"), m)


if __name__ == "__main__":
    unittest.main()
