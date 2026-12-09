"""Regression tests for the defects fixed in 2.2.1: release order, git cost, parser strictness, the index check,
the hook that fails closed, the compile guard, trace, stale branches and the exit codes."""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from datetime import date

from helpers import TEMPLATE, TOOLS, _env, base_files, git, make_repo, refine_for, req_text, write
from reqlib import __version__, gitutil
from reqlib.baseline import baselined, check_baseline, check_refine_baseline
from reqlib.build import compile_errors
from reqlib.checks import check_inbox, check_requirements
from reqlib.gitutil import latest_baseline_tag, read_files, read_tree, remote_branches
from reqlib.model import (AC, ParseError, _value, load_config, load_glossary, load_requirements, load_smells,
                          load_team, parse_table, release_key)
from reqlib.overview import remote_work, status_lines
from reqlib.refine import load_refines
from reqlib.report import check_pr, compared_files, report_name, report_path
from reqlib.trace import ReleaseReq, find_markers, parse_release, trace_lines
from test_cli import _find_sh, _repo, run_req

A, B = "REQ-pay-a", "REQ-pay-b"
LIMIT = "reqs/pay/REQ-pay-refund-limit.md"


def path_of(rid: str) -> str:
    return "reqs/pay/%s.md" % rid


def commit(repo, msg="change"):
    git(repo, "add", "-A")
    git(repo, "commit", "-m", msg)


def with_tools(repo):
    shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    return repo


def checked(repo, lang="en"):
    """What the requirement checks say about the repo's files."""
    reqs, issues = load_requirements(repo, ".")
    return issues + check_requirements(reqs, load_team(repo, "."), load_glossary(repo, "."),
                                       load_smells(repo, ".", lang), lang, ".", [])


def one(text: str, **more):
    """A repo with one requirement file."""
    return make_repo({**base_files(), path_of(A): text, "refine/pay.md": refine_for([A]), **more})


def said(issues, part: str, level: str = "error") -> bool:
    return any(part in i.message and i.level == level for i in issues)


class ReleaseOrderTest(unittest.TestCase):
    def test_numbers_in_a_release_name_sort_as_numbers(self):
        self.assertEqual(sorted(["v10", "v9", "v2"], key=release_key), ["v2", "v9", "v10"])
        self.assertEqual(sorted(["2026-S10", "2026-S9", "2025-S52"], key=release_key),
                         ["2025-S52", "2026-S9", "2026-S10"])
        self.assertLess(release_key("1.9.0"), release_key("1.10.0"))

    def two_releases(self, first, second):
        """One requirement released and tagged in <first>, then one in <second>."""
        repo = make_repo({**base_files(), path_of(A): req_text(id=A, status="approved", release=first),
                          "refine/pay.md": refine_for([A, B])})
        git(repo, "tag", "req/" + first)
        write(repo, path_of(B), req_text(id=B, status="approved", release=second))
        commit(repo)
        git(repo, "tag", "req/" + second)
        return repo

    def test_v10_comes_after_v9(self):
        repo = self.two_releases("v9", "v10")
        self.assertEqual(latest_baseline_tag(repo), "req/v10")
        self.assertEqual(sorted(baselined(repo, ".")[1]), [path_of(A), path_of(B)])
        write(repo, path_of(B), req_text(id=B, status="approved", release="v10", title="Edited"))
        reqs = load_requirements(repo, ".")[0]
        self.assertTrue(said(check_baseline(repo, ".", reqs), "baselined requirement changed"))
        self.assertTrue(any("latest tag req/v10" in l for l in status_lines(repo, ".", None, reqs, date(2026, 12, 9))))

    def test_history_beats_the_name(self):
        repo = self.two_releases("2026-S50", "2026-R1")  # R1 sorts before S50, but it was tagged later
        self.assertEqual(latest_baseline_tag(repo), "req/2026-R1")
        self.assertEqual(sorted(baselined(repo, ".")[1]), [path_of(A), path_of(B)])

    def test_a_dependency_in_v9_is_earlier_than_v10(self):
        repo = make_repo({**base_files(), path_of(A): req_text(id=A, status="approved", release="v9"),
                          path_of(B): req_text(id=B, status="approved", release="v10", depends_on="[%s]" % A),
                          "refine/pay.md": refine_for([A, B])})
        self.assertEqual(compile_errors(load_requirements(repo, ".")[0], "v10", load_refines(repo, ".")[0]), [])

    def test_a_bad_release_name_is_an_error(self):
        self.assertTrue(said(checked(one(req_text(id=A, release="next sprint"))), "bad release 'next sprint'"))


