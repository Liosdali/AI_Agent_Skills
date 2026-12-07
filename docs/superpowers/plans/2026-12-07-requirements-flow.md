# Requirements Flow Kit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a second plugin, `requirements-flow`, to this marketplace: a template + Python checker that makes a team write, compare, settle and compile requirements the same way.

**Architecture:** `template/` is copied into the requirements repo by `install.sh` (or the `install` skill). All gating logic lives in `template/tools/req.py` + `template/tools/reqlib/` (stdlib Python). Skills only draft, compare and call the script; they never decide.

**Tech Stack:** Python 3.8+ stdlib (`unittest`, `hashlib`, `dataclasses`, `subprocess`), POSIX `sh`, Git, GitHub Actions, Claude Code plugin format.

**Spec:** `docs/superpowers/specs/2026-12-07-requirements-flow-design.md` (sections cited as `§n`).

## Global Constraints

- Python 3.8 compatible: `from __future__ import annotations` in every module; no `match`, no `str.removeprefix`, no third-party imports.
- Every file read: `encoding="utf-8-sig"`, CRLF normalized to LF. Every write: `encoding="utf-8", newline="\n"`.
- `req.py` calls `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` (and stderr) at start.
- Repo root = `Path(__file__).resolve().parent.parent`. Requirements root = the line `REQ_ROOT = os.environ.get("REQ_ROOT", ".")` in `req.py`; `install.sh` rewrites the `"."` default.
- Issue output: `error: <where>: <message>` / `warning: <where>: <message>`, then `Requirements check: <E> error(s), <W> warning(s)`.
- Exit codes: 0 clean, 1 errors, 2 errors in `--hook` mode (messages on stderr), like `check-architecture.sh`.
- Fixed English headings in requirement files for every language: `## Statement`, `## Rationale`, `## Acceptance criteria`, `## Open questions`, `## Assumptions`.
- Enums: `type` ∈ `functional|quality|constraint`; `status` ∈ `draft|approved|in-progress|done|cancelled|superseded`; finding kind ∈ `duplicate|overlap|conflict|dependency`; light decision ∈ `merge|cancel|depend|accepted-difference|vote: CONFLICT-<slug>`.
- Skills never commit or push without asking the user. Work on branch `feat/requirements-flow`.
- Tests: `python -m unittest discover -s requirements-flow/tests -v` from repo root.

## Review Focus

1. **Windows CRLF checkout** (`core.autocrlf=true`): the same requirement must hash identically on Windows and Linux → `set_hash` normalizes `\r\n` (test in Task 5).
2. **UTF-8 BOM and non-UTF-8 console** (Notepad files, cp1254 console): a BOM must not hide `---`; Turkish text must print → `utf-8-sig` read (test in Task 1), stdout reconfigure (test in Task 4).
3. **Turkish case folding**: `HIZLI` must match smell `hızlı`, `İade` must match `iade` → `fold(text, "tr")` (tests in Tasks 1 and 2).
4. **Windows `python3` Store stub** that exists but does not run: `req.sh` probes each candidate with a version check (test in Task 4).
5. **Shallow CI clone**: no `origin/main`, no tags → PR checks would pass silently. Workflow uses `fetch-depth: 0`; `check --base` fails loudly on a missing base ref (test in Task 5).

---

## File structure

```
.claude-plugin/marketplace.json                      modify: add plugin entry
.gitattributes                                       modify: add *.py text eol=lf
README.md                                            modify: add kit row
.github/workflows/test-requirements-flow.yml         create
requirements-flow/
  .claude-plugin/plugin.json
  README.md
  install.sh
  skills/{install,req-write,req-check,req-compare,req-decide,req-compile}/SKILL.md
  agents/req-reviewer.md
  template/
    AGENTS.md  CLAUDE.md  .gitattributes
    .claude/settings.json  .githooks/pre-commit
    .github/workflows/requirements.yml  .github/CODEOWNERS
    tools/req.sh  tools/req.py
    tools/reqlib/__init__.py   (empty)
    tools/reqlib/model.py      parsing, loading, Issue, fold
    tools/reqlib/checks.py     requirement, inbox, cycle checks
    tools/reqlib/gitutil.py    git plumbing
    tools/reqlib/baseline.py   baseline immutability
    tools/reqlib/report.py     hash, report parse, path, PR checks
    tools/reqlib/votes.py      vote parse, Majority Judgment, tally
    tools/reqlib/build.py      release compile
    req.config  team.md  glossary.md  smells-tr.txt  smells-en.txt
    templates/requirement.md
    inbox/.gitkeep  reqs/.gitkeep  reports/.gitkeep  decisions/.gitkeep  releases/.gitkeep
  tests/
    helpers.py  test_model.py  test_checks.py  test_baseline.py  test_cli.py
    test_report.py  test_votes.py  test_tally.py  test_build.py  golden/2026-S50.md
    test-install.sh
```

The requirement-root files (`req.config` … `releases/`) sit directly in `template/`; `install.sh` copies them under `--req-root`.

---

### Task 1: Plugin skeleton and model parser

**Files:**
- Create: `requirements-flow/.claude-plugin/plugin.json`, `requirements-flow/template/tools/reqlib/__init__.py`, `requirements-flow/template/tools/reqlib/model.py`, `requirements-flow/tests/helpers.py`, `requirements-flow/tests/test_model.py`
- Modify: `.claude-plugin/marketplace.json` (add `{"name": "requirements-flow", "source": "./requirements-flow", "description": "Team requirements: one format, comparison, equal-voice decisions and a compiled release file"}`), root `.gitattributes` (add `*.py text eol=lf`)

