# Requirements Flow v2: From Any Request to Verified Code — Design

Date: 2026-12-08 · Status: implemented · Extends: `2026-12-07-requirements-flow-design.md` (v1)

Marks: **[user]** = decided by the user in the design conversation. **[call]** = the designer's call, open to correction. **[src: …]** = idea taken from a reviewed repo (n8n-io/n8n, earendil-works/pi). Unmarked = follows from a marked decision.

## 1. Intent

A team member who has never written a requirement says what they want in plain words, at any size: from "I want to build an e-commerce site" to "change the colour of the button under section Y on page X". The kit leads them, through rounds of questions, to a list of requirements that Claude Code can implement without guessing. When needed, several teammates answer the questions together. After Claude Code implements a release, the kit checks the code against the requirements. **[user]**

The goal is the quality of the final output. **[user]** Quality is bound to checks that run the same way on every machine, not to how careful an agent is on a given day. **[user: approach C]**

v1 checked requirements that a skilled writer had already written. v2 adds what comes before (opening a request into requirements) and after (implementing and verifying them). The v1 stages, checks, comparison, votes and compile stay as they are unless this document changes them.

## 2. Goals, non-goals, anti-goals

Goals
- Any request, at any size, becomes one or more requirements through one entry point. **[user]**
- "Ready to implement" is checked by the script: every question answered, every leaf linked to a requirement, every requirement small and testable. **[user: C]**
- Technology decisions (language, framework, database, payment provider) are asked in the same flow and written as `type: constraint` requirements. **[user: A]**
- The implementer is Claude Code. Requirements carry what it needs: exact values, location, order, test layer, explicit out-of-scope. **[user]**
- Teammates can answer questions together, asynchronously, through the repo. **[user]**
- After implementation, each acceptance criterion is traced to a test, and the code is checked against the requirements. **[user: all 18 parts]**

Non-goals
- Running Claude inside CI.
- Hosts other than GitHub (unchanged from v1).
- Estimating calendar effort or scheduling releases. Size is only a "small enough to implement in one go" gate.
- Authenticating individual answers in a refine file (see §8.3 for why).

Anti-goals (failure even if it works)
- An agent's suggestion becomes a requirement without anyone choosing it, or it is recorded as the user's own answer.
- A broad requirement ("the system shall provide a user interface") reaches a release.
- Claude Code meets an open decision while implementing and makes it silently.
- A branch the user cut from scope disappears without a record.
- The verify step reports "done" from the agent's own claim, with no test traced to the acceptance criterion.

## 3. Constraints

- Python 3.8+, standard library only; Git for Windows; `sh` wrapper. Unchanged from v1.
- One frontmatter dialect everywhere: `key: value`, inline lists `[a, b]`, `#` comments. Refine files use the same parser. v2 adds one rule to the shared parser: a value or list item in double quotes is literal, so `#` and `,` inside it are kept (`answer: "#1A73E8"`, `options: ["Pay, then ship", "Ship first"]`). Unquoted text parses as in v1. **[call]**
- Repo text in English. Requirement and refine text in the repo's language (`req.config` `lang`).
- Skills stay portable (Agent Skills spec) and short: `SKILL.md` under ~200 lines, detail in reference files one level deep, a thin parent that delegates. **[src: n8n create-skill, pi docs/skills.md]**
- **License:** n8n is under the Sustainable Use License (not sublicensable). We take ideas from n8n, never text. pi is MIT; adapted text keeps an attribution line in the file that uses it. **[call]**
- `install.sh` never overwrites files. v1 is not installed in any real repo **[user]**, so v2 is a clean break: no per-file format marker, no exemption for v1 requirements, no upgrade mode. The plugin version goes to `2.0.0`; the README says a 1.x install is replaced by installing 2.0 fresh. **[call]**

## 4. Approaches

