from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import TEMPLATE, TOOLS, base_files, git, make_repo, refine_for, req_text, write


def _repo(**kw) -> Path:
    files = base_files()
    files["reqs/pay/REQ-pay-refund-limit.md"] = req_text(**kw)
    repo = make_repo(files)
    shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
    return repo


def _run(cmd, repo, env=None):
    r = subprocess.run(cmd, cwd=str(repo), env=env, capture_output=True)
    return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")


def run_req(repo, *args, env=None):
    return _run([sys.executable, "tools/req.py", *args], repo, env)


def _find_sh():
    sh = shutil.which("sh")
    if sh:
        return sh
    for p in (r"C:\Program Files\Git\bin\sh.exe", r"C:\Program Files (x86)\Git\bin\sh.exe"):
        if os.path.exists(p):
            return p
    return None


class CliTest(unittest.TestCase):
    def test_clean_repo_exits_0(self):
        code, out, _ = run_req(_repo(), "check")
        self.assertEqual(code, 0, out)
        self.assertTrue(out.rstrip().endswith("Requirements check: 0 error(s), 0 warning(s)"))

    def test_error_exits_1(self):
        code, out, _ = run_req(_repo(author="bob"), "check")
        self.assertEqual(code, 1)
        self.assertIn("error: reqs/pay/REQ-pay-refund-limit.md:", out)

    def test_check_reports_refine_errors(self):
        repo = _repo()
        write(repo, "refine/pay.md", refine_for(["REQ-pay-refund-limit"]) + "\n## N2 \u00b7 B\nquestion: q?\nowner: ayse\n")
        code, out, _ = run_req(repo, "check")
        self.assertEqual(code, 1, out)
        self.assertIn("error: refine/pay.md:", out)

    def test_hook_mode_exits_2_on_stderr(self):
        code, out, err = run_req(_repo(author="bob"), "check", "--hook")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("bob", err)

    def test_hook_mode_clean_exits_0(self):
        code, out, _ = run_req(_repo(), "check", "--hook")
        self.assertEqual((code, out), (0, ""))

    def test_base_flag_is_accepted(self):
        code, _, _ = run_req(_repo(), "check", "--base", "main")
        self.assertEqual(code, 0)

    def test_compile_rejects_bad_release_name(self):
        repo = _repo()
        for bad in ("../x", "a/b", "-x", ""):
            code, out, err = run_req(repo, "compile", "--release=" + bad)
            self.assertEqual((code, out), (3, ""), bad)  # could not run: the reason is on stderr
            self.assertIn("error:", err)
        self.assertFalse((repo / "x.md").exists())

    def _release_repo(self, marker_ac2=True):
        rel = ("### REQ-pay-refund-limit · T\n\n#### Acceptance criteria\n\n"
               "- [AC1] Given a, when b, then c (test: unit)\n"
               "- [AC2] Given a, when b, then c (test: unit)\n\n## Out of scope\n")
        repo = _repo()
        write(repo, "releases/X.md", rel)
        write(repo, "tests/t.py", "# REQ-pay-refund-limit#AC1\n"
              + ("# REQ-pay-refund-limit#AC2\n" if marker_ac2 else ""))
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "x")
        return repo

    def test_trace_exit_codes(self):
        code, out, _ = run_req(self._release_repo(), "trace", "--release", "X")
        self.assertEqual(code, 0, out)
        self.assertIn("REQ-pay-refund-limit#AC1: tests/t.py", out)
        code, out, _ = run_req(self._release_repo(False), "trace", "--release", "X")
        self.assertEqual(code, 1)
        self.assertTrue(any(l.endswith("#AC2: missing") for l in out.splitlines()), out)
        code, _, err = run_req(self._release_repo(), "trace", "--release", "X", "--id", "REQ-nope")
        self.assertEqual(code, 3)  # 1 means a criterion without a test; this run could not start
        self.assertIn("error:", err)

    def test_trace_needs_compiled_release(self):
        code, _, err = run_req(_repo(), "trace", "--release", "X")
        self.assertEqual(code, 3)
        self.assertIn("not found; run compile first", err)
        code, _, _ = run_req(_repo(), "trace", "--release", "../x")
        self.assertEqual(code, 3)

    def test_trace_code_must_be_a_folder(self):
        repo = self._release_repo()
        for code_dir in (repo / "nope", repo / "tests" / "t.py"):
            code, out, err = run_req(repo, "trace", "--release", "X", "--code", str(code_dir))
            self.assertEqual(code, 3, out + err)
            self.assertTrue(err.startswith("error: ") and "is not a folder" in err, err)
            self.assertNotIn("Traceback", err)

    def test_git_errors_are_reported(self):
        code, _, err = run_req(_repo(), "compare-hash", "--base", "nope")
        self.assertEqual(code, 3)
        self.assertTrue(err.startswith("error: git: "), err)
        plain = Path(tempfile.mkdtemp(prefix="reqflow-nogit-"))
        shutil.copytree(str(TOOLS), str(plain / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        for k, v in base_files().items():
            write(plain, k, v)
        code, _, err = run_req(plain, "compile", "--release", "2026-S50")
        self.assertEqual(code, 3)
        self.assertTrue(err.startswith("error: git: "), err)

    def test_dirty_requirements_refused(self):
        repo = _repo(status="approved", release="2026-S50")
        (repo / "reqs/pay/REQ-pay-new.md").write_text(req_text(id="REQ-pay-new"), encoding="utf-8")
        write(repo, "refine/pay.md", refine_for(["REQ-pay-refund-limit", "REQ-pay-new"]))
        # check --base ran and found an error (1, stdout); the other two could not run (3, stderr)
        for want, args in ((3, ("compare-hash", "--base", "main")), (1, ("check", "--base", "main")),
                           (3, ("compile", "--release", "2026-S50"))):
            code, out, err = run_req(repo, *args)
            self.assertEqual(code, want, args)
            self.assertIn("commit requirement changes first", out if want == 1 else err, args)
        self.assertFalse((repo / "releases").exists())
        self.assertEqual(run_req(repo, "check")[0], 0)  # plain check works on uncommitted files

    def test_dirty_refine_or_decisions_refused(self):
        repo = _repo(status="approved", release="2026-S50")
        write(repo, "refine/pay.md", refine_for(["REQ-pay-refund-limit"]).replace("the order total", "the paid total"))
        for want, args in ((1, ("check", "--base", "main")), (3, ("compile", "--release", "2026-S50"))):
            code, out, err = run_req(repo, *args)
            self.assertEqual(code, want, args)
            self.assertIn("refine has uncommitted changes", out if want == 1 else err, args)
        self.assertEqual(run_req(repo, "compare-hash", "--base", "main")[0], 0)  # it reads reqs/ only
        git(repo, "checkout", "--", "refine")
        write(repo, "decisions/CONFLICT-x/options.md", "x\n")  # decisions feed the release's Decisions section
        code, out, err = run_req(repo, "compile", "--release", "2026-S50")
        self.assertEqual(code, 3, out)
        self.assertIn("decisions has uncommitted changes", err)
        self.assertFalse((repo / "releases").exists())

    def test_unmarked_inbox_warns_on_commit_fails_on_pr(self):
        repo = _repo()
        (repo / "inbox").mkdir()
        (repo / "inbox/ayse.md").write_text("- refund limit\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "intake")
        code, out, _ = run_req(repo, "check")
        self.assertEqual(code, 0, out)
        self.assertIn("warning: inbox/ayse.md:1:", out)
        code, out, _ = run_req(repo, "check", "--base", "main")
        self.assertEqual(code, 1, out)
        self.assertIn("error: inbox/ayse.md:1:", out)

    def test_non_utf8_team_file_is_an_error(self):
        repo = _repo()
        (repo / "team.md").write_bytes(base_files()["team.md"].replace("Ayse", "Ayşe").encode("cp1254"))
        code, out, err = run_req(repo, "check")
        self.assertEqual(code, 1, out + err)
        self.assertIn("error: team.md: ", out)
        self.assertNotIn("Traceback", err)

    def test_commands_with_req_root(self):
        files = {"requirements/" + k: v for k, v in base_files().items()}
        files["requirements/reqs/pay/REQ-pay-a.md"] = req_text(id="REQ-pay-a", status="approved", release="2026-S50")
        files["requirements/reqs/pay/REQ-pay-b.md"] = req_text(id="REQ-pay-b")
        files["requirements/refine/pay.md"] = refine_for(["REQ-pay-a", "REQ-pay-b"])
        files["requirements/decisions/CONFLICT-refund/options.md"] = (
            "---\nconflict: CONFLICT-refund\noptions: [A, B]\n---\n## A\naffects: [REQ-pay-a]\n\n## B\naffects: [REQ-pay-b]\n")
        repo = make_repo(files)
        shutil.copytree(str(TOOLS), str(repo / "tools"), ignore=shutil.ignore_patterns("__pycache__"))
        git(repo, "checkout", "-b", "feat")
        (repo / "requirements/reqs/pay/REQ-pay-b.md").write_text(req_text(id="REQ-pay-b", title="Other"), encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "edit")
        env = dict(os.environ, REQ_ROOT="requirements")
        code, out, err = run_req(repo, "check", env=env)
        self.assertEqual(code, 0, out + err)
        self.assertIn("Requirements check: 0 error(s), 0 warning(s)", out)
        code, out, err = run_req(repo, "compare-hash", "--base", "main", env=env)
        self.assertEqual(code, 0, out + err)
        self.assertRegex(out, r"base_hash: [0-9a-f]{64}\r?\nhead_hash: [0-9a-f]{64}")
        code, out, err = run_req(repo, "tally", "CONFLICT-refund", "--start", env=env)
        self.assertEqual((code, out.strip()), (0, "facilitator: mehmet"), err)
        self.assertTrue((repo / "requirements/decisions/CONFLICT-refund/facilitator.md").is_file())
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "start")  # compile refuses uncommitted decisions
        code, out, err = run_req(repo, "compile", "--release", "2026-S50", env=env)
        self.assertEqual(code, 0, out + err)
        self.assertIn("### REQ-pay-a", (repo / "requirements/releases/2026-S50.md").read_text(encoding="utf-8"))

    def test_turkish_output_survives_legacy_console(self):
        env = dict(os.environ, PYTHONUTF8="0")
        env.pop("PYTHONIOENCODING", None)
        code, out, _ = run_req(_repo(title="İade sınırı", author="İbo"), "check", env=env)
        self.assertEqual(code, 1)
        self.assertIn("İbo", out)

    def test_req_sh_skips_broken_python(self):
        sh = _find_sh()
        if not sh:
            self.skipTest("no sh available")
        repo = _repo()
        bindir = Path(tempfile.mkdtemp(prefix="reqflow-bin-"))
        for name, body in (("python3", "exit 9009\n"), ("python", 'exec "%s" "$@"\n' % Path(sys.executable).as_posix())):
            p = bindir / name
            with open(str(p), "w", encoding="utf-8", newline="\n") as fh:  # write_text(newline=) is 3.10+
                fh.write("#!/bin/sh\n" + body)
            p.chmod(p.stat().st_mode | stat.S_IEXEC)
        env = dict(os.environ, PATH=str(bindir) + os.pathsep + os.environ["PATH"])
        code, out, err = _run([sh, "tools/req.sh", "check"], repo, env)
        self.assertEqual(code, 0, out + err)
        self.assertIn("Requirements check: 0 error(s)", out)

    def test_fresh_template_passes_check(self):
        sh = _find_sh()
        if not sh:
            self.skipTest("no sh available")
        repo = Path(tempfile.mkdtemp(prefix="reqflow-tpl-")) / "r"
        shutil.copytree(str(TEMPLATE), str(repo), ignore=shutil.ignore_patterns("__pycache__"))
        git(repo, "init", "-b", "main")
        with open(str(repo / "team.md"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write("| ayse | Ayse | ayse@x.invalid |\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "init")
        code, out, err = _run([sh, "tools/req.sh", "check"], repo)
        self.assertEqual(code, 0, out + err)

    def test_template_requirement_frontmatter_parses(self):
        from reqlib.model import parse_frontmatter
        text = (TEMPLATE / "templates/requirement.md").read_text(encoding="utf-8")
        self.assertTrue(parse_frontmatter(text))

    def test_settings_json_is_valid_and_denies_tools(self):
        s = json.loads((TEMPLATE / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertEqual(s["permissions"]["deny"], [
            "Edit(tools/req.*)", "Edit(tools/reqlib/**)", "Edit(.github/workflows/requirements.yml)",
            "Edit(.github/CODEOWNERS)", "Edit(.githooks/**)", "Edit(.claude/settings.json)",
            "Edit(**/decisions/*/result.md)", "Edit(**/decisions/*/summary-*.md)", "Edit(**/releases/**)",
            "Edit(**/reports/approval/**)", "Edit(**/decisions/*/facilitator.md)", "Edit(**/team.md)",
            "Edit(**/req.config)"])  # narrow: code repos keep their own tools/
        self.assertIn("req.sh", s["hooks"]["PostToolUse"][0]["hooks"][0]["command"])
        # the commit guard reads the command; a pattern on the word --no-verify blocked harmless commands too
        self.assertIn("guard --hook", s["hooks"]["PreToolUse"][0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