**Interfaces:**
- Produces (`reqlib/model.py`):
  - `class ParseError(Exception)`
  - `@dataclass Issue: level: str; where: str; message: str` (`level` ∈ `error|warning`)
  - `read_text(path: Path) -> str` — utf-8-sig, CRLF→LF.
  - `parse_frontmatter(text: str) -> tuple[dict, str]` — values `str` or `list[str]`; `[a, b]` → list, `[]` → `[]`, empty → `""`; strips a comment only when `#` follows whitespace; raises `ParseError` on missing fences, a line without `key:`, duplicate keys.
  - `parse_sections(body: str) -> dict[str, str]` — keyed by `## ` heading text, values stripped.
  - `list_items(section: str) -> list[str]` — text of lines starting with `- `.
  - `@dataclass Requirement: path: str; fields: dict; sections: dict` (path repo-relative POSIX) with properties `id`, `status`, `area`, `author`, `release`, `depends_on -> list[str]`, `supersedes -> str`, `review_by -> str`.
  - `load_requirements(repo: Path, req_root: str) -> tuple[list[Requirement], list[Issue]]` — every `*.md` under `<req_root>/reqs/`, sorted by path; parse failures become error Issues.
  - `@dataclass Member: handle: str; name: str; email: str`
  - `parse_table(text: str) -> list[list[str]]` — Markdown table rows after the `|---|` line, cells stripped.
  - `load_team(repo, req_root) -> list[Member]`; `load_glossary(repo, req_root) -> dict[str, list[str]]` (term → forbidden synonyms split on `,`); `load_config(repo, req_root) -> dict` (`key: value` lines); `load_smells(repo, req_root, lang) -> list[str]` (non-empty, non-`#` lines of `smells-<lang>.txt`).
  - `fold(text: str, lang: str) -> str` — `tr`: `İ`→`i`, `I`→`ı`, then `.lower()`; otherwise `.casefold()`.
- Produces (`tests/helpers.py`): inserts `requirements-flow/template/tools` into `sys.path` and exposes `TOOLS`, `TEMPLATE`; `TEAM` (table with ayse, mehmet, zeynep, emails `<handle>@x.invalid`); `req_text(**kw) -> str` (defaults: id `REQ-pay-refund-limit`, title `Refund limit`, area `pay`, type `functional`, status `draft`, author `ayse`, source `inbox/ayse-2026-12-07.md#L1`, statement `When a refund is requested, the system shall reject refunds above the order total.`, one acceptance criterion, empty open questions); `make_repo(files: dict[str, str], email="ayse@x.invalid") -> Path` (temp dir, `git init -b main`, isolated git config like `test-kit.sh`, writes files, commits all); `write(repo, rel, text)`; `git(repo, *args, email=None) -> str`; `base_files() -> dict` (`team.md`, `glossary.md` with row `| user | customer, client |`, `req.config` `lang: en`, `smells-en.txt` with `fast`, `appropriate`).

- [ ] **Step 1: Write the failing tests** in `test_model.py`

```python
def test_frontmatter_lists_and_comments(self):
    fm, body = parse_frontmatter("---\nid: REQ-a-b\ndepends_on: [REQ-a-c, REQ-a-d]\nstatus: draft  # note\nsource: inbox/x.md#L3\nempty:\n---\n## Statement\nx\n")
    self.assertEqual(fm["depends_on"], ["REQ-a-c", "REQ-a-d"])
    self.assertEqual(fm["status"], "draft")
    self.assertEqual(fm["source"], "inbox/x.md#L3")
    self.assertEqual(fm["empty"], "")
    self.assertEqual(parse_sections(body)["Statement"], "x")

def test_frontmatter_errors(self):
    for bad in ["id: x\n", "---\nid: x\n", "---\nno colon\n---\n", "---\na: 1\na: 2\n---\n"]:
        with self.assertRaises(ParseError):
            parse_frontmatter(bad)

def test_read_text_bom_and_crlf(self):
    p = self.tmp / "f.md"
    p.write_bytes("﻿---\r\nid: x\r\n---\r\n".encode("utf-8"))
    self.assertEqual(read_text(p), "---\nid: x\n---\n")

def test_load_requirements_reports_parse_errors(self):
    repo = make_repo({**base_files(), "reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a"), "reqs/pay/REQ-pay-bad.md": "no frontmatter"})
    reqs, issues = load_requirements(repo, ".")
    self.assertEqual([r.id for r in reqs], ["REQ-pay-a"])
    self.assertEqual([(i.level, i.where) for i in issues], [("error", "reqs/pay/REQ-pay-bad.md")])

def test_team_and_glossary(self):
    repo = make_repo(base_files())
    self.assertEqual([m.handle for m in load_team(repo, ".")], ["ayse", "mehmet", "zeynep"])
    self.assertEqual(load_glossary(repo, "."), {"user": ["customer", "client"]})

def test_fold_turkish(self):
    self.assertEqual(fold("HIZLI İade", "tr"), "hızlı iade")
    self.assertEqual(fold("FAST", "en"), "fast")
```

- [ ] **Step 2: Run** `python -m unittest discover -s requirements-flow/tests -p test_model.py -v` — Expected: FAIL (`No module named 'reqlib'`).
- [ ] **Step 3: Implement** `model.py` per Interfaces; `plugin.json` copies `project-architecture/.claude-plugin/plugin.json` fields with `"name": "requirements-flow"`, `"version": "1.0.0"`, matching description, homepage `.../tree/main/requirements-flow`, keywords `["requirements", "ears", "decision-making", "agents"]`.
- [ ] **Step 4: Run** the same command — Expected: PASS.
- [ ] **Step 5: Commit** `git add -A requirements-flow .claude-plugin .gitattributes && git commit -m "Add requirements-flow model parser"`

---

### Task 2: Requirement checks

**Files:**
- Create: `requirements-flow/template/tools/reqlib/checks.py`, `requirements-flow/tests/test_checks.py`

**Interfaces:**
- Consumes: Task 1.
- Produces (`reqlib/checks.py`):
  - `find_cycles(reqs: list[Requirement]) -> list[list[str]]` — each cycle as IDs rotated to start at its smallest ID; list sorted; unknown IDs ignored.
  - `check_requirements(reqs, team: list[Member], glossary: dict, smells: list[str], lang: str) -> list[Issue]`
  - `check_inbox(repo: Path, req_root: str) -> list[Issue]` — every line matching `^\s*- ` in `<req_root>/inbox/*.md` must contain `→` or `->` (error, `where` = `<file>:<line>`).

