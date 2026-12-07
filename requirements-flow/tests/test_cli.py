from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import TOOLS, base_files, make_repo, req_text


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


if __name__ == "__main__":
    unittest.main()
