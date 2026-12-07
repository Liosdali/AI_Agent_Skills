# Requirements Flow v2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the requirements-flow kit so any request becomes script-checked, implementation-ready requirements through question trees, then is implemented by Claude Code and verified against the code.

**Architecture:** A new refine file (question tree) sits between the inbox and the requirements; `reqlib/refine.py` parses and checks it, and `check`, `compile` and the baseline check learn the new links. Requirements gain `size`, `refine`, `screen` and labelled acceptance criteria with a test layer. A new `trace` command maps `REQ-<id>#AC<n>` test markers to a compiled release; skills (`req-write` v2, `req-implement`, `req-verify`) drive the conversation and the code work.

**Tech Stack:** Python 3.8+ standard library (unittest), POSIX sh (`install.sh`, `tests/test-install.sh`), Markdown skills for Claude Code (Agent Skills format).

**Spec:** `docs/superpowers/specs/2026-12-08-requirements-refine-design.md` (extends `docs/superpowers/specs/2026-12-07-requirements-flow-design.md`). Section numbers below (§n) refer to the v2 spec.

## Global Constraints

- Python 3.8+, stdlib only. Every module starts with `from __future__ import annotations`. No `str.removeprefix`, no `match`, no `Path.write_text(newline=)`; write files with `open(..., "w", encoding="utf-8", newline="\n")`.
- One frontmatter dialect: `key: value`, inline lists `[a, b]`, `#` comments after a space; double-quoted values and list items are literal (`#` and `,` kept inside quotes).
- Compile output is byte-identical on any machine: LF, sorted inputs, no timestamps.
- `install.sh` never overwrites an existing file.
- Repo text (code, skills, docs) in English. n8n is Sustainable Use License: take no text from it. Text adapted from pi (MIT) keeps a line `Adapted from earendil-works/pi (MIT).` in the file that uses it.
- Every `SKILL.md` stays under 200 lines; detail goes into reference files one level deep in the skill folder.
- Skills never commit or push without asking; never edit generated files (`result.md`, `summary-*.md`, `<req-root>/releases/**`); never invent answers.
- Plugin version `2.0.0` in `requirements-flow/.claude-plugin/plugin.json`; v2 is a clean break (no v1 compatibility mode, no upgrade mode).
- Tests: `python -m unittest discover -s requirements-flow/tests -v` and `bash requirements-flow/tests/test-install.sh` from the repo root; both must pass on ubuntu, macOS and Windows (CI matrix exists) and the unit tests on Python 3.8.
- `claude plugin validate requirements-flow` passes at the end of every phase.

## Review Focus

1. **Marker collisions in `trace`:** `REQ-pay-a#AC1` must not be satisfied by `REQ-pay-ab#AC1` or `REQ-pay-a#AC10`. Test owned by Task 14.
2. **Turkish and non-ASCII answers:** `source: suggestion` with `options: [kredi kartı, havale]` and `answer: kredi kartı` must pass; comparison is exact text after trimming. Test owned by Task 4.
3. **Windows-edited refine files:** CRLF line endings and a UTF-8 BOM parse the same as LF. Test owned by Task 3.
4. **A mistyped node heading** (`## N3 - Payment`, `## n3 · Payment`) is an error, not a silently ignored section. Test owned by Task 3.
5. **An answer that is present but empty** (`answer:` with no value) counts as unanswered, so a tree with it cannot be `closed`. Test owned by Task 4.

---

## Before Task 1

- [ ] Create the branch: `git switch -c feat/requirements-flow-v2` from an up-to-date `main`.
- [ ] Run both test suites once and confirm they pass (114 unit tests today).

---

## Phase 1: Core

### Task 1: Quoted values in the shared parser

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/model.py` (`_value`)
- Test: `requirements-flow/tests/test_model.py`

**Interfaces:**
- Produces: `split_list(raw: str) -> List[str]` in `model.py`: splits on commas outside double quotes, trims items, strips one pair of surrounding double quotes per item, drops empty items. `_value(raw)` keeps its signature and return types (`str` or `List[str]`) and now: cuts the `#` comment only at a whitespace-`#` outside quotes; returns the inner text of a fully quoted scalar; uses `split_list` inside `[...]`.

- [ ] **Step 1: Write the failing tests** in `test_model.py`:

```python
def test_quoted_scalar_keeps_hash(self):
    self.assertEqual(_value(' "#1A73E8"'), "#1A73E8")

def test_quoted_list_items_keep_commas_and_hash(self):
    self.assertEqual(_value(' ["Pay, then ship", "#000000", card]  # note'),
                     ["Pay, then ship", "#000000", "card"])

def test_unquoted_values_parse_as_v1(self):
    self.assertEqual(_value(" a b # comment"), "a b")
    self.assertEqual(_value(" [a, b]"), ["a", "b"])
    self.assertEqual(_value(" x#y"), "x#y")

def test_split_list(self):
    self.assertEqual(split_list('card, "bank, transfer" ,'), ["card", "bank, transfer"])
```

