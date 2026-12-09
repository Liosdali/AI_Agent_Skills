# AGENTS.md

This file is binding for all AI agents working with the requirements in this repo. People write and decide; agents draft, check and compare.

## This repo

Requirements root: `.`

- `<req-root>` in this file and in the requirements-flow skills means the folder on the line above, relative to the repo root (`.` is the repo root). Requirement data lives under it; `tools/`, `.githooks/`, `.github/` and `.claude/` stay at the repo root.
- Run every command from the repo root.
- Check: `sh tools/req.sh check`
- Check in Windows PowerShell: `& "$env:ProgramFiles\Git\bin\sh.exe" tools/req.sh check`
- Other commands (same prefix):
  - `sh tools/req.sh status [--base origin/main]`: where the work stands and the next step
  - `sh tools/req.sh summary [--remote --base origin/main]`: one line per requirement
  - `sh tools/req.sh impact <ID> [--code <dir>]`: what a change of one requirement touches
  - `sh tools/req.sh review-hash --base origin/main` (or `review-hash <ID...>`)
  - `sh tools/req.sh candidates --base origin/main [--remote]`
  - `sh tools/req.sh compare-hash --base origin/main`
  - `sh tools/req.sh path <ID...>`
  - `sh tools/req.sh pr-text --base origin/main`: a pull-request description from the branch's files
  - `sh tools/req.sh tally <CONFLICT> --start|--status|--close`
  - `sh tools/req.sh compile --release <X>`
  - `sh tools/req.sh trace --release <X> [--code <dir>] [--id <REQ-id>]`
- `compare-hash`, `check --base` and `compile` refuse to run while `<req-root>/reqs` has uncommitted changes; `check --base` and `compile` also while `<req-root>/refine` has, and `compile` also while `<req-root>/decisions` has. Commit requirement changes first.
- Language and word lists: `<req-root>/req.config`, the vague words in `<req-root>/smells-en.txt` and `smells-tr.txt`, the absolute terms in `<req-root>/absolutes-en.txt` and `absolutes-tr.txt`. Team and facilitator order: `<req-root>/team.md`. Terms and their definitions: `<req-root>/glossary.md`.

## Core rules

### 1. Think Before Coding

- Don't assume. If something is unclear, stop and ask.
- Don't hide confusion. Name what's confusing.
- Surface tradeoffs before you make the call.
- Restate the assumption back so we know we agree.

### 2. Simplicity First

- Minimum text that states the requirement.
- No speculative requirements. No flexibility nobody asked for.
- One requirement, one file, one sentence.

### 3. Surgical Changes

- Touch only what you must to satisfy the request.
- Don't reword or "improve" requirements nobody asked you to change.
- If you notice a problem in an unrelated requirement, mention it. Do not fix it.

### 4. Goal-Driven Execution

- Turn the task into a checkable goal first. Run `check` after every change.
- Loop until the check is clean. Do not declare done until it is.

## Stages

| # | Stage | Who | Exit condition |
|---|---|---|---|
| 1 | Intake: raw input copied verbatim into `<req-root>/inbox/` | Person | File committed |
| 2 | Triage + refine + write (`req-write`): each inbox item is classed need / constraint / bug / change / task, after a search for the same work in the repo and on other unmerged branches; question rounds go in a refine file `<req-root>/refine/<slug>.md`; leaves become requirements; the item gets an appended marker (`→ RF-<slug>` while the tree has no requirement, then `→ REQ-x, REQ-y`, or `→ skip: <reason>`). An open point is a node with an owner; a person may cut it from scope or let the work go on with a recorded assumption | Agent + people | Every inbox item marked (commits only warn; the PR check fails); every node answered or owned |
| 3 | Check + review + approve (`req-check`): script checks; an independent reviewer judges each requirement (necessary, singular, unambiguous, complete, verifiable, feasible, leaf, consistent) and quotes the text for every finding; the review is recorded in `<req-root>/reports/review/<branch>.md`; the author fixes each finding or keeps the text with a reason; then the tree is closed and the author names the requirements to approve and their release | Script + agent, person decides | Script clean; every review finding fixed or kept with a reason; tree `closed`; `status: approved` and `release:` set for the requirements the author names |
| 4 | Compare (`req-compare`): agent compares the branch's requirements with the base and with other unmerged branches; writes `<req-root>/reports/<branch>.md` | Agent, CI verifies | Report present and fresh |
| 5 | Settle (`req-decide`): every finding gets a decision; a teammate approves the pull request | People, script gates | All findings decided, the PR check passes, one teammate approves the PR |
| 6 | Compile + baseline (`req-compile`): `<req-root>/releases/<release>.md`, then tag `req/<release>` | Script | Compile passes |
| 7 | Implement (`req-implement`): requirements in release order; tests first, each with the marker `<ID>#AC<n>` in its name or a comment next to it; an open point stops the work and goes back to `req-write` as a change; requirement files stay unchanged | Claude Code | `trace` shows every non-manual AC covered; the code repo's tests pass |
| 8 | Verify (`req-verify`): run the code repo's tests and `trace`; open each marked test and check that it checks its criterion with the exact values, at its layer, and passes; check that the code does what the statement says; class each requirement aligned, drift or gap with `file:line` evidence; write `<req-root>/reports/verify/<release>.md` (print it with a dedicated requirements repo); list `manual` criteria for a person; a drift is fixed in code or becomes a change through `req-write`, and a person picks which; requirement files stay unchanged except `status` | Agent + script, person confirms | Report has no drift or gap; status set to `done` for aligned requirements, only with a person's agreement |
| ↺ | Change: a baselined requirement changes only through a new requirement with `supersedes:`; the old one becomes `superseded`; `req-write` lists what the change touches (`impact`) and the author of the old requirement is told; the new requirement then goes on from stage 3 | Agent + people | New release file lists the change |

