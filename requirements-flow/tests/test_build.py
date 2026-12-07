from __future__ import annotations

import shutil
import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets up sys.path)
from helpers import TOOLS, base_files, git, make_repo, req_text
from reqlib.build import compile_errors, compile_release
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


def fixture():
    a, b = R("REQ-pay-a"), R("REQ-pay-b")
    c = R("REQ-pay-c", depends_on="[REQ-pay-a]")
    d = R("REQ-pay-d", supersedes="REQ-pay-old")
    old = R("REQ-pay-old", status="superseded")
    e = R("REQ-pay-e", status="draft", release="2026-S51", review_by=X)
    a.sections["Rationale"] = "Because."
    return [c, e, d, old, b, a]


class BuildTest(unittest.TestCase):
    @unittest.expectedFailure  # regenerated in Task 6
    def test_golden_output(self):
        out = compile_release(fixture(), [{"conflict": "CONFLICT-x", "status": "decided", "winner": "A",
                                           "affects": ["REQ-pay-b"], "objections_kept": 2},
                                          {"conflict": "CONFLICT-y", "status": "decided", "winner": "B",
                                           "affects": ["REQ-other"], "objections_kept": 0},
                                          {"conflict": "CONFLICT-z", "status": "tied", "winner": "",
                                           "affects": ["REQ-pay-b"], "objections_kept": 0}], X, "h")
        self.assertEqual(out, (GOLDEN / "2026-S50.md").read_text(encoding="utf-8"))

    def test_deterministic_with_shuffled_input(self):
        reqs = fixture()
        self.assertEqual(compile_release(reqs, [], X, "h"), compile_release(list(reversed(reqs)), [], X, "h"))

    def test_draft_in_release_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", status="draft")], X))

    def test_open_question_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", questions="- [ ] who?")], X))
        self.assertFalse(compile_errors([R("REQ-pay-a", questions="- [x] who? me")], X))

    def test_dependency_in_later_release_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", depends_on="[REQ-pay-b]"),
                                        R("REQ-pay-b", release="2026-S51")], X))

    def test_dependency_not_approved_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", depends_on="[REQ-pay-b]"),
                                        R("REQ-pay-b", status="draft", release="")], X))

    def test_dependency_in_earlier_release_ok(self):
        self.assertFalse(compile_errors([R("REQ-pay-a", depends_on="[REQ-pay-b]"),
                                         R("REQ-pay-b", status="done", release="2026-S49")], X))

    def test_cycle_fails(self):
        self.assertTrue(compile_errors([R("REQ-pay-a", depends_on="[REQ-pay-b]"),
                                        R("REQ-pay-b", depends_on="[REQ-pay-a]")], X))

    def test_cli(self):
        files = base_files()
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