- [ ] **Step 2: Run** `cd requirements-flow && python -m unittest tests.test_model -v`. Expected: the new tests fail.
- [ ] **Step 3: Implement** `split_list` and the new `_value` in `model.py`. A quote character cannot appear inside a quoted value; add `# shortcut: no escape for '"' inside quotes; add one if a team needs it`.
- [ ] **Step 4: Run the whole unit suite.** Expected: all pass (v1 behaviour unchanged).
- [ ] **Step 5: Commit** `git add requirements-flow/template/tools/reqlib/model.py requirements-flow/tests/test_model.py && git commit -m "Let quoted values keep # and commas in the shared parser"`

### Task 2: Requirement v2 fields and acceptance-criteria format

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/model.py` (Requirement properties, `AC`, `parse_acs`)
- Modify: `requirements-flow/template/tools/reqlib/checks.py` (`REQUIRED`, new rules in `check_requirements`)
- Modify: `requirements-flow/template/templates/requirement.md`
- Modify: `requirements-flow/tests/helpers.py` (`req_text` v2 defaults)
- Test: `requirements-flow/tests/test_checks.py`, `requirements-flow/tests/test_model.py`

**Interfaces:**
- Produces in `model.py`: `Requirement.size`, `Requirement.refine`, `Requirement.screen` (string properties like `release`); `@dataclass AC(n: int, text: str, layer: str)`; `parse_acs(section: str) -> Tuple[List[AC], List[str]]` returns parsed criteria and one problem message per bad `- ` line. Accepted line: `- [AC<n>] <text> (test: unit|integration|e2e|manual)`; `n` unique and strictly ascending.
- Produces in `checks.py`: `SIZES = ("XS", "S", "M", "L", "XL")`, `READY_SIZES = ("XS", "S")`, `TEST_LAYERS = ("unit", "integration", "e2e", "manual")`, `REFINE_REF = re.compile(r"^RF-[a-z0-9]+(-[a-z0-9]+)*#N\d+$")`.
- Produces in `helpers.py`: `req_text(...)` defaults add `size: S`, `refine: RF-pay#N1`, and the criterion becomes `[AC1] Given an order of 10, when a refund of 11 is requested, then it is rejected. (test: unit)`; keyword overrides `size`, `refine`, `screen` (a key passed as `None` is left out of the output).

Rules (all errors unless noted), from spec §9:
- `size` and `refine` join `REQUIRED`; `size` must be in `SIZES`; `refine` must match `REFINE_REF`.
- Status `approved`, `in-progress`, `done` require `size` in `READY_SIZES` ("size L is too large for approved; split it").
- Every `- ` line in `## Acceptance criteria` must parse with `parse_acs` (any status).
- Warnings: statement over 30 words; statement with more than one sentence (a `.`, `!` or `?` followed by whitespace or end, counted after trimming; `120.00` does not count).

- [ ] **Step 1: Write the failing tests** in `test_checks.py`, each calling `run_checks` with one requirement:
  - `test_v2_requirement_is_clean`: default `req_text()` → `[]`.
  - `test_size_and_refine_required`: `size=None` and `refine=None` → errors naming `size` and `refine`.
  - `test_bad_size_and_refine_format`: `size="XXL"`, `refine="shop#3"` → two errors.
  - `test_approved_requires_small_size`: `status="approved", release="2026-S50", size="M"` → error containing `"too large"`.
  - `test_ac_label_and_layer_required`: `criteria="- Given x, when y, then z."` → error; `criteria="- [AC1] a (test: unit)\n- [AC1] b (test: e2e)"` → error (not ascending); `criteria="- [AC1] a (test: smoke)"` → error.
  - `test_statement_style_warnings`: a 31-word statement → warning containing `"31 words"`; `"The system shall a. The system shall b."` → warning containing `"one sentence"`; `"... charge 120.00 TRY."` → no sentence warning.
  - In `test_model.py`: `test_parse_acs` asserting `parse_acs("- [AC1] a (test: unit)\n- [AC2] b (test: manual)")[0] == [AC(1, "a", "unit"), AC(2, "b", "manual")]`.
- [ ] **Step 2: Run** the two test files. Expected: new tests fail.
- [ ] **Step 3: Implement** the properties, `AC`, `parse_acs` and the rules. Update `templates/requirement.md` to the §9 example shape (`size`, `screen` with its comment, `refine`, labelled criteria with the test layer, comments listing allowed values).
- [ ] **Step 4: Update `helpers.req_text`** to the v2 defaults above, then run the whole unit suite. Fix fixtures in older tests that build requirements by hand (for example `test_build.R`) so they carry `size`, `refine` and labelled criteria. Expected: everything passes except `test_build.test_golden_output`, which Task 6 regenerates; mark it `@unittest.expectedFailure` with the comment `# regenerated in Task 6`.
- [ ] **Step 5: Commit** the touched files: `git commit -m "Require size, refine link and labelled acceptance criteria"`

### Task 3: Refine file parser

**Files:**
- Create: `requirements-flow/template/tools/reqlib/refine.py`
- Create: `requirements-flow/template/refine/.gitkeep`
- Test: `requirements-flow/tests/test_refine.py`

