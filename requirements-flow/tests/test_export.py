"""2.6.0: the optional fields priority, stakeholder and parent; history; the JSON views (check, status, trace,
export); metrics; an inbox item that quotes a saved document; an answer with a comma in it."""
from __future__ import annotations

import json
import os
import shutil
import unittest
from contextlib import contextmanager
from datetime import date

from helpers import TOOLS, base_files, git, make_repo, refine_for, req_text, write
from reqlib.build import _requirement
from reqlib.checks import check_inbox, check_requirements
from reqlib.export import export_data, history_lines, metrics_data, metrics_lines
from reqlib.model import AC, load_glossary, load_requirements, load_smells, load_team
from reqlib.overview import answer_stats, impact_lines, pr_lines
from reqlib.refine import answer_values, check_refines, load_refines
from reqlib.review import review_hash
from reqlib.trace import ReleaseReq, trace_data, trace_lines
from test_cli import run_req

ID = "REQ-pay-refund-limit"
PATH = "reqs/pay/%s.md" % ID
OPEN = "\n## N2 · Refund window\nquestion: For how many days is a refund open?\nowner: mehmet\n"


def issues_of(files: dict) -> list:
    repo = make_repo({**base_files(), **files})
    reqs, _ = load_requirements(repo, ".")
    return check_requirements(reqs, load_team(repo, "."), load_glossary(repo, "."), load_smells(repo, ".", "en"), "en")


def messages(files: dict, level: str = "error") -> list:
    return [i.message for i in issues_of(files) if i.level == level]


def with_tools(files: dict):
    repo = make_repo({**base_files(), **files})
    shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    return repo


@contextmanager
def on(day: str):
    """Commits made inside carry this day."""
    keys = ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")
    before = {k: os.environ.get(k) for k in keys}
    for k in keys:
        os.environ[k] = day + "T12:00:00+00:00"
    try:
        yield
    finally:
        for k, v in before.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


class FieldsTest(unittest.TestCase):
    def test_priority_is_one_of_three(self):
        self.assertEqual(messages({PATH: req_text(priority="must")}), [])
        self.assertEqual(messages({PATH: req_text(priority="")}), [])  # the empty line of the template
        self.assertEqual(messages({PATH: req_text(priority="high")}),
                         ["bad priority 'high' (allowed: must, should, could)"])

    def test_stakeholder_is_a_person_of_team_md(self):
        self.assertEqual(messages({PATH: req_text(stakeholder="mehmet")}), [])
        self.assertEqual(messages({PATH: req_text(stakeholder="finance")}),
                         ["stakeholder 'finance' is not a handle in team.md"])

    def test_parent_names_another_requirement_and_makes_no_cycle(self):
        child = "reqs/pay/REQ-pay-refund-limit-message.md"
        both = {PATH: req_text(), child: req_text(id="REQ-pay-refund-limit-message", parent=ID)}
        self.assertEqual(messages(both), [])
        self.assertEqual(messages({PATH: req_text(parent=ID)}), ["parent names the requirement itself"])
        self.assertEqual(messages({PATH: req_text(parent="REQ-pay-nothing")}),
                         ["parent 'REQ-pay-nothing' is not a requirement of this repo"])
        loop = {PATH: req_text(parent="REQ-pay-refund-limit-message"), child: both[child]}
        self.assertEqual(sorted(messages(loop)), [  # each of the two files gets the error
            "parent cycle: REQ-pay-refund-limit -> REQ-pay-refund-limit-message -> REQ-pay-refund-limit",
            "parent cycle: REQ-pay-refund-limit-message -> REQ-pay-refund-limit -> REQ-pay-refund-limit-message"])

    def test_a_parent_that_is_gone_gets_a_warning(self):
        child = "reqs/pay/REQ-pay-refund-limit-message.md"
        files = {PATH: req_text(status="cancelled"), child: req_text(id="REQ-pay-refund-limit-message", parent=ID)}
        self.assertEqual(messages(files), [])
        self.assertIn("parent REQ-pay-refund-limit is cancelled; name the requirement that took its place, or delete "
                      "the line", messages(files, "warning"))

    def test_the_review_reads_the_parent_and_not_the_planning_fields(self):
        def h(**kw) -> str:
            other = "reqs/pay/REQ-pay-other.md"
            repo = make_repo({**base_files(), PATH: req_text(**kw), other: req_text(id="REQ-pay-other")})
            by_id = {r.id: r for r in load_requirements(repo, ".")[0]}
            return review_hash(by_id[ID], by_id)
        plain = h()
        self.assertEqual(h(priority="must", stakeholder="mehmet"), plain)
        self.assertNotEqual(h(parent="REQ-pay-other"), plain)

    def test_a_compiled_text_names_the_fields_that_are_set(self):
        def line(**kw) -> str:
            repo = make_repo({**base_files(), PATH: req_text(**kw)})
            return _requirement(load_requirements(repo, ".")[0][0])[1]
        old = "type: functional · area: pay · size: S · screen: - · status: draft · depends_on: -"
        self.assertEqual(line(), old)  # a repo that does not use the fields compiles what it compiled before
        self.assertEqual(line(priority="", stakeholder=""), old)
        self.assertEqual(line(priority="should", parent="REQ-pay-x"), old + " · priority: should · parent: REQ-pay-x")

    def test_impact_names_the_parent_and_what_details_it(self):
        child = "reqs/pay/REQ-pay-refund-limit-message.md"
        repo = make_repo({**base_files(), PATH: req_text(),
                          child: req_text(id="REQ-pay-refund-limit-message", parent=ID)})
        reqs = load_requirements(repo, ".")[0]
        self.assertIn("parent: - · details of it: REQ-pay-refund-limit-message", impact_lines(repo, ".", ID, reqs, None))
        self.assertIn("parent: REQ-pay-refund-limit · details of it: none",
                      impact_lines(repo, ".", "REQ-pay-refund-limit-message", reqs, None))
        alone = make_repo({**base_files(), PATH: req_text()})
        lines = impact_lines(alone, ".", ID, load_requirements(alone, ".")[0], None)
        self.assertFalse([l for l in lines if l.startswith("parent:")], lines)