`sh tools/req.sh status --base origin/main` says which stage waits for whom. End every skill's summary with the next step.

`req-flow` runs the stages one after another: it reads `status`, runs the next stage's skill in full and stops only where a person outside the session, or another session, must act. It adds no rule and drops none.

`req-gaps` is not a stage. It can run at any time: it reads the existing requirements, lists what they imply but nobody wrote, and the items a person picks go to the inbox for `req-write`.

## Requirement files

- Start from `<req-root>/templates/requirement.md`. One requirement per file: `<req-root>/reqs/<area>/REQ-<area>-<slug>.md`.
- Frontmatter is `key: value`, inline lists `[a, b]` and `#` comments (a space before `#`). Nothing else.
- Statement: one sentence in one EARS pattern (When, While, If ... then, Where, While ... when, or plain "The system shall"), at most 30 words. Turkish repos use the Turkish forms listed in the template.
- Rationale: why the requirement exists, from the person's answers. A draft with an empty Rationale gets a warning.
- Fields:
  - `status`: `draft` until the author approves it for a release in `req-check`; `approved` needs `release:`, a closed tree and a recorded review; `done` is set by `req-verify` with a person's agreement. `in-progress` is optional: no skill sets it, a person may.
  - `size`: `XS`, `S`, `M`, `L` or `XL`. `approved` and later need `XS` or `S`. `S` is one focused change that one agent session can finish and test (about one developer-day). Split anything larger.
  - `refine`: `RF-<slug>#N<k>`, the leaf node in `<req-root>/refine/<slug>.md` that this requirement came from. That node lists this ID in `reqs:`. `approved` and later need the refine file to be `closed`.
  - `screen`: optional, `<menu>/<screen>#<section>`, for example `checkout/payment#methods`.
  - `review_by`: the release that revisits the requirement. A vote that kept an objection sets it. A person sets it when the requirement has assumptions; `approved` needs it then.
- Acceptance criteria: one line each, `- [AC<n>] Given ..., when ..., then ... (test: <layer>)`. Number from 1 in ascending order. The layer is `unit`, `integration`, `e2e` or `manual`; pick the lowest layer that proves the criterion. Write exact values as values: amounts with currency, limits, colour codes, quoted UI text.
- Open points live in the refine file, as nodes with an owner. A requirement file has no open-question list. An unchecked `- [ ]` under `## Open questions` in an older file still blocks approval.
- Assumptions: a node answered with `source: assumption` is an assumption a person allowed. Every requirement that comes from it, or from a node below it, lists it under `## Assumptions`. The release file collects them.
- Refine files are question trees written by `req-write`. Format: `skills/req-write/refine-format.md` in the plugin, or `.agents/skills/req-write/refine-format.md` when the skills were copied for other agent tools. Refine files are never deleted. A tree is closed in `req-check`, after the review of its requirements. A closed refine file is never edited; new work on it goes through a new refine file with `continues:`.
- Files are never deleted: set `cancelled` or `superseded`.
- A requirement released in the latest `req/<X>` tag (not draft, `release` X or earlier) is frozen: only `status` and `review_by` may change.

## Writing rule

- English (ASD-STE100 style): short sentences, active voice, one statement per sentence.
- Turkish: kısa cümle, etken çatı, cümle başına tek ifade. `skills/req-write/writing-tr.md` lists the forms to avoid.
- This applies to requirements, refine files and your summaries.