**Interfaces:**
- Consumes: `parse_frontmatter`, `_value`, `split_list`, `read_text`, `ParseError`, `Issue`, `_join` from `model.py`.
- Produces in `refine.py`:
  - `@dataclass Answer(handle: str, text: str, source: str)` from body lines `- <handle>: <answer> (source: suggestion|user)` (Phase 2 uses them; parse now).
  - `@dataclass Node(nid: str, title: str, line: int, fields: dict, answers: List[Answer])`; `fields` values parsed with `_value`.
  - `@dataclass Refine(path: str, fields: dict, request: str, nodes: List[Node])` with properties `id`, `status`, `author`, `source`, `slug` (`id` without `RF-`) and method `node(nid: str) -> Optional[Node]`.
  - `parse_refine(path: str, text: str) -> Refine`; raises `ParseError("line <n>: ...")`.
  - `load_refines(repo: Path, req_root: str) -> Tuple[List[Refine], List[Issue]]`: every `<req-root>/refine/*.md` (not subfolders), sorted; a parse error becomes `Issue("error", path, msg)`.
  - `parse_ref(value: str) -> Optional[Tuple[str, str]]`: `"RF-shop#N3"` → `("RF-shop", "N3")`, else `None`.
- Format (spec §7): frontmatter, then `## Request`, then node sections `## N<k> · <title>`. Inside a node: `key: value` lines (duplicate key → error), `- ` answer lines, blank lines. Any other `## ` heading is an error ("node heading must be '## N<k> · <title>'"); `N<k>` must be unique. Text between the frontmatter and the first heading must be blank.

- [ ] **Step 1: Write the failing tests** in `test_refine.py`, using a module constant `SHOP` holding the §7 example file:
  - `test_parses_example`: id, `status == "open"`, three nodes, `node("N3").fields["reqs"] == ["REQ-checkout-card", "REQ-checkout-transfer"]`, `node("N1").fields["out_of_scope"] == ["shipment tracking"]`.
  - `test_crlf_and_bom_parse_the_same`: write `"﻿" + SHOP.replace("\n", "\r\n")` to a temp repo's `refine/shop.md`, load with `load_refines`, and compare field by field with the LF parse.
  - `test_bad_headings_are_errors`: `## N3 - Payment`, `## n3 · Payment`, `## Notes` each raise `ParseError` mentioning the line.
  - `test_duplicate_node_and_key`: two `## N1 · x` → error; two `answer:` lines in a node → error.
  - `test_answer_lines`: `- ayse: card, bank transfer (source: user)` → `Answer("ayse", "card, bank transfer", "user")`; a line without `(source: …)` → error.
  - `test_load_refines_reports_parse_errors`: a repo with one good and one broken file → one refine, one error issue.
- [ ] **Step 2: Run** `test_refine.py`. Expected: fails (module missing).
- [ ] **Step 3: Implement** `refine.py` and add `template/refine/.gitkeep`.
- [ ] **Step 4: Run** the whole suite. Expected: pass (except the marked golden test).
- [ ] **Step 5: Commit** `git commit -m "Parse refine files"`