class HistoryTest(unittest.TestCase):
    TWO = "When a refund is requested, the system shall reject refunds above 500 TL."
    AC3 = "[AC1] Given an order of 600 TL, when a refund of 501 TL is requested, then it is rejected. (test: unit)"

    def reqs(self):
        repo = make_repo({
            **base_files(),
            PATH: req_text(status="superseded"),
            "reqs/pay/%s-2.md" % ID: req_text(id=ID + "-2", title="Refund limit of 500 TL", status="superseded",
                                              supersedes=ID, statement=self.TWO),
            "reqs/pay/%s-3.md" % ID: req_text(id=ID + "-3", title="Refund limit of 500 TL", status="approved",
                                              release="2026-S52", supersedes=ID + "-2", statement=self.TWO,
                                              criterion=self.AC3),
            "reqs/pay/REQ-pay-other.md": req_text(id="REQ-pay-other"),
        })
        return load_requirements(repo, ".")[0]

    def test_the_chain_with_the_change_of_each_step(self):
        want = [
            "REQ-pay-refund-limit · superseded · release - · Refund limit",
            "REQ-pay-refund-limit-2 · superseded · release - · Refund limit of 500 TL",
            "  replaces REQ-pay-refund-limit:",
            "    Title:",
            "    - Refund limit",
            "    + Refund limit of 500 TL",
            "    Statement:",
            "    - When a refund is requested, the system shall reject refunds above the order total.",
            "    + " + self.TWO,
            "REQ-pay-refund-limit-3 · approved · release 2026-S52 · Refund limit of 500 TL",
            "  replaces REQ-pay-refund-limit-2:",
            "    Acceptance criteria:",
            "    - - [AC1] Given an order of 10, when a refund of 11 is requested, then it is rejected. (test: unit)",
            "    + - " + self.AC3,
        ]
        reqs = self.reqs()
        # the same chain, whichever of its requirements is asked for
        for rid in (ID, ID + "-2", ID + "-3"):
            self.assertEqual(history_lines(rid, reqs), want, rid)

    def test_a_requirement_without_a_chain(self):
        self.assertEqual(history_lines("REQ-pay-other", self.reqs()), [
            "REQ-pay-other · draft · release - · Refund limit",
            "  it replaces no requirement, and no requirement replaces it"])

    def test_one_requirement_that_replaces_two(self):
        repo = make_repo({
            **base_files(),
            "reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a", status="superseded"),
            "reqs/pay/REQ-pay-b.md": req_text(id="REQ-pay-b", status="superseded"),
            "reqs/pay/REQ-pay-c.md": req_text(id="REQ-pay-c", supersedes="REQ-pay-a, REQ-pay-gone, REQ-pay-b"),
        })
        lines = history_lines("REQ-pay-a", load_requirements(repo, ".")[0])
        self.assertEqual([l for l in lines if not l.startswith("    ")], [
            "REQ-pay-a · superseded · release - · Refund limit",
            "REQ-pay-b · superseded · release - · Refund limit",
            "REQ-pay-c · draft · release - · Refund limit",
            "  replaces REQ-pay-a:", "  replaces REQ-pay-gone: no such requirement in this repo", "  replaces REQ-pay-b:"])
        self.assertEqual(lines.count("    the same title and text"), 2)

    def test_the_command(self):
        repo = with_tools({PATH: req_text()})
        code, out, err = run_req(repo, "history", ID)
        self.assertEqual(code, 0, out + err)
        self.assertIn("it replaces no requirement", out)
        code, out, err = run_req(repo, "history", "REQ-pay-nothing")
        self.assertEqual(code, 3)
        self.assertIn("unknown requirement id: REQ-pay-nothing", err)


