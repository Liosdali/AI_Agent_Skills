from __future__ import annotations

import shutil
import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from helpers import TOOLS, base_files, make_repo, refine_for, req_text
from reqlib.build import compile_errors, compile_release
from reqlib.refine import Node, Refine
from reqlib.model import Requirement, parse_frontmatter, parse_sections
from test_cli import run_req

GOLDEN = Path(__file__).resolve().parent / "golden"
X = "2026-S50"


def R(id, status="approved", release=X, **kw):
    area = id.split("-")[1]
    extra = {k: kw.pop(k) for k in ("depends_on", "supersedes", "review_by", "questions") if k in kw}
    fm, body = parse_frontmatter(req_text(id=id, area=area, status=status, release=release,
                                          title="Title of " + id, **dict(extra, **kw)))
    if "review_by" in extra:
        fm["review_by"] = extra["review_by"]  # req_text has no review_by slot
    return Requirement("reqs/%s/%s.md" % (area, id), fm, parse_sections(body))


def RF(rid="RF-pay", status="closed", oos=("b item", "a item")):
    return Refine("refines/%s.md" % rid, {"id": rid, "status": status}, "",
                  [Node("N1", "T", 1, {"out_of_scope": list(oos)})])


def fixture():
    a, b = R("REQ-pay-a"), R("REQ-pay-b")
    c = R("REQ-pay-c", depends_on="[REQ-pay-a]")
    d = R("REQ-pay-d", supersedes="REQ-pay-old")
    old = R("REQ-pay-old", status="superseded")
    e = R("REQ-pay-e", status="draft", release="2026-S51", review_by=X)
    a.sections["Rationale"] = "Because."
    return [c, e, d, old, b, a]