class GitCostTest(unittest.TestCase):
    def processes(self, n):
        """git processes that the baseline checks start in a repo with n frozen requirements."""
        ids = ["REQ-pay-r%d" % i for i in range(n)]
        files = {**base_files(), "refine/pay.md": refine_for(ids)}
        files.update({path_of(i): req_text(id=i, status="approved", release="v1") for i in ids})
        repo = make_repo(files)
        git(repo, "tag", "req/v1")
        calls = []
        real = gitutil.subprocess.run

        def counting(cmd, *a, **kw):
            calls.append(cmd)
            return real(cmd, *a, **kw)

        gitutil.subprocess.run = counting
        try:
            base = baselined(repo, ".")
            check_baseline(repo, ".", load_requirements(repo, ".")[0], base)
            check_refine_baseline(repo, ".", load_refines(repo, ".")[0], base)
        finally:
            gitutil.subprocess.run = real
        self.assertEqual(len(base[1]), n)
        return len(calls)

    def test_git_processes_do_not_grow_with_the_requirements(self):
        self.assertEqual(self.processes(2), self.processes(12))

    def test_batched_reads_return_the_committed_bytes(self):
        repo = make_repo({"reqs/a/x.md": "one\n", "reqs/b/ş.md": "iki\n", "other/y.md": "no\n"})
        self.assertEqual(read_tree(repo, "HEAD", "reqs"), {"reqs/a/x.md": b"one\n", "reqs/b/ş.md": b"iki\n"})
        self.assertEqual(read_files(repo, "HEAD", ["other/y.md", "nope.md", "reqs"]), {"other/y.md": b"no\n"})
        self.assertEqual(read_files(repo, "HEAD", []), {})


class ParserTest(unittest.TestCase):
    def test_a_hash_inside_a_value_is_data(self):
        for value in ("Fix bug #12 in cart", "blue #1A73E8", "docs/a.md#L3"):
            self.assertEqual(_value(value), value)
        self.assertEqual(_value("S   # one focused change"), "S")
        self.assertEqual(_value("S #"), "S")

    def test_a_section_written_twice_is_an_error(self):
        repo = one(req_text(id=A) + "\n## Statement\nThe system shall do another thing.\n")
        reqs, issues = load_requirements(repo, ".")
        self.assertEqual(reqs, [])
        self.assertTrue(said(issues, "'## Statement' is there twice"), issues)

    def test_an_unknown_key_is_an_error(self):
        text = req_text(id=A).replace("author: ayse\n", "author: ayse\ndependson: [%s]\n" % B)
        self.assertTrue(said(checked(one(text)), "unknown key 'dependson'"))

    def test_the_statement_is_required_in_every_status(self):
        self.assertTrue(said(checked(one(req_text(id=A, statement=""))), "'## Statement' is empty"))
        text = req_text(id=A).replace("## Statement\n", "## Notes\n")
        self.assertTrue(said(checked(one(text)), "missing '## Statement'"))

    def test_only_the_first_table_of_team_md_names_members(self):
        text = base_files()["team.md"] + "\n## Guests\n\n| handle | name | email |\n|---|---|---|\n| eve | Eve | e@x.invalid |\n"
        self.assertEqual([r[0] for r in parse_table(text)], ["ayse", "mehmet", "zeynep"])

    def test_config_comment_and_missing_files_are_findings(self):
        repo = make_repo({**base_files(), "req.config": "lang: tr  # Turkish\n"})
        self.assertEqual(load_config(repo, ".")["lang"], "tr")
        with self.assertRaises(ParseError) as cm:
            load_smells(repo, ".", "tr")  # no smells-tr.txt here
        self.assertIn("req.config: lang 'tr' has no word list", str(cm.exception))
        (repo / "glossary.md").unlink()
        with self.assertRaises(ParseError) as cm:
            load_glossary(repo, ".")
        self.assertIn("glossary.md: cannot be read", str(cm.exception))


