# Requirements Flow Kit — Design

Date: 2026-12-07 · Status: draft, awaiting approval

Marks: **[user]** = decided by the user in the design conversation. **[call]** = the designer's call, open to correction. Unmarked = follows directly from a marked decision.

## 1. Intent

A team turns gathered to-dos, meeting notes and ideas into requirements, compares them within one person's set and across people, settles conflicts, and hands a single Markdown file per release to whoever implements it. **[user]**

The point is consistency: whoever writes, the output has the same shape, and whoever runs a check, the verdict is the same. Consistency comes from fixed templates and deterministic scripts; the AI agent drafts and finds, it never gates or decides. **[user: equal voice; call: script gates, agent advises]**

Today the output is a `.md` per release read by people. Later an agent may implement from it, so acceptance criteria are written testable from day one. **[user]**

## 2. Goals, non-goals, anti-goals

Goals
- One requirement format (EARS sentence + testable acceptance criteria) for everyone.
- Every raw input item traceable to a requirement or to a recorded reason for skipping it.
- Overlaps, conflicts and dependencies found within a set, against `main` and against open PRs.
- Conflicts settled with equal voice by a defined, deterministic decision procedure. **[user]**
- Byte-identical release output from the same input on any machine.
- Works with requirements in a dedicated repo or in a folder of the code repo. **[user]**
- Ships as a Claude Code plugin in this marketplace, plus `install.sh` for people without Claude Code. **[user]**

Non-goals (v1)
- Agent implementation of requirements.
- Secret ballots (commit-reveal). Documented as a possible v2 switch. **[call]**
- Running Claude inside CI (GitHub Action). Possible later. **[call]**
- Release prioritisation scoring (WSJF, RICE).
- Hosts other than GitHub (CODEOWNERS, Actions). **[call: matches the existing kit]**
- Sync with Jira/Confluence.

Anti-goals (failure even if it works)
- The agent's judgment decides a merge, a vote or a score.
- Two machines compile different release files from the same commit.
- A requirement file is deleted, or a baselined requirement is silently edited.
- One person's role or seniority gives their vote more weight.

## 3. Constraints

- Scripts: **Python 3.8+, standard library only**, no pip packages. **[user]**
- Git for Windows (Git Bash) is already required by the existing kit; a small `sh` wrapper finds the interpreter (`python3`, `python`, `py -3`).
- Follow the existing kit's shape: `template/` copied into the target repo, `install` skill with `disable-model-invocation: true`, `install.sh` that never overwrites files, tests run on ubuntu/macos/windows in CI.
- A plugin only acts in the installer's Claude Code. Everything that binds the team (scripts, CI, hooks, templates, `team.md`) is committed to the requirements repo.
- Repo text in English (repo convention). Requirement text may be Turkish or English, chosen per repo. **[call]**

## 4. Approaches

| | Approach | Trade-off |
|---|---|---|
| A | `sh` + `awk`, like `project-architecture` | No new dependency; Majority Judgment, hash checks and cycle detection are fragile and hard to test in awk |
| **B (chosen) [user]** | Python 3 stdlib | Readable and testable; every member needs Python 3.8+ |
| C (dropped) | Build on Doorstop/StrictDoc | Their formats are YAML/SDoc, not `.md`; voting and comparison would still be custom; adds a dependency |

## 5. Plugin layout (this repo)

```
requirements-flow/
  .claude-plugin/plugin.json
  README.md
  install.sh
  skills/
    install/SKILL.md       installs template into the requirements repo (disable-model-invocation)
    req-write/SKILL.md     stage 2
    req-check/SKILL.md     stage 4 (and lists open questions for stage 3)
    req-compare/SKILL.md   stage 5
    req-decide/SKILL.md    stage 6
    req-compile/SKILL.md   stage 7 and the change loop
  agents/
    req-reviewer.md        read-only (Read, Grep, Glob) subagent used by req-compare
  template/                see §6
  tests/
```

