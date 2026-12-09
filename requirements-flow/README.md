# Requirements Flow Kit

This kit takes a team from a request of any size — "build an e-commerce site" or "change the colour of this button" — to verified code. It asks questions until every decision is made, writes small testable requirements, has them reviewed by a reviewer that did not write them, compares them with other people's work, settles conflicts with equal voice, compiles one Markdown file per release, and then lets Claude Code implement and verify that release.

People write and decide. AI agents draft, check and compare. Scripts gate: the same input gives the same verdict and the same release file on any machine.

## Quick start

One person, in a repo of their own:

```sh
sh install.sh /path/to/repo --mode solo
```

Add yourself to `team.md`, commit, and say what you want: `/requirements-flow:req-flow Change the label of the Pay now button to "Pay order".` Claude asks, writes the requirement, has it reviewed, and asks you to approve it. Nobody else has to approve or vote: your approval and your decisions are recorded in files, and the same checks run.

A team:

```sh
sh install.sh /path/to/repo --owner @org/requirements
```

Fill in `team.md`, commit, and turn on the merge rule of your Git host: the requirements check and one approval. Each person starts with `/requirements-flow:req-flow <request>` on a branch of their own; a teammate approves the pull request, and conflicts between two people's requirements go to a vote.

With the Claude Code plugin, `/requirements-flow:install` runs the same script after asking for these settings. The details are under "Choose an install path".

To see the whole flow before you install it, read [`docs/walkthrough.md`](docs/walkthrough.md): one request from the inbox to `done`, with the files and the output of every stage. [`docs/states.md`](docs/states.md) draws the states of each file, and [`docs/glossary.md`](docs/glossary.md) explains the words of the kit. For a Turkish team: `install.sh --lang tr`, then the "Language" section below. The people of an installed repo find a short guide in its `GUIDE.md`.

## Stages