class HeuristicsTest(unittest.TestCase):
    def test_the_test_layer_is_not_a_number(self):
        text = req_text(id=A, type="quality", statement="The system shall answer a search quickly.",
                        criterion="[AC1] Given a search, when it runs, then the answer comes quickly. (test: e2e)")
        self.assertTrue(said(checked(one(text)), "quality requirement states no number", "warning"))

    def test_a_placeholder_may_start_with_any_letter(self):
        self.assertTrue(said(checked(one(req_text(id=A, title="<şehir> listesi"))), "template placeholder", "warning"))

    def test_the_plural_of_a_forbidden_term_is_found(self):
        text = req_text(id=A, statement="When customers ask for a refund, the system shall show the order total.")
        self.assertTrue(said(checked(one(text)), "forbidden term 'customer'; use 'user'"))

    def test_an_inbox_marker_stands_at_the_end_of_the_item(self):
        inbox = ("- Move the order from A -> B on the board\n"
                 "- Refund limit → REQ-pay-refund-limit\n"
                 "- Old idea -> skip: dropped by ayse\n"
                 "- New tree → RF-pay\n"
                 "  - a detail of the item above\n"
                 "```\n- a sample line in a code block\n```\n")
        repo = make_repo({**base_files(), "inbox/a.md": inbox})
        self.assertEqual([i.where for i in check_inbox(repo, ".")], ["inbox/a.md:1"])


class ComparisonReportTest(unittest.TestCase):
    def test_two_branches_never_share_a_report_name(self):
        self.assertEqual(report_name("feat/a-b"), "feat~a-b.md")
        self.assertNotEqual(report_name("feat/a-b"), report_name("feat-a-b"))

    def test_a_report_under_the_old_name_is_still_read(self):
        repo = make_repo(base_files())
        self.assertEqual(report_path(repo, ".", "feat/x"), "reports/feat~x.md")
        write(repo, "reports/feat-x.md", "x\n")
        self.assertEqual(report_path(repo, ".", "feat/x"), "reports/feat-x.md")
        write(repo, "reports/feat~x.md", "x\n")
        self.assertEqual(report_path(repo, ".", "feat/x"), "reports/feat~x.md")
        self.assertEqual(report_path(repo, ".", "feat/x", "review"), "reports/review/feat~x.md")

    def test_an_approval_alone_needs_no_comparison(self):
        repo = one(req_text(id=A))
        git(repo, "checkout", "-b", "feat/approve")
        write(repo, path_of(A), req_text(id=A, status="approved", release="v1", review_by="v2"))
        commit(repo)
        self.assertEqual(compared_files(repo, ".", "main"), ([], []))
        self.assertEqual(check_pr(repo, ".", "main", load_requirements(repo, ".")[0]), [])
        write(repo, path_of(A), req_text(id=A, status="approved", release="v1", title="Refund limit, changed"))
        commit(repo)
        self.assertEqual(compared_files(repo, ".", "main"), ([path_of(A)], []))
        self.assertTrue(said(check_pr(repo, ".", "main", load_requirements(repo, ".")[0]),
                             "comparison report missing"))


