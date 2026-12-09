# Requirements Flow Kit

This kit takes a team from a request of any size — "build an e-commerce site" or "change the colour of this button" — to verified code. It asks questions until every decision is made, writes small testable requirements, has them reviewed by a reviewer that did not write them, compares them with other people's work, settles conflicts with equal voice, compiles one Markdown file per release, and then lets Claude Code implement and verify that release.

People write and decide. AI agents draft, check and compare. Scripts gate: the same input gives the same verdict and the same release file on any machine.

## Stages

| # | Stage | Who | Exit condition |
|---|---|---|---|
| 1 | Intake: raw input copied verbatim into `inbox/` | Person | File committed |
| 2 | Triage + refine + write (`req-write`): a search for the same work here and on other unmerged branches, question rounds in `refine/<slug>.md`, then small draft requirements | Agent + people | Every inbox item marked (`→ RF-<slug>` while the tree has no requirement, then `→ REQ-x, REQ-y`, or `→ skip: <reason>`; commits only warn, the PR check fails); every node answered or owned |
| 3 | Check + review + approve (`req-check`): script check, an independent review recorded in `reports/review/<branch>.md`, the tree closed, the author's approval for a release | Script + agent, person decides | Script clean; every review finding fixed or kept with a reason; tree `closed`; `status: approved` and `release:` on the requirements the author names |
| 4 | Compare (`req-compare`): writes `reports/<branch>.md` | Agent, CI verifies | Report present and fresh |
| 5 | Settle (`req-decide`) | People, script gates | All findings decided, the PR check passes, one teammate approves the PR |
| 6 | Compile + baseline (`req-compile`): `releases/<release>.md`, tag `req/<release>` | Script | Compile passes |
| 7 | Implement (`req-implement`): in release order, tests first, each marked `<ID>#AC<n>`; an open point stops the work and goes back to `req-write` | Claude Code | `trace` shows every non-manual AC covered; the code repo's tests pass |
| 8 | Verify (`req-verify`): runs the tests and `trace`, opens each marked test and the code behind it, classes each requirement aligned, drift or gap with `file:line` evidence; writes `reports/verify/<release>.md` (printed with a dedicated requirements repo); a drift is fixed in code or changed through `req-write`, never by editing the requirement | Agent + script, person confirms | Report has no drift or gap; status `done` for aligned requirements, set only with a person's agreement |
| ↺ | Change: a baselined requirement changes only through a new requirement with `supersedes:`; `req-write` lists what the change touches and the old author is told | Agent + people | New release file lists the change |

`sh tools/req.sh status --base origin/main` prints where the work stands and the next step. Every skill ends its summary with the next step. `req-flow` is the all-in-one command: it reads that state and runs the stage skills one after another.

## The flow

```text
prompt or inbox file
  -> req-write: branch check, copy the prompt to inbox/, search existing and unmerged work, triage
  -> one refine file per item: question rounds with concrete examples, answers with their source,
     scope cuts, assumptions a person allowed
  -> drafts shown and approved -> requirement files (size XS or S, rationale, labelled criteria, refine link)
  -> req-check: script check -> independent review -> fix, ask or keep -> close the tree -> approve for a release
  -> req-compare (base + other unmerged branches) -> req-decide -> pull request -> req-compile
  -> req-implement -> trace + req-verify
```

## Skills

The plugin adds ten skills and two read-only reviewer agents to Claude Code. Call each skill as `/requirements-flow:<name>`, or describe the task and Claude loads the right skill. With `install.sh --agents-skills` the same skills (except `install`) are copied to `.agents/skills/` for other agent tools. No skill commits or pushes without asking.

