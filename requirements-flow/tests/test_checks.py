from __future__ import annotations

import unittest

from helpers import base_files, make_repo, req_text
from reqlib.checks import check_inbox, check_requirements, find_cycles
from reqlib.model import (load_absolutes, load_config, load_glossary, load_requirements, load_smells, load_team,
                          load_terms)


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

    def test_assumptions_need_review_by_once_approved(self):
        def errs(**kw):
            return msgs(run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(
                assumptions="- Refunds are in TRY only.", **kw)}), "error")
        self.assertEqual(errs(), [])  # a draft may still wait for the release that revisits it
        self.assertTrue(any("requires review_by" in m for m in errs(status="approved", release="2026-S50")))
        self.assertEqual(errs(status="approved", release="2026-S50", review_by="2026-S51"), [])

    def _warns(self, lang="en", absolutes=(), **kw):
        base = base_files() if lang == "en" else {**base_files(), "req.config": "lang: tr\n", "smells-tr.txt": "hızlı\n"}
        repo = make_repo({**base, "reqs/pay/REQ-pay-refund-limit.md": req_text(**kw)})
        reqs, _ = load_requirements(repo, ".")
        issues = check_requirements(reqs, load_team(repo, "."), load_glossary(repo, "."),
                                    load_smells(repo, ".", lang), lang, ".", absolutes)
        self.assertEqual(msgs(issues, "error"), [])
        return msgs(issues, "warning")

    def test_absolute_term_warns(self):
        w = self._warns(absolutes=["always", "100%"], statement="The system shall always reject 100% of late refunds.")
        self.assertEqual(sorted(m.split(";")[0] for m in w), ["absolute term '100%'", "absolute term 'always'"])
        self.assertEqual(self._warns(statement="The system shall always reject late refunds."), [])  # no list, no warning

    def test_absolutes_file_is_optional(self):
        repo = make_repo({**base_files(), "absolutes-en.txt": "# absolute terms\nalways\n\nnever\n"})
        self.assertEqual(load_absolutes(repo, ".", "en"), ["always", "never"])
        self.assertEqual(load_absolutes(make_repo(base_files()), ".", "en"), [])

    def test_two_obligations_warn(self):
        w = self._warns(statement="The system shall reject the refund and shall tell the user.")
        self.assertTrue(any("2 obligations" in m for m in w), w)
        self.assertEqual(self._warns(statement="The system shall reject the refund and tell the user."), [])
        w = self._warns("tr", statement="Sistem iadeyi reddetmeli ve kullanıcıya bildirmelidir.")
        self.assertTrue(any("2 obligations" in m for m in w), w)
        # 'temeli' is a noun: only a clause-final '-meli' counts
        self.assertEqual(self._warns("tr", statement="Sistem ödeme temeli üzerinde çalışmalıdır."), [])

    def test_quality_requirement_needs_a_number(self):
        crit = "[AC1] Given a search, when it runs, then the result shows. (test: integration)"
        w = self._warns(type="quality", statement="The system shall answer a search.", criterion=crit)
        self.assertTrue(any("states no number" in m for m in w), w)
        self.assertEqual(self._warns(type="quality", statement="The system shall answer a search within 2 s.",
                                     criterion=crit), [])

    def test_template_placeholder_warns(self):
        for kw in ({"statement": "When <trigger>, the system shall <response>."},
                   {"criterion": "[AC1] Given ..., when ..., then ... (test: unit)"}):
            self.assertTrue(any("placeholder" in m for m in self._warns(**kw)), kw)
        self.assertEqual(self._warns(statement="The system shall reject a refund when total < 5 and > 3."), [])

    def test_turkish_ne_zaman_calque_warns(self):
        w = self._warns("tr", statement="Ne zaman bir iade istenirse, sistem iadeyi reddetmelidir.")
        self.assertTrue(any("Ne zaman" in m for m in w), w)
        self.assertEqual(self._warns("tr", statement="Bir iade istendiğinde, sistem iadeyi reddetmelidir."), [])

    def test_empty_rationale_warns_only_on_a_draft_with_the_section(self):
        self.assertTrue(any("rationale is empty" in m for m in self._warns(rationale="")))
        self.assertEqual(self._warns(rationale="A refund above the order total loses money."), [])
        self.assertEqual(self._warns(rationale="", status="approved", release="2026-S50"), [])
        self.assertEqual(self._warns(), [])  # no section at all: a hand-written file

    def test_glossary_with_definition_column(self):
        glossary = ("# Glossary\n\n| term | definition | forbidden |\n|---|---|---|\n"
                    "| user | A person with an account. | customer, client |\n| order | A paid basket. | |\n")
        base = {**base_files(), "glossary.md": glossary}
        issues = run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(
            statement="When a Customer asks, the system shall refund the person.")}, base)
        self.assertEqual(msgs(issues, "error"), ["forbidden term 'customer'; use 'user'"])
        repo = make_repo(base)
        self.assertEqual(load_terms(repo, "."), {"user": "A person with an account.", "order": "A paid basket."})
        self.assertEqual(load_terms(make_repo(base_files()), "."), {"user": ""})  # two columns: no definitions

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