Also: a row in the root `README.md`, an entry in `.claude-plugin/marketplace.json`, and `.github/workflows/test-requirements-flow.yml` mirroring the existing test workflow.

## 6. Requirements repo layout (what `template/` installs)

`<req-root>` is `.` for a dedicated repo or e.g. `requirements` in a code repo (`install.sh --req-root`). Tooling and CI live at the repo root.

```
<repo>/
  AGENTS.md, CLAUDE.md            rules for any AI tool (CLAUDE.md = @AGENTS.md)
  .claude/settings.json           PostToolUse hook runs check --hook; deny rules (§12)
  .gitattributes                  LF rules for the kit's files and the requirement Markdown
  .githooks/pre-commit            runs check
  .github/workflows/requirements.yml
  .github/CODEOWNERS              the whole team owns the kit's files and <req-root> (equal voice)
  tools/req.sh                    interpreter finder → tools/req.py
  tools/req.py                    subcommands: check, compare-hash, path, tally, compile
  <req-root>/
    req.config                    lang: tr|en
    team.md                       handle | name | git email, in facilitator order
    glossary.md                   term | forbidden synonyms
    smells-tr.txt, smells-en.txt  vague-word lists
    templates/requirement.md
    inbox/<handle>-<YYYY-MM-DD>.md
    reqs/<area>/REQ-<area>-<slug>.md
    reports/<branch>.md           comparison reports
    decisions/CONFLICT-<slug>/    options, votes, results
    releases/<release>.md         compiled output (generated)
```

The kit scopes itself to its own files so it can sit in a code repo: CODEOWNERS, `.gitattributes` and the deny rules (§12) name the kit's paths and `<req-root>`, not the whole repo. `AGENTS.md` carries a `Requirements root: <req-root>` line that `install.sh` rewrites; skills read the root from it. **[call]**

## 7. Requirement file

One requirement per file (git-friendly, borrowed from Doorstop). Slug IDs, not numbers, so parallel branches don't collide. **[call]**

```markdown
---
id: REQ-payment-refund-limit
title: Refund limit per order
area: payment
type: functional            # functional | quality | constraint
status: draft               # draft | approved | in-progress | done | cancelled | superseded
author: ayse                # handle from team.md
release: 2026-S50           # required from approved on
depends_on: [REQ-payment-order-total]
supersedes:                 # change loop only
source: inbox/ayse-2026-12-07.md#L12
review_by:                  # set by a decision (§10.6)
---
## Statement
When a refund is requested, the system shall reject refunds above the order total.

## Rationale
## Acceptance criteria
- Given ..., when ..., then ...
## Open questions
- [ ] Is a partial refund allowed? (owner: mehmet)
## Assumptions
```

- Frontmatter is a strict subset: `key: value`, inline lists `[a, b]`, `#` comments. Anything else is a check error. No YAML library.
- Statement: one sentence in an EARS pattern (ubiquitous, `When`, `While`, `If ... then`, `Where`). Turkish repos use the Turkish equivalents defined in the template (e.g. `... olduğunda, sistem ... -meli`). **[call]**
- No `review` status: the PR is the review. `draft` may be merged to `main` but is never compiled. **[call]**
- Files are never deleted: `cancelled` or `superseded` instead.
- Release names must sort lexicographically in time order (`2026-S50`, `2027-S01`). **[call]**
- The PR author sets `approved` in the PR; merging is the approval. `in-progress` and `done` are set by hand in later PRs. **[call]**

## 8. Stages