class BuildTest(unittest.TestCase):
    def test_golden_output(self):
        out = compile_release(fixture(), [{"conflict": "CONFLICT-x", "status": "decided", "winner": "A",
                                           "affects": ["REQ-pay-b"], "objections_kept": 2},
                                          {"conflict": "CONFLICT-y", "status": "decided", "winner": "B",
                                           "affects": ["REQ-other"], "objections_kept": 0},
                                          {"conflict": "CONFLICT-z", "status": "tied", "winner": "",
                                           "affects": ["REQ-pay-b"], "objections_kept": 0}], X, "h", [RF()])
        self.assertEqual(out, (GOLDEN / "2026-S50.md").read_text(encoding="utf-8"))

    def test_deterministic_with_shuffled_input(self):
        reqs = fixture()
        self.assertEqual(compile_release(reqs, [], X, "h", [RF()]), compile_release(list(reversed(reqs)), [], X, "h", [RF()]))

    def test_draft_in_release_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", status="draft")], X, [RF()]))

    def test_open_question_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", questions="- [ ] who?")], X, [RF()]))
        self.assertFalse(compile_errors([R("REQ-pay-a", questions="- [x] who? me")], X, [RF()]))

    def test_dependency_in_later_release_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", depends_on="[REQ-pay-b]"),
                                        R("REQ-pay-b", release="2026-S51")], X, [RF()]))

    def test_dependency_not_approved_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", depends_on="[REQ-pay-b]"),
                                        R("REQ-pay-b", status="draft", release="")], X, [RF()]))

    def test_dependency_in_earlier_release_ok(self):
        self.assertFalse(compile_errors([R("REQ-pay-a", depends_on="[REQ-pay-b]"),
                                         R("REQ-pay-b", status="done", release="2026-S49")], X, [RF()]))

    def test_cycle_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", depends_on="[REQ-pay-b]"),
                                        R("REQ-pay-b", depends_on="[REQ-pay-a]")], X, [RF()]))

    def test_out_of_scope_section(self):
        out = compile_release([R("REQ-pay-a"), R("REQ-pay-b")], [], X, "h", [RF()])
        self.assertIn("## Out of scope\n\n- a item (RF-pay#N1)\n- b item (RF-pay#N1)\n", out)
        self.assertEqual(out.count("a item"), 1)
        self.assertLess(out.index("## Requirements"), out.index("## Out of scope"))

    def test_no_out_of_scope_section_when_empty(self):
        self.assertNotIn("## Out of scope", compile_release([R("REQ-pay-a")], [], X, "h", [RF(oos=())]))

    def test_scalar_out_of_scope(self):
        rf = RF()
        rf.nodes[0].fields["out_of_scope"] = "shipment tracking"
        out = compile_release([R("REQ-pay-a")], [], X, "h", [rf])
        self.assertIn("\n- shipment tracking (RF-pay#N1)\n", out)
        self.assertNotIn("- s (", out)

    def test_same_item_in_two_nodes_gives_two_lines(self):
        rf = RF()
        rf.nodes.append(Node("N2", "T2", 5, {"out_of_scope": ["a item"]}))
        out = compile_release([R("REQ-pay-a")], [], X, "h", [rf])
        self.assertIn("- a item (RF-pay#N1)\n- a item (RF-pay#N2)\n- b item (RF-pay#N1)", out)

    def test_assumptions_section(self):
        a = R("REQ-pay-a", review_by="2026-S51")
        a.sections["Assumptions"] = "- Refunds are in TRY only.\n- One refund per order."
        out = compile_release([R("REQ-pay-b"), a], [], X, "h", [RF()])
        self.assertIn("## Assumptions\n\n- REQ-pay-a · Refunds are in TRY only.\n- REQ-pay-a · One refund per order.\n", out)
        self.assertLess(out.index("## Out of scope"), out.index("\n## Assumptions"))
        self.assertNotIn("Assumptions", compile_release([R("REQ-pay-b")], [], X, "h", [RF()]))

    def test_missing_refine_file_fails(self):
        errs = compile_errors([R("REQ-pay-a")], X, [])
        self.assertTrue(any("names no refine file" in i.message for i in errs))

    def test_missing_refine_node_fails(self):
        errs = compile_errors([R("REQ-pay-a", refine="RF-pay#N9")], X, [RF()])
        self.assertTrue(any("names no such node" in i.message for i in errs))

    def test_malformed_or_empty_refine_fails(self):
        for v in ("", "RF-pay", "nonsense"):
            errs = compile_errors([R("REQ-pay-a", refine=v)], X, [RF()])
            self.assertTrue(any("not a valid" in i.message for i in errs), v)

    def test_open_refine_blocks_compile(self):
        errs = compile_errors([R("REQ-pay-a")], X, [RF(status="open")])
        self.assertTrue(any("refine file RF-pay is not closed" in i.message for i in errs))

    def test_cli(self):
        files = base_files()
        files["refine/pay.md"] = refine_for(["REQ-pay-a"])  # compile runs the check first
        files["reqs/pay/REQ-pay-a.md"] = req_text(id="REQ-pay-a", status="approved", release=X)
        repo = make_repo(files)
        shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        code, out, _ = run_req(repo, "compile", "--release", X, "--stdout")
        self.assertEqual(code, 0, out)
        self.assertIn("### REQ-pay-a · Refund limit", out)
        code, _, _ = run_req(repo, "compile", "--release", X)
        self.assertEqual(code, 0)
        self.assertEqual((repo / "releases" / (X + ".md")).read_bytes(), out.encode("utf-8"))

    def test_cli_writes_nothing_on_error(self):
        files = base_files()
        files["reqs/pay/REQ-pay-a.md"] = req_text(id="REQ-pay-a", status="draft", release=X)
        repo = make_repo(files)
        shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        code, out, _ = run_req(repo, "compile", "--release", X)
        self.assertEqual(code, 1)
        self.assertIn("error:", out)
        self.assertFalse((repo / "releases" / (X + ".md")).exists())


if __name__ == "__main__":
    unittest.main()