| | Approach | Trade-off |
|---|---|---|
| A | One entry (`req-write`), the agent judges readiness | One command for beginners; quality depends on the agent's care, nothing stops a forgotten branch |
| B (dropped) | Separate `req-refine` hands leaves to `req-write` | Each skill does one job; beginners must know which to call, and the hand-off point is a source of errors |
| **C (chosen) [user]** | One entry (`req-write`) plus a machine-readable question tree that `req.sh check` gates | Readiness is deterministic and enforced on every PR; costs more Python, tests and a strict tree format |

## 5. The flow

```
prompt or inbox file
  → req-write: copy prompt to inbox → triage → search existing requirements
  → refine file per item: question rounds (frontier), answers with provenance, scope cuts
  → leaves → requirement files (size ≤ S, labelled ACs with test layer, refine link)
  → check (tree closed? links both ways? sizes? labels?) ─ fails → back to questions
  → req-check → req-compare → req-decide → req-compile   (v1, small additions)
  → req-implement (Claude Code, in compile order, tests carry REQ#AC markers)
  → trace (script) + req-verify (agent): aligned / drift / gaps → status done
```

Stages table additions (AGENTS.md and README):

| # | Stage | Who | Exit condition |
|---|---|---|---|
| 2 | Triage + refine + write (`req-write`) | Agent + people | Every inbox item marked; every refine file linked from a requirement is `closed` before that requirement is `approved` |
| 8 | Implement (`req-implement`) | Claude Code | `trace` shows every non-manual AC covered; the code repo's tests pass |
| 9 | Verify (`req-verify`) | Agent + script, person confirms | Report has no drift; status set to `done` for aligned requirements |

## 6. Entry: `req-write` v2

Input: a free-text request, or an inbox file. **[call: one entry point, `req-write` keeps its name]**

1. **Intake.** A free-text request is written to `<req-root>/inbox/<handle>-<YYYY-MM-DD>.md`, one `- ` item per non-empty line, text unchanged apart from the `- ` prefix. If the file exists, items are appended. This keeps `source:` traceability for prompts. **[call]**
2. **Triage.** One row per item: class and size.
   - Classes: `need`, `constraint`, `bug`, `change`, `task`. A UI change ("button colour") is a `need` or `change`, not a `task`. `bug` now becomes a requirement in the EARS unwanted-behaviour form ("If …, then the system shall …") with the reproduction steps as acceptance criteria. **[user: any request becomes a requirement; src: n8n create-issue type templates]** `task` (work with no behaviour, such as "upgrade the library") is still skipped with a reason.
   - `change`: the item alters behaviour that an existing requirement states. The agent searches `reqs/` first; the result is a new requirement with `supersedes:` (v1 change loop). **[src: n8n create-issue "search before creating"]**
   - The user approves the triage table before any question round starts (v1 rule).
3. **Facts first.** Before asking, the agent looks up what it can: existing requirements, `glossary.md`, `team.md`, and in a code repo the screen and section the request names. If the request names a place that does not exist, that is the first question. The agent does not trust a solution stated in the request: it asks for the need behind it when the need would change what gets built ("the button is not noticed" → a visibility requirement, not only a colour). **[src: pi /is; grilling: facts are the agent's job, decisions are the person's]**
4. **Refine file.** Every approved item gets a refine file (§7), even a small one: a button colour is a tree of one or two nodes. One format for every size keeps the check uniform. **[call]**
5. **Question rounds.** The agent asks the whole frontier (every question whose prerequisites are answered) in one round, numbered, each with options and a recommendation; in Claude Code through the multiple-choice question tool, with free text always allowed. Each answer is written to its node with `source: suggestion` (an offered option was chosen) or `source: user` (own words). **[src: grilling; pi questionnaire.ts `wasCustom`]** The depth follows the request: one or two rounds for a narrow change, round after round by area for a product.
6. **Scope.** The first question on every branch is whether it belongs in this release. A cut branch goes to the node's `out_of_scope:` list, never silently dropped. **[src: n8n "Out of scope"; pi "Carry-over"]**
7. **Leaves.** A node becomes a leaf when its answer states one behaviour or one constraint that one requirement can carry. Each leaf gets a requirement file (§9) and the node lists it in `reqs:`.
8. **Inbox markers.** `→ REQ-a, REQ-b` (several IDs allowed; v1 marker check already accepts this) or `→ skip: <reason>`.
9. **Check.** Run `sh tools/req.sh check` and fix until clean.
10. **Session summary.** Always in this order: a three-to-five-line summary; then "Decisions needed": one line per open node with its owner, and "no owner" written out when there is none; then files written. **[src: n8n linear-issue-triager]**