class JsonTest(unittest.TestCase):
    def test_export_holds_every_field_and_section(self):
        repo = make_repo({**base_files(),
                          PATH: req_text(priority="must", stakeholder="mehmet", depends_on="[REQ-pay-other]",
                                         rationale="Refunds above the total lose money.", assumptions="- One currency."),
                          "reqs/pay/REQ-pay-other.md": req_text(id="REQ-pay-other", status="approved", release="2026-S50")})
        reqs = load_requirements(repo, ".")[0]
        data = export_data(reqs, "2.6.0")
        self.assertEqual((data["kit"], data["count"]), ("2.6.0", 2))
        row = [r for r in data["requirements"] if r["id"] == ID][0]
        self.assertEqual(row, {
            "id": ID, "title": "Refund limit", "area": "pay", "type": "functional", "status": "draft", "size": "S",
            "risk": "normal", "priority": "must", "author": "ayse", "stakeholder": "mehmet", "release": "",
            "carried_from": [], "screen": "", "refine": "RF-pay#N1", "parent": "", "depends_on": ["REQ-pay-other"],
            "supersedes": [], "source": "inbox/ayse-2026-12-07.md#L1", "review_by": "",
            "statement": "When a refund is requested, the system shall reject refunds above the order total.",
            "rationale": "Refunds above the total lose money.",
            "criteria": [{"n": 1, "text": "Given an order of 10, when a refund of 11 is requested, then it is rejected.",
                          "layer": "unit"}],
            "assumptions": ["One currency."], "path": PATH})
        self.assertEqual([r["id"] for r in export_data(reqs, "x", release="2026-S50")["requirements"]], ["REQ-pay-other"])
        self.assertEqual([r["id"] for r in export_data(reqs, "x", status="draft")["requirements"]], [ID])

    def test_the_commands_print_json_with_the_same_exit_code(self):
        repo = with_tools({PATH: req_text(), "refine/pay.md": refine_for([ID], status="open") + OPEN})
        code, out, err = run_req(repo, "export", "--status", "draft")
        self.assertEqual(code, 0, out + err)
        self.assertEqual([r["id"] for r in json.loads(out)["requirements"]], [ID])

        code, out, err = run_req(repo, "check", "--json")
        data = json.loads(out)
        self.assertEqual((code, data["ok"], data["errors"]), (0, True, 0), out + err)
        write(repo, PATH, req_text(author="bob"))
        code, out, err = run_req(repo, "check", "--json")
        data = json.loads(out)
        self.assertEqual((code, data["ok"], data["errors"]), (1, False, 1), out + err)
        self.assertEqual(data["issues"][0], {"level": "error", "where": PATH, "message": "author 'bob' is not in team.md"})
        code, out, err = run_req(repo, "check", "--json", "--hook")
        self.assertEqual((code, out), (2, ""))  # hook mode fails closed, also on a wrong pair of flags
        self.assertIn("--json is for a program", err)

        write(repo, PATH, req_text())
        code, out, err = run_req(repo, "status", "--json", "--as", "mehmet")
        data = json.loads(out)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(data["requirements"], {"draft": 1})
        self.assertEqual(data["trees"], {"open": 1, "total": 1})
        self.assertEqual([(n["tree"], n["node"], n["waits_for"]) for n in data["open_nodes"]], [("RF-pay", "N2", ["mehmet"])])
        self.assertEqual(data["answers"]["user"], 1)
        self.assertEqual(data["next"], "req-write: answer the open nodes with their owners")
        self.assertEqual(data["lines"][-1], "Next: " + data["next"])

    def test_trace_rows_say_what_the_lines_say(self):
        reqs = [ReleaseReq("REQ-pay-a", [AC(1, "x", "unit"), AC(2, "y", "manual")]),
                ReleaseReq("REQ-pay-b", [AC(1, "z", "unit")]), ReleaseReq("REQ-pay-c", []),
                ReleaseReq("REQ-pay-d", [AC(1, "w", "unit")])]
        markers = {"REQ-pay-a#AC1": ["src/a_test.py"], "REQ-pay-b#AC1": ["src/b_test.py"]}
        results = {"REQ-pay-a#AC1": ("passed", "1 test"), "REQ-pay-b#AC1": ("failed", "test_b")}
        data = trace_data(reqs, markers, None, None, {"REQ-pay-d": "2026-S51"}, results)
        self.assertEqual([(r["requirement"], r["state"]) for r in data["rows"]], [
            ("REQ-pay-a", "passed"), ("REQ-pay-a", "manual"), ("REQ-pay-b", "failed"), ("REQ-pay-c", "no-criteria"),
            ("REQ-pay-d", "carried")])
        self.assertEqual((data["ok"], data["covered"], data["automated"], data["manual"], data["carried"]),
                         (False, 1, 2, 1, 1))
        lines, ok = trace_lines(reqs, markers, None, None, {"REQ-pay-d": "2026-S51"}, results)
        self.assertFalse(ok)
        self.assertEqual(lines, [
            "REQ-pay-a#AC1: src/a_test.py · passed (1 test)", "REQ-pay-a#AC2: manual, needs a person",
            "REQ-pay-b#AC1: src/b_test.py · failed: test_b", "REQ-pay-c: no acceptance criteria",
            "REQ-pay-d: carried over to release 2026-S51; not counted here",
            "Trace: 1 of 2 automated criteria covered, 1 manual, 1 requirement(s) carried over"])
        plain = trace_data(reqs[:2], {"REQ-pay-a#AC1": ["src/a_test.py"]}, None)
        self.assertEqual([r["state"] for r in plain["rows"]], ["marked", "manual", "missing"])

    def test_trace_json_of_a_release(self):
        repo = with_tools({PATH: req_text()})
        write(repo, "releases/X.md", "### %s · T\n\n#### Acceptance criteria\n\n- [AC1] Given a, when b, then c "
                                     "(test: unit)\n- [AC2] Given a, when b, then c (test: unit)\n\n## Out of scope\n" % ID)
        write(repo, "tests/t.py", "# %s#AC1\n" % ID)
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "x")
        code, out, err = run_req(repo, "trace", "--release", "X", "--json")
        data = json.loads(out)
        self.assertEqual(code, 1, out + err)  # AC2 has no test: the answer is no, with or without --json
        self.assertEqual([(r["criterion"], r["state"], r["files"]) for r in data["rows"]],
                         [(ID + "#AC1", "marked", ["tests/t.py"]), (ID + "#AC2", "missing", [])])
        self.assertEqual((data["ok"], data["covered"], data["automated"], data["release"]), (False, 1, 2, "X"))
        self.assertEqual(data["lines"][-1], "Trace: 1 of 2 automated criteria covered, 0 manual")


