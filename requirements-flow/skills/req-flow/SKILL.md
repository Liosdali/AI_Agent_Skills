---
name: req-flow
description: The all-in-one command. Reads where the work stands and runs the stage skills one after another (req-write, req-check, req-compare, req-decide, req-compile, req-implement, req-verify). It stops only where a person outside the session, or another session, must act; run it again to go on from there. Use it when the user asks to run or continue the whole flow. For a single stage, use that stage's skill.
argument-hint: "[request text, inbox file or release name; empty to go on]"
---

# Run the whole flow

Input: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

Before the first step, run `sh tools/req.sh version --need 2.6.0`. If it fails, whatever it prints, stop: the `tools/` folder of this repo is older than this skill. Tell the user to update it (kit README, "Update an installed repo").

Language: each stage skill says in which language it writes (`lang:` in `<req-root>/req.config`, and `writing-tr.md` of the `req-write` skill for Turkish). Follow it in every stage. Talk to the user in the language they write in.

You are the conductor. Each stage has its own skill, and that skill holds the rules of its stage. You pick the next stage, run its skill in full and go on to the next one. You add no rule and you drop none: every question, every approval and every "Do not" of a stage skill stays in force.

The state of the work is in the files, not in this conversation. `sh tools/req.sh status` reads it. So the flow can stop at any point and go on later, in another session or with another person.

## Steps

### 1. Find the state

1. Read `AGENTS.md`.
2. Find the base: the branch this work is merged into, as a ref that exists here. It is `origin/main` by default, and the local `main` in a repo without a remote. If you cannot tell, ask the user.
3. If the repo has a remote, run `git fetch origin`. If it fails, say so and go on.
4. Run `sh tools/req.sh status --base <base>` and show its output. Its last line starts with `Next:`. The line is written for one person: the member of `team.md` whose e-mail is this clone's Git e-mail (the output has a line `for <handle>:`). When the user is someone else, or that line is missing while trees are open, run it with `--as <handle>`.

### 2. Pick the stage

Take the first row that fits.

| What you see | What you run |
|---|---|
| The input is a request in words, or an inbox file | `req-write` with that input |
| `Next: req-write: ...` | `req-write` with no input: it takes the unmarked inbox items and the open trees |
| `Next: req-check: ...` | `req-check` |
| `Next: commit the requirement changes, then req-compare` | The commit stop (section 4), then `req-compare` |
| `Next: req-compare ...` | `req-compare` |
| `Next: req-decide: ...` | `req-decide` |
| `Next: open the pull request ...` | The pull-request stop (section 4) |
| `Next: req-compile: release <X>` | `req-compile` with `<X>`, after the stop "Before `req-compile`" (section 4) |
| `Next: req-compile on this branch: release <X> ...` | `req-compile` with `<X>`, here: the small-change lane compiles a release of its own on the work branch. Do not switch to the base. The release file goes into the same pull request; then follow the next `Next:` line |
| `Next: merge the branch into <base> ...` | The merge stop of mode solo (section 4) |
| `Next: merge the release file ...` | The release stop (section 4) |
| `Next: req-implement, then req-verify: release <X>` | Section 5 decides between the two. `<X>` is the earliest release that still has work; a `Carried over:` block lists the requirements that left an earlier release |
| `Next: nothing is waiting for you ...` | Say who the open nodes and votes wait for; the line names them. Do not answer another person's node. Ask for a request if the user wants to start one |
| `Next: nothing is waiting ...` | Say so. Ask for a request if the user wants to start one |

The input may be a release name. Then go to the row that the `Next:` line gives for that release; if the line names another release or another stage, show it and ask the user which one they mean.

Run a stage by loading its skill with the Skill tool. In Claude Code with the plugin, its name is `requirements-flow:<name>`. If you cannot load skills, read `<name>/SKILL.md` in the folder next to this skill's folder and follow it.

### 3. Go on

After a stage's skill ends:
1. Say in one or two lines what the stage decided and what it left open. The stage already gave its own summary; do not repeat it.
2. Run `sh tools/req.sh status --base <base>` again.
3. Check the stops of section 4. If one applies, stop there.
4. If the `Next:` line names the stage you just ran and nothing changed, stop: the stage waits for something. Say what it waits for.
5. Otherwise run the next stage. Do not ask whether to go on: the person's decisions are asked inside each stage.

### 4. Stops

The flow stops at these points. Say which stop it is, what must happen and who does it. Then say: "Run `req-flow` again to go on."