Question banks ship as reference files read only when relevant **[call]**:

| File | Asked for |
|---|---|
| `questions/product.md` | Requests for a product or a large feature: users and roles, core flows, release scope, platforms |
| `questions/ui.md` | Anything on a screen: location (screen › section › row), states (empty, loading, success, error), exact copy, destructive confirmation labels, what an edit to a verified value resets **[src: n8n content-design, prototype-design UX rules — ideas only]** |
| `questions/data.md` | Fields, validation, limits, retention |
| `questions/access.md` | Who may do it, roles, audit |
| `questions/tech.md` | Language, framework, database, hosting, third-party services, as `constraint` requirements **[user: A]** |
| `questions/quality.md` | Measurable non-functional targets (response time, availability), with numbers |

## 7. Refine file

Path: `<req-root>/refine/<slug>.md`, `id` = `RF-<slug>` = file name. **[call]**

```markdown
---
id: RF-shop
source: inbox/ayse-2026-12-08.md#L1
author: ayse
status: open                # open | closed
---
## Request
I want to build an e-commerce site.

## N1 · Release scope
question: Which flows are in the first release?
options: [catalogue, cart, checkout, accounts, shipment tracking]
recommended: [catalogue, cart, checkout]
answer: catalogue, cart, checkout, accounts
source: user                # suggestion | user
by: ayse
children: [N2, N3, N4, N5]
out_of_scope: [shipment tracking]

## N3 · Payment methods
parent: N1
question: Which payment methods does checkout accept?
options: [card, bank transfer, cash on delivery]
recommended: [card]
answer: card, bank transfer
source: suggestion
by: ayse
reqs: [REQ-checkout-card, REQ-checkout-transfer]

## N4 · Accounts
parent: N1
question: Can a customer check out without an account?
owner: mehmet               # open node: who must answer
```

Node rules (errors unless marked):
- Heading `## N<k> · <title>`; `N<k>` unique; `parent:` names an existing node; no cycles.
- Every node has `question:`. An unanswered node has `owner:` (a `team.md` handle).
- An answered node has `answer:`, `source:` (`suggestion` | `user`) and `by:` (a `team.md` handle), and resolves to at least one of `children:`, `reqs:`, `out_of_scope:`, or `no_requirement: <reason>`.
- `recommended:` values must appear in `options:`. `source: suggestion` requires the answer to consist of values from `options:`. **[call: keeps the provenance honest]**
- `reqs:` IDs exist, and each of those requirements has `refine: RF-<slug>#N<k>` pointing back.
- `status: closed` only when every node is answered and resolved. An open tree is allowed on `main`: work spans sessions and people. While a tree is open, its inbox item carries `→ RF-<slug>`; once leaves exist the marker lists the requirement IDs.

Lifecycle **[call]**:
- `closed` is final. A closed file that a requirement with status `approved` or later links to may not change at all; the baseline check extends to it, so recompiling a release gives the same bytes.
- Work cut to `out_of_scope:` comes back through a new inbox item and a new refine file with `continues: RF-<slug>#N<k>` pointing at the node that cut it. The check verifies the reference exists and that the cut item is in that node's `out_of_scope:`.

## 8. Team questions

### 8.1 Asking several people **[src: pi apps/p2/docs/questions.md]**

A node may name an audience and a policy instead of a single owner:

```markdown
## N3 · Payment methods
question: Which payment methods does checkout accept?
options: [card, bank transfer, cash on delivery]
audience: [ayse, mehmet, can]   # or: team
policy: all                     # first | quorum-<n> | all
deadline: 2026-12-12
- ayse: card, bank transfer (source: user)
- mehmet: card (source: suggestion)
```

- `audience: team` means `team.md` at the moment the node is written, frozen in the file like the vote electorate (v1). **[call]**
- `first`: the first answer resolves the node. `quorum-<n>`: `n` answers. `all`: every member of the audience.
- When the policy is met and all answers agree, `answer:` must equal that answer. When they differ, the node needs `decision: vote: CONFLICT-<slug>`: the existing vote path, with options built from the distinct answers and `affects: []` (v1 tally accepts an empty list). Once `result.md` is decided, `answer:` cites the winner.
- Electorate for such a vote: the node's audience, not the whole team; quorum is ⌈2/3⌉ of the audience. `options.md` gains `electorate: [<handles>]` in its frontmatter; `tally --start` uses it when present and `team.md` otherwise (v1 behaviour unchanged). Votes are committed on the branch of the PR that resolves the node. `check --base` verifies the result of every `decision: vote:` in refine nodes the PR changes, as it already does for report findings. **[call]**
- After `deadline`, the tree author may close a node with fewer answers than the policy asks by writing `closed_with_missing: [<handles>]`. The check verifies that the list equals the audience minus those who answered and that `deadline` is set. It does not compare dates with today: like the v1 two-business-day wait, the deadline is a team rule, so the gate gives the same verdict on any day. `all` without agreement still needs the vote. **[call]**

### 8.2 Where questions are seen

`req-check` lists open nodes grouped by owner and audience member, next to open questions in requirements. Nothing is pushed to people; the repo is the channel. **[call]**

### 8.3 Why answers are not authenticated

Votes are authenticated by the last commit's email because each voter has their own file. Answers share one refine file. Authenticating per line (`git blame`) is possible but adds complexity for little gain: a contested answer goes to the vote path, which is authenticated. **[call]**

### 8.4 Skills for other tools

`install.sh --agents-skills` also copies the `req-*` skills into `.agents/skills/` of the target repo, so teammates who use other agent tools get them. Skills that dispatch `req-reviewer` fall back to doing the review inline when no subagent is available. **[src: n8n .agents/skills layout; pi Agent Skills support] [call: opt-in flag]**

## 9. Requirement file v2

```markdown
---
id: REQ-checkout-card
title: Card payment at checkout
area: checkout
type: functional
status: draft
author: ayse
release:
size: S                     # XS | S | M | L | XL
screen: checkout/payment#methods   # optional: <menu>/<screen>#<section>
depends_on: [REQ-checkout-total]
supersedes:
source: inbox/ayse-2026-12-08.md#L1
refine: RF-shop#N3
review_by:
---
## Statement
When the customer selects card payment, the system shall charge the order total to the card.

## Rationale
## Acceptance criteria
- [AC1] Given a cart total of 120.00 TRY, when the card is charged, then the payment provider receives 120.00 TRY. (test: integration)
- [AC2] If the provider declines, then the page shows "Payment declined. Try another card." (test: e2e)
## Open questions
## Assumptions
```

New and changed rules:
- `refine:` required; it names an existing refine node whose `reqs:` lists this ID. **[call]**
- `size:` required. `approved` and later require `XS` or `S`; anything larger must be split. S means one focused change that Claude Code can finish and test in one session (about one developer-day). **[src: n8n linear-issue t-shirt sizes] [call]**
- `approved` and later require the linked refine file to be `closed`.
- Acceptance criteria: each item starts with `[AC<n>]` (unique, ascending within the file) and ends with `(test: unit | integration | e2e | manual)`. Exact values are written as values (amounts, limits, colour codes, quoted UI text). **[src: n8n reproduce-bug test layers]**
- `screen:` optional; it uses the screen › section names of the `project-architecture` kit so Claude Code can find the code by folder. `req-write` checks the place exists in a code repo; the script does not. **[call]**
- Statement warnings (writing style): more than 30 words; more than one sentence. AGENTS.md gains a writing rule: short sentences, active voice, one statement per sentence; for English, ASD-STE100 style. **[src: n8n create-issue, idea only] [call]**