| # | Stage | Who | Exit condition |
|---|---|---|---|
| 1 | Intake: raw input copied verbatim into `inbox/` | Person | File committed |
| 2 | Triage + write (`req-write`): each inbox line classed need / constraint / bug / task; needs and constraints become requirements; the inbox line gets an appended marker `→ REQ-x` or `→ skip: <reason>` | Agent | Every inbox item marked |
| 3 | Clarify: open questions go to their owner; unanswered ones become recorded assumptions | People | No unchecked open question on approved requirements |
| 4 | Self-check (`req-check`): script checks (§9); agent reviews against ISO 29148 (necessary, singular, unambiguous, verifiable) and within-set duplicates/contradictions | Script + agent | Script clean |
| 5 | Compare (`req-compare`): agent compares the PR's requirements with `main` and open PRs; writes `reports/<branch>.md` | Agent, CI verifies | Report present and fresh |
| 6 | Settle + approve (`req-decide`): every finding gets a decision (§10) | People, script gates | All findings decided, one teammate approves the PR |
| 7 | Compile + baseline (`req-compile`): `releases/<release>.md`, then tag `req/<release>` | Script | Compile passes (§11) |
| ↺ | Change: a baselined requirement changes only through a new requirement with `supersedes:`; the old one becomes `superseded`; restart at stage 4 | Agent + people | New release file lists the change |

## 9. Deterministic checks (`req.py check`)

Errors fail the hook, pre-commit and CI; warnings only print.

Errors
- Frontmatter parse, required fields, enum values; `id` equals file name; `area` equals folder; IDs unique.
- `author` in `team.md`; `depends_on` and `supersedes` point to existing IDs; no dependency cycles.
- `approved` and later: `release` set, no unchecked open question, at least one acceptance criterion.
- Forbidden glossary synonyms in Statement or Acceptance criteria.
- Baseline immutability: for requirements in the latest `req/<X>` tag with status other than `draft`, a non-empty `release` and `release <= X`, only `status` and `review_by` may change; such files may not be deleted. **[call]**
- Inbox list items (`- ` lines) without a `→` marker: a warning in plain `check` (so a stage-1 intake commit passes), an error in `check --base`. **[call]**
- PR mode (`check --base <ref>`): report exists for changed requirements, its hash is fresh (§10.1), every finding has a decision, votes are valid (§10). Report parsing is strict: an unknown `###` heading and an empty, unbracketed or unknown-ID `ids:` line are errors. **[call]**
- `check --base`, `compare-hash` and `compile` refuse to run while `<req-root>/reqs` has uncommitted changes, since they read git and would miss them. **[call]**

Warnings
- Smell-list words (vague terms). Warnings only: published smell detectors reach ~59% precision. **[call]**
- Statement not matching an EARS pattern.

`--hook` mode: same checks, output formatted for the Claude Code hook, like the existing kit.

## 10. Comparison and settlement

### 10.1 Report

`req-compare` (via `req-reviewer`) writes `reports/<branch>.md`:

