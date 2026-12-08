# Requirements Flow Kit

This kit takes a team from a request of any size — "build an e-commerce site" or "change the colour of this button" — to verified code. It asks questions until every decision is made, writes small testable requirements, compares them with other people's work, settles conflicts with equal voice, compiles one Markdown file per release, and then lets Claude Code implement and verify that release.

People write and decide. AI agents draft, check and compare. Scripts gate: the same input gives the same verdict and the same release file on any machine.

## Stages

| # | Stage | Who | Exit condition |
|---|---|---|---|
| 1 | Intake: raw input copied verbatim into `inbox/` | Person | File committed |
| 2 | Triage + refine + write (`req-write`): question rounds in `refine/<slug>.md`, then small requirements | Agent + people | Every inbox item marked (`→ RF-<slug>` while the tree is open, then `→ REQ-x, REQ-y`, or `→ skip: <reason>`; commits only warn, the PR check fails); a refine file linked from a requirement is `closed` before the requirement is `approved` |
| 3 | Clarify: open questions go to their owner | People | No unchecked open question on approved requirements |
| 4 | Self-check (`req-check`) | Script + agent | Script clean |
| 5 | Compare (`req-compare`): writes `reports/<branch>.md` | Agent, CI verifies | Report present and fresh |
| 6 | Settle + approve (`req-decide`) | People, script gates | All findings decided, one teammate approves the PR |
| 7 | Compile + baseline (`req-compile`): `releases/<release>.md`, tag `req/<release>` | Script | Compile passes |
| 8 | Implement (`req-implement`): in release order, tests first, each marked `<ID>#AC<n>`; an open point stops the work and goes back to `req-write` | Claude Code | `trace` shows every non-manual AC covered; the code repo's tests pass |
| 9 | Verify (`req-verify`): runs the tests and `trace`, opens each marked test and the code behind it, classes each requirement aligned, drift or gap with `file:line` evidence; writes `reports/verify/<release>.md` (printed with a dedicated requirements repo); a drift is fixed in code or changed through `req-write`, never by editing the requirement | Agent + script, person confirms | Report has no drift or gap; status `done` for aligned requirements, set only with a person's agreement |
| ↺ | Change: a baselined requirement changes only through a new requirement with `supersedes:` | Agent + people | New release file lists the change |

## The flow

```text
prompt or inbox file
  -> req-write: copy the prompt to inbox/, triage, search existing requirements
  -> one refine file per item: question rounds, answers with their source, scope cuts
  -> leaves -> requirement files (size XS or S, labelled criteria, refine link)
  -> check (tree closed? links both ways? sizes? labels?)  -- fails -> back to the questions
  -> req-check -> req-compare -> req-decide -> req-compile
  -> req-implement -> trace + req-verify
```

## Skills

The plugin adds eight skills to Claude Code. Call each one as `/requirements-flow:<name>`, or describe the task and Claude loads the right skill. With `install.sh --agents-skills` the same skills (except `install`) are copied to `.agents/skills/` for other agent tools. No skill commits or pushes without asking.

| Skill | Stage | Input | Writes |
|---|---|---|---|
| `install` | setup | requirements root, owner, language | the kit's files in your repo |
| `req-write` | 2 | a request in plain words, or an inbox file | `inbox/`, `refine/<slug>.md`, `reqs/<area>/REQ-*.md` |
| `req-check` | 4 | requirement IDs or an area (default: this branch) | nothing; a review in chat |
| `req-compare` | 5 | base ref (default `origin/main`) | `reports/<branch>.md` |
| `req-decide` | 6 | a finding or `CONFLICT-<slug>` | `decision:` lines, `decisions/CONFLICT-<slug>/options.md` |
| `req-compile` | 7 | release name, e.g. `2026-S50` | `releases/<release>.md`, a local `req/<release>` tag |
| `req-implement` | 8 | release name or release file | code and tests in the code repo |
| `req-verify` | 9 | release name or release file | `reports/verify/<release>.md`, `status: done` with your agreement |

### install