## 10. v1 skills: small changes

- `req-check`: adds a fifth review question, "Is it a leaf? Could two developers implement it very differently?", and lists open refine nodes by owner. It does not repeat what the script already fails on. **[src: n8n review-rules]**
- `req-reviewer`: sharper definitions. Duplicate: the same behaviour or the same change; sharing a screen, a term or an error message is not enough. Overlap: part of the same behaviour. **[src: pi /dup, adapted, MIT]**
- `req-compile`: the release file adds, per requirement, `size` and `screen`, and a release-level "Out of scope" section collected from the `out_of_scope:` lists of the refine files linked to included requirements, sorted. Byte-identical output stays a rule.

## 11. Implement and verify

### 11.1 Markers

Every test that covers an acceptance criterion carries the marker `REQ-<id>#AC<n>` in its name or a comment next to it. This is the traceability link between requirements and code. **[call]**

### 11.2 `req.sh trace --release <X> [--code <dir>]`

- Reads `releases/<X>.md` (the compiled file, so the input is fixed) and the code tree at `--code` (default: repo root). Searches the files git knows or would add: tracked plus untracked-but-not-ignored (`git ls-files --cached --others --exclude-standard` in the code dir), excluding `<req-root>`. New tests count before they are committed, and generated or ignored files do not. **[call]**
- Prints, per requirement and AC: the files that carry the marker, or `missing`. `manual` ACs are listed as "needs a person", not searched.
- Exit 1 if any non-manual AC is missing. Deterministic and sorted.
- Replaces self-reported "done" marks: progress is what the markers show. **[src: pi plan-mode [DONE:n], made checkable] [call]**

For a dedicated requirements repo, `trace` runs from the requirements repo with `--code` pointing at a checkout of the code repo.

### 11.3 `req-implement` (new skill)

Runs where the code is written. Input: release name (or path to a release file).
1. Read the release file and the code repo's `AGENTS.md`/`CLAUDE.md`.
2. Work requirement by requirement in the release file's order (it is already topological).
3. Per requirement: write the tests for each non-manual AC first, with markers; implement; run the code repo's tests; run `trace` for that requirement.
4. Respect "Out of scope". Never add behaviour no requirement states.
5. If anything is ambiguous, stop and report it as a new request for `req-write` (a change). Never decide it in code. Never edit requirement files.
6. No commit or push without asking (kit rule).

### 11.4 `req-verify` (new skill)

Input: release name, code location.
1. Run the code repo's tests and `trace`.
2. For each requirement read the statement, the ACs and the code the markers point to. Classify: **aligned** (code does what the statement says, every AC traced and passing), **drift** (code differs from the requirement), **gap** (not implemented or AC missing). **[src: n8n spec-driven-development verification pass, idea only]**
3. Drift is fixed in code, or, when the code is right and the requirement is wrong, through a new requirement with `supersedes:` via `req-write`. A requirement is never edited to match code.
4. `manual` ACs are listed for a person to confirm.
5. Report: `<req-root>/reports/verify-<X>.md` when the requirements are in the same repo, otherwise printed. Report order: summary, decisions needed (with owners), drift, gaps, aligned.
6. Propose `status: done` for aligned requirements; set it only with the user's agreement (status changes are allowed on baselined requirements).

## 12. Prototype (optional)

For a UI branch, `req-write` may offer a single-file HTML wireframe at `<req-root>/refine/<slug>/<node>.html`: plain HTML/CSS/JS, no build step, monochrome, one control per scenario, where each scenario is labelled with the AC it shows, failure paths included, outcomes fixed (no randomness). The node links it with `prototype:`. A beginner sees what they approve before the leaf is written. The script checks only that a linked file exists. Our own template; nothing copied from n8n. **[src: n8n prototype-design, idea only] [call]**