| Skill | Stage | Input | Writes |
|---|---|---|---|
| `install` | setup | requirements root, owner, Git host, language | the kit's files in your repo |
| `req-flow` | all | a request, an inbox file or a release name; empty to go on | what the stage skills write; nothing of its own |
| `req-write` | 2 | a request in plain words, or an inbox file | `inbox/`, `refine/<slug>.md`, `reqs/<area>/REQ-*.md` |
| `req-check` | 3 | requirement IDs or a base ref (default: this branch) | `reports/review/<branch>.md`; with your agreement: fixes, `status: closed` on the tree, `status: approved` and `release:` |
| `req-gaps` | any time | an area, a release or IDs (default: everything) | inbox items you pick, for `req-write` |
| `req-compare` | 4 | base ref (default `origin/main`) | `reports/<branch>.md` |
| `req-decide` | 5 | a finding or `CONFLICT-<slug>` | `decision:` lines, `decisions/CONFLICT-<slug>/options.md`, the PR description |
| `req-compile` | 6 | release name, e.g. `2026-S50` | `releases/<release>.md`, a local `req/<release>` tag |
| `req-implement` | 7 | release name or release file | code and tests in the code repo |
| `req-verify` | 8 | release name or release file | `reports/verify/<release>.md`, `status: done` with your agreement |

### install

Installs the kit into the open Git repository. Claude picks `--req-root` (`.` for a dedicated requirements repo, a folder such as `requirements` in a code repo), asks you for the Git host, the CODEOWNERS team and the language (`tr` or `en`) when it cannot tell, shows the `install.sh` command and runs it only after you approve. It never overwrites an existing file. Afterwards it lists the remaining steps: fill in `team.md`, commit, and turn on the merge rule of your Git host. Run it only by name; Claude does not start it on its own.

### req-flow

The all-in-one command. Give it a request, or nothing, and it runs the stage skills in order: `req-write`, `req-check`, `req-compare`, `req-decide`, then `req-compile`, `req-implement` and `req-verify`. It reads where the work stands from the files (`status`), runs the next stage's skill in full and goes on without asking whether to continue. It adds no rule and drops none: every question and approval of a stage is still asked.

```text
/requirements-flow:req-flow Change the colour of the Pay now button to the new brand blue.
/requirements-flow:req-flow            # go on from where the flow stopped
```

One command cannot do everything in one go, because some steps belong to other people or to another session. The flow stops there and says what must happen; run `req-flow` again afterwards:

- a question belongs to someone who is not in the session, or a vote waits for other people;
- a commit or a push needs your yes (it asks once per commit);
- a teammate approves the pull request, and the merge happens on the Git host;
- the release file is merged and tagged;
- the review and the verification want a session that did not write the requirements or the code. With a subagent tool the review runs at once through the reviewer agent; `req-verify` is recommended in a fresh session.

A typical path is three or four runs: request to pull request; after the merge, compile; then implement; then verify.

### req-write

The single entry for anything new. Give it a sentence or a whole idea; you do not need to know the requirement format.

1. **Branch.** On the default branch it proposes a work branch and creates it only when you agree. On a branch that is behind its base it tells you, because requirements merged since then are missing from its searches.
2. **Intake.** A free-text request is copied to `inbox/<handle>-<date>.md`, word for word.
3. **Triage.** It first looks for the same work: in the repo, on other people's unmerged branches and, with a code repo at hand, in the code ("already built"). Then each item is classed `need`, `constraint`, `bug`, `change` or `task`, and you approve the table. A `change` to behaviour an existing requirement states becomes a new requirement with `supersedes:`. A `task` without behaviour is skipped with a reason.
4. **Facts first.** Claude looks up existing requirements, the glossary, the team and, in a code repo, the screen you named, before it asks you anything. For a `change` it lists what the change touches (`impact`: dependents, the same screen, marked tests) and writes a message for the old requirement's author. If you state a solution ("make the button blue"), it asks for the need behind it when that would change what gets built.
5. **Question rounds.** Each item gets a refine file. Claude asks every question it can ask now, numbered, each with options and its recommendation. You pick an option or answer in your own words; the file records which (`source: suggestion` or `source: user`). Rules are asked through concrete examples ("Order 1042 is already refunded. The user presses Refund again. What must happen?"), and the example becomes an acceptance criterion. The first question on every branch is whether it belongs in this release; cut parts are kept in `out_of_scope:`. Technology choices are asked too and become `type: constraint` requirements. Question banks for the need, examples, products, screens, data, access, technology and quality targets guide the rounds.
6. **Policy questions.** On a business decision (a price, a fee, a refund rule, who may do what) Claude offers the options and recommends none.
7. **When nobody knows.** You pick: ask someone (the node stays open under that owner), cut the part, or go on with an assumption. An assumption is recorded on the node (`source: assumption`), shows in the requirement under `## Assumptions` and in the release file, and needs a `review_by:` release before approval.
8. **Team questions.** A question for several people gets an audience, a rule (`first`, `quorum-<n>`, `all`) and a deadline. Each person writes their own answer.
9. **Prototype (optional).** For a screen, Claude can offer a single-file HTML wireframe with one button per scenario, labelled with the criterion it shows, so you see what you approve.
10. **Drafts, then requirements.** Claude shows the draft statements and criteria and marks every value that no answer gives. After your approval each leaf becomes one requirement file: one EARS sentence, a rationale from your answers, size `XS` or `S`, criteria with exact values and a test layer, and a link back to its node.
11. **Check.** Claude runs `sh tools/req.sh check` until it is clean and ends with a summary: what is decided, which questions are open and who owns them, which values came from its suggestions, the files written and the next step.