| Stop | Why | What you do |
|---|---|---|
| A node belongs to someone who is not in this session, or a team node waits for answers | Only that person can answer | List the nodes with their owners, as `req-write` does. Go on with the other trees if there are any |
| This session wrote the requirements that `req-check` must review, and you have no subagent tool | An author reads what they meant, not what the file says | Stop after `req-write`. The user opens a fresh session and runs `req-flow` there. If the user says to go on here, `req-check` records `reviewer: inline` |
| Commit | `req-compare` and `check --base` read Git, so the changes under `<req-root>` must be committed | List the changed files under `<req-root>` and ask once whether to commit them. Commit only after a yes. With a no, stop |
| A vote is open | Other people vote in their own sessions | Show `tally --status`: who has voted, who has not, and the deadline. After the deadline the facilitator closes the round with the votes it has (`req-decide`, step 6) |
| Pull request | A teammate approves it, and the merge happens on the Git host | Give the `pr-text` output as the description. Offer to push the branch. Push or open the pull request only when the user asks. Then stop. On a later run with the same `Next:` line, ask the user whether the pull request is merged: after a squash merge the script cannot see it |
| Merge in mode solo | Nobody else approves: the author's approval is recorded (`req-decide`, last step), and the merge is the author's | Say that the branch is ready. With a remote, offer to push it; the user opens and merges the pull request. Without a remote, offer to merge the branch into the base. Do either only after a yes. Then stop |
| Before `req-compile` | The release is compiled from the merged base | If you are not on the base branch, ask before you switch to it and update it. Then run `req-compile`; it proposes a branch for the release file before the commit |
| Release file | It is merged through its own pull request and then tagged | `req-compile` covers this. Stop until the user says the file is merged; then `req-compile` offers the tag |
| The code repo is not known, or `req-implement` hit a stop case | The requirements may live in another repo; a stop case needs a decision | Ask for the path. For a stop case, give the stop report: it goes to `req-write` as a change |
| This session ran `req-implement`, and `req-verify` is next | `req-verify` must not rest on what this session believes it built | Recommend a fresh session for `req-verify`. If the user says to verify here, do it and say in the summary that the same session built and verified |
| `status: done` was set | The status change and the verify report go through a pull request like any requirement change | Go on with the commit stop; the commit holds `<req-root>/reports/verify/<X>.md` too, because the PR check asks for it. Then follow the `Next:` line. A change of `status` alone needs no comparison, so it names the pull-request stop |

One yes covers one commit or one push. Ask again at the next one.

### 5. Implement or verify

For `Next: req-implement, then req-verify: release <X>`:
1. Find the code: this repo, or another one. Ask for its path if the requirements have a repo of their own.
2. If `<req-root>/reports/verify/<X>.md` exists, show its Summary and its Decisions needed. Each of them waits for a person: fix the code (`req-implement`), change the requirement (`req-write`), or verify again. Ask which, and run that stage. The report's header names the code commit it was written for: when the code repo is at another commit now, say so and offer to verify again. A report with no drift, no gap and no decision needed leaves one thing open: `status: done` for its aligned requirements (`req-verify`, step 7). Ask the user.
3. Otherwise run `sh tools/req.sh trace --release <X>`, with `--code <code repo>` for another repo.
   - A criterion is `missing` (exit code 1): run `req-implement` with `<X>`.
   - The command could not run (exit code 3, the reason is on stderr): report the message. A missing release file means `req-compile` comes first.
   - Every criterion that is not `manual` lists a file (exit code 0): run `req-verify` with `<X>`. If this session ran `req-implement`, the stop of section 4 applies first.

## Do not

- Answer a question, approve a draft, decide a finding, close a tree, approve a requirement, vote or name a release for the person. A stage skill asks; the person answers.
- Skip a stage, a question of a stage or the review to get to the end faster.
- Review requirements you wrote in this session when a reviewer agent or a fresh session is available.
- Approve a pull request. In mode team a teammate does that. In mode solo the author says yes, and `req-decide` records it; a yes to something else is no approval. Merge only when the user says so.
- Commit or push without asking, or treat an earlier yes as a yes for the next commit.
- Go on past a stop of section 4.
- Change the check, the lists or the tools to get a clean `Next:` line.

## Result

When the flow stops, tell the user, in this order:
1. The stages that ran in this session, each with one line: what it produced.
2. Where the flow stands: the last `status` output.
3. The stop: what must happen, and who does it.
4. Next step: "Run `req-flow` again" after that has happened, in this session or in a fresh one when the stop asks for it.
