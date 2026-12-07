from __future__ import annotations

import unittest

from helpers import base_files, make_repo, req_text
from reqlib.checks import check_inbox, check_requirements, find_cycles
from reqlib.model import load_config, load_glossary, load_requirements, load_smells, load_team


def load(files, base=None):
    return load_requirements(make_repo({**(base or base_files()), **files}), ".")[0]


def run_checks(files, base=None):
    repo = make_repo({**(base or base_files()), **files})
    reqs, _ = load_requirements(repo, ".")
    lang = load_config(repo, ".")["lang"]
    return check_requirements(reqs, load_team(repo, "."), load_glossary(repo, "."), load_smells(repo, ".", lang), lang)


def run_checks_tr(files):
    base = {**base_files(), "req.config": "lang: tr\n", "smells-tr.txt": "hızlı\n"}
    return run_checks(files, base)


def msgs(issues, level):
    return [i.message for i in issues if i.level == level]


class ChecksTest(unittest.TestCase):
    def test_clean_requirement_has_no_issues(self):
        self.assertEqual(run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text()}), [])

    def test_v2_requirement_is_clean(self):
        self.assertEqual(run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text()}), [])

    def test_size_and_refine_required(self):
        errs = msgs(run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(size=None, refine=None)}), "error")
        self.assertTrue(any("'size'" in m for m in errs))
        self.assertTrue(any("'refine'" in m for m in errs))

    def test_bad_size_and_refine_format(self):
        errs = msgs(run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(size="XXL", refine="shop#3")}), "error")
        self.assertEqual(len(errs), 2)

    def test_approved_requires_small_size(self):
        errs = msgs(run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(
            status="approved", release="2026-S50", size="M")}), "error")
        self.assertTrue(any("too large" in m for m in errs))

    def test_ac_label_and_layer_required(self):
        for crit in ("- Given x, when y, then z.",
                     "- [AC1] a (test: unit)\n- [AC1] b (test: e2e)",
                     "- [AC1] a (test: smoke)"):
            errs = msgs(run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(criteria=crit)}), "error")
            self.assertEqual(len(errs), 1, crit)

    def test_statement_style_warnings(self):
        def warns(stmt):
            return msgs(run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(statement=stmt)}), "warning")
        long = "The system shall " + " ".join(["word"] * 28) + "."
        self.assertEqual(len(long.split()), 31)
        self.assertTrue(any("31 words" in m for m in warns(long)))
        self.assertTrue(any("one sentence" in m for m in warns("The system shall a. The system shall b.")))
        self.assertFalse(any("one sentence" in m for m in warns("The system shall charge 120.00 TRY.")))

    def test_id_must_match_file_and_area(self):
        issues = run_checks({"reqs/pay/REQ-pay-x.md": req_text(id="REQ-ops-y", area="ops")})
        errs = " ".join(msgs(issues, "error"))
        self.assertIn("file name", errs)
        self.assertIn("area", errs)

    def test_duplicate_ids(self):
        issues = run_checks({"reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a"),
                             "reqs/pay/sub/REQ-pay-a.md": req_text(id="REQ-pay-a")})
        self.assertTrue(any("duplicate" in m for m in msgs(issues, "error")))

    def test_unknown_author_and_reference(self):
        issues = run_checks({"reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a", author="bob", depends_on="[REQ-pay-missing]")})
        errs = " ".join(msgs(issues, "error"))
        self.assertIn("bob", errs)
        self.assertIn("REQ-pay-missing", errs)

    def test_cycle_reported_once(self):
        files = {"reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a", depends_on="[REQ-pay-b]"),
                 "reqs/pay/REQ-pay-b.md": req_text(id="REQ-pay-b", depends_on="[REQ-pay-a]")}
        self.assertEqual(find_cycles(load(files)), [["REQ-pay-a", "REQ-pay-b"]])
        self.assertEqual(sum("cycle" in m for m in msgs(run_checks(files), "error")), 1)

    def test_approved_needs_release_answers_and_criteria(self):
        issues = run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(
            status="approved", release="", questions="- [ ] Partial? (owner: mehmet)", criteria="")})
        self.assertEqual(len(msgs(issues, "error")), 3)

    def test_supersedes_requires_superseded_status(self):
        issues = run_checks({"reqs/pay/REQ-pay-old.md": req_text(id="REQ-pay-old", status="approved", release="2026-S50"),
                             "reqs/pay/REQ-pay-new.md": req_text(id="REQ-pay-new", supersedes="REQ-pay-old")})
        self.assertTrue(any("superseded" in m for m in msgs(issues, "error")))

    def test_glossary_synonym_is_error(self):
        issues = run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(statement="When a Customer asks, the system shall refund.")})
        self.assertTrue(any("user" in m for m in msgs(issues, "error")))

    def test_smell_is_warning_only(self):
        issues = run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(statement="The system shall respond fast.")})
        self.assertEqual(msgs(issues, "error"), [])
        self.assertEqual(len(msgs(issues, "warning")), 1)

    def test_turkish_smell_and_ears(self):
        issues = run_checks_tr({"reqs/pay/REQ-pay-refund-limit.md": req_text(statement="Sistem HIZLI yanıt vermelidir.")})
        self.assertEqual(len(msgs(issues, "warning")), 1)

    def test_inbox_markers(self):
        repo = make_repo({**base_files(), "inbox/ayse-2026-12-07.md": "- refund limit → REQ-pay-a\n- old bug -> skip: bug\n- unmarked\n"})
        self.assertEqual([i.level for i in check_inbox(repo, ".")], ["warning"])
        self.assertEqual([i.level for i in check_inbox(repo, ".", strict=True)], ["error"])

    def test_area_folder_anchored_on_root(self):
        for root in ("reqs", "docs/reqs"):
            base = {root + "/" + k: v for k, v in base_files().items()}
            repo = make_repo({**base, root + "/reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a"),
                              root + "/reqs/REQ-pay-b.md": req_text(id="REQ-pay-b")})
            reqs, _ = load_requirements(repo, root)
            issues = check_requirements(reqs, load_team(repo, root), {}, [], "en", root)
            self.assertEqual([(i.where, i.message) for i in issues],
                             [(root + "/reqs/REQ-pay-b.md", "folder '' does not match area 'pay'")], root)

    def test_non_utf8_files_are_errors(self):
        bad = "- iade sınırı\n".encode("cp1254")
        repo = make_repo({**base_files(), "reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a")})
        (repo / "reqs/pay/REQ-pay-a.md").write_bytes(req_text(id="REQ-pay-a", title="İade").encode("cp1254"))
        (repo / "inbox").mkdir()
        (repo / "inbox/x.md").write_bytes(bad)
        reqs, issues = load_requirements(repo, ".")
        self.assertEqual([(i.level, i.where) for i in issues], [("error", "reqs/pay/REQ-pay-a.md")])
        self.assertIn("UTF-8", issues[0].message)
        inbox = check_inbox(repo, ".")
        self.assertEqual([(i.level, i.where) for i in inbox], [("error", "inbox/x.md")])


if __name__ == "__main__":
    unittest.main()