It never invents an answer, never records an offered option as your own words, and never closes a tree or approves a requirement: that is `req-check`.

### req-check

1. **Script check.** Runs `check` and reports every error and warning.
2. **Independent review.** A reviewer that did not write the requirements (the `req-quality-reviewer` agent, or a fresh session) answers eight questions for each one: is it necessary, singular, unambiguous, complete, verifiable, feasible, a leaf, and consistent with the others? Every finding quotes the requirement's words or names what is missing. A finding is `fix` (the information is there, the wording is wrong) or `ask` (information is missing; the reviewer proposes no value). The reviewer also says for each script warning whether it is valid.
3. **Record.** The review goes to `reports/review/<branch>.md`, with a hash of each reviewed text.
4. **Settle.** For each finding you choose: change the wording, answer the question (through `req-write`), or keep the text with your reason (`decision: keep: <reason>`). Changed text is reviewed again; after three rounds the rest is kept with a reason or goes to the team.
5. **Close and approve.** When every node is answered and every finding is settled, Claude asks whether to close the tree, then which requirements you approve and for which release. It writes `status: approved` and `release:` only for the ones you name.

The PR check fails on an approved requirement without a review of its current text, or with a finding that has no decision.

### req-gaps

Reads the requirements of an area, a release or the whole repo and lists what they imply but nobody wrote: a record that is created and never removed, a normal flow without its failure case, an action without a rule for who may do it. Each candidate quotes the requirement that implies it. You pick; the picked candidates become inbox items for `req-write`. It writes no requirement and proposes no value.

### req-compare

Compares the requirements changed on your branch with the base and with other people's unmerged branches. It reads the fetched remote branches, so it works on any Git host and needs no pull-request API. The script narrows the candidates (`candidates`: same area, same screen, a dependency, a glossary term or several shared words), a read-only reviewer agent compares them, and the skill writes `reports/<branch>.md` with findings of five kinds: `duplicate`, `overlap`, `conflict`, `dependency`, `term`. Each finding quotes both requirements and gets a `light` or `full` path from the script. A requirement that exists only on another branch is named in `elsewhere:`, and its author is named in the summary. It keeps decisions already made on a re-run and never fills in a new one. The PR check fails while the report is missing or stale.

### req-decide

Helps people settle each finding. For a light finding the PR author picks `merge`, `cancel`, `depend` or `accepted-difference`; Claude explains the consequences but does not choose. A `conflict` takes only `merge`, `cancel` or a vote: two requirements that cannot both be satisfied may not both stay. For a full finding Claude writes `options.md` with facts only, runs `tally --start` to assign a facilitator, and explains the vote file each person writes for themselves (grades 0–5; an objection needs consequence, evidence and an alternative). The script closes the round with Majority Judgment and writes `result.md`. A disagreement on a team question runs the same vote among that question's audience. Claude never votes or grades for anyone. When everything is decided it prints the pull-request description (`pr-text`).

### req-compile

