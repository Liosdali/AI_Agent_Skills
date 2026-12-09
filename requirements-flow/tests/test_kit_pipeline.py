"""The kit's own pipeline: the lint gate, the type check and the coverage floor. This test does not run the three
tools (the kit's tests need nothing but Python). It checks that the workflow, the three configuration files and
the documents name the same commands and the same baseline, so that none of them drifts."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
WORKFLOW = KIT.parent / ".github" / "workflows" / "test-requirements-flow.yml"
BASELINE = ["build", "overview", "records", "refine", "report", "votes"]


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


class ConfigTest(unittest.TestCase):
    def test_the_lint_gate_is_unused_names_and_syntax(self):
        text = _read(KIT / "ruff.toml")
        self.assertIn('select = ["F", "E9"]', text)
        self.assertIn('target-version = "py38"', text)  # the tools run on Python 3.8

    def test_the_type_check_names_its_baseline(self):
        text = _read(KIT / "mypy.ini")
        self.assertIn("files = template/tools/req.py, template/tools/reqlib", text)
        skipped = sorted(re.findall(r"(?m)^\[mypy-reqlib\.(\w+)\]\nignore_errors = True$", text))
        self.assertEqual(skipped, BASELINE)
        for name in skipped:  # a module that is gone has no section left behind
            self.assertTrue((KIT / "template" / "tools" / "reqlib" / (name + ".py")).is_file(), name)
        for doc in (KIT / "CHANGELOG.md", KIT.parent / "docs" / "requirements-flow-decisions.md"):
            if doc.is_file():  # the documents name the same six modules
                self.assertIn("`votes`, `refine`, `records`, `build`, `report`, `overview`", _read(doc), doc.name)

    def test_coverage_measures_the_library(self):
        self.assertIn("source = template/tools/reqlib", _read(KIT / ".coveragerc"))

    def test_the_readme_gives_the_three_commands(self):
        readme = _read(KIT / "README.md")
        for cmd in ("python -m ruff check .", "python -m mypy", "python -m coverage run -m unittest discover -s tests"):
            self.assertIn(cmd, readme)


@unittest.skipUnless(WORKFLOW.is_file(), "the workflow lives in the repo that holds the kit")
class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.text = _read(WORKFLOW)

    def test_the_quality_job_runs_the_three_checks(self):
        job = self.text.split("\n  quality:\n")[1].split("\n  evals:\n")[0]
        self.assertIn("working-directory: requirements-flow", job)
        for cmd in ("python -m ruff check .", "python -m mypy", "python -m coverage run -m unittest discover -s tests"):
            self.assertIn("run: " + cmd + "\n", job, cmd)
        floor = re.search(r"python -m coverage report --fail-under=(\d+)\n", job)
        self.assertTrue(floor, "the coverage step has a floor")
        self.assertTrue(40 <= int(floor.group(1)) <= 100, floor.group(1))
        self.assertRegex(job, r'pip install "ruff==[\d.]+" "mypy==[\d.]+" "coverage==[\d.]+"')  # pinned

    def test_the_evals_start_only_by_hand(self):
        self.assertIn("\n  workflow_dispatch:\n", self.text)
        job = self.text.split("\n  evals:\n")[1]
        self.assertIn("if: github.event_name == 'workflow_dispatch' && inputs.evals\n", job)
        self.assertIn("ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}", job)
        self.assertIn("claude plugin eval . --eval-dir tests/evals --scaffold --allow-tools Bash Write Edit", job)
        self.assertIn("bubblewrap socat", job)  # a shell grant needs a sandbox backend
        # the command of the eval README is the one of the job, less the options of a pipeline
        readme = _read(KIT / "tests" / "evals" / "README.md")
        self.assertIn("claude plugin eval . --eval-dir tests/evals --scaffold --allow-tools Bash Write Edit "
                      "--no-publish", readme)

    def test_the_old_jobs_are_still_there(self):
        for part in ("os: [ubuntu-latest, macos-latest, windows-latest]", 'python-version: "3.8"',
                     "python -m unittest discover -s requirements-flow/tests -v",
                     "bash requirements-flow/tests/test-install.sh"):
            self.assertIn(part, self.text)


if __name__ == "__main__":
    unittest.main()
