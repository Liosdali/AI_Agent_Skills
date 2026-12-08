# Requirements Flow Kit

This kit gives a team one way to turn gathered to-dos, meeting notes and ideas into requirements, compare them, settle conflicts with equal voice and hand one Markdown file per release to whoever implements it.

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

## The v2 flow

```text
prompt or inbox file
  -> req-write: copy the prompt to inbox/, triage, search existing requirements
  -> one refine file per item: question rounds, answers with their source, scope cuts
  -> leaves -> requirement files (size XS or S, labelled criteria, refine link)
  -> check (tree closed? links both ways? sizes? labels?)  -- fails -> back to the questions
  -> req-check -> req-compare -> req-decide -> req-compile
  -> req-implement -> trace + req-verify
```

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