Compiles every approved requirement of one release into `releases/<release>.md`, in dependency order, with size, screen, criteria, an Out of scope section, the assumptions the release rests on, decisions, items to revisit and changes. It never approves anything: approval happens in `req-check`. It refuses uncommitted requirement, refine or decision files, so the output is the same on every machine. It shows the diff against the previous release, and after the merge offers to tag `origin/main` as `req/<release>` locally. Pushing the tag is your call.

### req-implement

Lets Claude Code build a release in the code repo, one requirement at a time in release order:

1. Read the release file and the code repo's own rules (`AGENTS.md`, `CLAUDE.md`).
2. Write the tests for each automated criterion first, each marked `REQ-<id>#AC<n>`, and see them fail.
3. Write only the code the statement and criteria ask for, with their exact values, and respect Out of scope.
4. Run the tests and `sh tools/req.sh trace --release <X> --id <ID>` (with `--code <path>` when the requirements live in a separate repo).

It stops instead of guessing: a missing value, a conflict with another requirement or with existing behaviour the release does not change, an assumption that the code shows to be false, a dependency not built yet, or a test suite that cannot run. Each stop comes back as a new request for `req-write`. It never edits requirement files. It can resume a release across sessions.

### req-verify

Checks the built code against the release. It runs the tests and `trace`, then opens every marked test and the code behind it: a marker alone is not evidence. A test must check its criterion with the exact values at the stated layer and pass; skipped, expected-failure or `todo` tests do not count. Each requirement is classed:

- **aligned** — the statement holds in the code and every automated criterion has a passing test;
- **drift** — the code differs from the requirement; you choose whether the code is fixed (`req-implement`) or the requirement changes (`req-write` with `supersedes:`);
- **gap** — not built, or a criterion has no test.

Manual criteria are listed for a person to check, and each assumption of the release is reported as confirmed, contradicted or not shown. The report goes to `reports/verify/<release>.md` (or is printed when the requirements live in another repo). Claude proposes `status: done` for aligned requirements and sets it only after you agree.

### Refine files