## 13. Protection changes

- Deny list unchanged. Refine files and the verify report are agent-written and reviewed in the PR, like the comparison report; `trace` output is not stored. **[call]**
- CODEOWNERS and `.gitattributes`: `<req-root>/refine/**` falls under the existing `<req-root>` rules.
- CI: `check --base` adds the refine rules. `trace` is not in the requirements CI (the code may live elsewhere); the code repo may add it to its own CI. **[call]**

## 14. Tests and evaluation

- Unit tests (unittest): refine parser and every rule in §7 and §8.1; requirement v2 rules (§9); compile "Out of scope", `size`, `screen` (golden file updated); `trace` against a temp git repo (marker found, missing, manual, untracked file found, git-ignored file skipped, `<req-root>` excluded); quoted values in the parser, including that v1 files parse unchanged.
- Skill samples (extends `test_skill_samples.py`): two worked examples kept in `tests/samples/`: "build an e-commerce site" (multi-level tree, a tech constraint, an out-of-scope branch, a team node) and "change the button colour" (two-node tree, a `change` with `supersedes:`). Both must pass `check`.
- Behaviour evals for the skills: the same two requests played by a simulated beginner; expectations: every produced requirement passes `check`, every refine file is `closed`, no leaf above `S`, every suggestion-sourced answer was offered as an option. Run with Claude Code's plugin eval support if available, otherwise a documented manual script. **[src: n8n create-agent-runtime-eval, idea only]**
- `test-install.sh`: `--agents-skills` copies skills, never overwrites.

## 15. Delivery order **[user: all parts, in order]**

1. **Core:** requirement v2 template and checks (§9), refine file and checks (§7), `req-write` v2 with question banks (§6), compile additions, `req-check` and `req-reviewer` changes (§10), samples and evals (§14).
2. **Team:** audience, policy, deadline, vote link (§8.1–8.3); `--agents-skills` (§8.4).
3. **Implement and verify:** `trace` (§11.2), `req-implement`, `req-verify`.
4. **Prototype** (§12).

Each step ends with tests green, `claude plugin validate .` passing and the README updated.

## 16. Left to the builder

- Internal structure of the refine parser and the exact check messages.
- Wording and content of the question banks (short, in the kit's writing style).
- Turkish forms of the writing rule and the warnings.
- How the "options from distinct answers" are written into `options.md` for a team node conflict.
- Whether Claude Code reads `.agents/skills/`; if it does, document how to avoid duplicates with the plugin.

## Deviations from this design

The build changed these points. This section wins over the text above.

- The verify report lives at `<req-root>/reports/verify/<X>.md`, not `reports/verify-<X>.md`. A branch named `verify/<X>` would make the PR check read the verify report as its comparison report.
- Unknown keys in a refine file are errors. `## Request` must be present and not empty.
- A `closed_with_missing` that covers the whole audience allows no `answer:`. The node resolves only through `out_of_scope:` or `no_requirement:`.
- The facilitator of a team-node vote is picked from the electorate (the `electorate:` list in `options.md`), not from all of `team.md`. An empty `electorate: []` is an error.
- In `trace`, a release requirement with no criteria counts as missing.
- `compile` fails on a missing or invalid refine link.
- The exit condition of stage 9 is "no drift or gap", not only "no drift".
- A literal `audience: team` is an error. `req-write` expands "team" into the `team.md` handles when it writes the node, so the file always lists handles.
- The check accepts only `prototype: refine/<slug>/<nid>.html` (this file's slug, this node's ID), and the file must exist with that exact case. It checks more than that a linked file exists.
- `trace` takes `--id <REQ-id>` to trace one requirement; `req-implement` runs it after each requirement.
- "Never write `source: user` for an option you offered" is a rule for the agent, not a script check: a person may type an option's text as their own answer.