| # | Stage | Who | Exit condition |
|---|---|---|---|
| 1 | Intake: raw input copied verbatim into `inbox/` | Person | File committed |
| 2 | Triage + refine + write (`req-write`): a search for the same work here and on other unmerged branches, question rounds in `refine/<slug>.md`, then small draft requirements | Agent + people | Every inbox item marked (`→ RF-<slug>` while the tree has no requirement, then `→ REQ-x, REQ-y`, or `→ skip: <reason>`; commits only warn, the PR check fails); every node answered or owned |
| 3 | Check + review + approve (`req-check`): script check, an independent review recorded in `reports/review/<branch>.md`, the tree closed, the author's approval for a release | Script + agent, person decides | Script clean; every review finding fixed or kept with a reason; tree `closed`; `status: approved` and `release:` on the requirements the author names |
| 4 | Compare (`req-compare`): writes `reports/<branch>.md` | Agent, CI verifies | Report present and fresh |
| 5 | Settle (`req-decide`) | People, script gates | All findings decided, the PR check passes, one teammate approves the PR (mode solo: the author's approval record is committed) |
| 6 | Compile + baseline (`req-compile`): `releases/<release>.md`, tag `req/<release>` | Script | Compile passes |
| 7 | Implement (`req-implement`): in release order, tests first, each marked `<ID>#AC<n>`; an open point stops the work and goes back to `req-write`; `reports/implement/<release>.md` records the start commit, the stops and the changed tests | Claude Code | `trace` shows every non-manual AC covered; the code repo's tests pass |
| 8 | Verify (`req-verify`): runs the tests and `trace`, opens each marked test and the code behind it, classes each requirement aligned, drift or gap with `file:line` evidence; writes `reports/verify/<release>.md` in the requirements repo, also when the code lives in another repo; a drift is fixed in code or changed through `req-write`, never by editing the requirement | Agent + script, person confirms | Report has no drift or gap; status `done` for aligned requirements, set only with a person's agreement, and for a manual criterion only with the record of who checked it |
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

## One person, and small changes

**Mode.** `mode:` in `req.config` is `team` (the default) or `solo`. Mode solo is for one person who writes and approves the requirements alone. Two gates need other people, so they change:

| Gate | Mode team | Mode solo |
|---|---|---|
| Approval of the pull request | A teammate approves it on the Git host | You read the pull-request text and say yes; `req.sh approve` writes `reports/approval/<branch>.md` with the hash of each approved text. The PR check asks for it, and for a new one when an approved text changes |
| A full-path finding | A vote in `decisions/CONFLICT-<slug>/` | One file, `decisions/DECISION-<slug>.md`: the context, the options, the one you chose and why |

Everything else is the same in both modes: the questions, the independent review, the comparison, the script checks, the frozen baseline. A team of two stays in mode team; for a full-path finding it may write a decision record that both commit, in place of a vote that two people cannot decide.

**Small-change lane.** A change to something an existing requirement states takes one question round when it becomes one requirement of size `XS` with `risk: low` and nothing depends on the old requirement. Its tree has `lane: small` and two nodes: the need and the change. There is no scope question, no coverage question and no prototype. With a release of its own (`2026-S50.1`), the release file is compiled on the same branch, so the requirement side is one pull request. The lane skips no gate: the answer sources are recorded, the requirement is reviewed, compared and approved, and its tests carry markers. The check refuses a lane tree with a second requirement, a larger size or another risk.

**Risk.** `risk:` on a requirement is `low`, `normal` or `high`; empty means `normal`. `risk-topics.txt` lists the topics that rule out `low`: money, who may do what, personal data, stored data, a contract with another system. Change the list for your product. The reviewer checks every `low`.

**Question rounds.** A round has at most four questions, the ones that change the most first. From the second round on you can answer "use your recommendations for the rest"; a policy question is never covered by that. Every value that came from a suggestion is listed again where you approve: in the pull-request text and in the release file. `status` prints how many answers came from your own words, from a suggestion or from an assumption, and how often the recommended option was the one taken.

## Releases over time

A release is a name that requirements carry in `release:`, a compiled file `releases/<X>.md` and a tag `req/<X>`. The names sort in time order: `2026-S50` before `2026-S51`, and numbers in a name sort as numbers.

| Case | What you do | What the kit does |
|---|---|---|
| A sprint ends with work left | `sh tools/req.sh carry --to 2026-S51 <ID...>`, merged through a pull request (`req-compile` asks for each such requirement) | Sets `release: 2026-S51` and records `carried_from: [2026-S50]`. The ID and the text stay, so the markers in tests and code stay valid and no review goes stale. The file of `2026-S50` does not change; `trace` and `req-verify` skip the requirement there, and the file of `2026-S51` lists it under `## Carried over` |
| A hotfix between two releases | Approve its requirements for a name that sorts between the two, for example `2026-S50.1`; compile and tag it like any release | Each release is judged by its own tag, so a hotfix tagged after a later release opens nothing in that release |
| A release has its tag | Nothing more goes into it | The PR check fails on a requirement that is approved for, or carried into, a tagged release. A change is a new requirement with `supersedes:` in a later release |
| "What is in force now?" | `sh tools/req.sh compile --current` | Prints every requirement that is `approved`, `in-progress` or `done`, whatever its release, in dependency order. It writes nothing and is no baseline |
| "Is everything that is done still tested?" | `sh tools/req.sh trace --all-done --results <JUnit XML>` in the pipeline that runs the tests | Reads every requirement with `status: done`, whatever its release, and exits 1 when one of its criteria has no marked test or its test did not pass |

Only a requirement that is `approved` or `in-progress` is carried over, only to a later release, and only to one without a tag. `status` lists every release that still has work, and the carried requirements in a `Carried over:` block.

**Test results as evidence.** Without `--results`, `trace` proves that a marker stands in a code file. With `--results <files or folders>` it also reads the test results as JUnit XML and counts a criterion only when its marked test ran and passed; a line then ends with `passed (<n> test(s))`, or says `failed`, `skipped` or `no result`. pytest writes the format with `--junitxml=<file>`, Jest with `jest-junit`, Maven Surefire and Gradle on every run, Go through `gotestsum --junitfile <file>`. The script finds the result of a marker in three steps and takes the first that gives one:

1. The marker is in the result itself: in the test name, the class name or a property. This is the exact way, and the reason to put the marker into the test name where the language allows it.
2. The marker stands on a test in the source file (a comment on the line of the test, above it, or in its first lines), and a result carries that test's name.
3. Neither: every result of the file that holds the marker counts. This is the weakest step. One failed test of that file then fails the criterion, and a file whose other tests pass covers it.

A pipeline for the code repo, with the requirements in a repo of their own checked out next to it:

```sh
python -m pytest --junitxml=build/results.xml
sh requirements/tools/req.sh trace --all-done --code "$PWD" --results build/results.xml
```

**Manual checks.** A criterion with `(test: manual)` is checked by a person. `req-verify` lists it under `## Manual checks` of the verify report, and the line ends with who checked it: `· checked: <handle> <YYYY-MM-DD> pass` (or `fail`). The PR check lets a requirement with manual criteria become `done` only when each of them has a `pass` from a person of `team.md`.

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
| `req-decide` | 5 | a finding or `CONFLICT-<slug>` | `decision:` lines, `decisions/CONFLICT-<slug>/options.md` or `decisions/DECISION-<slug>.md`, the PR description; in mode solo the approval record |
| `req-compile` | 6 | release name, e.g. `2026-S50` | `releases/<release>.md`, a local `req/<release>` tag |
| `req-implement` | 7 | release name or release file | code and tests in the code repo |
| `req-verify` | 8 | release name or release file | `reports/verify/<release>.md`, `status: done` with your agreement |

### install

Installs the kit into the open Git repository. Claude picks `--req-root` (`.` for a dedicated requirements repo, a folder such as `requirements` in a code repo), asks you for the Git host, the CODEOWNERS team, the language (`tr` or `en`) and the mode (`team` or `solo`) when it cannot tell, shows the `install.sh` command and runs it only after you approve. It never overwrites an existing file. Afterwards it lists the remaining steps: fill in `team.md`, commit, and turn on the merge rule of your Git host. Run it only by name; Claude does not start it on its own.

### req-flow

The all-in-one command. Give it a request, or nothing, and it runs the stage skills in order: `req-write`, `req-check`, `req-compare`, `req-decide`, then `req-compile`, `req-implement` and `req-verify`. It reads where the work stands from the files (`status`), runs the next stage's skill in full and goes on without asking whether to continue. It adds no rule and drops none: every question and approval of a stage is still asked.

```text
/requirements-flow:req-flow Change the colour of the Pay now button to the new brand blue.
/requirements-flow:req-flow            # go on from where the flow stopped
```

One command cannot do everything in one go, because some steps belong to other people or to another session. The flow stops there and says what must happen; run `req-flow` again afterwards:

- a question belongs to someone who is not in the session, or a vote waits for other people;
- a commit or a push needs your yes (it asks once per commit);
- a teammate approves the pull request, and the merge happens on the Git host (in mode solo you approve it yourself, and the flow asks before it pushes or merges);
- the release file is merged and tagged;
- the review and the verification want a session that did not write the requirements or the code. With a subagent tool the review runs at once through the reviewer agent; `req-verify` is recommended in a fresh session.

A typical path is three or four runs: request to pull request; after the merge, compile; then implement; then verify. A change in the small-change lane with a release of its own is compiled in the first run.

### req-write

The single entry for anything new. Give it a sentence or a whole idea; you do not need to know the requirement format.

1. **Branch.** On the default branch it proposes a work branch and creates it only when you agree. On a branch that is behind its base it tells you, because requirements merged since then are missing from its searches.
2. **Intake.** A free-text request is copied to `inbox/<handle>-<date>.md`, word for word. A document (meeting notes, a mail, a specification) is saved unchanged under `inbox/docs/`, and each request in it becomes an inbox item that quotes the document and names the line: `- "<words>" (inbox/docs/<file>#L<n>)`. The check fails on a quote that does not stand there. The requests of one document are triaged together. A link or an attachment that Claude was not given is listed and asked for; nothing is written from what it probably says.
3. **Triage.** It first looks for the same work: in the repo, on other people's unmerged branches and, with a code repo at hand, in the code ("already built"). Then each item is classed `need`, `constraint`, `bug`, `change` or `task`, and you approve the table. A `change` to behaviour an existing requirement states becomes a new requirement with `supersedes:`. A `task` without behaviour is skipped with a reason.
4. **Facts first.** Claude looks up existing requirements, the glossary, the team and, in a code repo, the screen you named, before it asks you anything. For a `change` it lists what the change touches (`impact`: dependents, the same screen, marked tests) and writes a message for the old requirement's author. If you state a solution ("make the button blue"), it asks for the need behind it when that would change what gets built.
5. **Question rounds.** Each item gets a refine file. Claude asks every question it can ask now, numbered, each with options and its recommendation. You pick an option or answer in your own words; the file records which (`source: suggestion` or `source: user`). Rules are asked through concrete examples ("Order 1042 is already refunded. The user presses Refund again. What must happen?"), and the example becomes an acceptance criterion. The tree starts with the need (`N0 · Need`): what goes wrong today, for whom, and how you will know that it works; the Rationale of each requirement comes from that answer. Then the first question on every branch is which parts belong in this release; cut parts are kept in `out_of_scope:`. Technology choices are asked too and become `type: constraint` requirements. Question banks for the need, examples, products, screens, data, access, technology and quality targets guide the rounds.
6. **Policy questions.** On a business decision (a price, a fee, a refund rule, who may do what) Claude offers the options and recommends none.
7. **When nobody knows.** You pick: ask someone (the node stays open under that owner), cut the part, or go on with an assumption. The someone may be a person who never opens the repo, such as a customer contact or a domain expert: a stakeholder in `team.md`. `questions --owner <handle>` prints that person's open questions as text to send, and the answer that comes back is recorded with both names: `by:` the person who answered and `via:` the teammate who wrote it down. An assumption is recorded on the node (`source: assumption`), shows in the requirement under `## Assumptions` and in the release file, and needs a `review_by:` release before approval.
8. **Team questions.** A question for several people gets an audience, a rule (`first`, `quorum-<n>`, `all`) and a deadline. Each person writes their own answer.
9. **Prototype (optional).** For a screen, Claude can offer a single-file HTML wireframe with one button per scenario, labelled with the criterion it shows, so you see what you approve.
10. **Drafts, then requirements.** Claude shows the draft statements and criteria and marks every value that no answer gives. After your approval each leaf becomes one requirement file: one EARS sentence, a rationale from your answers, size `XS` or `S`, criteria with exact values and a test layer, and a link back to its node. Its ID names the thing and the behaviour, never a value: `REQ-orders-pay-button`, and `REQ-orders-pay-button-2` for the requirement that supersedes it.
11. **Check.** Claude runs `sh tools/req.sh check` until it is clean and ends with a summary: what is decided, which questions are open and who owns them, which values came from its suggestions, the files written and the next step.

It never invents an answer, never records an offered option as your own words, and never closes a tree or approves a requirement: that is `req-check`.

A round has at most four questions. A one-line change that meets the conditions of the small-change lane gets one round and a tree of two nodes; see "One person, and small changes".

### req-check

1. **Script check.** Runs `check` and reports every error and warning.
2. **Independent review.** A reviewer that did not write the requirements (the `req-quality-reviewer` agent, or a fresh session) answers eight questions for each one: is it necessary, singular, unambiguous, complete, verifiable, feasible, a leaf, and consistent with the others? Then one for the requirements of each tree together: do they cover what the request and its answers ask for (`coverage`)? A part that nobody stated and nobody cut is a finding on the set. Every finding quotes the requirement's words or names what is missing. A finding is `fix` (the information is there, the wording is wrong) or `ask` (information is missing; the reviewer proposes no value). The reviewer also says for each script warning whether it is valid, and for a requirement marked `risk: low` whether it really touches no topic of `risk-topics.txt`.
3. **Record.** The review goes to `reports/review/<branch>.md`, with a hash of each reviewed text. The hash covers the requirement and the requirements it depends on: when one of those changes on a branch, the approved requirement that rests on it is reviewed again.
4. **Settle.** For each finding you choose: change the wording, answer the question (through `req-write`), or keep the text with your reason (`decision: keep: <reason>`). Changed text is reviewed again; after three rounds the rest is kept with a reason or goes to the team. A warning or a finding that you accept beyond this branch goes into `accepted.md` with your reason (`what`, `where`: a requirement, `area: <area>` or `all`, `reason`, `by`, `date`); the check then leaves that warning out and the reviewer does not raise that finding again. A row never silences an error.
5. **Close and approve.** When every node is answered and every finding is settled, Claude asks whether to close the tree, then which requirements you approve and for which release. It writes `status: approved` and `release:` only for the ones you name. When the request came from another person than the tree's author, it asks whether that person read the finished statements and records `confirmed_by: <handle>`; `pr-text` shows it, or says `not confirmed`. A closed tree takes no edit. Until one of its requirements is in a baseline tag you can have it opened again (its approved requirements go back to `draft` until the next review); after the baseline a change is a new requirement with `supersedes:`.

The PR check fails on an approved requirement without a review of its current text, or with a finding that has no decision.

In a repo with `lang: tr` the reviewer quotes and suggests in Turkish, and reads `skills/req-write/writing-tr.md` before it writes a `suggest:`, so that a suggested sentence passes the same check as the author's.

### req-gaps

Reads the requirements of an area, a release or the whole repo and lists what they imply but nobody wrote: a record that is created and never removed, a normal flow without its failure case, an action without a rule for who may do it. Each candidate quotes the requirement that implies it. You pick; the picked candidates become inbox items for `req-write`. It writes no requirement and proposes no value.

### req-compare

Compares the requirements changed on your branch with the base and with other people's unmerged branches. It reads the fetched remote branches, so it works on any Git host and needs no pull-request API. The script narrows the candidates (`candidates`: the same screen, a dependency, a glossary term, a value of the criteria such as `30 days` or a quoted text, several shared words, then the same area) to the closest 15 for each requirement and says how many it left out, a read-only reviewer agent compares them, and the skill writes `reports/<branch>.md` with findings of five kinds: `duplicate`, `overlap`, `conflict`, `dependency`, `term`. Each finding quotes both requirements and gets a `light` or `full` path from the script. A requirement that exists only on another branch is named in `elsewhere:`, and its author is named in the summary. On a re-run `keep-decisions` copies an earlier decision to the same finding when no text it names changed since; the skill never fills in a new one. The PR check fails while the report is missing or stale. A branch that changes only `status`, `release` or `review_by` (an approval, a `done`) needs no report.

### req-decide

Helps people settle each finding. In mode solo, and in a team of two that prefers it, a full finding is settled with a one-file decision record in place of a vote; in mode solo the skill also records your approval of the pull request as its last step. For a light finding the PR author picks `merge`, `cancel`, `depend` or `accepted-difference`; Claude explains the consequences but does not choose. A `conflict` takes only `merge`, `cancel` or a vote: two requirements that cannot both be satisfied may not both stay. For a full finding Claude writes `options.md` with facts only, runs `tally --start` to assign a facilitator, and explains the vote file each person writes for themselves (grades 0–5; an objection needs consequence, evidence and an alternative). The script closes the round with Majority Judgment and writes `result.md`. A disagreement on a team question runs the same vote among that question's audience. Claude never votes or grades for anyone. When everything is decided it prints the pull-request description (`pr-text`).

### req-compile

Compiles every approved requirement of one release into `releases/<release>.md`, in dependency order, with size, screen, criteria, an Out of scope section, the assumptions the release rests on, decisions, items to revisit and changes. It never approves anything: approval happens in `req-check`. Before the compile it asks what happens with the requirements that an earlier release did not deliver: the work goes on there, or `carry` moves them into this release ("Releases over time"). It refuses uncommitted requirement, refine or decision files, so the output is the same on every machine. It shows the diff against the previous release, and after the merge offers to tag `origin/main` as `req/<release>` locally. Pushing the tag is your call.

### req-implement

Lets Claude Code build a release in the code repo, one requirement at a time in release order:

1. Read the release file and the code repo's own rules (`AGENTS.md`, `CLAUDE.md`).
2. Write the tests for each automated criterion first, each marked `REQ-<id>#AC<n>`, and see them fail.
3. Write only the code the statement and criteria ask for, with their exact values, and respect Out of scope.
4. Run the tests and `sh tools/req.sh trace --release <X> --id <ID>` (with `--code <path>` when the requirements live in a separate repo).
5. Keep the log `reports/implement/<X>.md` in the requirements repo: the commit the work started at, one line per requirement, each stop report and each existing test it changed. `req-verify` reads it in a later session. For a release of more than five requirements it writes a plan first, `reports/plan/<X>.md`, and shows it to you.

It stops instead of guessing: a missing value, a conflict with another requirement or with existing behaviour the release does not change, an assumption that the code shows to be false, a dependency not built yet, or a test suite that cannot run. Each stop comes back as a new request for `req-write`. It never edits requirement files. It can resume a release across sessions.

### req-verify

Checks the built code against the release. It runs the tests and `trace`, then opens every marked test and the code behind it: a marker alone is not evidence. A test must check its criterion with the exact values at the stated layer and pass; skipped, expected-failure or `todo` tests do not count. Each requirement is classed:

- **aligned** — the statement holds in the code and every automated criterion has a passing test;
- **drift** — the code differs from the requirement; you choose whether the code is fixed (`req-implement`) or the requirement changes (`req-write` with `supersedes:`);
- **gap** — not built, or a criterion has no test.

With `trace --results` the test results are a second witness: a marked test that was skipped or did not run shows on its line. Manual criteria are listed for a person to check, with who checked each one, when and with which result, and each assumption of the release is reported as confirmed, contradicted or not shown. The report goes to `reports/verify/<release>.md` in the requirements repo, also when the code lives in another repo; its header then names the code commit. The PR check reads the file: a requirement becomes `done` only when the report lists it under `## Aligned`. Claude proposes `status: done` for aligned requirements and sets it only after you agree.

### Refine files

`req-write` is the single entry. It does not guess. It asks rounds of questions and records them in `refine/<slug>.md`, a question tree. Each node holds a question, its options, a recommendation, an owner and, once answered, the answer with its source: `suggestion` (an offered option), `user` (the person's own words) or `assumption` (a value the person allowed the work to go on with). A node that nobody can answer yet stays open under a named owner. This is the only place for an open point: a requirement file has no open-question list.

Parts the person cuts from scope go to the node's `out_of_scope:` list. `compile` collects them into an `## Out of scope` section of the release file. The check fails on a requirement whose refine file is missing, whose node does not list it, that rests on an assumption it does not name, or that is `approved` before its refine file is `closed`. A tree is closed in `req-check`, after the review. The format is in `skills/req-write/refine-format.md`.

A question for several people is a team node: `audience:` (handles), `policy:` (`first`, `quorum-<n>`, `all`) and `deadline:`. Each person writes their own answer line. Differing answers go to a vote among the audience. `req-check` lists who has not answered and which nodes are past their deadline.

A person who answers questions and takes no part in the team's decisions is a stakeholder: a row of `team.md` with `stakeholder` in the optional `role` column. The row needs no e-mail address. A stakeholder owns nodes and is named in `by:`. The tools leave them out of every electorate and quorum, of the facilitator's turn, of a decision record, of `decider:` and of `approve`. An answer that a teammate wrote down for another person carries `via:` with the teammate's handle, and `pr-text` lists it under `## Answers passed on`. A stakeholder who writes their own answer line in the repo can be in the `audience:` of a team node.

### Requirement fields

| Field | Meaning |
|---|---|
| `status` | `draft` until the author approves it in `req-check`; `approved` needs `release:`, a closed tree and a recorded review; `done` is set by `req-verify` with your agreement and needs the verify report that lists it under `## Aligned`. `in-progress` is optional: no skill sets it. Work starts only on an approved requirement, and a requirement in work or in a baseline does not go back to `draft`. |
| `size` | `XS`, `S`, `M`, `L` or `XL`. `approved` and later need `XS` or `S`. Larger work is split by more questions. |
| `risk` | Optional: `low`, `normal` or `high`; empty means `normal`. `low` only when no topic of `risk-topics.txt` is touched; the small-change lane asks for it. |
| `priority` | Optional: `must`, `should` or `could`. The team's order of importance. It gates nothing, and a change of it does not make a review stale. |
| `stakeholder` | Optional: the handle in `team.md` of the person the requirement is for. A change of it does not make a review stale. |
| `parent` | Optional: the ID of the requirement that this one details. It is not a dependency: nothing is built in its order. The check refuses a parent that does not exist and a cycle, and warns when the parent is cancelled or superseded. `impact` names the parent and the details of a requirement. |
| `refine` | `RF-<slug>#N<k>`: the leaf node this requirement came from. |
| `screen` | Optional: `<menu>/<screen>#<section>`, for example `checkout/payment#methods`. |
| `review_by` | The release that revisits the requirement: after a vote that kept an objection, or when it has assumptions. |
| `carried_from` | Optional: the releases the requirement left without being delivered, the earliest first. `req.sh carry` writes it. |
| Rationale | Why the requirement exists, from the person's answers. |
| Criteria | `- [AC<n>] Given ..., when ..., then ... (test: unit\|integration\|e2e\|manual)`, numbered from 1. In a Turkish repo the three parts are written in Turkish, without the words `Given`, `when`, `then`. |
| Assumptions | One line per assumption the requirement rests on. |

### What the script warns about

Warnings do not block. The reviewer judges each one in `req-check`.

- a vague word from `smells-<lang>.txt`, or an absolute term from `absolutes-<lang>.txt` ("always", "never", "instantly");
- a statement over 30 words, with more than one sentence, without an EARS form, or with more than one obligation;
- a `type: quality` requirement without a number;
- a template placeholder left in the text (`<...>` or `...`);
- an empty Rationale on a draft;
- with `check --base`: a comparison report whose `open_work:` is `not checked`, because it compared with no other branch;
- a `parent:` that names a cancelled or superseded requirement;
- in Turkish, a statement that starts with "Ne zaman" (`skills/req-write/writing-tr.md` lists the forms to use).

In Turkish a word of the two lists is also found with a common ending: `hızlıdır`, `uygunsa`, `verimliyken`, `kolayca`. The lists hold the bare words. A forbidden glossary term is matched as it is written. The obligation of a Turkish statement is a verb in `-meli` / `-malı` at the end of its clause, with or without `-dir` (`göstermelidir`, `vermelidirler`); a noun that ends the same way (`temeli`) is not one. `tests/samples/tr-probes.txt` holds the sentences these rules are measured on: 53 sentences with 31 expected words, none missed and none reported that was not expected, in this version.

### Language

`lang:` in `req.config` (`en` or `tr`) is the language of the requirement text: titles, statements, rationale, criteria, questions and answers. Every skill and both reviewers read it. Keys, section headings, IDs and file names stay as the kit writes them, in ASCII letters (`REQ-odeme-iade-suresi`). A quote keeps the language of its source. For Turkish, `skills/req-write/writing-tr.md` gives the sentence forms, the criterion form, how amounts and dates are written (`"1.500,00 TL"` in double quotes, because a comma separates the values of a list) and the ASCII spelling of IDs. `tests/samples/iade` is a finished Turkish repo: meeting notes as the source, two answers of a stakeholder, an amount with a comma.

## How it protects the flow

| Protection | File | Effect |
|---|---|---|
| Rules | `AGENTS.md`, `CLAUDE.md` | The team and AI learn the rules here. Following them is not guaranteed. |
| Immediate warning | `.claude/settings.json` | Claude Code runs the check after every edit of a file under the requirements root; an edit elsewhere in a code repo is not checked. A check that cannot run (a missing file, tools that do not load) blocks like an error does. It blocks edits to the kit's own files only (`tools/req.*`, `tools/reqlib/**`, `.github/workflows/requirements.yml`, `.github/CODEOWNERS`, `.githooks/**`, `.claude/settings.json`) to generated files (`result.md`, `summary-*.md`, `releases/**`, `reports/approval/**`) and to the three files that say who decides (`team.md`, `req.config`, the `facilitator.md` of a vote), so the rest of a code repo stays editable. |
| Commit guard | `.claude/settings.json` (`PreToolUse`), `tools/reqlib/guard.py` | Before Claude Code runs a shell command, the guard reads it word by word, as a shell does, and blocks one that skips the Git hooks: `--no-verify` on `commit`, `merge`, `push`, `pull`, `am` or `rebase`, `-n` on `commit` or `am`, `git -c core.hooksPath=...`, and a `git config core.hooksPath` that points away from `.githooks`. A command that only holds the word passes (`grep -r "--no-verify" docs/`, a commit message). It guards against a shortcut of the agent; it is not a wall. A script, an alias or a variable can hide the option, and a person at a terminal is not asked. The merge block is the gate that cannot be skipped. |
| Commit block | `.githooks/pre-commit` | A failing check cannot be committed. The hook checks the files as they are in the index (`check --staged`): what the commit will hold, not what the working tree holds. It can be skipped with `--no-verify`. Unmarked inbox items only warn here, so raw intake can be committed. |
| Merge block | `sh tools/req.sh check --base origin/<target>` in the pipeline; on GitHub `.github/workflows/requirements.yml` and `.github/CODEOWNERS` | A PR cannot be merged with a failing check, an approved requirement without a review of its current text, a review finding without a decision, a stale comparison report, an undecided finding, a `conflict` settled with `depend` or `accepted-difference`, or a `result.md` that does not match the committed votes. On GitHub the team owns the requirements root (`*` in a dedicated repo, `/<req-root>/` in a code repo) and the kit's files, so one teammate's approval merges them; other code keeps its own owners. |
| The judge | `.github/workflows/requirements.yml`, `check --base` | A pull request does not change its own judge. On GitHub the workflow unpacks `tools/` of the base branch and runs that copy on the files of the pull request. The check refuses a branch that changes the kit's files together with requirement data (`inbox/`, `refine/`, `reqs/`, `reports/`, `decisions/`, `releases/`), and warns on a branch that changes the kit's files alone. The mode, the team and the electorate of a vote are read from the base branch too. The first branch that brings the kit into a repo is exempt: its base has nothing to judge with. |
| Line endings | `.gitattributes` | LF only for the kit's scripts, the hook and the Markdown under the requirements root; other files keep the repo's own rules. |

**What the records of mode solo prove.** The approval record and the decision record say that the author approved and decided. The check proves that the record is there, complete, committed and written for the current text. It does not prove that a person read anything: an agent can run `approve`. `AGENTS.md` forbids that, and the kit's Claude Code settings refuse an edit of `reports/approval/`. Mode solo trades the second person for a record; when a second person exists, use mode team.

**What the reports prove.** `reports/review/<branch>.md`, `reports/<branch>.md`, `reports/verify/<release>.md` and `reports/implement/<release>.md` are files in the pull request. The check proves that they exist, that they fit the current text (the hashes) and that every finding has a decision. It does not prove that a reviewer ran, that it was independent, that it read the other branches or that the tests passed: a person or an agent can write such a file by hand. A vote file counts for the e-mail of its commit; `vote_identity:` in `req.config` says how strictly that is read (see the table below). So read the reports as a record for the teammate who approves the pull request. That approval is the gate.

### What each gate proves

Read this table before you rely on a gate. "Mode" says where the gate applies.

| Gate | What a passing check proves | What it does not prove | Mode |
|---|---|---|---|
| Script check (`check`) | Format, links, sizes, word lists, closed trees, a frozen baseline. | That a requirement is right, or wanted. | both |
| Review | This branch's report lists the current text of every approved requirement (hash), names the reviewer and the round, and every finding is fixed or kept with a sentence of the author. A second file cannot drop a finding. | That a reviewer ran, or that it was independent. The header says `inline` when the writing session reviewed, and `pr-text` shows it; a person or an agent can write any header. | both |
| Comparison | The report fits the base and the branch (two hashes), and every finding has a decision that its kind and its path allow. | That every pair was read, or that other branches were (`open_work: not checked` is shown). Recall on conflicts of three or more requirements is weak. | both |
| Vote | `result.md` is what the committed vote files give under the rules: electorate from `team.md` of the base, quorum, deadline, support for the winner. A result that the base holds is taken as it is. | `vote_identity: email` (default): that the voter made the commit. `git commit --author` sets any author e-mail. `committer` closes that for one person who commits for others; a person who also sets the committer name in their Git config passes. `signed` needs a signature that Git verifies, and keys that the team manages. | team of 3 or more |
| Decision record | The file is complete, committed, and committed by the people it names: in a team of two by each of the two, after a vote without a winner by its facilitator (or the `decider:`). | That a person decided. An agent can write the file; `AGENTS.md` forbids it. In mode solo the commit is not checked against a person. | solo, a team of two, after a vote without a winner |
| Approval record | The record exists for the current text and was written while the rest of the check passed. | That the author read anything. | solo |
| Teammate approval | Nothing: the Git host holds this gate (one approval, and "Require review from Code Owners" for the kit's files). | The kit cannot see whether the rule is turned on. `install.sh` names it under "Remaining steps". | team |
| Baseline | A tagged release file is the file of its tag, and a requirement of the latest baseline changed only in `status` and `review_by`, or was carried over to a later release with the release it left on record. No requirement was approved for, or moved into, a release that has its tag. | Anything, in a clone that has no tags. `check` warns when a release has a file and no tag after the flow moved on. | both |
| Commit hook | The staged files pass the check. | That the hook ran: `--no-verify` skips it. The commit guard stops the agent, not a person. | both |
| The judge | The check that ran is the one of the base branch (GitHub workflow of this kit), and the branch does not mix kit files with requirement data. | That a change of the kit is good. A person compares it with the kit's release; CODEOWNERS asks the owners. On another host the pipeline must unpack the base's tools itself ("Other Git hosts"). | both |
| Trace and verify | Every automated criterion has a marker in the code repo; with `--results`, its marked test ran and passed in the results given. A `done` requirement is listed as aligned in the verify report, and each of its manual criteria has a line that names who checked it, when, and `pass`. | That the marked test checks the criterion: `req-verify` reads the tests. That the result files are of this commit, or that the named person checked anything: the record is a line in a file. A marker that only a file-wide match ties to a result is covered by the other tests of that file. | both |
| Accepted warnings | Each row of `accepted.md` names what, where, a reason, a person of `team.md` and a date; only warnings are left out, never an error. | That the reason is good. The file goes through the pull request like any other; `where: all` is as wide as it reads. | both |
| Source document | An inbox item that names a document under `inbox/docs/` quotes words that stand in that file, at the line it names or in the ten lines after it. | That the file is the document the person was given, or that every request in it became an item. A page of a PDF (`#p<n>`) is not read. | both |
| Stakeholder | A person with `role: stakeholder` is in no electorate, quorum, decision record or approval, and `via:` names a teammate who is not the person in `by:`. | That the person named in `by:` gave the answer: the teammate in `via:` wrote it. | both |
| Request confirmed | `confirmed_by:` names a person of `team.md`. | That this person read the statements. It is shown in `pr-text` and gates nothing. | both |

## Files in the repo

```text
<req-root>/
├─ inbox/        # raw input, copied verbatim; inbox/docs/ keeps a document as it was given
├─ refine/       # one question tree per item: RF-<slug>
├─ reqs/<area>/  # one requirement per file
├─ reports/      # comparison reports <branch>.md; review reports in reports/review/<branch>.md;
│                # verify reports in reports/verify/<release>.md; the log and the optional plan of
│                # req-implement in reports/implement/ and reports/plan/; in mode solo approval records in
│                # reports/approval/<branch>.md. In <branch> a "/" is written as "~"
├─ decisions/    # CONFLICT-<slug>/ folders for votes; DECISION-<slug>.md decision records
├─ releases/     # compiled <release>.md (generated)
├─ templates/, team.md, glossary.md, req.config, smells-*.txt, absolutes-*.txt, risk-topics.txt
├─ accepted.md   # optional: warnings and findings a person accepted beyond one branch
├─ GUIDE.md      # a guide for the people of the team, in the language of req.config
tools/, .githooks/, .github/, .claude/   # at the repo root
```

Commands (run from the repo root, with `sh tools/req.sh` in front):

| Command | Prints |
|---|---|
| `check [--base <ref>]` | Errors and warnings. With `--base` also the PR gates: review, comparison report, decisions, votes. |
| `check --staged` | The same check on the files as they are in the index. The commit hook runs it. |
| `status [--base <ref>] [--as <handle>]` | Unmarked inbox items, open trees and their owners, where the answers came from (own words, a suggestion, an assumption; how often the recommended option was taken), this branch's review and comparison state, in mode solo the approval, open votes, releases, and the next step. The `Next:` line is written for one person: `--as`, or the member of `team.md` whose e-mail is this clone's Git e-mail. An open node or a vote that waits for someone else gives `nothing is waiting for you`, with the names. |
| `summary [--remote --base <ref>] [--max-age <days>]` | One line per requirement; with `--remote` also the requirements on other unmerged branches. A branch whose files are the same on the base (a squash merge leaves such a branch) is not listed; `--max-age`, or `remote_max_age: <days>` in `req.config`, leaves out branches without a commit in that time. |
| `candidates --base <ref> [--remote] [--limit <n>]` | For each changed requirement, the requirements worth comparing with it, the closest first, and why: at most 15 (`--limit`), with a last line that says how many were left out. A requirement that another branch wrote with the same ID is listed first. |
| `keep-decisions` | After `req-compare` wrote this branch's report again: copies the decision of the committed report to the same finding, when no text the finding names changed since and the other branch did not move. A decided finding that the new report no longer has, because its `merge` or `cancel` was carried out, stays as one line under `## Settled`. Prints what it kept and what it did not, with the reason. |
| `impact <ID> [--code <dir>]` | What a change of one requirement touches: dependents, the same screen, marked tests, light or full path, and whether the requirement is in a baseline (`baseline:` line). |
| `review-hash --base <ref>` or `review-hash <ID...>` | The requirements to review and the hash of their text, which covers the requirements they depend on. With `--base` also an approved requirement that depends on one whose text changed on this branch. |
| `compare-hash --base <ref>` | The two hashes of the comparison report. |
| `path [--kind <kind>] <ID...>` | `light` or `full` for a finding of that kind. Without `--kind`: the answer for a conflict. |
| `pr-text --base <ref>` | A pull-request description from the branch's files: requirements, the source documents, cuts, assumptions, the values taken from suggestions, the answers a teammate passed on, kept review findings, comparison decisions. |
| `questions [--owner <handle>]` | The open questions as Markdown to send to the people they wait for: each with its tree, its options and an empty `Answer:` line. Writes nothing and sends nothing. |
| `history <ID>` | The chain of `supersedes:` that the requirement stands in, the oldest first, with what changed in the title and in each section at every step. |
| `export [--release <X>] [--status <status>]` | The requirements as JSON: every field, the sections, the criteria with their layers and the path of each file. For a tracker, a report or a spreadsheet. Writes nothing. |
| `metrics [--json] [--today <date>]` | The days each open node has been open, the days from the first commit of a requirement to `done`, and where the answers came from. Read from the Git history; a figure for the team, not a gate. |
| `check --json`, `status --json`, `trace --json` | The same facts as JSON on stdout, with the same exit code. For a pipeline or a dashboard. Not for the hook: `--json` with `--hook` is refused. |
| `approve --base <ref> --by <handle>` | Mode solo only. Writes the author's approval record for this branch, when the rest of the PR check passes. |
| `tally <CONFLICT> --start\|--status\|--close` | Runs a vote: `--start` names the facilitator and the deadline, `--status` shows who voted, `--close` writes the summary of round 1 or the result. |
| `guard --command '<command line>'` | Says whether a shell command skips the Git hooks (exit 1 when it does). `guard --hook` is the Claude Code hook: it reads the tool call from stdin and blocks with exit 2. |
| `compile --release <X>` | Runs the check, then writes the release file. A release that has its tag `req/<X>` is not rewritten (`--stdout` prints what it would be; `--force` rewrites it). |
| `compile --current` | Prints every requirement in force (`approved`, `in-progress`, `done`), whatever its release. Writes nothing. |
| `carry --to <X> <ID...>` | Carries requirements that their release did not deliver over to the later release `<X>`: sets `release:` and records the old one in `carried_from:`. Names each requirement that depends on a carried one and stays behind. |
| `compile --check [--release <X>]` | Writes nothing. Verifies the release files: a tagged one is the file of its tag, an untagged one is what `compile` writes now. For CI. |
| `trace --release <X> [--code <dir>] [--id <REQ-id>] [--results <path...>]` | Finds the `<ID>#AC<n>` markers in the code repo; exits 1 while an automated criterion has no marker. With `--results` (JUnit XML files or folders) a criterion counts only when its marked test ran and passed. `trace --all-done` reads every requirement with `status: done` in place of one release. Documents (`.md`, `.rst`, `.adoc`) and binary files are not searched. A marker that points at no criterion gets an `orphan:` line. |
| `--version`, `version --need <X.Y.Z>` | The version of the installed tools; with `--need`, stops unless they are at least that version. |

Exit codes:

| Code | Meaning | Output |
|---|---|---|
| 0 | Nothing stands in the way. | stdout |
| 1 | The command ran and the answer is no: `check` found errors, `trace` found a criterion without a test, a release cannot be compiled, a vote has errors. | stdout |
| 2 | `check --hook` and `guard --hook` only: the edit or the command is blocked. | stderr |
| 3 | The command could not run: a wrong argument, git failed, a file cannot be read, uncommitted changes. | stderr |

In Windows PowerShell, `python tools/req.py <command>` (or `py -3 tools/req.py <command>`) runs the same commands without `sh`.

## Other Git hosts

The flow does not depend on a Git host. The skills and scripts use only Git: `req-compare` reads the fetched branches of the remote, not pull requests, and `check --base` is one command for any pipeline. Only two installed files are specific to GitHub: `.github/workflows/requirements.yml` and `.github/CODEOWNERS`. With `install.sh --host other` they are not copied.

On another host (Bitbucket, GitLab, Gitea, Azure DevOps, a plain Git server) set up three things yourself:

1. **The check on every pull request.** Run this in your pipeline and let a non-zero exit code fail the build:

   ```sh
   sh tools/req.sh check --base origin/<target branch>
   ```

   The build needs Python 3.8 or later, the full history (no shallow clone), the tags and the target branch as `origin/<target branch>`. Pass a branch name to the command through an environment variable of the pipeline, not by pasting it into the script text. To keep release files from changing after their tag, also run `sh tools/req.sh compile --check`.

   To let the base branch judge, as the GitHub workflow of this kit does, unpack its tools and point them at the checkout. `REQ_REPO` names the repo to check when the tools are not the ones in its `tools/` folder:

   ```sh
   mkdir -p "$TMPDIR/base-kit"
   git archive "origin/<target branch>" tools | tar -x -C "$TMPDIR/base-kit"
   REQ_REPO="$PWD" sh "$TMPDIR/base-kit/tools/req.sh" check --base "origin/<target branch>"
   ```

   Without this step a pull request that changes `tools/` is checked by its own copy.
2. **The branch name.** The reports are named after the branch (`reports/<branch>.md`, with `/` written as `~`). A pipeline often checks out a commit without a branch. The script then reads the name from `REQ_BRANCH`, `GITHUB_HEAD_REF`, `BITBUCKET_BRANCH`, `CI_MERGE_REQUEST_SOURCE_BRANCH_NAME` or `CHANGE_BRANCH`, in this order. If your pipeline uses another variable, set `REQ_BRANCH` to the source branch.
3. **The merge rule.** In the host's branch settings, block the merge while that build fails and require one approval from a teammate (in mode solo: the check alone, no approval by another person). Where the host can require reviewers by path, use it for the requirements root and for `tools/`.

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

A repo installed with 2.0 also needs `absolutes-*.txt` and the new text of `templates/requirement.md` from `template/`; then follow "Update an installed repo".

Version 2.0 changed the requirement format of 1.x. There is no upgrade mode from 1.x; install fresh in a new repo.

## Update an installed repo

`install.sh` never overwrites, so an installed repo keeps the files of the kit version it was installed with. `sh tools/req.sh --version` prints the version of the installed tools; 2.2.0 and older do not know the option. `CHANGELOG.md` lists what each version changes and which installed files it touches.

1. **The tools.** Run `sh install.sh /path/to/repo --upgrade` from the new kit. It puts the kit's `tools/req.py`, `tools/req.sh` and `tools/reqlib/` in place of the installed ones and keeps the requirements root they carry. It removes a module that the new kit no longer has, refreshes the skills in `.agents/skills/` when the repo has them, and adds the files that are new in the kit. It refuses while `tools/` has uncommitted changes. By hand, the same is: delete the three and run `install.sh` again with the same `--req-root`; replace all three together, because a `tools/` folder mixed from two versions refuses to run.
2. **The other kit files.** `--upgrade` lists the ones that differ from the kit under "Differ from this kit"; a file that the team changed is listed too. The script leaves `.githooks/pre-commit`, `.claude/settings.json`, `.github/workflows/requirements.yml` and `AGENTS.md` alone because they exist. When `CHANGELOG.md` names one of them, compare your file with the one in `template/` and take over the change.
3. **Check and merge.** Run `sh tools/req.sh check`, commit, and merge through a pull request of its own: the check refuses a branch that changes the kit's files together with requirement data. That pull request is still judged by the old tools of the base branch; the new tools judge from the next pull request on.

Claude Code cannot edit these kit files; that is intended. Make the change by hand.

Each skill checks the version of the tools before its first step. When the repo's `tools/` are older than the skill needs, it stops and names this section.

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
| `--mode team\|solo` | `team` (default): a teammate approves each pull request and conflicts go to a vote. `solo`: one person works alone; the approval and the decisions are the author's own records. Written to `req.config`; change the line there to switch later. |
| `--agents-skills` | Also copies the `req-*` skills and the two reviewers to `.agents/skills/` in the repo, for teammates who use other agent tools. Existing files are kept. |
| `--upgrade` | For a repo that has the kit: replaces the tools, refreshes copied skills, adds new files and names the kit files that differ. See "Update an installed repo". |

Use `--agents-skills` for teammates who work with other agent tools. Claude Code's skills documentation lists `.claude/skills/`, `~/.claude/skills/` and plugin `skills/` folders as skill locations and does not list `.agents/skills/`, so Claude Code does not read the copies. Passing the flag costs Claude Code and plugin users nothing. The script never overwrites, so the copies go stale after a kit update: delete `.agents/skills/req-*` and run the script again to refresh them. Skills that dispatch a reviewer do the review inline when the tool has no subagent support; for the quality review, use a fresh session then, so that the reviewer is not the author.

The script never overwrites an existing file, and it does not commit or push. Its "Remaining steps" output lists what to do by hand. Then fill in `team.md`, commit, and add a merge rule that requires the requirements check.

## Decision rules

- **Review findings:** Each finding of `reports/review/<branch>.md` ends when the text changes and is reviewed again, or when the author writes `decision: keep: <reason>`. Nobody else writes it, and no agent writes it on its own. A change of `status`, `release` or `review_by` alone does not make a review stale.
- **Which path:** `sh tools/req.sh path --kind <kind> <ID...>`. A `dependency` or a `term` finding is always `light`: a missing `depends_on` line or a second name for one thing changes no released behaviour, so its author settles it. A `duplicate`, an `overlap` or a `conflict` is `full` if a requirement it names is released in the latest baseline tag `req/<X>` (not draft, `release` X or earlier), is `in-progress` or `done`, has dependents or has `risk: high`. Otherwise it is `light`.
- **Light path:** The PR author writes `decision:` as `merge`, `cancel`, `depend` or `accepted-difference`. A `conflict` takes only `merge` or `cancel`; to keep both requirements, rewrite them so that a condition separates them and compare again. The team's lazy-consensus window (72 hours for objections) is a team rule that CI does not enforce. Any teammate can move the finding to the full path: write its `options.md`, then set `decision: vote: CONFLICT-<slug>`.
- **Full path:** The agent writes `decisions/CONFLICT-<slug>/options.md` with facts and no scores. `tally --start` assigns a facilitator: the next handle in `team.md` after the previous conflict's facilitator, skipping authors of the involved requirements. Each person writes only their own vote file on the PR's branch. The electorate is `team.md` of the base branch, or the audience of the node for a team-node vote. `tally --start` writes it into `facilitator.md`, and the check works it out again: a shortened list fails. When `team.md` changes on the base while a vote is open, the vote starts again in a new folder.
- **Decision record:** In mode solo a full-path finding takes `decision: record: DECISION-<slug>` in place of a vote: one file with the context, the options, the chosen one, the reason and `decided_by:`. A team of two may use it too; then both handles are in `decided_by:` and each of the two commits the file once with their `team.md` email. A team of three or more votes; its one use of a record is after a vote without a winner (below). A record keeps no objection and sets no `review_by`.
- **Approval in mode solo:** A branch that approves a requirement (new, with new text, or approved on this branch) needs `reports/approval/<branch>.md`. `req.sh approve` writes it only when the rest of the PR check passes. A change of `status`, `release` or `review_by` alone does not make it stale; a step from `approved` to `done` needs none.
- **Grades:** 5 full support, 4 support, 3 can accept, 2 concern (needs `reason:`), 1 objection (needs `consequence:`, `evidence:`, `alternative:`), 0 abstain. An incomplete objection counts as 2.
- **Closing a round:** `tally --start` writes a deadline: five business days later, or `vote_days:` of `req.config`. Until the deadline a round needs two thirds of the electorate; the facilitator runs `tally --close` after quorum and two business days, or as soon as everyone has voted. After the deadline the round closes with the votes it has. With at least half of the electorate, and at least two votes, the result stands and `result.md` says `quorum: reduced`. With fewer the result is `no-quorum`. Before closing, the facilitator records rejected objections in `facilitator.md` as `rejected: [<handle>:<option>]`; when round 1 opens round 2, the script freezes round 1's list as `rejected_r1:`. The PR check recomputes `result.md` from the committed votes; a hand-written or edited result fails. Non-voters are left out, not counted as 3.
- **Winner:** Majority Judgment: the highest median grade wins (lower median for an even count; ties are broken by removing one median grade from each tied option and repeating). Abstentions are not counted. An option wins only with support: most voters graded it, and its median is 3 (can accept) or more. In round 1, options with a valid objection are out. If no option is left, or none has support, round 2 opens and objections no longer block. A round 2 without a supported option ends `undecided`.
- **A vote without a winner** (`no-quorum`, `undecided`) does not hold its pull request for ever. One person decides: the facilitator of that vote, or the handle on the `decider:` line of `req.config`. They write a decision record with `after: CONFLICT-<slug>` and their handle alone in `decided_by:`, and commit it with their `team.md` email; the finding gets `decision: record: DECISION-<slug>`. The other way out is a new vote in a new folder with other options.
- **Who a vote file belongs to:** `vote_identity:` in `req.config`. `email` (default): the author e-mail of the last commit of the file is an address of the voter in `team.md` (`email`, or the optional `aliases` column, for example a host's noreply address). `committer`: the committer e-mail too, so nobody commits another person's vote with `git commit --author`. `signed`: also a signature that Git verifies. One address belongs to one handle; the check fails on a shared one.
- **A tie that cannot be broken** gives `result: tied`. The facilitator starts a new conflict folder (for example `CONFLICT-<slug>-2`) with a merged option and points the finding's decision to it.
- **Objections that were kept** are recorded in `result.md`, which names the winning requirements in `review_required:`. The author of each sets `review_by:` to the release that reads it again; `req-decide` asks for it. The usual answer is the next release: the first name after the requirement's own `release:`. The check fails until the field is set, and the requirement appears in that release's "Revisit" section.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `sh` is not recognized | You are in PowerShell. Open Git Bash, or run `python tools/req.py <command>`. |
| `the requirements tools cannot be loaded` | `tools/req.py` and `tools/reqlib/` come from two kit versions, or a file is missing. Replace `tools/req.py`, `tools/req.sh` and `tools/reqlib/` together; see "Update an installed repo". |
| `the tools in tools/ are version ...; this step needs ...` | The plugin is newer than the tools of this repo. See "Update an installed repo". |
| `unknown key '...'` | The frontmatter has a key that the template does not have, often a typing error such as `dependson:`. Correct or remove it. |
| `section '## ...' is there twice` | Keep one of the two sections. |
| `release ... is tagged (req/...)` | `compile` does not rewrite the file of a tagged release. A change goes into a new release; `--stdout` shows what the file would be now. |
| `not what compile writes now` (`compile --check`) | A requirement of an untagged release changed after its file was compiled. Run `compile --release <X>` again and commit the file. If the release is tagged, the tag is missing in this clone: fetch the tags or push the tag. |
| `orphan: <ID>#AC<n>: ...` in `trace` | A marker names a criterion or a requirement that does not exist, usually a typing error. Correct the marker. |
| Python not found | Install Python 3.8 or later. `tools/req.sh` tries `python3`, `python` and `py -3`. On Windows the `python3` Store stub does not work; install Python from python.org. |
| `status approved needs a review` | No review report lists the requirement. Run `req-check`; it writes `reports/review/<branch>.md`. |
| `review of ... is stale` | The requirement's text changed after the review. Run `req-check` again; it reviews only the changed ones. |
| `... has no decision; fix the text and review again, or write 'decision: keep: <reason>'` | A review finding is open. Fix the text through `req-check`, or let the author keep it with a reason. |
| `rests on an assumption ...; list it under '## Assumptions'` | The requirement's node, or a node above it, has `source: assumption`. Name the assumption in the requirement. |
| `status ... with assumptions requires review_by` | Set `review_by:` to the release that revisits the assumption. The author names it. |
| `kept objections; set review_by on ...` | A vote closed with an objection against the winner. The author of the named requirement sets `review_by:` to the release that reads it again; `req-decide` asks for it. |
| `status done needs a record of each manual check` | The requirement has a `(test: manual)` criterion. A person checks it; `req-verify` then ends its line under `## Manual checks` with `· checked: <handle> <YYYY-MM-DD> pass`. |
| `release changed from ... on a baselined requirement. A carry-over records the release it leaves` | `release:` was edited by hand. Undo it and run `sh tools/req.sh carry --to <X> <ID>`. |
| `release <X> has its tag req/<X>: a tagged release takes no more requirements` | Name a later release; for a fix between two releases, a name such as `<X>.1`. |
| `only a requirement that is approved or in-progress is carried over` | The requirement is `done` (or cancelled). A change of delivered work is a new requirement with `supersedes:`. |
| `review of <B> is stale: <A>, which it depends on, changed on this branch` | Run `req-check`; it reviews B against the new text of A. |
| `<ID>#AC<n>: ... · no result: the marked test is not in the test results` (`trace --results`) | The test did not run, or its result carries another name. Put the marker into the test name, or give the result file of the run that holds the test. |
| `accepted.md: row <n>: ...` | A row of `accepted.md` is incomplete: `what` (the start of the warning), `where` (an ID, `area: <area>` or `all`), a reason, a handle of `team.md` and a date. |
| `status done needs a verify record` | `reports/verify/<release>.md` is missing, or it does not list the requirement under `## Aligned`. Run `req-verify` and commit its report in the same pull request. |
| `status ..., but the requirement is ... on the base` | `in-progress` and `done` need a requirement that is approved on the base. Approve it through `req-check` and merge that first. |
| `it does not go back to draft` | The requirement is in work or in a baseline. Write a change with `supersedes:` through `req-write`, or set `cancelled`. |
| `status approved needs RF-... to be closed` | The tree was opened again, or never closed. Set the requirement to `draft` while the tree is open; `req-check` closes the tree and records the approval again. |
| `refine file linked from a baselined requirement changed` | A tree is opened again only before the baseline. Undo the edit; the new work goes through `req-write` as a change. |
| `open_work is 'not checked'` (warning) | The comparison did not read other people's branches. Run `git fetch origin`, then `req-compare` again. |
| `mode solo: this branch approves ... and has no approval record` | Expected in mode solo until the last step of `req-decide`: read `pr-text`, then `sh tools/req.sh approve --base <base> --by <handle>` and commit the file. |
| `the approval of ... is stale` | The text changed after you approved it. Have it reviewed and compared again, then run `approve` again. |
| `approve is for mode: solo` | The repo is in mode team: a teammate approves the pull request. One person alone sets `mode: solo` in `req.config`. |
| `a decision record is for mode solo or a team of two` | A team of three or more settles a full-path finding with a vote: `req-decide`. |
| `no commit of this file carries the team.md email of ...` | In a team of two each person commits the decision record once. The second person adds a line under `## Result` and commits. |
| `lane: small takes ...` | The tree is in the small-change lane and its requirement is larger than `XS`, is not `risk: low`, or is not alone. Delete `lane: small` from the refine file and let `req-write` ask the scope question. |
| `mode '...' must be team or solo` | Correct the `mode:` line in `req.config`. |
| `a conflict cannot be settled with '...'` | Use `merge`, `cancel` or a vote, or rewrite the two requirements so that a condition separates them. |
| The report is stale | A requirement file changed after the report was written. Run `req-compare` again. |
| Base ref missing | Run `git fetch origin`, or give the right ref with `--base`. In CI the checkout needs full history (`fetch-depth: 0` on GitHub). |
| `comparison report missing` in CI although the file is there | The pipeline could not tell the branch name. Set `REQ_BRANCH` to the source branch; see "Other Git hosts". The file is named after the branch with `/` written as `~`. |
| A commit is blocked although the file looks right | The hook checks the index. Stage the corrected file (`git add`), then commit. |
| `... is not a Git repository` | Run `git init` in the folder. |
| `refine file ... is not closed` | A requirement is `approved` or compiled while its refine file is still open. Answer the open nodes through `req-write`, then let `req-check` review and close it. |
| `size ... is too large` | `approved` and later need size `XS` or `S`. Ask more questions in `req-write` to split the requirement. |
| `status draft cannot be in release ...` | A draft carries a `release:`. Approve it through `req-check`, or clear the field. |
| `trace: <ID>#AC<n>: missing` | No test carries that marker. Add a test with `<ID>#AC<n>` in its name or a comment next to it, or run `req-implement`. `no acceptance criteria` means the requirement has no criteria lines; add them through `req-write`. |
| A commit is blocked | Fix the error in the output. Do not use `--no-verify`. |
| `commit requirement changes first` | `compare-hash`, `check --base` and `compile` read Git, so they refuse to run while `reqs/` has uncommitted changes. `check --base` and `compile` also check `refine/`, and `compile` also checks `decisions/`. The message names the folder. Commit the changes, then run the command again. |
| A vote is rejected | The voter must be in `team.md` of the base branch, and the last commit that touches the file must carry that person's e-mail or one of their `aliases`. With `vote_identity: committer` the committer e-mail must be theirs too: each person commits their own vote. |
| `no quorum: ... After the deadline <date> the round closes with the votes it has` | Wait for the votes, or for the deadline; then `tally --close` gives a result with the reduced quorum, or `no-quorum`. |
| `CONFLICT-... ended without a winner (no-quorum)` or `(undecided)` | The facilitator of that vote writes a decision record with `after: CONFLICT-<slug>` and commits it; the finding gets `decision: record: DECISION-<slug>`. Or the team votes again in a new folder. |
| `facilitator.md: electorate is [...], but the electorate of this vote is [...]` | The line was edited, or `team.md` changed after the vote started. Restore the line; after a team change, merge that change and start the vote again in a new folder. |
| `this branch changes the kit's files (...) and requirement data` | Move the kit change to a pull request of its own and merge it first. |
| `mode is solo on this branch and team on <base>` | The check uses the mode of the base branch. Merge the change of `req.config` first; the new mode counts from the next pull request on. |
| `this report lists <ID>, but it is not the review report of this branch` | The review of a branch is recorded in `reports/review/<branch>.md` only. Run `req-check`. |
| `reviewer: '...' must be one of subagent, session, inline` or `round: '...' must be the number` | Correct the header of the review report. |
| `'decision: keep: ...' gives no reason` | The author writes their reason as a sentence after `keep:`. |
| `release <X> has no tag req/<X> in this clone` | Run `git fetch --tags`. If the release was never tagged, `req-compile` offers the tag and its push. |
| `blocked: ... skips the hooks` | The commit guard stopped a command of Claude Code. Fix what the commit hook reports and commit again. |
| `<a> and <b> share the e-mail address ...` | One address belongs to one handle in `team.md`. |
| `the quoted words of the inbox item do not stand at ...#L<n>` | The item quotes a document under `inbox/docs/`, and the words are not at that line or in the ten lines after it. Quote the document as it is written, or correct the line. The document itself is not edited. |
| `inbox item names ..., and there is no such file` | Save the document under `inbox/docs/` first; `req-write` does that before it writes an item. |
| `... is a stakeholder in team.md; a stakeholder answers questions and does not vote` (or `decide`, `approve`) | The person has `role: stakeholder`. Leave them out of the electorate, the decision record or the approval, and ask them with a node of their own. To give them a vote, clear the `role` cell through a pull request of its own. |
| `via '...' must be a member of team.md`, `via and by are both '...'` | `via:` names the teammate who wrote down another person's answer. Delete the line when the person answered themselves. |
| `parent '...' is not a requirement of this repo`, `parent cycle: ...` | `parent:` names the requirement that this one details. Correct the ID, or clear the line. |
| `role '...' of ... must be member or stakeholder` | Correct the `role` cell in `team.md`. An empty cell means member. |
| A Turkish repo shows new warnings after the update to 2.6.0 | The word lists now match a word with its ending (`hızlıdır`, `uygunsa`), and the kit's lists have five more words. Change the text, or accept the warning with a reason in `accepted.md`. |
| Claude Code cannot edit a protected file | This is expected. Make the change by hand. |

## Working on the kit

```text
requirements-flow/
├─ .claude-plugin/  # Plugin definition
├─ README.md        # This guide
├─ CHANGELOG.md     # What each version changed, and what an installed repo does about it
├─ docs/            # walkthrough.md (one request from the inbox to done), states.md, glossary.md,
│                   # guide-en.md and guide-tr.md (installed into a repo as GUIDE.md)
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

The pipeline of the kit (`../.github/workflows/test-requirements-flow.yml`) also runs three checks of the code. They need `ruff`, `mypy` and `coverage` (`python -m pip install ruff mypy coverage`); the tools of an installed repo need nothing but Python.

```sh
python -m ruff check .     # ruff.toml: names that are not used or not defined, syntax errors
python -m mypy             # mypy.ini: the type check; it lists six modules that are not checked yet
python -m coverage run -m unittest discover -s tests && python -m coverage report   # .coveragerc
```

The behaviour evals (`tests/evals/`) call a model. Run them before a release, on Linux or macOS, or start the job `evals` of the workflow by hand; `tests/evals/README.md` has the command.

Why a rule is the way it is: `../docs/requirements-flow-decisions.md`.

Increase `version` in `.claude-plugin/plugin.json` whenever the kit changes.