`req-write` is the single entry. It does not guess. It asks rounds of questions and records them in `refine/<slug>.md`, a question tree. Each node holds a question, its options, a recommendation, an owner and, once answered, the answer with its source: `suggestion` (an offered option), `user` (the person's own words) or `assumption` (a value the person allowed the work to go on with). A node that nobody can answer yet stays open under a named owner. This is the only place for an open point: a requirement file has no open-question list.

Parts the person cuts from scope go to the node's `out_of_scope:` list. `compile` collects them into an `## Out of scope` section of the release file. The check fails on a requirement whose refine file is missing, whose node does not list it, that rests on an assumption it does not name, or that is `approved` before its refine file is `closed`. A tree is closed in `req-check`, after the review. The format is in `skills/req-write/refine-format.md`.

A question for several people is a team node: `audience:` (handles), `policy:` (`first`, `quorum-<n>`, `all`) and `deadline:`. Each person writes their own answer line. Differing answers go to a vote among the audience. `req-check` lists who has not answered and which nodes are past their deadline.

### Requirement fields

| Field | Meaning |
|---|---|
| `status` | `draft` until the author approves it in `req-check`; `approved` needs `release:`, a closed tree and a recorded review; `done` is set by `req-verify` with your agreement. `in-progress` is optional: no skill sets it. |
| `size` | `XS`, `S`, `M`, `L` or `XL`. `approved` and later need `XS` or `S`. Larger work is split by more questions. |
| `refine` | `RF-<slug>#N<k>`: the leaf node this requirement came from. |
| `screen` | Optional: `<menu>/<screen>#<section>`, for example `checkout/payment#methods`. |
| `review_by` | The release that revisits the requirement: after a vote that kept an objection, or when it has assumptions. |
| Rationale | Why the requirement exists, from the person's answers. |
| Criteria | `- [AC<n>] Given ..., when ..., then ... (test: unit\|integration\|e2e\|manual)`, numbered from 1. |
| Assumptions | One line per assumption the requirement rests on. |

### What the script warns about

Warnings do not block. The reviewer judges each one in `req-check`.

- a vague word from `smells-<lang>.txt`, or an absolute term from `absolutes-<lang>.txt` ("always", "never", "instantly");
- a statement over 30 words, with more than one sentence, without an EARS form, or with more than one obligation;
- a `type: quality` requirement without a number;
- a template placeholder left in the text (`<...>` or `...`);
- an empty Rationale on a draft;
- in Turkish, a statement that starts with "Ne zaman" (`skills/req-write/writing-tr.md` lists the forms to use).

## How it protects the flow

| Protection | File | Effect |
|---|---|---|
| Rules | `AGENTS.md`, `CLAUDE.md` | The team and AI learn the rules here. Following them is not guaranteed. |
| Immediate warning | `.claude/settings.json` | Claude Code runs the check after every edit. It blocks edits to the kit's own files only (`tools/req.*`, `tools/reqlib/**`, `.github/workflows/requirements.yml`, `.github/CODEOWNERS`, `.githooks/**`, `.claude/settings.json`) and to generated files (`result.md`, `summary-*.md`, `releases/**`), so the rest of a code repo stays editable. |
| Commit block | `.githooks/pre-commit` | A failing check cannot be committed. It can be skipped with `--no-verify`. Unmarked inbox items only warn here, so raw intake can be committed. |
| Merge block | `sh tools/req.sh check --base origin/<target>` in the pipeline; on GitHub `.github/workflows/requirements.yml` and `.github/CODEOWNERS` | A PR cannot be merged with a failing check, an approved requirement without a review of its current text, a review finding without a decision, a stale comparison report, an undecided finding, a `conflict` settled with `depend` or `accepted-difference`, or a `result.md` that does not match the committed votes. On GitHub the team owns the requirements root (`*` in a dedicated repo, `/<req-root>/` in a code repo) and the kit's files, so one teammate's approval merges them; other code keeps its own owners. |
| Line endings | `.gitattributes` | LF only for the kit's scripts, the hook and the Markdown under the requirements root; other files keep the repo's own rules. |

## Files in the repo

```text
<req-root>/
├─ inbox/        # raw input, copied verbatim
├─ refine/       # one question tree per item: RF-<slug>
├─ reqs/<area>/  # one requirement per file
├─ reports/      # comparison reports <branch>.md; review reports in reports/review/<branch>.md;
│                # verify reports in reports/verify/<release>.md
├─ decisions/    # CONFLICT-<slug>/ folders for votes
├─ releases/     # compiled <release>.md (generated)
├─ templates/, team.md, glossary.md, req.config, smells-*.txt, absolutes-*.txt
tools/, .githooks/, .github/, .claude/   # at the repo root
```

Commands (run from the repo root, with `sh tools/req.sh` in front):

| Command | Prints |
|---|---|
| `check [--base <ref>]` | Errors and warnings. With `--base` also the PR gates: review, comparison report, decisions, votes. |
| `status [--base <ref>]` | Unmarked inbox items, open trees and their owners, this branch's review and comparison state, open votes, releases, and the next step. |
| `summary [--remote --base <ref>]` | One line per requirement; with `--remote` also the requirements on other unmerged branches. |
| `candidates --base <ref> [--remote]` | For each changed requirement, the requirements worth comparing with it, and why. |
| `impact <ID> [--code <dir>]` | What a change of one requirement touches: dependents, the same screen, marked tests, light or full path. |
| `review-hash --base <ref>` or `review-hash <ID...>` | The requirements to review and the hash of their text. |
| `compare-hash --base <ref>` | The two hashes of the comparison report. |
| `path <ID...>` | `light` or `full`. |
| `pr-text --base <ref>` | A pull-request description from the branch's files. |
| `tally <CONFLICT> --start\|--status\|--close` | Runs a vote. |
| `compile --release <X>` | Writes the release file. |
| `trace --release <X> [--code <dir>] [--id <REQ-id>]` | Finds the `<ID>#AC<n>` markers in the code repo; exits 1 while an automated criterion has no marker. |

## Other Git hosts

The flow does not depend on a Git host. The skills and scripts use only Git: `req-compare` reads the fetched branches of the remote, not pull requests, and `check --base` is one command for any pipeline. Only two installed files are specific to GitHub: `.github/workflows/requirements.yml` and `.github/CODEOWNERS`. With `install.sh --host other` they are not copied.

On another host (Bitbucket, GitLab, Gitea, Azure DevOps, a plain Git server) set up three things yourself:

1. **The check on every pull request.** Run this in your pipeline and let a non-zero exit code fail the build:

   ```sh
   sh tools/req.sh check --base origin/<target branch>
   ```

   The build needs Python 3.8 or later, the full history (no shallow clone) and the target branch as `origin/<target branch>`.
2. **The branch name.** The reports are named after the branch (`reports/<branch>.md`). A pipeline often checks out a commit without a branch. The script then reads the name from `REQ_BRANCH`, `GITHUB_HEAD_REF`, `BITBUCKET_BRANCH`, `CI_MERGE_REQUEST_SOURCE_BRANCH_NAME` or `CHANGE_BRANCH`, in this order. If your pipeline uses another variable, set `REQ_BRANCH` to the source branch.
3. **The merge rule.** In the host's branch settings, block the merge while that build fails and require one approval from a teammate. Where the host can require reviewers by path, use it for the requirements root and for `tools/`.

Two starting points. They were not run for this kit; check the variable names against your host's documentation and adapt them.

```yaml
# bitbucket-pipelines.yml
pipelines:
  pull-requests:
    '**':
      - step:
          name: Requirements
          image: python:3.12
          clone:
            depth: full
          script:
            - git fetch origin "+refs/heads/$BITBUCKET_PR_DESTINATION_BRANCH:refs/remotes/origin/$BITBUCKET_PR_DESTINATION_BRANCH"
            - sh tools/req.sh check --base "origin/$BITBUCKET_PR_DESTINATION_BRANCH"
```

```groovy
// Jenkinsfile, multibranch pipeline
stage('Requirements') {
  when { changeRequest() }
  steps {
    sh 'git fetch origin "+refs/heads/${CHANGE_TARGET}:refs/remotes/origin/${CHANGE_TARGET}"'
    sh 'sh tools/req.sh check --base "origin/${CHANGE_TARGET}"'
  }
}
```

## From 2.0

Versions 2.1 and 2.2 keep the 2.0 file format; old requirement, refine and report files still parse. Version 2.2 adds the `req-flow` command and no rule. These rules are new since 2.0:

- **Review gate.** A requirement that is `approved` (or later) and is new, changed or newly approved on a branch needs an entry in `reports/review/*.md`. Run `req-check` on open branches before their next push.
- **Conflicts.** `depend` and `accepted-difference` no longer settle a `conflict` finding.
- **Assumptions.** A requirement below a node with `source: assumption` must list it; with assumptions, `approved` needs `review_by:`.
- **Where things happen.** `req-write` no longer closes a tree, and `req-check` records the approval.
- **Open questions.** The template has no `## Open questions` section. An unchecked `- [ ]` in an old file still blocks approval; move it into a refine node.
- **Glossary.** The table has a `definition` column: `| term | definition | forbidden |`. A two-column table still works.
- **Comparison report.** `open_prs:` is now `open_work:`; both are read.

`install.sh` never overwrites, so an installed repo keeps its 2.0 files. To update one, replace `tools/req.py`, `tools/req.sh` and `tools/reqlib/` by hand (delete them and run `install.sh` again with the same `--req-root`), add `absolutes-*.txt`, and copy the new text of `AGENTS.md` and `templates/requirement.md` from `template/`. Claude Code cannot edit those kit files; that is intended.

Version 2.0 changed the requirement format of 1.x. There is no upgrade mode from 1.x; install fresh in a new repo.

## Requirements

- **Git:** On Windows, [Git for Windows](https://git-scm.com/download/win), which includes Git Bash.
- **Python 3.8 or later:** The scripts use only the standard library. `tools/req.sh` looks for `python3`, `python` and `py -3`.
- **A Git host with pull requests:** Only for the merge block. GitHub gets a ready workflow; see "Other Git hosts" for the rest. No host command-line tool is needed.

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
| `--host github\|other` | Git host. Default `github`. With `other` the `.github/` files are not copied, and the remaining steps name the pipeline command instead. |
| `--lang tr\|en` | Language of the requirement text and the word checks. Default `en`. |
| `--agents-skills` | Also copies the `req-*` skills and the two reviewers to `.agents/skills/` in the repo, for teammates who use other agent tools. Existing files are kept. |

Use `--agents-skills` for teammates who work with other agent tools. Claude Code's skills documentation lists `.claude/skills/`, `~/.claude/skills/` and plugin `skills/` folders as skill locations and does not list `.agents/skills/`, so Claude Code does not read the copies. Passing the flag costs Claude Code and plugin users nothing. The script never overwrites, so the copies go stale after a kit update: delete `.agents/skills/req-*` and run the script again to refresh them. Skills that dispatch a reviewer do the review inline when the tool has no subagent support; for the quality review, use a fresh session then, so that the reviewer is not the author.

The script never overwrites an existing file, and it does not commit or push. Its "Remaining steps" output lists what to do by hand. Then fill in `team.md`, commit, and add a merge rule that requires the requirements check.

## Decision rules

- **Review findings:** Each finding of `reports/review/<branch>.md` ends when the text changes and is reviewed again, or when the author writes `decision: keep: <reason>`. Nobody else writes it, and no agent writes it on its own. A change of `status`, `release` or `review_by` alone does not make a review stale.
- **Which path:** `sh tools/req.sh path <ID...>` says `full` if any involved requirement is released in the latest baseline tag `req/<X>` (not draft, `release` X or earlier), is `in-progress` or `done`, or has dependents. Otherwise it is `light`.
- **Light path:** The PR author writes `decision:` as `merge`, `cancel`, `depend` or `accepted-difference`. A `conflict` takes only `merge` or `cancel`; to keep both requirements, rewrite them so that a condition separates them and compare again. The team's lazy-consensus window (72 hours for objections) is a team rule that CI does not enforce. Any teammate can move the finding to the full path: write its `options.md`, then set `decision: vote: CONFLICT-<slug>`.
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
| `status approved needs a review` | No review report lists the requirement. Run `req-check`; it writes `reports/review/<branch>.md`. |
| `review of ... is stale` | The requirement's text changed after the review. Run `req-check` again; it reviews only the changed ones. |
| `... has no decision; fix the text and review again, or write 'decision: keep: <reason>'` | A review finding is open. Fix the text through `req-check`, or let the author keep it with a reason. |
| `rests on an assumption ...; list it under '## Assumptions'` | The requirement's node, or a node above it, has `source: assumption`. Name the assumption in the requirement. |
| `status ... with assumptions requires review_by` | Set `review_by:` to the release that revisits the assumption. The author names it. |
| `a conflict cannot be settled with '...'` | Use `merge`, `cancel` or a vote, or rewrite the two requirements so that a condition separates them. |
| The report is stale | A requirement file changed after the report was written. Run `req-compare` again. |
| Base ref missing | Run `git fetch origin`, or give the right ref with `--base`. In CI the checkout needs full history (`fetch-depth: 0` on GitHub). |
| `comparison report missing` in CI although the file is there | The pipeline could not tell the branch name. Set `REQ_BRANCH` to the source branch; see "Other Git hosts". |
| `... is not a Git repository` | Run `git init` in the folder. |
| `refine file ... is not closed` | A requirement is `approved` or compiled while its refine file is still open. Answer the open nodes through `req-write`, then let `req-check` review and close it. |
| `size ... is too large` | `approved` and later need size `XS` or `S`. Ask more questions in `req-write` to split the requirement. |
| `status draft cannot be in release ...` | A draft carries a `release:`. Approve it through `req-check`, or clear the field. |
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
├─ agents/          # Read-only reviewers: req-quality-reviewer (req-check), req-reviewer (req-compare; adapted from earendil-works/pi, MIT)
├─ skills/          # install, req-flow, req-write, req-check, req-gaps, req-compare, req-decide, req-compile, req-implement, req-verify
├─ template/        # Files copied into the repository
└─ tests/           # Unit tests, sample repos, install test, behaviour evals (tests/evals)
```

```sh
python -m unittest discover -s tests -v
bash tests/test-install.sh
claude plugin validate .
```

Increase `version` in `.claude-plugin/plugin.json` whenever the kit changes.