## Reviews

- The quality review is done by a reviewer that did not write the requirement: the `req-quality-reviewer` agent, or a fresh session. It answers each criterion with yes or no and quotes the requirement for every no.
- `<req-root>/reports/review/<branch>.md` records it. Each reviewed requirement is listed with the hash from `review-hash`. A finding is `fix` (the information is in the file or its tree; the wording is wrong) or `ask` (information is missing; only a person can give it).
- A finding ends in one of two ways: the text changes and the requirement is reviewed again, or the author keeps the text and the finding gets `decision: keep: <reason>`. Never write `keep:` on your own.
- The PR check fails on a requirement that is `approved` (or later) without a review of its current text, or with a finding that has no decision. Changing only `status`, `release` or `review_by` does not make a review stale.

## Conflicts and votes

- A comparison finding is `duplicate`, `overlap`, `conflict`, `dependency` or `term`. Its `decision:` is `merge | cancel | depend | accepted-difference` (light path) or `vote: CONFLICT-<slug>` (full path). `sh tools/req.sh path <ID...>` says which path applies.
- A `conflict` cannot be settled with `depend` or `accepted-difference`: two requirements that cannot both be satisfied may not both stay. It takes `merge`, `cancel` or a vote. To keep both, rewrite them so that a condition separates them, then run `req-compare` again.
- A requirement that exists only on another unmerged branch goes into the finding's `elsewhere: [<branch>:<REQ-id>]` line, not into `ids:`.
- Full path folder:

```
<req-root>/decisions/CONFLICT-<slug>/
  options.md          agent: options A, B, ... with facts, no scores
  facilitator.md      script: assigned facilitator
  r1/<handle>.md      round 1 votes
  summary-r1.md       script: distribution + objection/concern texts, no names
  r2/<handle>.md      round 2 votes (if needed)
  result.md           script: tally, winner, kept objections, review_by
```

- Vote file: frontmatter `voter: <handle>` and `round: <n>`, then one `## <option>` section per option with `grade: 0-5`. Grades: 5 full support, 4 support, 3 can accept, 2 concern (needs `reason:`), 1 objection (needs `consequence:`, `evidence:`, `alternative:`), 0 abstain.
- Each person writes only their own vote file, on the PR's branch.
- The PR check recomputes `result.md` from the committed votes; a hand-written or edited result fails.
- The facilitator records rejected objections in `facilitator.md` `rejected:`. When round 1 closes into round 2, the script writes `rejected_r1:` there (the rejections round 1 used); nobody edits it.
- After a `tied` result, the facilitator starts a new conflict folder (for example `CONFLICT-<slug>-2`) with a merged option and points the finding's decision to it.

## Never

- Never commit or push without asking the user.
- Never edit generated files: `result.md`, `summary-*.md`, `<req-root>/releases/**`.
- Never edit the kit's files: `tools/req.sh`, `tools/req.py`, `tools/reqlib/**`, `.github/workflows/requirements.yml`, `.github/CODEOWNERS`, `.githooks/**` or `.claude/settings.json`.
- Never use `--no-verify`.
- Never invent answers to open questions. Ask the owner, or record an assumption only when the user says so.
- Never recommend an option on a business-policy question: prices, fees, refunds, penalties, who is allowed to do what, what a contract or a law asks. Offer the options without a recommendation.
- Never assign grades or vote for anyone. Never write another person's vote file.
- Never change inbox item text. Only append a marker after `→`: `→ RF-<slug>`, `→ REQ-x, REQ-y` or `→ skip: <reason>`. `req-write` may later rewrite the marker text it appended; nothing else changes.
- Never write `source: user` for an option you offered. `source: suggestion` is for chosen options; `source: user` is for the person's own words; `source: assumption` is for a value the person allowed as an assumption.
- Never close a refine file (`status: closed`) with an open node, or before the review of its requirements.
- Never set `status: approved`, `release:` or `review_by:` on your own. The person names the requirements and the release.
- Never review requirements you wrote in the same session when a reviewer agent or a fresh session is available. If you must, say so in the report (`reviewer: inline`).
- Never change `req.config`, `team.md`, `glossary.md` or the word lists without asking the user.

## If the check fails

Fix the requirement to follow the rule. Do not change the check, the lists or the tools to pass. If the rule cannot be followed, stop and tell the user why.

## Before finishing

1. Run `sh tools/req.sh check`.
2. Tell the user: the files changed, the check result, any open question or finding that still needs a person, and the next step.