class TraceTest(unittest.TestCase):
    def test_documents_and_binary_files_are_not_tests(self):
        repo = make_repo({"README.md": "See REQ-pay-a#AC1.\n", "docs/design.rst": "REQ-pay-a#AC1\n",
                          "tests/t.py": "# REQ-pay-a#AC2\n"})
        (repo / "logo.bin").write_bytes(b"\x00\x01 REQ-pay-a#AC3")
        self.assertEqual(find_markers(repo, ["README.md", "docs/design.rst", "tests/t.py", "logo.bin"]),
                         {"REQ-pay-a#AC2": ["tests/t.py"]})

    def test_a_marker_that_points_at_nothing_is_listed(self):
        reqs = [ReleaseReq("REQ-a-x", [AC(1, "t", "unit")])]
        markers = {"REQ-a-x#AC1": ["t.py"], "REQ-a-x#AC7": ["t.py"], "REQ-a-typo#AC1": ["u.py"],
                   "REQ-b-other#AC1": ["v.py"]}  # the last one belongs to another release
        lines, ok = trace_lines(reqs, markers, None, {"REQ-a-x", "REQ-b-other"})
        self.assertEqual(lines, ["REQ-a-x#AC1: t.py",
                                 "orphan: REQ-a-typo#AC1: no requirement has this ID (u.py)",
                                 "orphan: REQ-a-x#AC7: REQ-a-x has no AC7 (t.py)",
                                 "Trace: 1 of 1 automated criteria covered, 0 manual, 2 orphan marker(s)"])
        self.assertTrue(ok)  # an orphan is a hint, not a failure

    def test_a_heading_inside_a_section_is_no_requirement(self):
        text = ("## Requirements\n\n### REQ-x-a · T\n\n#### Statement\n\nThe system shall x.\n\n"
                "#### Acceptance criteria\n\n- [AC1] Given a, when b, then c (test: unit)\n\n"
                "#### Rationale\n\n### Background · history\n\nOld text.\n\n"
                "#### Acceptance criteria\n\n- junk\n\n## Out of scope\n")
        self.assertEqual([(r.id, [a.n for a in r.acs]) for r in parse_release(text)], [("REQ-x-a", [1])])


class StaleBranchTest(unittest.TestCase):
    def setUp(self):
        self.repo = repo = make_repo({**base_files(), path_of(A): req_text(id=A)})
        git(repo, "checkout", "-b", "other")
        write(repo, path_of(B), req_text(id=B, title="Cap"))
        commit(repo, "cap")
        git(repo, "update-ref", "refs/remotes/origin/feat-y", "HEAD")
        git(repo, "checkout", "main")
        git(repo, "branch", "-D", "other")

    def test_a_squash_merged_branch_is_no_open_work(self):
        self.assertEqual([r.id for _, r in remote_work(self.repo, ".", "main")], [B])
        write(self.repo, path_of(B), req_text(id=B, title="Cap"))  # the same change, as a squash merge brings it
        commit(self.repo, "squash")
        self.assertEqual([n for n, _ in remote_branches(self.repo, "main")], ["origin/feat-y"])  # for git: unmerged
        self.assertEqual(remote_work(self.repo, ".", "main"), [])

    def test_old_branches_can_be_left_out(self):
        self.assertEqual(len(remote_branches(self.repo, "main", 30, date.today())), 1)
        self.assertEqual(remote_branches(self.repo, "main", 30, date(2099, 1, 1)), [])
        self.assertEqual(remote_work(self.repo, ".", "main", 30, date(2099, 1, 1)), [])

    def test_only_the_remote_of_the_base_is_read(self):
        git(self.repo, "update-ref", "refs/remotes/origin/main", "main")
        git(self.repo, "update-ref", "refs/remotes/fork/feat-y", "refs/remotes/origin/feat-y")
        self.assertEqual([n for n, _ in remote_branches(self.repo, "origin/main")], ["origin/feat-y"])
        self.assertEqual([n for n, _ in remote_branches(self.repo, "main")], ["fork/feat-y", "origin/feat-y"])