class MetricsTest(unittest.TestCase):
    def setUp(self):
        with on("2026-11-02"):
            self.repo = with_tools({PATH: req_text(), "refine/pay.md": refine_for([ID], status="open") + OPEN,
                                    "reqs/pay/REQ-pay-other.md": req_text(id="REQ-pay-other", size="XS")})
        with on("2026-11-04"):
            write(self.repo, "reqs/pay/REQ-pay-other.md", req_text(id="REQ-pay-other", size="XS", status="done"))
            git(self.repo, "add", "-A")
            git(self.repo, "commit", "-m", "other is done")
        with on("2026-11-10"):
            # the file moves to another folder and gets its status in the same commit: the ID keeps its start
            git(self.repo, "mv", PATH, "reqs/%s.md" % ID)
            write(self.repo, "reqs/%s.md" % ID, req_text(status="done"))
            git(self.repo, "add", "-A")
            git(self.repo, "commit", "-m", "limit is done")

    def data(self):
        return metrics_data(self.repo, ".", load_requirements(self.repo, ".")[0], load_refines(self.repo, ".")[0],
                            date(2026, 11, 20))

    def test_the_measures(self):
        data = self.data()
        self.assertEqual(data["open_nodes"]["count"], 1)
        node = data["open_nodes"]["nodes"][0]
        self.assertEqual((node["tree"], node["node"], node["waits_for"], node["since"], node["age_days"]),
                         ("RF-pay", "N2", ["mehmet"], "2026-11-02", 18))
        self.assertEqual(data["cycle_time"]["requirements"], [
            {"id": "REQ-pay-other", "size": "XS", "first_commit": "2026-11-02", "done": "2026-11-04", "days": 2},
            {"id": ID, "size": "S", "first_commit": "2026-11-02", "done": "2026-11-10", "days": 8}])
        self.assertEqual((data["cycle_time"]["count"], data["cycle_time"]["median_days"], data["cycle_time"]["longest_days"]),
                         (2, 5.0, 8))
        self.assertEqual(data["cycle_time"]["by_size"], {
            "XS": {"count": 1, "median_days": 2, "longest_days": 2}, "S": {"count": 1, "median_days": 8, "longest_days": 8}})
        self.assertEqual(metrics_lines(data), [
            "Open nodes: 1 · median age 18 day(s) · oldest 18 day(s)",
            "  RF-pay#N2 · mehmet · 18 day(s) · since 2026-11-02",
            "Cycle time, first commit to status done: 2 requirement(s) · median 5 day(s) · longest 8 day(s)",
            "  by size: XS median 2 day(s) (1) · S median 8 day(s) (1)",
            "Answers: 1 · own words 1 · a suggestion 0 · an assumption 0 · the recommended option taken 0 of 0"])

    def test_a_requirement_that_went_back_is_not_counted(self):
        write(self.repo, "reqs/%s.md" % ID, req_text(status="in-progress"))
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "back to work")
        self.assertEqual([c["id"] for c in self.data()["cycle_time"]["requirements"]], ["REQ-pay-other"])

    def test_a_node_that_no_commit_holds(self):
        write(self.repo, "refine/pay.md", refine_for([ID], status="open") + OPEN
              + "\n## N3 · Refund fee\nquestion: Who pays the fee?\nowner: zeynep\n")
        nodes = {n["node"]: n for n in self.data()["open_nodes"]["nodes"]}
        self.assertEqual((nodes["N3"]["since"], nodes["N3"]["age_days"]), ("", 0))
        self.assertIn("  RF-pay#N3 · zeynep · 0 day(s) · not committed yet", metrics_lines(self.data()))

    def test_the_command(self):
        code, out, err = run_req(self.repo, "metrics", "--today", "2026-11-20")
        self.assertEqual(code, 0, out + err)
        self.assertIn("Open nodes: 1", out)
        code, out, err = run_req(self.repo, "metrics", "--json", "--today", "2026-11-20")
        self.assertEqual((code, json.loads(out)["cycle_time"]["count"]), (0, 2), out + err)