### Task 4: Refine checks and the `check` command

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/refine.py` (`check_refines`)
- Modify: `requirements-flow/template/tools/req.py` (`cmd_check`)
- Modify: `requirements-flow/install.sh` (map `refine/*` under `--req-root`)
- Modify: `requirements-flow/tests/helpers.py` (`refine_for`, `base_files`)
- Test: `requirements-flow/tests/test_refine.py`, `requirements-flow/tests/test_cli.py`, `requirements-flow/tests/test-install.sh`

**Interfaces:**
- Consumes: Task 3 types; `Requirement`, `Member`, `Issue`.
- Produces: `check_refines(refines: List[Refine], reqs: List[Requirement], team: List[Member]) -> List[Issue]` in `refine.py`; `helpers.refine_for(ids: List[str], slug: str = "pay", status: str = "closed") -> str` (one root node `N1` answered by `ayse`, `source: user`, `reqs: [<ids>]`); `base_files()` gains `"refine/pay.md": refine_for(["REQ-pay-refund-limit"])`.

Rules (spec §7 and §9), errors:
- Frontmatter: `id` = `RF-<slug>` = file stem; `status` in `open | closed`; `author` in `team.md`; `source` present.
- `parent:` names an existing node; `children:` entries exist and each has `parent:` equal to this node; no parent cycles.
- Every node has `question:`. A node is answered when `answer:` is non-empty. An unanswered node (without `audience:`, which Phase 2 adds) has `owner:` in `team.md`.
- An answered node (without `audience:`) has `source:` in `suggestion | user` and `by:` in `team.md`, and at least one of `children`, `reqs`, `out_of_scope`, `no_requirement`.
- `recommended:` values ⊆ `options:`. `source: suggestion` requires every value of `split_list(answer)` to be in `options:` (exact text after trim).
- Every ID in `reqs:` exists and that requirement's `refine` equals `<RF-id>#<nid>`; every requirement's `refine` names an existing file and node whose `reqs:` lists it.
- `status: closed` requires every node answered and resolved.
- A requirement with status `approved | in-progress | done` requires its refine file `closed`.
- `continues:` (optional) is a `parse_ref` reference to an existing node, and `continues_item:` (required with it) is in that node's `out_of_scope:`.

- [ ] **Step 1: Write the failing tests** in `test_refine.py` (helper `issues(files)` builds a repo from `base_files()` plus `files`, loads requirements and refines, returns `check_refines(...)` messages):
  - `test_base_files_are_clean` → `[]`.
  - `test_closed_tree_with_open_node_fails`; `test_empty_answer_counts_as_unanswered` (`answer:` empty, `status: closed` → error).
  - `test_unanswered_node_needs_owner`; `test_answered_node_needs_source_by_and_resolution`.
  - `test_suggestion_must_come_from_options`: `options: [card]`, `answer: cash`, `source: suggestion` → error; `options: [kredi kartı, havale]`, `answer: kredi kartı` → clean.
  - `test_links_both_ways`: requirement pointing to `RF-pay#N2` that does not list it → error; node listing a requirement whose `refine` points elsewhere → error.
  - `test_approved_requires_closed_tree`.
  - `test_children_parent_consistency_and_cycle`.
  - `test_continues_must_name_a_cut_item`.
  - In `test_cli.py`: `test_check_reports_refine_errors` (open node in a closed tree → exit 1, message names `refine/pay.md`).
  - In `test-install.sh`: with `--req-root requirements`, `requirements/refine/.gitkeep` exists.
- [ ] **Step 2: Run** them. Expected: fail.
- [ ] **Step 3: Implement** `check_refines`; in `cmd_check` load refines with `load_refines` and add `check_refines(refines, reqs, team)` issues (skip the refine checks when `team.md` failed to load; its error is already reported). Add `refine/*` to the `--req-root` case list in `install.sh`.
- [ ] **Step 4: Run** both suites; fix older tests whose repos now need a refine file by adding `"refine/pay.md": refine_for([...their IDs])`. Expected: pass (except the marked golden test).
- [ ] **Step 5: Commit** `git commit -m "Check refine trees and their links to requirements"`

### Task 5: Baseline freezes linked refine files

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/baseline.py`
- Modify: `requirements-flow/template/tools/req.py` (`cmd_check`)
- Test: `requirements-flow/tests/test_baseline.py`

**Interfaces:**
- Consumes: `parse_refine`, `parse_ref`, `Refine` (Task 3); `baselined` (existing).
- Produces: `check_refine_baseline(repo: Path, req_root: str, refines: List[Refine]) -> List[Issue]` in `baseline.py`: for the latest `req/<X>` tag, take the refine files that the frozen requirements (from `baselined`) link to; each must exist now and parse to the same frontmatter, request and nodes as the tagged blob. Messages: "refine file linked from a baselined requirement changed (baseline req/X)" and "refine file linked from a baselined requirement deleted (baseline req/X)".

- [ ] **Step 1: Write the failing tests** in `test_baseline.py`, using its temp-repo pattern: tag `req/2026-S50` with an approved requirement linked to `refine/pay.md`; then (a) edit a node's `question:` → error; (b) delete the file → error; (c) edit a refine file linked only from a draft requirement → no error.
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement** and call it from `cmd_check` next to `check_baseline`.
- [ ] **Step 4: Run** the suite. Expected: pass (except the marked golden test).
- [ ] **Step 5: Commit** `git commit -m "Freeze refine files linked from baselined requirements"`

### Task 6: Compile adds size, screen and Out of scope

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/build.py`
- Modify: `requirements-flow/template/tools/req.py` (`cmd_compile`)
- Modify: `requirements-flow/tests/golden/2026-S50.md`
- Test: `requirements-flow/tests/test_build.py`

**Interfaces:**
- Consumes: `Refine`, `load_refines`, `parse_ref` (Task 3).
- Produces: `compile_errors(reqs: List[Requirement], release: str, refines: List[Refine]) -> List[Issue]` (adds "refine file RF-x is not closed" for included requirements); `compile_release(reqs, results, release, base_hash, refines: List[Refine]) -> str`.
- Release file changes: the per-requirement line becomes `type: <t> · area: <a> · size: <s> · screen: <screen or -> · status: <st> · depends_on: <...>`; a `## Out of scope` section after `## Requirements` and before `## Decisions`, one line per item `- <item> (<RF-id>#<nid>)`, collected from every node of every refine file that an included requirement links to, deduplicated, sorted by the whole line; omitted when empty.

- [ ] **Step 1: Write the failing tests:** remove the `expectedFailure` mark; add `test_out_of_scope_section` (two included requirements linking to one refine file with `out_of_scope: [b item, a item]` on N1 → the section lists `a item` then `b item`, once each); `test_open_refine_blocks_compile`.
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement**; `cmd_compile` loads refines and passes them.
- [ ] **Step 4: Regenerate the golden file** from the new `compile_release` output, read it and confirm the header line and the section order match this task, then run the suite. Expected: all pass.
- [ ] **Step 5: Commit** `git commit -m "Compile size, screen and the out-of-scope list into the release"`

### Task 7: `req-write` v2 skill, question banks and refine format reference

**Files:**
- Modify: `requirements-flow/skills/req-write/SKILL.md`
- Create: `requirements-flow/skills/req-write/refine-format.md`
- Create: `requirements-flow/skills/req-write/questions/product.md`, `ui.md`, `data.md`, `access.md`, `tech.md`, `quality.md`
- Test: `requirements-flow/tests/test_skill_samples.py`

**Interfaces:**
- Consumes: the file formats of Tasks 2–4 (the samples must pass `check_refines` and `check_requirements`).

Content (spec §6):
- `SKILL.md` (under 200 lines), steps in this order: input is free text or an inbox file; intake with the `- ` prefix, appending to an existing file; triage table with classes `need | constraint | bug | change | task` and the user's approval; facts first (search `reqs/` for `change`, check a named screen exists in a code repo, ask for the need behind a stated solution when it would change what gets built); a refine file for every approved item; question rounds over the frontier, numbered, each with options and a recommendation, through the multiple-choice question tool when available, free text always allowed; provenance `suggestion | user`; the scope question first on each branch, cuts into `out_of_scope:`; leaves become requirement files with `size` ≤ S, labelled criteria with exact values and a test layer, the `refine:` back-link, `screen:` when on a screen; technology choices as `type: constraint`; inbox markers `→ RF-<slug>` while the tree is open, requirement IDs once leaves exist; run `check` until clean; session summary in the order summary → decisions needed with owners ("no owner" written out) → files. The "Do not" list keeps v1's items and adds: never write `source: user` for an option you offered; never close a tree with an open node; never write a requirement larger than S.
- `refine-format.md`: the §7 format and rules, with ```markdown samples of a closed tree (button colour: two nodes, a `change` with `supersedes`, a quoted colour value) and the requirement files it links to.
- Question banks: one file per §6 table row, each a short list of questions grouped by topic, each with typical options. `ui.md` covers location (screen › section › row), states (empty, loading, success, error), exact copy, destructive confirmation labels and what an edit to a verified value resets. `tech.md` covers language, framework, database, hosting and third-party services, and says the answers become `type: constraint` requirements.

- [ ] **Step 1: Write the failing test** `test_req_write_refine_sample_is_valid` in `test_skill_samples.py`: take the ```markdown blocks of `skills/req-write/refine-format.md`, fill placeholders with the existing `fill`, write the refine file and the requirement files into a temp repo with `base_files()`, and assert `check_refines` and `check_requirements` return no errors.
- [ ] **Step 2: Run.** Expected: fail (file missing).
- [ ] **Step 3: Write** `SKILL.md`, `refine-format.md` and the six banks.
- [ ] **Step 4: Run** the suite and `wc -l requirements-flow/skills/req-write/SKILL.md` (under 200).
- [ ] **Step 5: Commit** `git commit -m "Turn req-write into the single entry with question rounds"`

### Task 8: Worked samples and behaviour evals

**Files:**
- Create: `requirements-flow/tests/samples/shop/` and `requirements-flow/tests/samples/button/` (each a minimal requirements root: `team.md`, `glossary.md`, `req.config`, `smells-en.txt`, `inbox/`, `refine/`, `reqs/`)
- Create: `requirements-flow/tests/test_samples.py`
- Create: `requirements-flow/tests/evals/README.md` (plus suite files if Claude Code's plugin eval exists)

**Interfaces:**
- Consumes: `make_repo`, `TOOLS` from `helpers.py`; `run_req` from `test_cli.py`.

- `shop`: "I want to build an e-commerce site." → a refine tree at least three levels deep, one `out_of_scope` branch, one `type: constraint` technology requirement, the tree closed, every requirement `size` ≤ S. (Task 11 adds the team node.)
- `button`: "Change the colour of the button under the summary section on the order detail page." → a two-node tree, an existing approved requirement `superseded` by a new one with `supersedes:`, a quoted colour value, `screen: orders/order-detail#summary`.

- [ ] **Step 1: Write the failing test** `test_samples.py`: for each sample folder, copy it into a temp git repo with `tools/`, commit, run `req.py check`; assert exit 0 and `0 error(s)`.
- [ ] **Step 2: Run.** Expected: fail (folders missing).
- [ ] **Step 3: Write the samples.** Run `claude plugin eval --help`; if the command exists, write an eval suite in its format for both requests, played by a simulated beginner, with the expectations of spec §14; otherwise write `tests/evals/README.md` with the two scenarios, the simulated-user script and the expectations as a manual checklist.
- [ ] **Step 4: Run** the suite. Expected: pass.
- [ ] **Step 5: Commit** `git commit -m "Add worked samples and behaviour evals for req-write"`

### Task 9: `req-check`, `req-reviewer`, rules and docs for Phase 1

**Files:**
- Modify: `requirements-flow/skills/req-check/SKILL.md`, `requirements-flow/agents/req-reviewer.md`, `requirements-flow/skills/req-compile/SKILL.md`
- Modify: `requirements-flow/template/AGENTS.md`, `requirements-flow/README.md`, `requirements-flow/.claude-plugin/plugin.json`

- `req-check`: a fifth review question ("Is it a leaf? Could two developers implement it very differently?"); open refine nodes listed by owner next to open questions; it does not repeat what the script already fails on.
- `req-reviewer`: duplicate = the same behaviour or the same change; sharing a screen, a term or an error message is not enough; overlap = part of the same behaviour. Ends with `Adapted from earendil-works/pi (MIT).`
- `req-compile`: the result summary mentions size, screen and the Out of scope section.
- Template `AGENTS.md`: stage rows 2, 8 and 9 from spec §5; "Requirement files" lists `size`, `refine`, `screen`, the criterion format and test layers; a writing rule (short sentences, active voice, one statement per sentence; English in ASD-STE100 style; Turkish: kısa cümle, etken çatı, cümle başına tek ifade); "Never" gains "never write `source: user` for an offered option" and "never close a refine file with an open node".
- `README.md`: stages table, refine files, new fields, the flow diagram, and a "From 1.x" note: install 2.0 fresh.
- `plugin.json`: `"version": "2.0.0"`.

- [ ] **Step 1:** Make the edits.
- [ ] **Step 2: Run** the unit suite, `bash requirements-flow/tests/test-install.sh` and `claude plugin validate requirements-flow`. Expected: all pass.
- [ ] **Step 3: Commit** `git commit -m "Document v2 core rules and bump the kit to 2.0.0"`

---

## Phase 2: Team

### Task 10: Team nodes in refine files

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/refine.py` (`check_refines`)
- Modify: `requirements-flow/template/tools/req.py` (pass `repo`, `req_root`)
- Test: `requirements-flow/tests/test_refine.py`

**Interfaces:**
- Changes: `check_refines(refines, reqs, team, repo: Path, req_root: str) -> List[Issue]` (it now reads `decisions/` for vote-resolved nodes); update the caller and the test helper.
- Produces: `node_status(node: Node) -> str` returning `"unanswered" | "waiting" | "agreed" | "disagreed"` for nodes with `audience:`, used in check messages.

Rules (spec §8.1), errors:
- `audience:` is a non-empty list of `team.md` handles; the literal `team` is an error ("write the handles; team is expanded when the node is written").
- `policy:` is `first`, `quorum-<n>` with 1 ≤ n ≤ audience size, or `all`. `deadline:` is `YYYY-MM-DD`. Both are required with `audience:`; `owner:`, `by:` and node-level `source:` are not used with it.
- Answer lines: handle in the audience, at most one per handle, `source: suggestion` values ⊆ `options:`.
- Policy met: `first` ≥ 1 answer; `quorum-<n>` ≥ n; `all` every audience member, or `closed_with_missing:` equal (as a set) to the audience minus those who answered, with `deadline:` present.
- `answer:` is allowed only when the policy is met. One distinct answer text → `answer:` equals it. More than one → the node needs `decision: vote: CONFLICT-<slug>`, that conflict's `result.md` must be `decided`, and `answer:` must equal the `answer:` line of the winning option in its `options.md`.
- Dates are never compared with today.

- [ ] **Step 1: Write the failing tests:** `test_audience_must_be_handles`, `test_policy_and_deadline_formats`, `test_first_quorum_all_resolution` (a table of cases), `test_closed_with_missing_must_match`, `test_agreed_answer_must_match`, `test_disagreement_needs_vote`, `test_answer_follows_vote_winner` (temp `decisions/CONFLICT-x/` with `options.md` carrying `answer:` lines and a decided `result.md`).
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the suite. Expected: pass.
- [ ] **Step 5: Commit** `git commit -m "Let several teammates answer a refine node"`

### Task 11: Votes for team nodes

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/votes.py` (`start`)
- Modify: `requirements-flow/template/tools/reqlib/report.py` (`check_vote`, `check_pr`)
- Modify: `requirements-flow/tests/samples/shop/` (add a team node resolved by a vote)
- Test: `requirements-flow/tests/test_tally.py`, `requirements-flow/tests/test_report.py`

**Interfaces:**
- Produces in `votes.py`: `options_frontmatter(folder: Path) -> dict`; `start(...)` (same signature) uses `options.md` `electorate:` when present, every handle in `team.md` (else `ValueError` naming the handle), otherwise `team.md` (v1). `_options` is unchanged.
- Produces in `report.py`: `check_vote(conflict: str, repo: Path, req_root: str, reqs: List[Requirement]) -> Optional[str]`, the vote branch of `check_decision` moved out (which now calls it); `check_pr` also loads the refine files changed on the branch (`changed_files(repo, base, _join(req_root, "refine"))`) and runs `check_vote` for every node with `decision: vote: CONFLICT-<slug>`, even when no requirement file changed.

- [ ] **Step 1: Write the failing tests:** `test_start_uses_options_electorate` (an electorate of three in a team of five; quorum 2); `test_start_rejects_unknown_electorate_handle`; `test_pr_checks_votes_of_changed_refine_nodes` (a PR changing only a refine file whose vote decision has a hand-edited `result.md` → error).
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement**, then extend the `shop` sample with team node `N3` (audience of three, `policy: all`, two different answers, a decided conflict with `electorate:`, `affects: []` and `answer:` lines). `test_samples` must still pass.
- [ ] **Step 4: Run** the suite. Expected: pass.
- [ ] **Step 5: Commit** `git commit -m "Run team-node disagreements through the vote with the node's audience"`

### Task 12: Team flow in the skills, and skills for other tools

**Files:**
- Modify: `requirements-flow/skills/req-write/SKILL.md`, `requirements-flow/skills/req-write/refine-format.md`, `requirements-flow/skills/req-check/SKILL.md`, `requirements-flow/skills/req-decide/SKILL.md`, `requirements-flow/skills/req-compare/SKILL.md`, `requirements-flow/skills/install/SKILL.md`
- Modify: `requirements-flow/install.sh`, `requirements-flow/tests/test-install.sh`, `requirements-flow/README.md`

- `req-write`: when a question belongs to several people, write `audience:` as explicit handles (expand "team" from `team.md` at that moment), `policy:` and `deadline:`; never answer for them. `refine-format.md` gains a team-node sample that `test_req_write_refine_sample_is_valid` also checks.
- `req-check`: open nodes listed per owner and per audience member who has not answered; past-deadline nodes listed with who is missing.
- `req-decide`: team-node conflicts get `options.md` with `electorate: [<audience>]`, one option per distinct answer with `affects: []` and `answer: <text>`; after the result, the node's `answer:` copies the winner's `answer:` text.
- `req-compare`: if no subagent tool is available, do the review inline following `req-reviewer.md` in this skill's folder or the plugin's `agents/req-reviewer.md`.
- `install.sh --agents-skills`: copies `skills/<name>/**` for `req-write req-check req-compare req-decide req-compile req-implement req-verify` (those that exist) to `.agents/skills/<name>/`, and `agents/req-reviewer.md` to `.agents/skills/req-compare/req-reviewer.md`, each through `copy_new`. The usage text, the install skill and the README document the flag.

- [ ] **Step 1: Write the failing install tests:** `--agents-skills` creates `.agents/skills/req-write/SKILL.md` and `.agents/skills/req-compare/req-reviewer.md`; a pre-existing `.agents/skills/req-write/SKILL.md` is left alone and listed as kept; without the flag nothing is created under `.agents/`.
- [ ] **Step 2: Run** `bash requirements-flow/tests/test-install.sh`. Expected: fail.
- [ ] **Step 3: Implement** the flag and the skill text.
- [ ] **Step 4: Run** both suites and `claude plugin validate requirements-flow`. Find out whether Claude Code reads `.agents/skills/`; if it does, the README tells plugin users not to pass the flag.
- [ ] **Step 5: Commit** `git commit -m "Support team questions in the skills and install skills for other tools"`

---

## Phase 3: Implement and verify

### Task 13: Release file parser

**Files:**
- Create: `requirements-flow/template/tools/reqlib/trace.py` (first part)
- Test: `requirements-flow/tests/test_trace.py`

**Interfaces:**
- Consumes: `AC`, `parse_acs` (Task 2), `ParseError`.
- Produces: `@dataclass ReleaseReq(id: str, acs: List[AC])`; `parse_release(text: str) -> List[ReleaseReq]` reading `### <ID> · <title>` headings and the following `#### Acceptance criteria` section up to the next `####` or `###`; raises `ParseError` on a criterion that `parse_acs` rejects.

- [ ] **Step 1: Write the failing test** `test_parse_release_reads_golden`: parse `tests/golden/2026-S50.md`; assert the IDs in file order and that the first requirement's `acs[0].layer == "unit"` and `acs[0].n == 1`.
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run.** Expected: pass.
- [ ] **Step 5: Commit** `git commit -m "Read requirements and criteria back from a release file"`

### Task 14: `trace` command

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/trace.py`
- Modify: `requirements-flow/template/tools/req.py` (`cmd_trace`, parser)
- Modify: `requirements-flow/template/AGENTS.md` (command list)
- Test: `requirements-flow/tests/test_trace.py`, `requirements-flow/tests/test_cli.py`

**Interfaces:**
- Produces in `trace.py`:
  - `MARKER = re.compile(r"(?<![A-Za-z0-9-])(REQ-[a-z0-9]+(?:-[a-z0-9]+)+#AC\d+)(?![0-9])")`.
  - `DATA_DIRS = ("decisions", "inbox", "refine", "releases", "reports", "reqs", "templates")`.
  - `code_files(code_dir: Path) -> List[str]` from `git ls-files -z --cached --others --exclude-standard`, sorted.
  - `excluded(path: str, req_root: str, same_repo: bool) -> bool`: when the code is this repo, skip `<req-root>/`, or every `DATA_DIRS` folder when `req_root == "."`.
  - `find_markers(code_dir: Path, files: List[str]) -> Dict[str, List[str]]`: marker → sorted files; unreadable or non-UTF-8 files are skipped.
  - `trace_lines(reqs: List[ReleaseReq], markers: Dict[str, List[str]], only: Optional[str]) -> Tuple[List[str], bool]`: lines `<ID>#AC<n>: <files joined by ', '>`, `<ID>#AC<n>: missing`, `<ID>#AC<n>: manual, needs a person`, then `Trace: <c> of <a> automated criteria covered, <m> manual`; the bool means nothing is missing.
- CLI: `req.sh trace --release <X> [--code <dir>] [--id <REQ-id>]`; the release name is validated with `RELEASE_RE`; a missing `releases/<X>.md` prints `error: <path> not found; run compile first`; exit 1 when anything is missing.

- [ ] **Step 1: Write the failing tests:**
  - `test_marker_boundaries`: text `REQ-pay-ab#AC1 REQ-pay-a#AC10` yields exactly `{"REQ-pay-ab#AC1", "REQ-pay-a#AC10"}`, so `REQ-pay-a#AC1` stays missing.
  - `test_untracked_counts_ignored_does_not`: a temp git repo with a committed test, an untracked test and a `.gitignore`d file, each with its own marker; only the first two are found.
  - `test_requirement_data_is_excluded`: a marker inside `reports/verify-X.md` of the same repo is not counted.
  - `test_manual_listed_not_searched`, `test_only_filters_one_requirement`.
  - CLI: `test_trace_exit_codes` (all covered → 0; one missing → 1 and a line ending `#AC1: missing`); `test_trace_needs_compiled_release`.
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the suite. Expected: pass.
- [ ] **Step 5: Commit** `git commit -m "Trace acceptance criteria to test markers in the code"`

### Task 15: `req-implement` skill

**Files:**
- Create: `requirements-flow/skills/req-implement/SKILL.md`
- Modify: `requirements-flow/README.md`, `requirements-flow/template/AGENTS.md` (stage 8)

Content (spec §11.3): input is a release name or a path; read the release file and the code repo's `AGENTS.md`/`CLAUDE.md`; work in release order; per requirement, write tests first with `REQ-<id>#AC<n>` in the test name or an adjacent comment, then implement, run the code repo's tests, run `sh tools/req.sh trace --release <X> --id <ID>` (with `--code` when the requirements repo is separate); respect "Out of scope"; never add behaviour no requirement states; on any ambiguity stop and report it as a request for `req-write`; never edit requirement files; no commit or push without asking. Result: requirements done, the trace output, anything stopped and why.

- [ ] **Step 1:** Write the skill (under 200 lines) and the doc rows.
- [ ] **Step 2: Run** `claude plugin validate requirements-flow`. Expected: pass.
- [ ] **Step 3: Commit** `git commit -m "Add req-implement for Claude Code to build a release"`

### Task 16: `req-verify` skill

**Files:**
- Create: `requirements-flow/skills/req-verify/SKILL.md`
- Modify: `requirements-flow/README.md`, `requirements-flow/template/AGENTS.md` (stage 9)

Content (spec §11.4): run the code repo's tests and `trace`; per requirement, read the statement, the criteria and the code the markers point to; classify aligned, drift or gap with the §11.4 definitions; drift is fixed in code or, when the requirement is wrong, becomes a request for `req-write` with `supersedes:`; never edit a requirement to match code; list `manual` criteria for a person; write `<req-root>/reports/verify-<X>.md` when the requirements are in this repo, otherwise print the report; propose `status: done` for aligned requirements and set it only with the user's agreement. Report shape as a ```markdown block with the headings `## Summary`, `## Decisions needed`, `## Drift`, `## Gaps`, `## Aligned`, `## Manual checks`, in that order.

- [ ] **Step 1:** Write the skill and the doc rows.
- [ ] **Step 2: Run** `claude plugin validate requirements-flow` and the unit suite. Expected: pass.
- [ ] **Step 3: Commit** `git commit -m "Add req-verify to check code against a release"`

---

## Phase 4: Prototype

### Task 17: Wireframe prototypes for UI branches

**Files:**
- Modify: `requirements-flow/template/tools/reqlib/refine.py` (`prototype:` rule)
- Create: `requirements-flow/skills/req-write/prototype.md`, `requirements-flow/skills/req-write/prototype.html`
- Modify: `requirements-flow/skills/req-write/SKILL.md` (one step that offers the prototype)
- Test: `requirements-flow/tests/test_refine.py`

**Interfaces:**
- Rule: a node's `prototype:` is a path relative to `<req-root>` of the form `refine/<slug>/<nid>.html` (this file's slug and this node's id), and the file exists. Error otherwise.

- `prototype.html` is our own template: one HTML file, inline CSS and JS, no external requests, monochrome, light and dark via `prefers-color-scheme`, a row of scenario buttons above the screen, each labelled with the criterion it shows (`AC2 · card declined`), failure scenarios included, fixed outcomes (no randomness), real `<button>` elements, visible focus, `role="alert"` for errors, `prefers-reduced-motion` respected.
- `prototype.md`: when to offer it (a UI branch before its leaves are written), how to fill the template, that the user approves it before the leaf requirements are written, and that nothing from it is product code.

- [ ] **Step 1: Write the failing test** `test_prototype_path_and_existence`: wrong folder → error; missing file → error; correct path with the file → clean.
- [ ] **Step 2: Run.** Expected: fail.
- [ ] **Step 3: Implement** the rule, write the two files and the skill step.
- [ ] **Step 4: Run** the suite; open `prototype.html` in a browser once and click every scenario button.
- [ ] **Step 5: Commit** `git commit -m "Offer wireframe prototypes for UI branches"`

### Task 18: Final docs

**Files:**
- Modify: `requirements-flow/README.md`, the root `README.md` (kit row), `docs/superpowers/specs/2026-12-08-requirements-refine-design.md` (status line: implemented; note any deviation)

- [ ] **Step 1:** Make the README match what was built: stages 1–9, the file tree with `refine/`, commands including `trace`, the skill list (install, req-write, req-check, req-compare, req-decide, req-compile, req-implement, req-verify), troubleshooting rows for "refine file is not closed", "size is too large" and "trace: missing".
- [ ] **Step 2: Run** both suites and `claude plugin validate requirements-flow`. Expected: pass.
- [ ] **Step 3: Commit** `git commit -m "Bring the docs in line with requirements-flow 2.0"`