Installs the kit into the open Git repository. Claude picks `--req-root` (`.` for a dedicated requirements repo, a folder such as `requirements` in a code repo), asks you for the CODEOWNERS team and the language (`tr` or `en`) when it cannot tell, shows the `install.sh` command and runs it only after you approve. It never overwrites an existing file. Afterwards it lists the remaining steps: fill in `team.md`, commit, and turn on the GitHub branch rule. Run it only by name; Claude does not start it on its own.

### req-write

The single entry for anything new. Give it a sentence or a whole idea; you do not need to know the requirement format.

1. **Intake.** A free-text request is copied to `inbox/<handle>-<date>.md`, word for word.
2. **Triage.** Each item is classed `need`, `constraint`, `bug`, `change` or `task`, and you approve the table. A `change` to behaviour an existing requirement states becomes a new requirement with `supersedes:`. A `task` without behaviour is skipped with a reason.
3. **Facts first.** Claude looks up existing requirements, the glossary, the team and, in a code repo, the screen you named, before it asks you anything. If you state a solution ("make the button blue"), it asks for the need behind it when that would change what gets built.
4. **Question rounds.** Each item gets a refine file. Claude asks every question it can ask now, numbered, each with options and its recommendation. You pick an option or answer in your own words; the file records which (`source: suggestion` or `source: user`). The first question on every branch is whether it belongs in this release; cut parts are kept in `out_of_scope:`. Technology choices (language, framework, database, providers) are asked too and become `type: constraint` requirements. Question banks for products, screens, data, access, technology and quality targets guide the rounds.
5. **Team questions.** A question for several people gets an audience, a rule (`first`, `quorum-<n>`, `all`) and a deadline. Each person writes their own answer.
6. **Prototype (optional).** For a screen, Claude can offer a single-file HTML wireframe with one button per scenario, labelled with the criterion it shows, so you see what you approve.
7. **Requirements.** Each leaf becomes one requirement file: one EARS sentence, size `XS` or `S`, criteria with exact values and a test layer, and a link back to its node.
8. **Check.** Claude runs `sh tools/req.sh check` until it is clean and ends with a summary: what is decided, which questions are open and who owns them, and the files written.

It never invents an answer, never records an offered option as your own words, and never closes a tree with an open question.

### req-check

Runs the script check and reports every error and warning. Then it reviews each requirement in scope with five questions: is it necessary, singular, unambiguous, verifiable, and is it a leaf (or could two developers build it very differently)? It looks for duplicates and contradictions within one person's set, and lists open questions and open refine nodes grouped by owner — including team members who have not answered and nodes past their deadline. It changes requirement text only after you agree.

### req-compare

Compares the requirements changed on your branch with `main` and with open pull requests (through `gh`, when available). It narrows the candidates by area, glossary terms and dependencies, sends them to a read-only reviewer agent, and writes `reports/<branch>.md` with findings of four kinds: `duplicate`, `overlap`, `conflict`, `dependency`. Each finding gets a `light` or `full` path from the script. It keeps decisions already made on a re-run and never fills in a new one. The PR check fails while the report is missing or stale.

### req-decide

Helps people settle each finding. For a light finding the PR author picks `merge`, `cancel`, `depend` or `accepted-difference`; Claude explains the consequences but does not choose. For a full finding Claude writes `options.md` with facts only, runs `tally --start` to assign a facilitator, and explains the vote file each person writes for themselves (grades 0–5; an objection needs consequence, evidence and an alternative). The script closes the round with Majority Judgment and writes `result.md`. A disagreement on a team question runs the same vote among that question's audience. Claude never votes or grades for anyone.

### req-compile

Compiles every approved requirement of one release into `releases/<release>.md`, in dependency order, with size, screen, criteria, an Out of scope section, decisions, items to revisit and changes. It refuses uncommitted requirement, refine or decision files, so the output is the same on every machine. It shows the diff against the previous release, and after the merge offers to tag `origin/main` as `req/<release>` locally. Pushing the tag is your call.

### req-implement

Lets Claude Code build a release in the code repo, one requirement at a time in release order:

1. Read the release file and the code repo's own rules (`AGENTS.md`, `CLAUDE.md`).
2. Write the tests for each automated criterion first, each marked `REQ-<id>#AC<n>`, and see them fail.
3. Write only the code the statement and criteria ask for, with their exact values, and respect Out of scope.
4. Run the tests and `sh tools/req.sh trace --release <X> --id <ID>` (with `--code <path>` when the requirements live in a separate repo).

It stops instead of guessing: a missing value, a conflict with another requirement or with existing behaviour the release does not change, a dependency not built yet, or a test suite that cannot run. Each stop comes back as a new request for `req-write`. It never edits requirement files. It can resume a release across sessions.

### req-verify

Checks the built code against the release. It runs the tests and `trace`, then opens every marked test and the code behind it: a marker alone is not evidence. A test must check its criterion with the exact values at the stated layer and pass; skipped, expected-failure or `todo` tests do not count. Each requirement is classed:

- **aligned** — the statement holds in the code and every automated criterion has a passing test;
- **drift** — the code differs from the requirement; you choose whether the code is fixed (`req-implement`) or the requirement changes (`req-write` with `supersedes:`);
- **gap** — not built, or a criterion has no test.

Manual criteria are listed for a person to check. The report goes to `reports/verify/<release>.md` (or is printed when the requirements live in another repo). Claude proposes `status: done` for aligned requirements and sets it only after you agree.

### Refine files