class SourceDocumentTest(unittest.TestCase):
    """An inbox item that quotes a document saved under inbox/docs/."""
    DOC = "inbox/docs/ayse-2026-12-09-refund-meeting.md"
    NOTES = ("# Refund meeting, 9 December\n\nPresent: Ayse, Mehmet, Selin\n\n"
             "Selin: refunds must be possible for 30 days\nafter the delivery, not after the order.\n"
             "Mehmet: the fee stays with the shop.\n")

    def problems(self, item: str, **more) -> list:
        repo = make_repo({**base_files(), self.DOC: self.NOTES, "inbox/ayse-2026-12-09.md": item + "\n", **more})
        return [(i.level, i.where, i.message) for i in check_inbox(repo, ".") if "marker" not in i.message]

    def test_a_true_quote_passes(self):
        self.assertEqual(self.problems('- "refunds must be possible for 30 days" (%s#L5) → skip: later' % self.DOC), [])
        # a quote may run on into the next line of the document, and the item may name the document alone
        self.assertEqual(self.problems('- "possible for 30 days after the delivery" (%s#L5) → skip: later' % self.DOC), [])
        self.assertEqual(self.problems("- Refund rules of the meeting (%s) → skip: later" % self.DOC), [])

    def test_a_quote_that_is_not_there_is_an_error(self):
        where = "inbox/ayse-2026-12-09.md:1"
        self.assertEqual(self.problems('- "refunds must be possible for 14 days" (%s#L5)' % self.DOC), [
            ("error", where, "the quoted words of the inbox item do not stand at %s#L5; quote the document as it is "
                             "written" % self.DOC)])
        self.assertEqual(self.problems('- "the fee stays with the shop" (%s#L40)' % self.DOC), [
            ("error", where, "inbox item names %s#L40; the file has 8 line(s)" % self.DOC)])
        self.assertEqual(self.problems('- "anything" (inbox/docs/nothing.md#L1)'), [
            ("error", where, "inbox item names inbox/docs/nothing.md, and there is no such file; save the document "
                             "under inbox/docs/ before you write its items")])

    def test_a_document_is_no_inbox_file(self):
        # its '- ' lines are no items: nothing asks for a marker on them
        repo = make_repo({**base_files(), self.DOC: "- buy milk\n- call the bank\n"})
        self.assertEqual(check_inbox(repo, ".", strict=True), [])

    def test_the_pull_request_text_lists_the_documents(self):
        repo = make_repo(base_files())
        git(repo, "checkout", "-b", "feat/x")
        write(repo, self.DOC, self.NOTES)
        write(repo, "inbox/ayse-2026-12-09.md",
              '- "refunds must be possible for 30 days" (%s#L5) → skip: later\n'
              '- "the fee stays with the shop" (%s#L7) → skip: the rule we have\n' % (self.DOC, self.DOC))
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "the meeting")
        text = "\n".join(pr_lines(repo, ".", "main", load_requirements(repo, ".")[0]))
        self.assertIn("## Source documents\n- %s · 2 inbox item(s) quote it" % self.DOC, text)
        self.assertEqual(text.count("- inbox/ayse-2026-12-09.md:"), 2)  # the two skipped items, and no line of the document