Rules in `check_requirements` (§9), `where` = requirement path:
- Errors: missing required field (`id title area type status author source`); bad enum; `id` ≠ file stem ("file name"); `id` not matching `^REQ-[a-z0-9]+(-[a-z0-9]+)+$` or not starting with `REQ-<area>-`; parent folder ≠ `area` ("area"); duplicate `id` ("duplicate"); `author` not a team handle; unknown ID in `depends_on`/`supersedes`; each cycle once ("cycle", `where` = smallest ID's path); `X.supersedes = Y` but `Y.status` ≠ `superseded`; status ∈ `approved|in-progress|done` with empty `release`, an unchecked `- [ ]` in Open questions, or no item in Acceptance criteria; forbidden glossary synonym (whole word, `fold`ed) in Statement or Acceptance criteria — message names the preferred term.
- Warnings: smell word (whole word, `fold`ed) in Statement or Acceptance criteria; EARS mismatch — `en` statement must match `(?i)\bshall\b`, `tr` statement must match `(?i)\w+(meli|malı)(dir|dır)?\b`.

- [ ] **Step 1: Write the failing tests** in `test_checks.py`. Helper `run_checks(files) -> list[Issue]` builds a repo with `base_files()` plus `files` and runs `check_requirements` with the loaded team/glossary/smells/lang; `msgs(issues, level)` returns messages. Inputs and assertions:

```python
def test_clean_requirement_has_no_issues(self):
    self.assertEqual(run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text()}), [])
def test_id_must_match_file_and_area(self):
    issues = run_checks({"reqs/pay/REQ-pay-x.md": req_text(id="REQ-ops-y", area="ops")})
    errs = " ".join(msgs(issues, "error"))
    self.assertIn("file name", errs); self.assertIn("area", errs)
def test_duplicate_ids(self):
    issues = run_checks({"reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a"), "reqs/pay/sub/REQ-pay-a.md": req_text(id="REQ-pay-a")})
    self.assertTrue(any("duplicate" in m for m in msgs(issues, "error")))
def test_unknown_author_and_reference(self):
    issues = run_checks({"reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a", author="bob", depends_on="[REQ-pay-missing]")})
    errs = " ".join(msgs(issues, "error"))
    self.assertIn("bob", errs); self.assertIn("REQ-pay-missing", errs)
def test_cycle_reported_once(self):
    files = {"reqs/pay/REQ-pay-a.md": req_text(id="REQ-pay-a", depends_on="[REQ-pay-b]"),
             "reqs/pay/REQ-pay-b.md": req_text(id="REQ-pay-b", depends_on="[REQ-pay-a]")}
    self.assertEqual(find_cycles(load(files)), [["REQ-pay-a", "REQ-pay-b"]])
    self.assertEqual(sum("cycle" in m for m in msgs(run_checks(files), "error")), 1)
def test_approved_needs_release_answers_and_criteria(self):
    issues = run_checks({"reqs/pay/REQ-pay-refund-limit.md": req_text(status="approved", release="", questions="- [ ] Partial? (owner: mehmet)", criteria="")})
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
    # base_files overridden: req.config "lang: tr", smells-tr.txt "hızlı"
    issues = run_checks_tr({"reqs/pay/REQ-pay-refund-limit.md": req_text(statement="Sistem HIZLI yanıt vermelidir.")})
    self.assertEqual(len(msgs(issues, "warning")), 1)
def test_inbox_markers(self):
    repo = make_repo({**base_files(), "inbox/ayse-2026-12-07.md": "- refund limit → REQ-pay-a\n- old bug -> skip: bug\n- unmarked\n"})
    self.assertEqual(len(check_inbox(repo, ".")), 1)
```

- [ ] **Step 2: Run** `python -m unittest discover -s requirements-flow/tests -p test_checks.py -v` — Expected: FAIL (`No module named 'reqlib.checks'`).
- [ ] **Step 3: Implement** `checks.py` per the rules. Cycle detection: DFS over sorted IDs with an explicit stack; dedupe cycles by their rotated tuple.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `git add requirements-flow && git commit -m "Add requirement checks"`

---

### Task 3: Git plumbing and baseline immutability

**Files:**
- Create: `requirements-flow/template/tools/reqlib/gitutil.py`, `requirements-flow/template/tools/reqlib/baseline.py`, `requirements-flow/tests/test_baseline.py`

**Interfaces:**
- Produces (`gitutil.py`):
  - `class GitError(Exception)`
  - `git(repo: Path, *args: str) -> bytes` — `subprocess.run([...], cwd=repo, capture_output=True)`; non-zero → `GitError(stderr)`.
  - `ref_exists(repo, ref) -> bool` — `git rev-parse --verify --quiet <ref>^{commit}`.
  - `latest_baseline_tag(repo) -> Optional[str]` — max of `git tag --list "req/*"` by string.
  - `read_tree(repo, ref, prefix: str) -> dict[str, bytes]` — repo-relative path → blob bytes for files under `prefix` (`"."` = whole repo).
  - `changed_files(repo, base: str, prefix: str) -> tuple[list[str], list[str]]` — (added/modified, deleted) from `git diff --name-status <base>...HEAD -- <prefix>`.
  - `last_commit_email(repo, path: str) -> Optional[str]` — `git log -1 --format=%ae -- <path>`; `None` if never committed.
  - `current_branch(repo) -> str` — `GITHUB_HEAD_REF` if set, else `git rev-parse --abbrev-ref HEAD`.
- Produces (`baseline.py`): `check_baseline(repo, req_root, reqs: list[Requirement]) -> list[Issue]` — for the latest tag: every requirement file in the tag must still exist (error "requirement files are never deleted"); for each, the current parsed file must equal the tagged parsed file after removing `status` and `review_by` from both frontmatters (error "baselined requirement changed; use supersedes"). No tag → `[]`.

- [ ] **Step 1: Write the failing tests** in `test_baseline.py`

```python
def test_no_tag_no_issues(self):
    self.assertEqual(check_baseline(repo, ".", reqs), [])
def test_status_change_allowed(self):
    # tag req/2026-S50 on an approved req; change status to in-progress; commit
    self.assertEqual(check_baseline(repo, ".", reload(repo)), [])
def test_statement_change_rejected(self):
    # tag, change the statement, commit
    self.assertTrue(any("supersedes" in i.message for i in check_baseline(repo, ".", reload(repo))))
def test_deleted_file_rejected(self):
    # tag, git rm the file, commit
    self.assertTrue(any("never deleted" in i.message for i in check_baseline(repo, ".", reload(repo))))
def test_latest_tag_by_name(self):
    # tags req/2026-S49, req/2026-S50
    self.assertEqual(latest_baseline_tag(repo), "req/2026-S50")
def test_changed_files(self):
    # branch feat from main; add reqs/pay/REQ-pay-new.md; git rm reqs/pay/REQ-pay-old.md; commit
    self.assertEqual(changed_files(repo, "main", "reqs"), (["reqs/pay/REQ-pay-new.md"], ["reqs/pay/REQ-pay-old.md"]))
```

- [ ] **Step 2: Run** `python -m unittest discover -s requirements-flow/tests -p test_baseline.py -v` — Expected: FAIL.
- [ ] **Step 3: Implement** `gitutil.py` and `baseline.py`.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `git add requirements-flow && git commit -m "Add baseline immutability check"`

---

### Task 4: `check` CLI, wrapper and hook mode

**Files:**
- Create: `requirements-flow/template/tools/req.py`, `requirements-flow/template/tools/req.sh`, `requirements-flow/tests/test_cli.py`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces: `req.py` with argparse subcommands; this task adds `check [--hook] [--base REF]`; later tasks add `compare-hash`, `path`, `tally`, `compile`. `main(argv: list[str]) -> int`. `check` runs `load_requirements` + `check_requirements` + `check_inbox` + `check_baseline` (+ `report.check_pr` once Task 5 lands, when `--base` is given).
- `req.sh`: POSIX sh; tries `python3`, `python`, `py -3` in order; uses the first for which `<cmd> -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)'` exits 0; `exec <cmd> "$(dirname "$0")/req.py" "$@"`; none → `Python 3.8+ not found.` on stderr, exit 1.

- [ ] **Step 1: Write the failing tests** in `test_cli.py` (copy `template/tools` into the temp repo's `tools/`; run as subprocess with `cwd=repo`; decode output as UTF-8)

```python
def test_clean_repo_exits_0(self):
    code, out, err = run_req(repo, "check")
    self.assertEqual(code, 0)
    self.assertTrue(out.rstrip().endswith("Requirements check: 0 error(s), 0 warning(s)"))
def test_error_exits_1(self):            # req_text(author="bob")
    code, out, _ = run_req(repo, "check")
    self.assertEqual(code, 1)
    self.assertIn("error: reqs/pay/REQ-pay-refund-limit.md:", out)
def test_hook_mode_exits_2_on_stderr(self):
    code, out, err = run_req(repo, "check", "--hook")
    self.assertEqual((code, out), (2, ""))
    self.assertIn("bob", err)
def test_turkish_output_survives_legacy_console(self):
    # title "İade sınırı", author "bob"; env PYTHONUTF8=0, PYTHONIOENCODING removed
    code, out, _ = run_req(repo, "check")
    self.assertEqual(code, 1)
    self.assertIn("İade", out)
def test_req_sh_skips_broken_python(self):
    # temp bin dir first on PATH containing an executable "python3" that does `exit 9009`,
    # and a "python" shim that execs sys.executable
    code, _, _ = run_sh(repo, "tools/req.sh", "check")
    self.assertEqual(code, 0)
```

- [ ] **Step 2: Run** `python -m unittest discover -s requirements-flow/tests -p test_cli.py -v` — Expected: FAIL.
- [ ] **Step 3: Implement** `req.py` and `req.sh` (`git add --chmod=+x`).
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `git add requirements-flow && git commit -m "Add req check command and wrapper"`

---

### Task 5: Comparison report, hashes and PR mode

**Files:**
- Create: `requirements-flow/template/tools/reqlib/report.py`, `requirements-flow/tests/test_report.py`
- Modify: `requirements-flow/template/tools/req.py` (add `compare-hash --base REF`, `path ID...`, wire `check --base REF`)

**Interfaces:**
- Consumes: Tasks 1, 3.
- Produces (`report.py`):
  - `set_hash(files: dict[str, bytes]) -> str` — SHA-256 hex over sorted paths of `path.encode() + b"\0" + content.replace(b"\r\n", b"\n") + b"\0"`.
  - `report_name(branch: str) -> str` — `branch.replace("/", "-") + ".md"`.
  - `@dataclass Finding: fid: str; kind: str; ids: list[str]; path: str; decision: str`
  - `@dataclass Report: base_ref: str; base_hash: str; head_hash: str; open_prs: object; findings: list[Finding]`
  - `parse_report(text: str) -> Report` — frontmatter as §10.1; findings from headings `^### (F\d+) · (duplicate|overlap|conflict|dependency)$`, each followed by `ids:`, `path:`, `decision:` lines (values parsed like frontmatter values) until the next `###`.
  - `finding_path(ids: list[str], reqs, baseline_ids: set[str]) -> str` — `"full"` if any id is in `baseline_ids`, has status `in-progress|done`, or appears in another requirement's `depends_on`; else `"light"`.
  - `hashes(repo, req_root, base: str) -> tuple[str, str]` — base: `set_hash(read_tree(repo, base, f"{req_root}/reqs"))`; head: `set_hash` of the added/modified requirement files read from `HEAD`.
  - `check_pr(repo, req_root, base: str, reqs) -> list[Issue]`: missing base ref → error `base ref <REF> not found; fetch full history (fetch-depth: 0)` and stop; deleted requirement files → error; if any requirement file changed: `<req_root>/reports/<report_name(current_branch)>` must exist ("reports/"), hashes must equal `hashes(...)` ("report is stale; run req-compare again"), every finding's `path` must equal `finding_path`, every `decision` non-empty and valid for its path (light: any light decision; full: only `vote: CONFLICT-<slug>`).
- CLI: `compare-hash --base REF` prints `base_hash: <h>` and `head_hash: <h>`; `path ID...` prints `full` or `light`.

- [ ] **Step 1: Write the failing tests** in `test_report.py`

```python
def test_hash_ignores_crlf_and_order(self):
    self.assertEqual(set_hash({"b": b"x\r\n", "a": b"y\n"}), set_hash({"a": b"y\n", "b": b"x\n"}))
def test_hash_changes_with_path(self):
    self.assertNotEqual(set_hash({"a": b"x"}), set_hash({"b": b"x"}))
def test_report_name(self):
    self.assertEqual(report_name("feat/pay-refund"), "feat-pay-refund.md")
def test_parse_report_findings(self):
    r = parse_report(REPORT_TWO_FINDINGS)   # F1 overlap light "merge"; F2 conflict full "vote: CONFLICT-refund"
    self.assertEqual([(f.fid, f.kind, f.decision) for f in r.findings],
                     [("F1", "overlap", "merge"), ("F2", "conflict", "vote: CONFLICT-refund")])
def test_finding_path(self):
    # a: draft; b: depends_on [a]; c: draft; baseline_ids {"REQ-pay-d"}
    self.assertEqual(finding_path(["REQ-pay-a"], reqs, set()), "full")       # has dependent b
    self.assertEqual(finding_path(["REQ-pay-d"], reqs, {"REQ-pay-d"}), "full")
    self.assertEqual(finding_path(["REQ-pay-c"], reqs, set()), "light")
def test_pr_requires_report(self):           # branch adds a req, no report
    self.assertTrue(any("reports/" in i.message for i in check_pr(repo, ".", "main", reqs)))
def test_pr_stale_report(self):              # report written with current hashes, then statement edited and committed
    self.assertTrue(any("stale" in i.message for i in check_pr(repo, ".", "main", reqs)))
def test_pr_fresh_report_with_light_decision(self):   # hashes from hashes(); finding light, decision "merge"
    self.assertEqual(check_pr(repo, ".", "main", reqs), [])
def test_pr_full_finding_needs_vote(self):   # finding on a baselined id, decision "merge"
    self.assertTrue(check_pr(repo, ".", "main", reqs))
def test_pr_missing_base_ref(self):
    self.assertIn("fetch-depth: 0", check_pr(repo, ".", "origin/nope", reqs)[0].message)
def test_pr_no_req_changes_no_report_needed(self):   # branch changes only inbox
    self.assertEqual(check_pr(repo, ".", "main", reqs), [])
```

- [ ] **Step 2: Run** `python -m unittest discover -s requirements-flow/tests -p test_report.py -v` — Expected: FAIL.
- [ ] **Step 3: Implement** `report.py` and the CLI wiring.
- [ ] **Step 4: Run** all tests: `python -m unittest discover -s requirements-flow/tests -v` — Expected: PASS.
- [ ] **Step 5: Commit** `git add requirements-flow && git commit -m "Add comparison report checks"`

---

### Task 6: Vote files and Majority Judgment

**Files:**
- Create: `requirements-flow/template/tools/reqlib/votes.py`, `requirements-flow/tests/test_votes.py`

**Interfaces:**
- Consumes: Task 1 (`parse_frontmatter`, `parse_sections`).
- Produces (`votes.py`, part 1):
  - `@dataclass Grade: value: int; fields: dict`
  - `@dataclass Vote: voter: str; round: int; grades: dict` (option → `Grade`)
  - `parse_vote(text: str) -> Vote` — frontmatter `voter`, `round`; each `## <option>` section holds `key: value` lines; `grade` required int.
  - `validate_vote(vote, stem: str, round_no: int, options: list[str], electorate: list[str]) -> list[str]` — one message each for: voter ≠ stem; voter not in electorate; round ≠ round_no; option missing; unknown option; grade outside 0–5; grade 2 without `reason`.
  - `is_objection(g: Grade) -> bool` — `value == 1` and `consequence`, `evidence`, `alternative` all non-empty.
  - `effective(g: Grade, rejected: bool) -> int` — `value == 1` and (not `is_objection` or `rejected`) → 2; else `value`.
  - `majority_judgment(grades: dict[str, list[int]]) -> list[str]` — caller removes abstentions (0); returns the sorted options tied at the top (length 1 = winner).

Majority Judgment (the signature does not determine the tie-break):

```python
def majority_judgment(grades):
    pool = {o: sorted(g) for o, g in grades.items()}
    alive = sorted(pool)
    while True:
        med = {o: (pool[o][(len(pool[o]) - 1) // 2] if pool[o] else None) for o in alive}
        valued = [o for o in alive if med[o] is not None]
        if not valued:
            return alive
        top = max(med[o] for o in valued)
        alive = [o for o in valued if med[o] == top]
        if len(alive) == 1:
            return alive
        for o in alive:
            pool[o].remove(top)
```

- [ ] **Step 1: Write the failing tests** in `test_votes.py`

```python
def test_parse_vote(self):
    v = parse_vote(SPEC_EXAMPLE)   # §10.4 example verbatim
    self.assertEqual({o: g.value for o, g in v.grades.items()}, {"A": 4, "B": 1, "C": 0})
    self.assertTrue(is_objection(v.grades["B"]))
def test_validate_vote_messages(self):
    # voter "bob" in file "bob", electorate ayse/mehmet, options A,B,C; grades A=7, B=2 (no reason), C missing
    self.assertEqual(len(validate_vote(v, "bob", 1, ["A", "B", "C"], ["ayse", "mehmet"])), 4)
def test_incomplete_or_rejected_objection_counts_as_2(self):
    self.assertEqual(effective(Grade(1, {"consequence": "x"}), False), 2)
    self.assertEqual(effective(Grade(1, {"consequence": "x", "evidence": "y", "alternative": "z"}), True), 2)
    self.assertEqual(effective(Grade(1, {"consequence": "x", "evidence": "y", "alternative": "z"}), False), 1)
def test_mj_highest_median(self):
    self.assertEqual(majority_judgment({"A": [4, 4, 5], "B": [3, 5, 5]}), ["B"])
def test_mj_even_count_lower_median(self):
    self.assertEqual(majority_judgment({"A": [3, 5], "B": [4, 4]}), ["B"])
def test_mj_tie_break(self):
    self.assertEqual(majority_judgment({"A": [3, 4, 4, 5], "B": [2, 4, 4, 4]}), ["A"])
def test_mj_exhausted_tie(self):
    self.assertEqual(majority_judgment({"A": [4, 4], "B": [4, 4]}), ["A", "B"])
def test_mj_option_without_grades_loses(self):
    self.assertEqual(majority_judgment({"A": [], "B": [2]}), ["B"])
```

- [ ] **Step 2: Run** `python -m unittest discover -s requirements-flow/tests -p test_votes.py -v` — Expected: FAIL.
- [ ] **Step 3: Implement** part 1 of `votes.py`.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `git add requirements-flow && git commit -m "Add vote parsing and Majority Judgment"`

---

### Task 7: Tally, facilitator and decision gate

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/votes.py`, `requirements-flow/template/tools/reqlib/report.py`, `requirements-flow/template/tools/req.py` (add `tally`)
- Create: `requirements-flow/tests/test_tally.py`

**Interfaces:**
- Consumes: Task 6; Task 3 (`last_commit_email`); Task 1 (`load_team`, `load_requirements`).
- Produces (`votes.py`, part 2):
  - `business_days(start: date, end: date) -> int` — weekdays strictly after `start` up to and including `end`.
  - `next_facilitator(order: list[str], previous: Optional[str], skip: set) -> str` — first handle after `previous` (wrapping; from the start when `None`) not in `skip`; if every handle is in `skip`, ignore `skip`.
  - `start(repo, req_root, conflict: str, today: date) -> str` — requires `decisions/<conflict>/options.md` (frontmatter `conflict`, `options: [A, B]`; each `## <option>` section has `affects: [REQ-...]`); writes `facilitator.md` with frontmatter `facilitator`, `electorate: [...]` (team.md order), `started: YYYY-MM-DD`, `rejected: []`; raises `ValueError` if it exists. Previous facilitator = from the other conflicts' `facilitator.md` with the greatest `(started, folder name)`. Skip = authors of every requirement in any option's `affects`. Returns the handle.
  - `tally(repo, req_root, conflict, close: bool, today: date) -> dict` — votes from `r1/`, or `r2/` once `summary-r1.md` exists. Validates each vote; on close also requires `last_commit_email(file) == team email of the voter` (uncommitted vote → error). Applies `rejected` entries (`<handle>:<option>`) via `effective`. Without `close`: returns `{"round", "voted", "quorum_met", "can_close", "errors"}`. With `close`: refuses (returns errors) unless quorum (`ceil(2 * len(electorate) / 3)` voters) and (`business_days(round_started, today) >= 2` or every elector voted). Round 1: options with any objection (complete, not rejected) are ineligible; MJ over eligible options' non-zero effective grades; none eligible → write `summary-r1.md` (frontmatter `started: <today>`; per option the grade histogram and the objection/concern texts, no handles) and return `{"status": "round2-open"}`. Round 2: MJ over all options; objections against the winner are kept. Writes `result.md`.
  - `result.md` frontmatter: `conflict`, `status` (`decided|tied`), `round`, `winner` (empty when tied), `review_required: [...]` (winner's `affects` when objections were kept, else `[]`). Body: table `| option | median | grades |`, `## Objections kept` (handle · option · consequence / evidence / alternative), `## Rejected objections`.
  - `read_result(repo, req_root, conflict) -> Optional[dict]` — frontmatter of `result.md`, `None` if absent.
- `report.check_pr` addition: a `vote: CONFLICT-x` decision is valid only if `read_result` returns `status: decided`; every id in its `review_required` must have a non-empty `review_by`.
- CLI: `tally CONFLICT-x (--start | --status | --close) [--today YYYY-MM-DD]` (default today = `date.today()`).

- [ ] **Step 1: Write the failing tests** in `test_tally.py` (team ayse/mehmet/zeynep; `options.md` with A affects `[REQ-pay-a]` by ayse, B affects `[REQ-pay-b]` by ayse; helper `vote(repo, handle, round, **grades)` writes `r<round>/<handle>.md` and commits with that member's email)

```python
def test_business_days(self):
    self.assertEqual(business_days(date(2026, 12, 4), date(2026, 12, 8)), 2)   # Fri → Tue
def test_facilitator_rotation_skips_authors(self):
    self.assertEqual(next_facilitator(["ayse", "mehmet", "zeynep"], "ayse", {"mehmet"}), "zeynep")
    self.assertEqual(next_facilitator(["ayse"], None, {"ayse"}), "ayse")
def test_start_writes_facilitator_once(self):
    self.assertEqual(start(repo, ".", "CONFLICT-refund", D), "mehmet")      # ayse skipped as author
    with self.assertRaises(ValueError): start(repo, ".", "CONFLICT-refund", D)
def test_close_needs_quorum(self):          # 1 of 3 voted, today = start + 3 business days
    self.assertTrue(tally(repo, ".", C, True, D3)["errors"])
def test_close_waits_two_business_days(self):
    # 2 of 3 voted, today = start → refused; third votes, same day → allowed
def test_round1_winner_without_objection(self):
    # A gets one complete objection; B grades 4,4,3 → result status decided, winner B, review_required []
def test_all_objected_opens_round2(self):
    # both options get a complete objection → returns round2-open; summary-r1.md exists and contains no handle
def test_round2_keeps_objection_and_requires_review(self):
    # r2: A median highest with an objection → winner A, review_required ["REQ-pay-a"]
def test_rejected_objection_downgraded(self):
    # facilitator.md rejected: [zeynep:A]; zeynep objected to A → A eligible in round 1
def test_vote_by_wrong_email_rejected_on_close(self):
    # r1/mehmet.md committed with ayse's email → close returns an error naming mehmet
def test_tied_result(self):
    # all grades 4 → result status tied, winner ""
def test_pr_full_decision_requires_decided_result(self):
    # report finding full, decision "vote: CONFLICT-refund": no result.md → error; decided result and review_by set → []
```

Write each commented test's assertions in full from the comment.

- [ ] **Step 2: Run** `python -m unittest discover -s requirements-flow/tests -p test_tally.py -v` — Expected: FAIL.
- [ ] **Step 3: Implement** part 2, the `check_pr` rule and the CLI.
- [ ] **Step 4: Run** all tests — Expected: PASS.
- [ ] **Step 5: Commit** `git add requirements-flow && git commit -m "Add tally, facilitator rotation and decision gate"`

---

### Task 8: Release compile

**Files:**
- Create: `requirements-flow/template/tools/reqlib/build.py`, `requirements-flow/tests/test_build.py`, `requirements-flow/tests/golden/2026-S50.md`
- Modify: `requirements-flow/template/tools/req.py` (add `compile --release X [--stdout]`)

**Interfaces:**
- Consumes: Task 2 (`find_cycles`), Task 5 (`set_hash`), Task 7 (`read_result`).
- Produces (`build.py`):
  - `compile_errors(reqs, release: str) -> list[Issue]` — requirement with `release == X` and status `draft|cancelled`; included requirement with an unchecked open question; a dependency not `approved|in-progress|done`, with empty `release`, or with `release > X`; cycles among included IDs.
  - `compile_release(reqs, results: list[dict], release: str, base_hash: str) -> str` — included = `release == X` and status `approved|in-progress|done`.

Output shape (LF, one trailing newline, blank line between blocks, empty optional sections omitted):

```markdown
# Release <X>

base_hash: <set_hash over all requirement files at HEAD>

## Requirements

### <ID> · <title>

type: <type> · area: <area> · status: <status> · depends_on: <comma list or ->

#### Statement

<text>

#### Acceptance criteria

<text>

#### Rationale

<text>

#### Assumptions

<text>

## Decisions

- <CONFLICT> · winner <W> · objections kept: <n>

## Revisit

- <ID> · <title>

## Changes

- <OLD> → <NEW>
```

- Decisions: results with `status: decided` whose winner's `affects` intersects the included IDs. Revisit: non-cancelled requirements with `review_by == X`. Changes: included requirements with `supersedes`.
- Requirement order: Kahn's topological sort over `depends_on` restricted to included IDs, always taking the smallest ready ID.
- CLI writes `<req_root>/releases/<X>.md` (or stdout with `--stdout`); on errors prints them, exits 1, writes nothing.

- [ ] **Step 1: Write the failing tests** in `test_build.py`

```python
def test_golden_output(self):
    # fixture: approved a, b; approved c depends_on [a]; approved d supersedes old (superseded); e draft release 2026-S51 review_by 2026-S50
    self.assertEqual(compile_release(reqs, [], "2026-S50", "h"), (GOLDEN / "2026-S50.md").read_text(encoding="utf-8"))
def test_deterministic_with_shuffled_input(self):
    self.assertEqual(compile_release(reqs, [], "2026-S50", "h"), compile_release(list(reversed(reqs)), [], "2026-S50", "h"))
def test_draft_in_release_fails(self):
    self.assertTrue(compile_errors([draft_in_s50], "2026-S50"))
def test_dependency_in_later_release_fails(self):
    self.assertTrue(compile_errors([a_s50_dep_b, b_s51], "2026-S50"))
def test_dependency_not_approved_fails(self):
    self.assertTrue(compile_errors([a_s50_dep_b, b_draft], "2026-S50"))
def test_cli_writes_nothing_on_error(self):
    code, _, _ = run_req(repo, "compile", "--release", "2026-S50")
    self.assertEqual(code, 1)
    self.assertFalse((repo / "releases/2026-S50.md").exists())
```

- [ ] **Step 2: Run** `python -m unittest discover -s requirements-flow/tests -p test_build.py -v` — Expected: FAIL.
- [ ] **Step 3: Implement** `build.py` and the CLI. Generate the golden file once with the implementation, read it against the shape above, then commit it.
- [ ] **Step 4: Run** all tests — Expected: PASS.
- [ ] **Step 5: Commit** `git add requirements-flow && git commit -m "Add release compile"`

---

### Task 9: Template files

**Files:**
- Create under `requirements-flow/template/`: `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`), `.gitattributes`, `.claude/settings.json`, `.githooks/pre-commit`, `.github/workflows/requirements.yml`, `.github/CODEOWNERS`, `req.config`, `team.md`, `glossary.md`, `smells-en.txt`, `smells-tr.txt`, `templates/requirement.md`, `.gitkeep` in `inbox/ reqs/ reports/ decisions/ releases/`
- Modify: `requirements-flow/tests/test_cli.py`

Values:
- `.gitattributes`: `* text=auto eol=lf`, `*.sh text eol=lf`, `*.py text eol=lf`, `.githooks/* text eol=lf`.
- `.githooks/pre-commit`: `#!/bin/sh` + `exec sh tools/req.sh check`.
- `.claude/settings.json`: PostToolUse `matcher: "Write|Edit"` → `sh "$CLAUDE_PROJECT_DIR/tools/req.sh" check --hook`, `shell: bash`, `timeout: 60`, `statusMessage: "Requirements check"`; deny list exactly as §12.
- `requirements.yml`: on `pull_request` and `push`; `actions/checkout@v4` with `fetch-depth: 0`; `actions/setup-python@v5` with `python-version: "3.x"`; PR step `sh tools/req.sh check --base "origin/${{ github.base_ref }}"`; push step `sh tools/req.sh check`.
- `CODEOWNERS`: first line `# Replace @YOUR_TEAM with the GitHub team that owns the requirements. Everyone has an equal say.`, then `* @YOUR_TEAM`.
- `req.config`: `lang: en`. `team.md`: header row `| handle | name | email |` + separator, no members. `glossary.md`: header `| term | forbidden |` + separator.
- Smell lists (one per line): en `fast, appropriate, adequate, user-friendly, easy, flexible, as needed, if possible, etc, some, several, minimal, efficient, robust, quickly, normally, usually, approximately, sufficient, reasonable`; tr `hızlı, uygun, yeterli, kullanıcı dostu, kolay, esnek, gerekirse, mümkünse, vb, bazı, birkaç, minimum, verimli, sağlam, çabuk, normalde, genellikle, yaklaşık, makul, gerektiği gibi`.
- `templates/requirement.md`: §7 example with placeholders (`REQ-<area>-<slug>`, `<handle>`), plus an HTML comment listing the five EARS patterns in English and Turkish (`... olduğunda, sistem ... -meli`, `... iken, sistem ... -meli`, `Eğer ... ise, sistem ... -meli`, `... varsa, sistem ... -meli`, `Sistem ... -meli`).
- `AGENTS.md`: the §8 stage table, the §13 "never" rules, commands `sh tools/req.sh check | compare-hash --base origin/main | path <ID...> | tally <CONFLICT> --start|--status|--close | compile --release <X>`, and the PowerShell form `& "$env:ProgramFiles\Git\bin\sh.exe" tools/req.sh check`.

- [ ] **Step 1: Write the failing tests** in `test_cli.py`

```python
def test_fresh_template_passes_check(self):
    # copy the whole template/ into a new git repo, append "| ayse | Ayse | ayse@x.invalid |" to team.md, commit
    code, out, _ = run_sh(repo, "tools/req.sh", "check")
    self.assertEqual(code, 0, out)
def test_settings_json_is_valid_and_denies_tools(self):
    s = json.loads((TEMPLATE / ".claude/settings.json").read_text(encoding="utf-8"))
    self.assertIn("Edit(tools/**)", s["permissions"]["deny"])
    self.assertIn("req.sh", s["hooks"]["PostToolUse"][0]["hooks"][0]["command"])
```

- [ ] **Step 2: Run** `python -m unittest discover -s requirements-flow/tests -p test_cli.py -v` — Expected: FAIL.
- [ ] **Step 3: Write** the template files with the values above.
- [ ] **Step 4: Run** all tests — Expected: PASS.
- [ ] **Step 5: Commit** `git add requirements-flow && git commit -m "Add requirements repo template"`

---

### Task 10: Installer

**Files:**
- Create: `requirements-flow/install.sh`, `requirements-flow/tests/test-install.sh`

**Interfaces:**
- `sh install.sh <repo-path> [--req-root <dir>] [--owner <team>] [--lang tr|en] [-h]`; default `--req-root .`, `--lang en`.
- Reuse `project-architecture/install.sh` verbatim where it applies: `set -u`/`LC_ALL=C` preamble, `fail`, `copy_new` (never overwrite), `escape_sed`, `replace_in_file`, `append_line`, CLAUDE.md `@AGENTS.md` handling, `.gitattributes` merge, existing `.claude/settings.json` → todo, `.githooks/pre-commit` chmod + `git add --chmod=+x`, `core.hooksPath` logic, final report (Added / Updated / Left alone / Check / Remaining steps) and exit code from the check.
- Repo-root files go to the repo root; requirement-root files (`req.config team.md glossary.md smells-*.txt templates/ inbox/ reqs/ reports/ decisions/ releases/`) go under `--req-root`.
- Rewrites in newly copied files: `"REQ_ROOT", "."` → `"REQ_ROOT", "<dir>"` in `tools/req.py`; `lang: en` → `lang: <lang>` in `req.config`; CODEOWNERS comment line removed and `@YOUR_TEAM` replaced when `--owner` is given (`@` added if missing). `--req-root` validated like `--src-root` (relative, no `..`, no drive letter); `--lang` must be `tr` or `en`.
- Remaining steps: add members to `team.md`; replace `@YOUR_TEAM` if not given; commit and push; turn on branch protection requiring the Requirements check and one approval; each member runs `git config core.hooksPath .githooks`; Python 3.8+ on each machine.

- [ ] **Step 1: Write the failing tests** in `test-install.sh`, using the helper style of `project-architecture/tests/test-kit.sh` (`ok`, `bad`, `new_repo`, `install`):

```
dedicated repo, defaults        → tools/req.py and team.md at root; exit 0
--req-root requirements         → requirements/team.md exists; tools/req.py contains "REQ_ROOT", "requirements"
existing AGENTS.md and team.md  → unchanged bytes; both listed under "Left alone"
--lang tr                       → req.config contains "lang: tr"
--lang de                       → exit 1
--owner org/req                 → CODEOWNERS contains "@org/req" and not "@YOUR_TEAM"
--req-root ../x                 → exit 1, output contains "must be relative"
target not a git repo           → exit 1
```

- [ ] **Step 2: Run** `bash requirements-flow/tests/test-install.sh` — Expected: `FAIL` lines, non-zero exit.
- [ ] **Step 3: Implement** `install.sh`.
- [ ] **Step 4: Run** — Expected: only `ok` lines, exit 0.
- [ ] **Step 5: Commit** `git add requirements-flow && git commit -m "Add requirements-flow installer"`

---

### Task 11: Skills, agent, docs and CI

**Files:**
- Create: `requirements-flow/skills/{install,req-write,req-check,req-compare,req-decide,req-compile}/SKILL.md`, `requirements-flow/agents/req-reviewer.md`, `requirements-flow/README.md`, `.github/workflows/test-requirements-flow.yml`
- Modify: root `README.md` (kit table row; quick start lines `/plugin install requirements-flow --marketplace Liosdali/AI_Agent_Skills` and `/requirements-flow:install`)

Content (each SKILL.md has frontmatter `name`, `description`, then Steps, "Do not", "Result", in the style of `project-architecture/skills/install/SKILL.md`; all run the script as `sh tools/req.sh ...`):
- `install`: `disable-model-invocation: true`, `argument-hint: "[req root, team or language]"`; mirrors the existing install skill with `--req-root` (`.` for a dedicated repo), `--owner`, `--lang`; shows the command and waits for approval.
- `req-write`: input an inbox file; propose the triage table (line → need / constraint / bug / task, with reason) and wait for approval; write files from `templates/requirement.md`, one EARS statement each; unknowns go to `## Open questions` with an owner from `team.md`; append inbox markers; run `check`.
- `req-check`: run `check`; review each changed requirement against necessary / singular / unambiguous / verifiable and within-author duplicates; list open questions grouped by owner; never edits requirement text without asking.
- `req-compare`: run `compare-hash --base origin/main`; collect candidates (same area, shared glossary terms, `depends_on` neighbours; open PRs via `gh pr list --json number,headRefOid` + `git fetch origin pull/<n>/head`, else `open_prs: not checked`); dispatch `req-reviewer`; set each finding's `path:` from `path <ids>`; write `reports/<branch with / → ->.md` in the §10.1 format with `decision:` empty.
- `req-decide`: light findings → help the PR author pick and write a decision; full findings → write `decisions/<CONFLICT>/options.md` (facts only, `affects:` per option), run `tally --start`, explain the §10.4 vote format, run `tally --status` / `--close` on request. Never writes a vote or a grade, never rejects an objection itself.
- `req-compile`: run `compile --release X`; show `git diff` against the previous release file; after the user merges, offer `git tag req/X` (never push).
- `agents/req-reviewer.md`: frontmatter `name: req-reviewer`, `tools: Read, Grep, Glob`; input changed IDs and candidate IDs; output only findings in the four categories with involved IDs and a two-line explanation; never proposes a winner or a grade.
- `test-requirements-flow.yml`: copy of `test-project-architecture.yml` with paths `requirements-flow/**` and its own file; matrix ubuntu/macos/windows with `actions/setup-python@v5` (`"3.x"`), steps `python -m unittest discover -s requirements-flow/tests -v` and `bash requirements-flow/tests/test-install.sh`; extra job `runs-on: ubuntu-22.04`, `python-version: "3.8"`, unittest step only.
- Kit `README.md`: purpose; stage table (§8); install paths (plugin / script) and settings table (`--req-root`, `--owner`, `--lang`); protection table like the existing kit; decision rules (§10.2–10.6) in plain words; troubleshooting: Python not found, stale report, missing base ref.

- [ ] **Step 1: Validate** with `claude plugin validate requirements-flow` if available — Expected: no errors. Otherwise confirm every SKILL.md frontmatter parses with `parse_frontmatter`.
- [ ] **Step 2: Run** the full suite: `python -m unittest discover -s requirements-flow/tests -v && bash requirements-flow/tests/test-install.sh` — Expected: PASS, exit 0.
- [ ] **Step 3: Commit** `git add -A requirements-flow README.md .github/workflows/test-requirements-flow.yml && git commit -m "Add requirements-flow skills, docs and CI"`