class StagedCheckTest(unittest.TestCase):
    def test_check_staged_reads_the_index(self):
        repo = _repo()
        write(repo, LIMIT, req_text(author="bob"))
        git(repo, "add", LIMIT)
        write(repo, LIMIT, req_text())  # fixed in the working tree, but the commit would hold the bad file
        self.assertEqual(run_req(repo, "check")[0], 0)
        code, out, err = run_req(repo, "check", "--staged")
        self.assertEqual(code, 1, out + err)
        self.assertIn("author 'bob' is not in team.md", out)
        git(repo, "add", LIMIT)
        write(repo, LIMIT, req_text(author="bob"))  # now the other way round
        code, out, err = run_req(repo, "check", "--staged")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(run_req(repo, "check")[0], 1)
        self.assertEqual(run_req(repo, "check", "--staged", "--base", "main")[0], 3)

    def test_check_staged_with_a_requirements_folder(self):
        files = {"requirements/" + k: v for k, v in base_files().items()}
        files["requirements/" + LIMIT] = req_text()
        files["src/app.py"] = "x = 1\n"
        repo = with_tools(make_repo(files))
        env = dict(os.environ, REQ_ROOT="requirements")
        code, out, err = run_req(repo, "check", "--staged", env=env)
        self.assertEqual(code, 0, out + err)
        write(repo, "requirements/" + LIMIT, req_text(author="bob"))
        git(repo, "add", "requirements")
        code, out, err = run_req(repo, "check", "--staged", env=env)
        self.assertEqual(code, 1, out + err)
        self.assertIn("error: requirements/%s:" % LIMIT, out)

    def test_the_pre_commit_hook_checks_what_is_committed(self):
        if not _find_sh():
            self.skipTest("no sh available")
        repo = _repo()
        shutil.copytree(str(TEMPLATE / ".githooks"), str(repo / ".githooks"))
        hook = repo / ".githooks" / "pre-commit"
        hook.chmod(hook.stat().st_mode | 0o111)
        git(repo, "config", "core.hooksPath", ".githooks")
        write(repo, LIMIT, req_text(author="bob"))
        git(repo, "add", LIMIT)
        write(repo, LIMIT, req_text(title="Refund limit, fixed"))

        def try_commit():
            r = subprocess.run(["git", "commit", "-m", "x"], cwd=str(repo), env=_env("ayse@x.invalid"),
                               capture_output=True)
            return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")

        code, text = try_commit()
        self.assertNotEqual(code, 0, text)
        self.assertIn("author 'bob' is not in team.md", text)
        git(repo, "add", LIMIT)
        code, text = try_commit()
        self.assertEqual(code, 0, text)