class CommaTest(unittest.TestCase):
    """'1.500,00 TL' is one amount. An answer that is one option as a whole is not split at its comma."""
    OPTIONS = 'options: ["1.000,00 TL", "1.500,00 TL"]\nrecommended: ["1.500,00 TL"]\n'

    def errors(self, node: str) -> list:
        repo = make_repo({**base_files(), PATH: req_text(), "refine/pay.md": refine_for([ID], status="open") + node})
        refines, issues = load_refines(repo, ".")
        self.assertEqual(issues, [])
        errs = [i.message for i in check_refines(refines, load_requirements(repo, ".")[0], load_team(repo, "."), repo, ".")]
        return errs, refines

    def test_the_values_of_an_answer(self):
        options = ["1.000,00 TL", "1.500,00 TL", "red", "blue"]
        self.assertEqual(answer_values("1.500,00 TL", options), ["1.500,00 TL"])
        self.assertEqual(answer_values("red, blue", options), ["red", "blue"])
        self.assertEqual(answer_values(["1.000,00 TL", "1.500,00 TL"], options), ["1.000,00 TL", "1.500,00 TL"])
        self.assertEqual(answer_values("1.500,00 TL"), ["1.500", "00 TL"])  # no such option: read as before
        self.assertEqual(answer_values(""), [])

    def test_an_amount_with_a_comma_is_a_chosen_option(self):
        node = ("\n## N2 · Refund limit\nquestion: What is the limit?\n" + self.OPTIONS
                + 'answer: "1.500,00 TL"\nsource: suggestion\nby: ayse\nno_requirement: the limit stays\n')
        errs, refines = self.errors(node)
        self.assertEqual(errs, [])
        stats = answer_stats(refines)
        self.assertEqual((stats["recommended"], stats["taken"]), (1, 1))
        # another amount is still not one of the options
        errs, _ = self.errors(node.replace('answer: "1.500,00 TL"', 'answer: "2.000,00 TL"'))
        self.assertEqual(errs, ["N2: source is suggestion but answer '2.000' is not in options",
                                "N2: source is suggestion but answer '00 TL' is not in options"])

    def test_the_answer_line_of_a_team_node(self):
        node = ("\n## N2 · Refund limit\nquestion: What is the limit?\n" + self.OPTIONS.split("\n")[0] + "\n"
                + 'audience: [ayse, mehmet]\npolicy: all\ndeadline: 2026-12-20\n'
                + '- ayse: "1.500,00 TL" (source: suggestion)\n')
        self.assertEqual(self.errors(node)[0], [])


if __name__ == "__main__":
    unittest.main()
