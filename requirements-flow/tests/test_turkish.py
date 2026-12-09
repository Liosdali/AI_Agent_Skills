"""2.6.0: the Turkish checks. A listed word is found with an ending that keeps its sense, a word that only starts
like a listed one is left alone, and the modal is the predicate of the clause. The probes in samples/tr-probes.txt
are run against the kit's own Turkish lists, and the counts of the run are asserted here: a change of the rule
or of a list that loses a probe shows as a changed number."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from helpers import TEMPLATE, base_files, make_repo, req_text
from reqlib.checks import EARS, MODAL, _words, check_inbox, check_requirements
from reqlib.model import load_absolutes, load_glossary, load_requirements, load_smells, load_team
from reqlib.overview import pr_lines
from reqlib.refine import load_refines
from reqlib.report import hashes, parse_report, report_path
from reqlib.review import parse_review, to_review
from test_cli import run_req
from test_samples import BRANCH, _repo, pr_repo

PROBES = Path(__file__).resolve().parent / "samples" / "tr-probes.txt"
_FOUND = re.compile(r"^(?:vague word|absolute term) '([^']+)'")


def lists() -> dict:
    return {name: (TEMPLATE / name).read_text(encoding="utf-8") for name in ("smells-tr.txt", "absolutes-tr.txt")}


def probes():
    for n, line in enumerate(PROBES.read_text(encoding="utf-8").split("\n"), start=1):
        if line.strip() and not line.startswith("#"):
            words, modal, statement = (c.strip() for c in line.split("|", 2))
            yield n, ([] if words == "-" else [w.strip() for w in words.split(",")]), modal == "yes", statement


def warnings(statement: str) -> list:
    repo = make_repo({**base_files(), **lists(), "req.config": "lang: tr\n",
                      "reqs/pay/REQ-pay-refund-limit.md": req_text(statement=statement)})
    reqs, _ = load_requirements(repo, ".")
    issues = check_requirements(reqs, load_team(repo, "."), load_glossary(repo, "."), load_smells(repo, ".", "tr"),
                                "tr", ".", load_absolutes(repo, ".", "tr"))
    return [i.message for i in issues if i.level == "warning"]


class WordTest(unittest.TestCase):
    def found(self, text: str, words: list) -> list:
        return _words(text, words, "tr")

    def test_a_listed_word_is_found_with_the_copula_the_conditional_and_the_adverb_ending(self):
        for text in ("Sistem hızlıdır.", "Sistem hızlıysa bekler.", "hızlıyken", "HIZLIDIR", "Sistem hızlı."):
            self.assertEqual(self.found(text, ["hızlı"]), ["hızlı"], text)
        self.assertEqual(self.found("Rapor uygunsa gönderilir.", ["uygun"]), ["uygun"])
        self.assertEqual(self.found("Arama verimlidir.", ["verimli"]), ["verimli"])
        self.assertEqual(self.found("Sistem basitçe gösterir.", ["basit"]), ["basit"])
        self.assertEqual(self.found("İşlem çabuktur.", ["çabuk"]), ["çabuk"])

    def test_a_derivation_is_another_word(self):
        for text, word in (("Sistem erişim sağlamalıdır.", "sağlam"), ("etkinlik kaydı", "etkin"),
                           ("uygulama sürümü", "uygun"), ("işlemi hızlandırır", "hızlı"),
                           ("girişi kolaylaştırır", "kolay"), ("yeterlilik belgesi", "yeterli"),
                           ("bazıları için", "bazı"), ("güçlükle", "güçlü")):
            self.assertEqual(self.found(text, [word]), [], text)

    def test_a_place_is_reported_once_under_the_longer_word(self):
        self.assertEqual(self.found("Sistem hızlıca yanıt verir.", ["hızlı", "hızlıca"]), ["hızlıca"])
        self.assertEqual(self.found("Sistem hızlıca ve hızlı yanıt verir.", ["hızlı", "hızlıca"]), ["hızlı", "hızlıca"])

    def test_a_forbidden_term_and_an_english_word_are_matched_as_before(self):
        self.assertEqual(_words("müşteridir", ["müşteri"], "tr", inflected=True), [])  # an error rests on no guess
        self.assertEqual(_words("müşteri arar", ["müşteri"], "tr", inflected=True), ["müşteri"])
        self.assertEqual(_words("the fastest reply", ["fast"], "en"), [])
        self.assertEqual(_words("two customers", ["customer"], "en", inflected=True), ["customer"])


class ModalTest(unittest.TestCase):
    def test_the_modal_is_the_predicate_of_its_clause(self):
        for text, n in (("Sistem toplamı göstermelidir.", 1), ("Kullanıcılar onay vermelidirler.", 1),
                        ("Sistem toplamı göstermeli.", 1), ("Sistem iadeyi reddetmeli ve kullanıcıya bildirmelidir.", 2),
                        ("Sistemin temeli sağlamdır.", 0), ("Sistem toplamı gösterir.", 0),
                        ("Sistem ödeme temeli üzerinde çalışmalıdır.", 1)):
            self.assertEqual(len(MODAL["tr"].findall(text)), n, text)
            self.assertEqual(bool(EARS["tr"].search(text)), n > 0, text)  # one form for both checks

    def test_a_statement_without_the_predicate_gets_the_warning(self):
        self.assertIn("statement does not follow the EARS pattern (tr)", warnings("Sistemin temeli sağlamdır."))
        self.assertEqual(warnings("Kullanıcılar onay vermelidirler."), [])


class ProbeTest(unittest.TestCase):
    """The measurement the plan asks for: how many listed words the check misses, and how many it reports
    where none stands, on the probe sentences."""

    def test_the_lists_of_the_template_hold_the_new_words(self):
        smells = lists()["smells-tr.txt"].split("\n")
        absolutes = lists()["absolutes-tr.txt"].split("\n")
        for w in ("bazen", "gerekli", "ilgili"):
            self.assertIn(w, smells)
        for w in ("hemen", "derhal"):
            self.assertIn(w, absolutes)

    def test_the_probes(self):
        expected = missed = wrong = modal_off = n = 0
        report = []
        for line, words, modal, statement in probes():
            n += 1
            got_w = warnings(statement)
            got = sorted(m.group(1) for m in map(_FOUND.match, got_w) if m)
            expected += len(words)
            lost = [w for w in words if w not in got]
            extra = [w for w in got if w not in words]
            missed += len(lost)
            wrong += len(extra)
            has_modal = "statement does not follow the EARS pattern (tr)" not in got_w
            if has_modal != modal:
                modal_off += 1
            if lost or extra or has_modal != modal:
                report.append("line %d: %s -> missed %s, wrong %s, modal %s" % (line, statement, lost, extra, has_modal))
        self.assertEqual(report, [])
        # the numbers that the README and the changelog give for this version
        self.assertEqual((n, expected, missed, wrong, modal_off), (53, 31, 0, 0, 0))


class SampleTest(unittest.TestCase):
    """samples/iade: what a Turkish team has after req-write and req-check. The request came as meeting notes, a
    stakeholder gave two answers that a teammate wrote down, and one answer is an amount with a comma."""
    DOC = "inbox/docs/ayse-2026-12-01-iade-toplantisi.md"

    def test_the_sample_passes_the_check_without_a_warning(self):
        repo = _repo("iade")
        code, out, err = run_req(repo, "check")
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 error(s), 0 warning(s)", out)  # a warning would teach bad style
        for name in ("smells-tr.txt", "absolutes-tr.txt"):  # the sample is judged by the lists the kit installs
            self.assertEqual((repo / name).read_text(encoding="utf-8"), lists()[name], name)
        reqs, _ = load_requirements(repo, ".")
        self.assertEqual([r.id for r in reqs], ["REQ-odeme-iade-onayi", "REQ-odeme-iade-suresi"])
        for r in reqs:
            self.assertRegex(r.id, r"^REQ-[a-z0-9-]+$")  # an ASCII ID; the title keeps the Turkish letters
            self.assertNotRegex(r.id, r"\d")             # and no value in it
            self.assertEqual(len(MODAL["tr"].findall(r.sections["Statement"])), 1, r.id)
            self.assertNotRegex(r.sections["Acceptance criteria"], r"(?i)\b(given|when|then)\b")
            self.assertEqual((r._s("stakeholder"), r.size), ("selin", "S"), r.id)
        self.assertEqual([r._s("priority") for r in reqs], ["should", "must"])
        self.assertIn("1.500,00 TL", reqs[0].sections["Statement"])

    def test_what_the_trees_record(self):
        repo = _repo("iade")
        refines, issues = load_refines(repo, ".")
        self.assertEqual(issues, [])
        by_id = {r.id: r for r in refines}
        self.assertEqual(sorted(by_id), ["RF-iade-onayi", "RF-iade-suresi"])
        for r in refines:
            self.assertEqual((r.status, r.node("N0").fields.get("source")), ("closed", "user"), r.id)
            self.assertIn("(%s#L" % self.DOC, r.request)  # the request is the quote, with its place
            scope = r.node("N1")  # the need first, then the scope question; what was cut is on record
            self.assertEqual((r.node("N0").title, scope.title, scope.fields["parent"], scope.fields["children"]),
                             ("İhtiyaç", "Sürüm kapsamı", "N0", ["N2"]), r.id)
            self.assertEqual(len(scope.fields["out_of_scope"]), 1, r.id)
        limit = by_id["RF-iade-onayi"].node("N2")
        self.assertEqual(limit.fields["answer"], "1.500,00 TL")  # one value, not two
        self.assertEqual(limit.fields["options"], ["1.000,00 TL", "1.500,00 TL", "2.500,00 TL"])
        self.assertNotIn("recommended", limit.fields)  # a refund rule is a policy question: no recommendation
        for node in (limit, by_id["RF-iade-suresi"].node("N2")):
            self.assertEqual((node.fields["by"], node.fields["via"], node.fields["source"]),
                             ("selin", "ayse", "suggestion"))
        team = {m.handle: m.role for m in load_team(repo, ".")}
        self.assertEqual(team, {"ayse": "", "mehmet": "", "selin": "stakeholder"})
        # every inbox item quotes the meeting notes, and the quotes stand where the items say
        items = (repo / "inbox/ayse-2026-12-01.md").read_text(encoding="utf-8").strip().split("\n")
        self.assertEqual([("(%s#L%d)" % (self.DOC, n)) in line for n, line in zip((5, 6, 7), items)], [True] * 3)
        self.assertEqual(check_inbox(repo, ".", strict=True), [])

    def test_the_sample_as_a_pull_request(self):
        repo = pr_repo("iade")
        reqs, _ = load_requirements(repo, ".")
        code, out, err = run_req(repo, "check", "--base", "main")
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 error(s), 0 warning(s)", out)
        review = parse_review((repo / report_path(repo, ".", BRANCH["iade"], "review")).read_text(encoding="utf-8"))
        self.assertEqual(review.entries, {r.id: h for r, h in to_review(repo, ".", "main", reqs)})
        rep = parse_report((repo / report_path(repo, ".", BRANCH["iade"])).read_text(encoding="utf-8"))
        self.assertEqual((rep.base_hash, rep.head_hash), hashes(repo, ".", "main"))
        text = "\n".join(pr_lines(repo, ".", "main", reqs))
        self.assertIn("## Source documents\n- %s · 3 inbox item(s) quote it" % self.DOC, text)
        self.assertIn("## Answers passed on\n- RF-iade-onayi#N2 · Onay sınırı · answer of selin, passed on by ayse\n"
                      "- RF-iade-suresi#N2 · İade süresi · answer of selin, passed on by ayse", text)
        self.assertIn("- RF-iade-suresi · request of ayse · the finished statements confirmed by selin", text)
        self.assertIn("- RF-iade-onayi#N2 · Onay sınırı · 1.500,00 TL → REQ-odeme-iade-onayi", text)


if __name__ == "__main__":
    unittest.main()