- Frontmatter: `base_ref`, `base_hash` (`req.py compare-hash`: SHA-256 over sorted `path\0content` of every requirement file on the base), `head_hash` (same over the PR's changed requirement files), `open_prs: [#12@<sha>, ...]` or `open_prs: not checked` when `gh` is missing.
- Candidate narrowing before the agent reads: same area, shared glossary terms, `depends_on` neighbours. The report lists the compared set.
- Findings: `### F<n> · duplicate | overlap | conflict | dependency`, involved IDs, explanation, `path:` (set by script, §10.2), `decision:` (filled by people).
- CI recomputes both hashes; mismatch means the report is stale and must be regenerated. Open-PR freshness is not verified (would be flaky). **[call]**
- Fixed rubric and categories in the skill keep reports comparable across people. Recall is known to be weak (multi-requirement conflicts), so the report advises; people decide.
- Regenerating a report carries existing decisions forward to the same finding (same kind and IDs); new findings start without one. **[call]**

### 10.2 Path per finding (computed by script)

- **Full** if any involved requirement is in the latest baseline tag, has status `in-progress`/`done`, or has dependents.
- **Light** otherwise: `decision:` written by the PR author (`merge | cancel | depend | accepted-difference`). Lazy consensus: 72 hours for objections is a documented team rule, not enforced by CI. Any teammate can set `decision: vote` to move it to the full path. **[call]** `shortcut: CI cannot measure 72h at merge time; enforce later with a scheduled workflow if it gets skipped.`
- `req.py path <ID...>` prints the path for a set of IDs, so agents and people do not compute it by hand. **[call]**

### 10.3 Full path files

```
decisions/CONFLICT-<slug>/
  options.md          agent: options A, B, ... with facts (affected requirements, quality issues), no scores
  facilitator.md      script: facilitator, electorate, started; facilitator: rejected; script: rejected_r1
  r1/<handle>.md      round 1 votes
  summary-r1.md       script: distribution + objection/concern texts, no names
  r2/<handle>.md      round 2 votes (if needed)
  result.md           script: tally, winner, kept objections, review_by
```

The finding's `decision:` becomes `vote: CONFLICT-<slug>` and passes the check only once `result.md` exists.

Votes are committed to the PR's own branch (one file per voter, so concurrent pushes only need a pull). The electorate is `team.md` at `tally --start`, written into `facilitator.md`; people added later do not vote in that conflict. Report file names use the branch name with `/` replaced by `-`. **[call]**

### 10.4 Vote file

```markdown
---
voter: ayse
round: 1
---
## A
grade: 4
## B
grade: 1
consequence: refunds above the total break the accounting export
evidence: export spec section 3
alternative: option C with a manual approval step
## C
grade: 0
```

Grades: 5 full support · 4 support · 3 can accept · 2 concern (needs `reason:`) · 1 objection (needs `consequence:`, `evidence:`, `alternative:`) · 0 abstain.

Validation: voter in `team.md`; one file per voter per round; the last commit touching the file has the voter's git email. `shortcut: git emails can be forged; require signed commits if trust becomes an issue.` A grade 1 missing a field counts as 2. Whether a complete objection is substantively valid is judged by the facilitator, with an agent hint; the facilitator records rejections in `facilitator.md` as `rejected: [<handle>:<option>]` before `tally --close` (downgraded to 2; `result.md` lists them). When round 1 closes into round 2, `tally` writes the rejections in force as `rejected_r1:` into `facilitator.md`; later `rejected:` entries count for round 2 only. `summary-r1.md` stays without names. **[call]**

### 10.5 Tally (`req.py tally`)

- Quorum: votes (abstain included) from at least ⌈2/3⌉ of `team.md`. Round closes when the facilitator runs `tally --close` after quorum and two business days, or as soon as everyone voted. Non-voters are excluded, not counted as 3. **[call, revised after research]**
- Abstentions do not enter the median.
- Round 1: options with a valid objection are ineligible. Winner by Majority Judgment among eligible options. If none is eligible, write `summary-r1.md` and open round 2.
- Round 2: Majority Judgment over all options; objections no longer block.
- Majority Judgment: highest median grade wins; with an even count use the lower median; ties broken by the standard rule (remove one median grade from each tied option and repeat). A tie that survives exhaustion yields `result: tied`; the facilitator starts a new conflict folder (`CONFLICT-<slug>-2`) with a merged option and points the finding's decision to it. **[call]**
- PR gate: `check --base` re-tallies the committed votes with `facilitator.md` (`rejected_r1:` for round 1, `rejected:` for round 2) and fails if `result.md` differs in round, status, winner or `review_required`. It does not re-check the two-business-day wait, which depends on the day it runs. **[call]**

### 10.6 After the decision

- If the winner carried objections, `result.md` records them and the winning requirements get `review_by: <next release>`. Compile lists them in a "Revisit" section of that release.
- Facilitator: next handle in `team.md` order after the previous conflict's facilitator, skipping authors of involved requirements. Deterministic from existing `decisions/` folders (sorted by name).

## 11. Compile (`req.py compile --release X`)

- `X` must match `^[A-Za-z0-9][A-Za-z0-9._-]*$`, which also keeps the output path inside `releases/`. **[call]**
- Inputs: requirements with `release == X` and status `approved | in-progress | done`.
- Fails on: draft or cancelled requirements targeted at X, dependencies in a later release or not approved, cycles, open questions.
- Order: topological by `depends_on`, ties by ID.
- Sections: header (release, `base_hash`), requirements, decisions with recorded objections, "Revisit" items whose `review_by == X`, "Changes" (superseded → superseding pairs).
- Byte-identical: LF endings, sorted inputs, no timestamps or machine data.
- `req-compile` skill creates tag `req/X` locally after the compiled file is merged, on `origin/main` after a fetch, never on the PR branch; pushing the tag is the user's call. **[call]**

## 12. Protection

- Hook (template `.claude/settings.json`): PostToolUse on `Write|Edit` runs `sh tools/req.sh check --hook`.
- Deny, scoped to the kit's files: `Edit(tools/req.*)`, `Edit(tools/reqlib/**)`, `Edit(.github/workflows/requirements.yml)`, `Edit(.github/CODEOWNERS)`, `Edit(.githooks/**)`, `Edit(.claude/settings.json)`, `Edit(**/decisions/*/result.md)`, `Edit(**/decisions/*/summary-*.md)`, `Edit(**/releases/**)`, `Bash(*--no-verify*)`, `PowerShell(*--no-verify*)`. `facilitator.md` is not denied: the facilitator edits `rejected:`. **[call]**
- Pre-commit: `check`. CI: `check --base origin/main` on PRs, `check` on push.
- CODEOWNERS: the whole team on `/<req-root>/` (`*` for a dedicated repo) and on the kit's files: `/tools/req.sh`, `/tools/req.py`, `/tools/reqlib/`, `/.github/workflows/requirements.yml`, `/.github/CODEOWNERS`, `/.githooks/`, `/.claude/settings.json`, `/AGENTS.md`, `/CLAUDE.md`. One teammate's approval merges. **[call]**
- `.gitattributes`: `eol=lf` for `tools/req.sh`, `tools/req.py`, `tools/reqlib/*.py`, `.githooks/*` and `*.md` (`<req-root>/**/*.md` in a code repo); lines are appended to an existing file. **[call]**

## 13. Skills, briefly

Each skill states inputs, the exact files it writes, and "do not" rules (no commit/push without asking, never edit generated files, never invent answers to open questions, never assign grades).

- `install`: like the existing install skill; options `--req-root`, `--owner`, `--lang`; asks before overwriting `AGENTS.md`/settings.
- `req-write`: reads an inbox file, proposes triage, writes requirement files from `templates/requirement.md`, appends inbox markers, runs `check`.
- `req-check`: runs `check`, then the 29148 review, prints open questions grouped by owner.
- `req-compare`: computes hashes, narrows candidates, dispatches `req-reviewer`, writes the report.
- `req-decide`: for light findings helps the PR author write decisions; for full findings writes `options.md`, runs `tally`, shows status. Never votes.
- `req-compile`: runs compile, shows the diff against the previous release, offers the tag.

## 14. Tests

- `tests/test_req.py` (unittest): parser subset, each check rule, cycle detection, hash freshness, vote validation, Majority Judgment (even count, ties, exhausted tie, objections across rounds), facilitator rotation, compile golden file, baseline immutability against a temp git repo.
- `tests/test-install.sh` in the style of the existing `test-kit.sh`: dedicated-repo and folder installs, no overwrite.
- CI matrix ubuntu/macos/windows.

## 15. Left to the builder

- Internal structure of `req.py` and the exact wording of check messages.
- The Turkish EARS equivalents and the initial smell lists (seed from published smell catalogues).
- Exact JSON shape of hook output, following the existing kit.
- Business-day counting (weekends only, no holiday calendar). **[call]**