`req-write` is the single entry. It does not guess. It asks rounds of questions and records them in `refine/<slug>.md`, a question tree. Each node holds a question, its options, a recommendation, an owner and, once answered, the answer with its source: `suggestion` (an offered option) or `user` (the person's own words). A node that nobody can answer yet stays open under a named owner.

Parts the person cuts from scope go to the node's `out_of_scope:` list. `compile` collects them into an `## Out of scope` section of the release file. The check fails on a requirement whose refine file is missing, whose node does not list it, or that is `approved` before its refine file is `closed`. The format is in `skills/req-write/refine-format.md`.

A question for several people is a team node: `audience:` (handles), `policy:` (`first`, `quorum-<n>`, `all`) and `deadline:`. Each person writes their own answer line. Differing answers go to a vote among the audience. `req-check` lists who has not answered and which nodes are past their deadline.

### Requirement fields

| Field | Meaning |
|---|---|
| `size` | `XS`, `S`, `M`, `L` or `XL`. `approved` and later need `XS` or `S`. Larger work is split by more questions. |
| `refine` | `RF-<slug>#N<k>`: the leaf node this requirement came from. |
| `screen` | Optional: `<menu>/<screen>#<section>`, for example `checkout/payment#methods`. |
| Criteria | `- [AC<n>] Given ..., when ..., then ... (test: unit\|integration\|e2e\|manual)`, numbered from 1. |

Statements that run over 30 words or hold more than one sentence get a warning.

## How it protects the flow

| Protection | File | Effect |
|---|---|---|
| Rules | `AGENTS.md`, `CLAUDE.md` | The team and AI learn the rules here. Following them is not guaranteed. |
| Immediate warning | `.claude/settings.json` | Claude Code runs the check after every edit. It blocks edits to the kit's own files only (`tools/req.*`, `tools/reqlib/**`, `.github/workflows/requirements.yml`, `.github/CODEOWNERS`, `.githooks/**`, `.claude/settings.json`) and to generated files (`result.md`, `summary-*.md`, `releases/**`), so the rest of a code repo stays editable. |
| Commit block | `.githooks/pre-commit` | A failing check cannot be committed. It can be skipped with `--no-verify`. Unmarked inbox items only warn here, so raw intake can be committed. |
| Merge block | `.github/workflows/requirements.yml`, `.github/CODEOWNERS` | A PR with a failing check, a stale report, an undecided finding or a `result.md` that does not match the committed votes cannot be merged. The team owns the requirements root (`*` in a dedicated repo, `/<req-root>/` in a code repo) and the kit's files, so one teammate's approval merges them; other code keeps its own owners. |
| Line endings | `.gitattributes` | LF only for the kit's scripts, the hook and the Markdown under the requirements root; other files keep the repo's own rules. |

## Files in the repo

```text
<req-root>/
├─ inbox/        # raw input, copied verbatim
├─ refine/       # one question tree per item: RF-<slug>
├─ reqs/<area>/  # one requirement per file
├─ reports/      # comparison reports <branch>.md; verify reports in reports/verify/<release>.md
├─ decisions/    # CONFLICT-<slug>/ folders for votes
├─ releases/     # compiled <release>.md (generated)
├─ templates/, team.md, glossary.md, req.config, smells-*.txt
tools/, .githooks/, .github/, .claude/   # at the repo root
```

Commands (run from the repo root, with `sh tools/req.sh` in front): `check`, `compare-hash --base <ref>`, `path <ID...>`, `tally <CONFLICT> --start|--status|--close`, `compile --release <X>` and `trace --release <X> [--code <dir>] [--id <REQ-id>]`. `trace` finds the `<ID>#AC<n>` markers in the code repo and exits 1 while an automated criterion has no marker.

## From 1.x

Version 2.0 changes the requirement format. Install 2.0 fresh in a new repo. There is no upgrade mode and no exemption for 1.x requirements.

## Requirements

- **Git:** On Windows, [Git for Windows](https://git-scm.com/download/win), which includes Git Bash.
- **Python 3.8 or later:** The scripts use only the standard library. `tools/req.sh` looks for `python3`, `python` and `py -3`.
- **GitHub:** Only for the merge block. `gh` is optional; without it, open PRs are not compared.

## Choose an install path

| Path | For |
|---|---|
| Claude Code plugin | Claude Code users |
| Install script | Users of other tools and anyone who prefers to install by hand |

The plugin only works in the Claude Code of the person who installed it. The files that bind the team are committed to the repository.

### Install as a Claude Code plugin

```text
/plugin install requirements-flow --marketplace Liosdali/AI_Agent_Skills
```

Open Claude Code in the Git repository that gets the kit and run:

```text
/requirements-flow:install
```

Claude chooses the settings, shows the command and asks for your approval. It does not commit or push.

### Install with the script

```sh
git clone https://github.com/Liosdali/AI_Agent_Skills.git
cd AI_Agent_Skills/requirements-flow
sh install.sh /path/to/repo --owner @org/requirements --lang en
```

If Windows PowerShell does not recognize `sh`:

```powershell
& "$env:ProgramFiles\Git\bin\sh.exe" install.sh "C:\path\to\repo" --owner "@org/requirements" --lang en
```

| Option | Meaning |
|---|---|
| `--req-root <dir>` | Folder for the requirements, relative to the repo root. `.` (default) for a dedicated repo, or for example `requirements` in a code repo. |
| `--owner <team>` | GitHub user or team for CODEOWNERS. |
| `--lang tr\|en` | Language of the requirement text and the smell checks. Default `en`. |
| `--agents-skills` | Also copies the `req-*` skills and the reviewer to `.agents/skills/` in the repo, for teammates who use other agent tools. Existing files are kept. |

Use `--agents-skills` for teammates who work with other agent tools. Claude Code's skills documentation lists `.claude/skills/`, `~/.claude/skills/` and plugin `skills/` folders as skill locations and does not list `.agents/skills/`, so Claude Code does not read the copies. Passing the flag costs Claude Code and plugin users nothing. The script never overwrites, so the copies go stale after a kit update: delete `.agents/skills/req-*` and run the script again to refresh them. Skills that dispatch `req-reviewer` do the review inline when the tool has no subagent support.

The script never overwrites an existing file, and it does not commit or push. Its "Remaining steps" output lists what to do by hand. Then fill in `team.md`, commit, and add a branch rule that requires the `requirements` check.

## Decision rules

- **Which path:** `sh tools/req.sh path <ID...>` says `full` if any involved requirement is released in the latest baseline tag `req/<X>` (not draft, `release` X or earlier), is `in-progress` or `done`, or has dependents. Otherwise it is `light`.
- **Light path:** The PR author writes `decision:` as `merge`, `cancel`, `depend` or `accepted-difference`. The team's lazy-consensus window (72 hours for objections) is a team rule that CI does not enforce. Any teammate can move the finding to the full path: write its `options.md`, then set `decision: vote: CONFLICT-<slug>`.
- **Full path:** The agent writes `decisions/CONFLICT-<slug>/options.md` with facts and no scores. `tally --start` assigns a facilitator: the next handle in `team.md` after the previous conflict's facilitator, skipping authors of the involved requirements. Each person writes only their own vote file on the PR's branch. The electorate is fixed at `tally --start`: people added to `team.md` later do not vote in that conflict.
- **Grades:** 5 full support, 4 support, 3 can accept, 2 concern (needs `reason:`), 1 objection (needs `consequence:`, `evidence:`, `alternative:`), 0 abstain. An incomplete objection counts as 2.
- **Closing a round:** At least two thirds of the electorate must have voted: the team at `tally --start`, or the node's audience for a team-node vote. The facilitator runs `tally --close` after quorum and two business days, or as soon as everyone has voted. Before closing, the facilitator records rejected objections in `facilitator.md` as `rejected: [<handle>:<option>]`; when round 1 opens round 2, the script freezes round 1's list as `rejected_r1:`. The PR check recomputes `result.md` from the committed votes; a hand-written or edited result fails. Non-voters are left out, not counted as 3.
- **Winner:** Majority Judgment: the highest median grade wins (lower median for an even count; ties are broken by removing one median grade from each tied option and repeating). Abstentions are not counted. In round 1, options with a valid objection are out. If none is left, round 2 opens and objections no longer block.
- **A tie that cannot be broken** gives `result: tied`. The facilitator starts a new conflict folder (for example `CONFLICT-<slug>-2`) with a merged option and points the finding's decision to it.
- **Objections that were kept** are recorded in `result.md`. The winning requirements get `review_by: <next release>` and appear in that release's "Revisit" section.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `sh` is not recognized | You are in PowerShell. Open Git Bash or use the PowerShell command above. |
| Python not found | Install Python 3.8 or later. `tools/req.sh` tries `python3`, `python` and `py -3`. On Windows the `python3` Store stub does not work; install Python from python.org. |
| The report is stale | A requirement file changed after the report was written. Run `req-compare` again. |
| Base ref missing | Run `git fetch origin`, or give the right ref with `--base`. In CI the checkout needs full history (`fetch-depth: 0`). |
| `... is not a Git repository` | Run `git init` in the folder. |
| `refine file ... is not closed` | A requirement is `approved` or compiled while its refine file is still open. Answer the open nodes through `req-write`, set `status: closed`, then try again. |
| `size ... is too large` | `approved` and later need size `XS` or `S`. Ask more questions in `req-write` to split the requirement. |
| `trace: <ID>#AC<n>: missing` | No test carries that marker. Add a test with `<ID>#AC<n>` in its name or a comment next to it, or run `req-implement`. `no acceptance criteria` means the requirement has no criteria lines; add them through `req-write`. |
| A commit is blocked | Fix the error in the output. Do not use `--no-verify`. |
| `commit requirement changes first` | `compare-hash`, `check --base` and `compile` read Git, so they refuse to run while `reqs/` has uncommitted changes. `check --base` and `compile` also check `refine/`, and `compile` also checks `decisions/`. The message names the folder. Commit the changes, then run the command again. |
| A vote is rejected | The voter must be in `team.md` and the last commit touching the file must use that person's git email. |
| Claude Code cannot edit a protected file | This is expected. Make the change by hand. |

## Working on the kit

```text
requirements-flow/
├─ .claude-plugin/  # Plugin definition
├─ README.md        # This guide
├─ install.sh       # Install script
├─ agents/          # Read-only reviewer used by req-compare (adapted from earendil-works/pi, MIT)
├─ skills/          # install, req-write, req-check, req-compare, req-decide, req-compile, req-implement, req-verify
├─ template/        # Files copied into the repository
└─ tests/           # Kit tests
```

```sh
python -m unittest discover -s tests -v
bash tests/test-install.sh
claude plugin validate .
```

Increase `version` in `.claude-plugin/plugin.json` whenever the kit changes.