class HookTest(unittest.TestCase):
    def hook(self, repo, *extra, stdin=None, env=None):
        r = subprocess.run([sys.executable, "tools/req.py", "check", "--hook", *extra], cwd=str(repo), env=env,
                           input=stdin, capture_output=True)
        return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")

    def blocked(self, repo, part):
        code, out, err = self.hook(repo)
        self.assertEqual((code, out), (2, ""), err)
        self.assertIn(part, err)
        self.assertNotIn("Traceback", err)

    def test_a_file_the_check_needs_blocks_when_it_is_gone_or_wrong(self):
        repo = _repo()
        self.assertEqual(self.hook(repo)[0], 0)
        (repo / "glossary.md").unlink()
        self.blocked(repo, "glossary.md: cannot be read")
        git(repo, "checkout", "--", "glossary.md")
        write(repo, "req.config", "lang: tr  # Turkish\n")
        self.blocked(repo, "req.config: lang 'tr' has no word list smells-tr.txt")
        write(repo, "smells-tr.txt", "hızlı\n")
        self.assertEqual(self.hook(repo)[0], 0)  # the comment is no part of the value
        git(repo, "checkout", "--", "req.config")
        (repo / "smells-en.txt").unlink()
        self.blocked(repo, "has no word list smells-en.txt")

    def test_a_wrong_argument_or_broken_tools_block_too(self):
        repo = _repo()
        code, out, err = self.hook(repo, "--no-such-option")
        self.assertEqual((code, out), (2, ""), err)
        write(repo, "tools/reqlib/__init__.py", "")  # tools/ mixed from two kit versions
        code, out, err = self.hook(repo)
        self.assertEqual((code, out), (2, ""), err)
        self.assertIn("cannot be loaded", err)
        self.assertEqual(run_req(repo, "check")[0], 3)

    def test_a_bug_in_the_tools_is_no_clean_check(self):
        import req
        real = req.collect
        req.collect = lambda *a, **kw: 1 // 0
        try:
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(req.main(["check", "--hook"]), 2)
                self.assertEqual(req.main(["check"]), 3)
        finally:
            req.collect = real
        self.assertIn("ZeroDivisionError", err.getvalue())

    def payload(self, *parts) -> bytes:
        return json.dumps({"tool_name": "Edit", "tool_input": {"file_path": os.path.join(*map(str, parts))}}).encode()

    def test_an_edit_outside_the_requirement_data_needs_no_check(self):
        files = {"requirements/" + k: v for k, v in base_files().items()}
        files["requirements/" + LIMIT] = req_text(author="bob")  # the check has an error to report
        files["src/app.py"] = "x = 1\n"
        repo = with_tools(make_repo(files))
        env = dict(os.environ, REQ_ROOT="requirements")

        def code(stdin):
            return self.hook(repo, "--tool-input", stdin=stdin, env=env)[0]

        self.assertEqual(code(self.payload(repo, "src", "app.py")), 0)
        self.assertEqual(code(self.payload(repo.parent, "elsewhere.txt")), 0)
        self.assertEqual(code(self.payload(repo, "requirements", "team.md")), 2)
        self.assertEqual(code(self.payload(repo, "requirements", "reqs", "pay", "REQ-pay-refund-limit.md")), 2)
        for unclear in (b"not json", b"{}", b"", json.dumps({"tool_input": {"file_path": 7}}).encode()):
            self.assertEqual(code(unclear), 2, unclear)  # any doubt: the full check
        self.assertEqual(self.hook(repo, env=env)[0], 2)  # without --tool-input stdin is not read

    def test_with_the_repo_as_requirement_root_only_code_folders_are_skipped(self):
        repo = _repo(author="bob")
        write(repo, "src/app.py", "x = 1\n")

        def code(*parts):
            return self.hook(repo, "--tool-input", stdin=self.payload(repo, *parts))[0]

        self.assertEqual(code("src", "app.py"), 0)
        self.assertEqual(code("team.md"), 2)
        self.assertEqual(code("reqs", "pay", "REQ-pay-refund-limit.md"), 2)
        self.assertEqual(code("inbox", "new.md"), 2)

    def test_the_hook_command_finds_the_tools_from_a_subfolder(self):
        sh = _find_sh()
        if not sh:
            self.skipTest("no sh available")
        settings = json.loads((TEMPLATE / ".claude/settings.json").read_text(encoding="utf-8"))
        command = settings["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
        repo = _repo(author="bob")
        (repo / "src").mkdir()
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(repo / "src"))

        def run():
            r = subprocess.run([sh, "-c", command], cwd=str(repo / "src"), env=env, capture_output=True,
                               input=self.payload(repo, "reqs", "pay", "REQ-pay-refund-limit.md"))
            return r.returncode, r.stderr.decode("utf-8", "replace")

        code, err = run()
        self.assertEqual(code, 2, err)
        self.assertIn("author 'bob' is not in team.md", err)
        write(repo, LIMIT, req_text())
        self.assertEqual(run()[0], 0)
        shutil.rmtree(str(repo / "tools"))
        code, err = run()
        self.assertEqual(code, 2, err)
        self.assertIn("tools/req.sh not found", err)


class ExitCodeTest(unittest.TestCase):
    def test_a_command_that_cannot_run_exits_3_and_says_why_on_stderr(self):
        repo = _repo()
        for args in (("compile", "--release", "../x"), ("compile",), ("trace", "--release", "X"),
                     ("impact", "REQ-nope"), ("compare-hash", "--base", "nope"), ("no-such-command",),
                     ("summary", "--remote"), ("version", "--need", "99.0.0")):
            code, out, err = run_req(repo, *args)
            self.assertEqual((code, out), (3, ""), args)
            self.assertTrue(err.strip(), args)
            self.assertNotIn("Traceback", err, args)

    def test_version(self):
        repo = _repo()
        code, out, _ = run_req(repo, "--version")
        self.assertEqual((code, out.strip()), (0, __version__))
        code, out, _ = run_req(repo, "version", "--need", "2.2.1")
        self.assertEqual((code, out.strip()), (0, __version__))
        self.assertIn("needs 99.0.0 or later", run_req(repo, "version", "--need", "99.0.0")[2])


class CompileGuardTest(unittest.TestCase):
    def test_compile_refuses_what_the_check_refuses(self):
        repo = _repo(status="approved", release="v1", size="XL")
        code, out, err = run_req(repo, "compile", "--release", "v1")
        self.assertEqual(code, 1, out + err)
        self.assertIn("size XL is too large for approved", out)
        self.assertFalse((repo / "releases").exists())

    def test_a_tagged_release_is_not_rewritten(self):
        repo = _repo(status="approved", release="v1")
        self.assertEqual(run_req(repo, "compile", "--release", "v1")[0], 0)
        commit(repo, "release v1")
        git(repo, "tag", "req/v1")
        first = (repo / "releases/v1.md").read_bytes()
        self.assertEqual(run_req(repo, "compile", "--check")[0], 0)
        code, out, err = run_req(repo, "compile", "--release", "v1")  # nothing changed: nothing to refuse
        self.assertEqual(code, 0, out + err)
        self.assertIn("releases/v1.md is up to date", out)
        write(repo, LIMIT, req_text(status="done", release="v1"))  # the status may change after the baseline
        commit(repo, "done")
        code, out, err = run_req(repo, "compile", "--release", "v1")
        self.assertEqual((code, out), (3, ""), err)
        self.assertIn("release v1 is tagged (req/v1)", err)
        self.assertEqual((repo / "releases/v1.md").read_bytes(), first)
        code, out, err = run_req(repo, "compile", "--check")
        self.assertEqual(code, 0, out + err)
        self.assertIn("releases/v1.md: same as tag req/v1", out)
        self.assertEqual(run_req(repo, "compile", "--release", "v1", "--stdout")[0], 0)
        self.assertEqual(run_req(repo, "compile", "--release", "v1", "--force")[0], 0)
        self.assertNotEqual((repo / "releases/v1.md").read_bytes(), first)
        code, out, _ = run_req(repo, "compile", "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("differs from the file in tag req/v1", out)

    def test_an_untagged_release_file_is_what_compile_writes(self):
        nxt = "REQ-pay-next"
        files = {**base_files(), LIMIT: req_text(status="approved", release="v1"),
                 path_of(nxt): req_text(id=nxt, title="Next"),
                 "refine/pay.md": refine_for(["REQ-pay-refund-limit", nxt])}
        repo = with_tools(make_repo(files))
        self.assertEqual(run_req(repo, "compile", "--release", "v1")[0], 0)
        commit(repo, "release v1")
        code, out, err = run_req(repo, "compile", "--check")
        self.assertEqual(code, 0, out + err)
        self.assertIn("releases/v1.md: up to date, not tagged", out)
        write(repo, path_of(nxt), req_text(id=nxt, title="Next, reworded"))  # a draft of a later release
        commit(repo, "draft")
        self.assertEqual(run_req(repo, "compile", "--check")[0], 0)
        write(repo, LIMIT, req_text(status="approved", release="v1", title="Refund limit, changed"))
        commit(repo, "change")
        code, out, _ = run_req(repo, "compile", "--check")
        self.assertEqual(code, 1, out)
        self.assertIn("releases/v1.md: not what compile writes now", out)
        code, out, _ = run_req(repo, "compile", "--check", "--release", "v2")
        self.assertEqual(code, 1, out)
        self.assertIn("releases/v2.md: not found", out)


if __name__ == "__main__":
    unittest.main()
