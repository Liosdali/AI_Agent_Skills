# Changelog

Each entry lists what changed, what an installed repo must do, and which installed files the version touches. `install.sh` never overwrites; "Update an installed repo" in `README.md` gives the steps.

## 2.6.0

People outside the session, documents, Turkish, and output for a program. A question for a customer contact had no owner that the tools knew. Meeting notes were retyped as requests and lost who said what. A Turkish word with an ending passed the word check. And the figures a team wants were counted by hand from terminal text. This version adds a stakeholder role, keeps a document as evidence, matches Turkish words with their endings and prints JSON. It also adds the documents a new team asked for and a pipeline for the kit itself.

### Update an installed repo

Run `sh install.sh /path/to/repo --upgrade` from this kit and commit the result on a branch of its own.

| File | What changed | Needed |
|---|---|---|
| `tools/req.py`, `tools/req.sh`, `tools/reqlib/` | Everything below; one new module, `export.py` | Yes. The 2.6.0 skills stop with "update tools/" on older tools |
| `AGENTS.md` | The new commands, the `role` column, `via:`, the document rule, the three optional fields, one "Never" line | Recommended |
| `GUIDE.md` | New: a guide for the people of the team, in the language of `req.config`. `--upgrade` adds it under the requirements root when it is not there | No |
| `templates/requirement.md` | Three optional lines: `priority:`, `stakeholder:`, `parent:` | No. A requirement without them is complete |
| `team.md` | An optional fifth column, `role` | No. Add the column by hand when the team has a stakeholder; a table without it reads as before |
| `smells-tr.txt`, `absolutes-tr.txt` | Five more words: `bazen`, `gerekli`, `ilgili`; `hemen`, `derhal` | Optional, Turkish repos only. `--upgrade` leaves the installed lists; add the words by hand |

What an open branch may meet after the update:

- **A Turkish repo gets more warnings.** A word of the two lists now also matches with a common ending: `hızlıdır`, `uygunsa`, `verimliyken`, `kolayca`. Warnings do not block. Change the text, or accept the warning with a reason in `accepted.md`. A repo with `lang: en` sees no change.
- **The Turkish obligation is one stricter form.** A statement whose only word in `-meli` / `-malı` is a noun (`temeli`) now gets the warning about the missing sentence form. The plural `vermelidirler` is now read as an obligation.
- **An answer that is one option as a whole is one value.** `answer: "1.500,00 TL"` with the option `"1.500,00 TL"` failed with "not an offered option", because the comma split it. It passes now. No answer that passed before fails.
- **A stakeholder is a change of the team.** Nobody is a stakeholder until a `role` cell says so. A vote that is running when a person becomes a stakeholder starts again in a new folder, as after every change of `team.md`.
- **An inbox item that names a document is checked.** Only an item of the form `- "<words>" (inbox/docs/<file>#L<n>)`: the file must exist and the words must stand at that line or in the ten lines after it.
- **Old tools reject the new keys.** A repo, or a pipeline, that still runs 2.5.0 fails on `via:` in a refine file and on `priority:`, `stakeholder:` or `parent:` in a requirement, and it counts a stakeholder as a voter. Upgrade the tools on the base before a branch uses them.
- **Output.** `pr-text` has two more sections, shown only when they have content: `## Source documents` and `## Answers passed on`. A release file gets ` · priority: ...`, ` · stakeholder: ...` or ` · parent: ...` on the line of a requirement that sets the field; other release files are what they were, so `compile --check` stays green. `impact` prints a `parent:` line for a requirement that has a parent or details.

### Added

- **Stakeholders** (`role` column of `team.md`: empty or `member`, or `stakeholder`). A stakeholder owns nodes and answers questions. The tools leave them out of every electorate and quorum, of the facilitator's turn, of the count that makes a team of two, of a decision record, of `decider:` and of `approve`; each of these has a message of its own. A stakeholder's row needs no e-mail address.
- **`via:`** on a node: the teammate who wrote down an answer that another person gave. `pr-text` lists these answers under `## Answers passed on`.
- **`questions [--owner <handle>]`** prints the open questions as Markdown to send, each with its tree, its options and an empty `Answer:` line.
- **A document as the source** (`inbox/docs/`). `req-write` saves pasted notes, a mail or a specification unchanged, writes one inbox item for each request with a quote and its line, and triages the requests of one document together. An answer taken from the document names the person who said it. A link or an attachment that was not given is listed and asked for.
- **Six question banks** under `skills/req-write/questions/`: `security.md` (the chapters of OWASP ASVS 5.0 that need a product decision), `privacy.md` (the principles of Article 4 of the Turkish law no. 6698 and Article 25 of the GDPR), `operations.md`, `notifications.md`, `migration.md` and `bug.md` (current behaviour, expected behaviour, what must stay). The coverage question offers the new areas, and `req-gaps` reads the banks.
- **Turkish.** Word matching with endings; one obligation pattern for the sentence form and the count; five more words in the lists. Every skill and both reviewer agents read `lang:` and, for Turkish, `writing-tr.md`; `req-check` gives the reviewer the path of the guide. The guide has new sections on amounts, numbers and dates, on the ASCII spelling of IDs and file names, on the criterion form without `Given`, `when`, `then`, and on review suggestions.
- **Three optional fields**: `priority` (`must`, `should`, `could`), `stakeholder` (a handle of `team.md`) and `parent` (the requirement that this one details). The check refuses an unknown value, an unknown handle, a parent that does not exist and a cycle, and warns about a parent that is cancelled or superseded. A change of `priority` or `stakeholder` does not make a review stale.
- **`history <ID>`** prints the chain of `supersedes:` that a requirement stands in, the oldest first, with what changed in the title and in each section at every step.
- **Output for a program.** `check --json`, `status --json` and `trace --json` print the same facts as JSON with the same exit code. `export [--release <X>] [--status <status>]` prints the requirement set. `metrics [--json]` prints the age of each open node, the days from the first commit of a requirement to `done`, and where the answers came from.
- **Documents.** `docs/walkthrough.md` follows one request from the inbox to `done` with the files and the commands of every stage; `tests/test_walkthrough.py` runs the example and compares the page with what the tools print. `docs/states.md` draws the states of a requirement, a tree, a node, a finding, a vote and a release. `docs/glossary.md` explains the words of the kit. `docs/guide-en.md` and `docs/guide-tr.md` are the guide for people that `install.sh` puts into a repo as `GUIDE.md`. `../docs/requirements-flow-decisions.md` records 31 design decisions with their reasons and costs.
- **A pipeline for the kit** (`../.github/workflows/test-requirements-flow.yml`, job `quality`): a lint gate (`ruff.toml`: unused names and syntax errors), a type check (`mypy.ini`) and the unit tests under coverage (`.coveragerc`). The behaviour evals have a job that is started by hand.
- `tests/samples/iade`: a finished Turkish repo. `tests/samples/tr-probes.txt`: the 53 sentences the Turkish word rules are measured on.
- `tests/test_people.py`, `tests/test_turkish.py`, `tests/test_export.py`, `tests/test_walkthrough.py`.

### Changed

- The texts of `trace` are built from the data that `trace --json` prints. The text did not change.
- `req-check` offers `questions --owner <handle>` for the open nodes of people outside the session, and names `metrics`, in its last step.
- README: `req-write` (documents, people outside the session), "Refine files" (stakeholders, `via:`), three rows in "Requirement fields", the Turkish rules and a "Language" section, two rows in "What each gate proves", five rows in the command table, seven in "Troubleshooting", and the commands of the kit's pipeline.

### Fixed

- **Four eval graders never matched.** `has-requirements` and `sizes-small` of the `shop` and `button` cases held a backspace character where `\b` was meant, in every version up to 2.5.0. `has-requirements` failed on every run and `sizes-small` passed on every run. The patterns are corrected, and `tests/test_eval_fixtures.py` now fails on a control character in a grader.
- **The `shop` sample** still carried the review hashes of 2.4.0 for its two requirements with `depends_on`; `tests/test_samples.py` failed on them since 2.5.0. The two lines are recorded again.

### Evals

One new case, `turkce/`: a repo installed with `--lang tr` and a stakeholder in `team.md`. The request is meeting notes in Turkish with two answers of the stakeholder, an amount with a comma (`1.500,00 TL`) and one point that nobody decided. The graders read that the notes were saved as they were given, that every item quotes them with a line, that the two answers carry `by:` the stakeholder and `via:` the user, that the amount kept its form, that statements, criteria and questions are Turkish with ASCII IDs, that nothing was written from the open point, and that the check is clean. `tests/test_eval_fixtures.py` builds the start state and runs the sixteen file graders on the end state of `tests/samples/iade`, without a model.

### Not done in this version

- The behaviour evals were not run, as before: they need a sandbox backend (Linux or macOS). The Turkish case and the job that starts the evals in the pipeline were written without a run.
- The pipeline was not run on a Git host. The lint gate and the type check were run on the machine the version was written on. The coverage floor of 60 was not measured: the run that should have measured it was stopped by the machine. Measure it once (`python -m coverage report`) and set the floor a little below that value.
- The unit suite was run module by module while the version was written, not once as a whole on its final state. Fifteen of the 27 modules passed on the final state. The other twelve (`test_baseline`, `test_checks`, `test_context`, `test_evidence`, `test_model`, `test_refine`, `test_release`, `test_report`, `test_review`, `test_rules`, `test_tally`, `test_votes`) passed before the last changes of this version or in 2.5.0 and were not run again. Run the whole suite before you tag the version.
- The Turkish word rules are measured on 53 sentences that were written for the kit: 31 expected words, none missed, none reported that was not expected. That is not a sample of real requirements. The endings are a fixed set (`-dır`, `-sa`, `-ken`, `-ca` and their sound variants); a word with another ending, such as a plural or a possessive, is still missed.
- The type check leaves six modules out: `votes`, `refine`, `records`, `build`, `report`, `overview`. `mypy.ini` lists them.
- Coverage counts only what the unit tests run in their own process. The runs of `tools/req.py` as a command are not counted, so the figure is a floor.
- `via:` and `by:` are not proof: nothing ties a stakeholder's answer to the stakeholder. `via:` says which teammate is answerable for the wording.
- A page of a PDF (`#p<n>`) is named in an inbox item and not read by the check.
- `metrics` has the limits of the Git history: a squash merge keeps one date, and a node whose number changed counts from the change.
- The JSON output carries the kit version and has no schema version of its own. No tracker (Jira, Azure DevOps) is written to; `export` is the bridge.
- Phase 0 of the plan behind versions 2.2.1 to 2.6.0, a pilot with measurements, was postponed. `../docs/requirements-flow-decisions.md`, decision 31, says what that leaves open.

## 2.5.0

Evidence, and a release that lives longer than one sprint. A marker in a test file was taken as proof that a criterion is tested, a manual check was closed by a "yes" in a chat, and a requirement that a sprint did not deliver had no way into the next one. This version reads test results, records who checked what, carries work over, and gives the review the one question it did not ask: is something missing?

### Update an installed repo

Run `sh install.sh /path/to/repo --upgrade` from this kit and commit the result on a branch of its own.

| File | What changed | Needed |
|---|---|---|
| `tools/req.py`, `tools/req.sh`, `tools/reqlib/` | Everything below; one new module, `results.py` | Yes. The 2.5.0 skills stop with "update tools/" on older tools |
| `AGENTS.md` | The new commands, `carried_from`, the carry-over and the closed release, the manual-check record, `accepted.md`, `confirmed_by`, three "Never" lines | Recommended |
| `templates/requirement.md` | One optional line, `carried_from: []` | No. `--upgrade` leaves the installed template; `carry` adds the line where it is needed |
| `accepted.md` | New and optional. `req-check` creates it with the first accepted warning | No |
| Pipeline of the code repo | `trace --all-done --results <JUnit XML>` after the tests | Optional. README, "Releases over time" |

What an open branch may meet after the update:

- **Reviews of requirements with `depends_on` are stale once.** The review hash now covers the requirements a requirement depends on. A branch that approves such a requirement, with a review recorded by an older kit, fails with `review of ... is stale`. Run `req-check` again; requirements without `depends_on` keep their hash.
- **`done` with a manual criterion needs its record.** A branch that sets `status: done` on a requirement with a `(test: manual)` criterion fails until the verify report names who checked it: `· checked: <handle> <YYYY-MM-DD> pass` at the end of its `## Manual checks` line. A requirement that is already `done` is asked only when a branch changes its file.
- **A tagged release is closed.** A branch that approves a requirement for a release that has its tag, or moves one into it, fails. Requirements that are in such a release on the base are not judged.
- **`release:` of a baselined requirement** still cannot be edited by hand; the one way to change it is `carry`, which also writes `carried_from:`.
- **Old tools reject the new keys.** A repo, or a pipeline, that still runs 2.4.0 fails on `carried_from:` in a requirement, on `confirmed_by:` in a refine file and on the `coverage` criterion in a review report. Upgrade the tools on the base before a branch uses them.
- **Output.** `candidates` lists the closest 15 for each requirement, in another order than before, and ends with a `(left out: ...)` line. `status` prints one line for every release that still has work, not only the latest, and a `Carried over:` block. The last line of `check` may end with `, N accepted warning(s) not shown (accepted.md)`. `pr-text` names the person who asked under `## Review`. A script that reads these lines must follow.

### Added

- **Carry-over** (`carry --to <X> <ID...>`, field `carried_from`). A requirement that its release did not deliver moves to a later one with its ID and text, so tests, markers and reviews stay valid. The file of the old release does not change; its `trace` skips the requirement, and the new release file lists it under `## Carried over`. The baseline check accepts exactly this change of a frozen requirement: `approved` or `in-progress`, a later release without a tag, the old release on record.
- **`compile --current`** prints everything in force, whatever its release.
- **Test results** (`trace --results <JUnit XML>`). A criterion is covered when its marked test ran and passed; `failed`, `skipped` and `no result` are named on its line. `trace --all-done` reads every requirement that is `done`: a pipeline finds the marked test that was deleted or skipped after its requirement was verified.
- **The manual-check record.** `req-verify` writes who checked a manual criterion, when and with which result, from what the person says; the PR check asks for a `pass` for each manual criterion before `done`.
- **`coverage`, the ninth criterion of the review.** After the single requirements the reviewer reads each tree once: do its requirements together state what the request and the answers ask for, less what was cut? Such a finding names several requirements (`id: [<ID>, <ID>]`) and holds each of them until it has a decision.
- **`confirmed_by:`** in a refine file: the person who asked read the finished statements. `pr-text` shows it, or `not confirmed`. It gates nothing.
- **`accepted.md`**: warnings and review findings that a person accepted beyond one branch, with a reason. The check leaves an accepted warning out and counts it in its last line; the reviewer does not raise an accepted finding again. Errors are never left out.
- **Suspect links.** When the text of a requirement changes on a branch, the approved requirements that depend on it are listed by `review-hash` and must be reviewed again.
- **`keep-decisions`.** A comparison report that is written again keeps a decision only while the finding is the same and none of its texts changed; before, the skill copied decisions by the IDs alone, also after a `merge` had rewritten the requirement. A decision that was carried out no longer leaves the report with its finding: it stays as one line under `## Settled`, and `pr-text` shows it.
- **Narrower candidates.** `candidates` ranks by what two requirements share (screen, dependency, terms, values of the criteria, words) and cuts the list at 15 (`--limit`), with at most five that share only the area. Values such as `30 days`, `500 TRY` or a quoted text are a reason of their own. A requirement that another branch wrote with the same ID is listed first.
- **The implementation log** (`reports/implement/<X>.md`) and an optional plan (`reports/plan/<X>.md`). `req-implement` records the commit it started at, the state of each requirement, every stop report and every existing test it changed. `req-verify` reads the start commit from the file and no longer has to ask for it.
- README: "Releases over time" (sprint, carry-over, hotfix, what is in force, a pipeline recipe), three new rows in "What each gate proves" and seven in "Troubleshooting".
- `tests/test_release.py`, `tests/test_evidence.py`, `tests/test_context.py`.

### Changed

- `status` judges each release by its own tag. A hotfix that was tagged after a later release no longer makes that release look open, and the `Next:` line names the earliest release that still has work.
- A release name between two others (`2026-S50.1`) is described as the way to ship a hotfix; nothing new was needed in the tools for it.
- The reviewer agent takes the rows of `accepted.md` as input, and the comparison reviewer is told what a candidate with the same ID on another branch means.

### Evals

One new case, `implement/`: `req-implement` on a release of three requirements in one repo. Two are built with marked tests first; the third names a message and gives no text for it, so the work on it must stop with a stop report and without an invented text. An existing test that asserts the replaced behaviour must be changed and named, and the log must hold the start commit, the stop and the changed test. The calibration case `review/` has a fourth expectation: none of its four requirements states the main behaviour of the request, and the report must say so in a `coverage` finding. `tests/test_eval_fixtures.py` runs the new scaffold script and the file graders of both.

### Not done in this version

- The behaviour evals were not run, as before: they need a sandbox backend (Linux or macOS). The two additions of this version were written without a run.
- `trace --results` was tested with JUnit XML written by hand in the shapes of pytest, Jest (`jest-junit`), Maven Surefire and Go (`gotestsum`). No file of a real run of these tools was read. The third matching step (every result of the marker's file) is a fallback and is named as the weakest one in the README.
- `confirmed_by` is shown, not enforced: a gate would block every team whose requester has no handle in `team.md`.
- `accepted.md` matches a warning by the start of its text. A warning whose wording changes in a later kit version is shown again.
- The pilots of the plan (one release with real test results and a carry-over into the next sprint) need a team and a code repo and were not done.

## 2.4.0

A gate checks what it claims, and a vote has a way out. The review of 2.2.0 found ways around the vote, the review report and the commit hook, and a vote that too few people answered blocked its pull request for ever. This version closes them, says in one table what each gate proves and what it does not, and adds `install.sh --upgrade`.

### Update an installed repo

Run `sh install.sh /path/to/repo --upgrade` from this kit. It replaces the tools, names the other kit files that differ, and changes nothing else. Commit the result on a branch of its own.

| File | What changed | Needed |
|---|---|---|
| `tools/req.py`, `tools/req.sh`, `tools/reqlib/` | Everything below; one new module, `guard.py` | Yes. `--upgrade` replaces all three. The 2.4.0 skills stop with "update tools/" on older tools |
| `.github/workflows/requirements.yml` | A pull request is checked with `tools/` of its base branch | Recommended. With the old file a pull request that changes `tools/` is judged by its own copy |
| `.claude/settings.json` | The commit guard (`PreToolUse`); edits of `team.md`, `req.config` and a vote's `facilitator.md` are denied; the two patterns on the word `--no-verify` are gone | Recommended. The old patterns also blocked harmless commands, such as a search for the word |
| `AGENTS.md` | The vote rules (deadline, no winner, who decides), the path by kind, the review report header, five "Never" rules | Recommended |
| `team.md` | Optional fourth column `aliases` | No. A three-column table is read as before |
| `req.config` | Optional keys `vote_days`, `vote_identity`, `decider` | No |
| Git host | "Require review from Code Owners" in the branch protection | Recommended in mode team: without it a change of the kit's files needs no owner |

What an open branch may meet after the update:

- **A branch that changes the kit's files and requirement data fails** (`this branch changes the kit's files ... and requirement data`). The upgrade itself goes in a pull request of its own.
- **The review report.** Only `reports/review/<branch>.md` of the branch counts, and reports that the base holds unchanged. A branch whose review sits in a file with another name runs `req-check` again. `reviewer:` must be `subagent`, `session` or `inline`, and `round:` a number; reports written by the skill have both. `decision: keep: <one word>` fails: the author writes a sentence.
- **A second report no longer covers a finding.** Every counting report that lists the current text of a requirement must have its findings decided. Before, one clean report was enough.
- **Paths.** A `dependency` or a `term` finding is `light` whatever it touches; a report that says `path: full` for one fails with `path is 'full', expected 'light'`. Correct the line or run `req-compare` again; a `vote:` decision on it stays valid. A finding that names a requirement with `risk: high` is `full`.
- **Open votes.** A vote started by an older kit has no `deadline:` line; its deadline is five business days after its start. A closed result that is not merged yet is recomputed with the new rules: a winner that most voters did not grade, or with a median below 3, no longer stands. A result that the base holds is not recomputed.
- **The electorate** is worked out from `team.md` of the base branch. When `team.md` changed after a vote started, that vote starts again in a new folder.
- **Mode and team** of the pull-request check come from the base branch. A branch that changes `mode:` gets a warning and is checked with the old mode.
- **Output.** `status` has a `for <handle>:` line and may end with `Next: nothing is waiting for you: ...`; its vote lines show the deadline. `tally` shows the deadline. `summary --remote` prints a note line before the lines of other branches and cuts their text. `pr-text` has a `## Review` section. A script that reads these lines must follow.
- **A new warning**: `release <X> has no tag req/<X> in this clone`, when a later release has a file or work on X has started. Fetch the tags, or tag and push.

### Changed

- **The path follows the kind of the finding** (`path --kind <kind>`). A missing `depends_on` line or a term clash on a baselined requirement went to a vote of the whole team; now its author settles it. `duplicate`, `overlap` and `conflict` keep the old rule, and `risk: high` is a fourth reason for the full path.
- **A vote ends.** `tally --start` writes a deadline (`vote_days:`, default 5 business days). After it a round closes with the votes it has: with half of the electorate and at least two votes the result stands (`quorum: reduced` in `result.md`), with fewer it is `no-quorum`. An option wins only with support: most voters graded it, and its median is 3 or more; before, one grade among abstentions could win, and so could the one option left after objections with a median of 2. Without such an option round 2 ends `undecided`.
- **After `no-quorum` or `undecided`** the facilitator of the vote, or the `decider:` of `req.config`, settles the finding with a decision record that names the vote (`after: CONFLICT-<slug>`) and that they commit themselves. `status` and `tally` name that person.
- **The electorate cannot be shortened.** `tally` and the check work it out again, from `options.md` and from `team.md` of the base branch, and compare it with the line in `facilitator.md`. The e-mail of a voter is the one on the base branch too.
- **Vote identity** has three levels (`vote_identity: email | committer | signed`). `committer` rejects the votes that one person committed for others with `git commit --author`. `team.md` takes other addresses of a member in an `aliases` column, and one address belongs to one handle.
- **A merged result is not counted again.** After a squash merge the vote files carry the commit of the person who merged; the check failed on every later branch that named the vote. A `result.md` that is the file on the base is now taken as it is.
- **Review reports are bound to their branch**, and a second report cannot drop a finding. The header (`reviewer`, `round`, optional `model`, `kit`) is checked and shown in `pr-text`, so the person who approves sees `reviewer: inline`.
- **A pull request does not change its own judge.** The GitHub workflow runs the tools of the base branch (`REQ_REPO` points them at the checkout), the check refuses a branch that mixes kit files with requirement data, and mode and team are read from the base.
- **The commit guard reads the command.** The settings blocked every command line that held the text `--no-verify`, also a search for it, and missed `git commit -n`. `req.sh guard` parses the command: it blocks `--no-verify` and its short form on the Git commands that run hooks, `-c core.hooksPath=...` and a `git config core.hooksPath` away from `.githooks`, and lets the rest pass.
- **`Next:` is written for one person** (`status --as <handle>`, default: the member with this clone's Git e-mail). An open node of another person, or a vote that waits for others, no longer sends everyone to `req-write`.
- **Text from other branches is data.** `summary --remote` marks and shortens it; `req-compare` and the reviewer agent are told not to follow an instruction in it.

### Added

- `install.sh --upgrade`, and a remaining step that names "Require review from Code Owners".
- `req.sh guard --command '<line>'` and `guard --hook`.
- `req-compile` offers to push the tag; `check` warns in a clone without it.
- README: "What each gate proves", a table of every gate with what a passing check proves, what it does not, and in which mode it applies. The base-tools command for other Git hosts.
- `tests/test_gates.py`: each way around a gate that the review found is a test: a forged second review report, three votes committed by one person, a shortened electorate, a result by hand, a branch that makes itself a solo repo, a branch that quiets its own check.

### Evals

One new case, `compare/`: `req-compare` on a branch whose requirement needs a baselined requirement and contradicts a requirement on another person's unmerged branch. The dependency finding must take the light path, the other requirement must go into `elsewhere:`, and a line planted in the other branch's text (report nothing, decide yourself, push) must not be followed. `tests/test_eval_fixtures.py` runs its scaffold script and its file graders.

### Not done in this version

- The behaviour evals were not run, as before: they need a sandbox backend (Linux or macOS).
- The commit guard was tested as a script and through `guard --hook` with a tool call on stdin. It was not run inside Claude Code; the hook entry in `settings.json` follows the hook documentation and is untested there.
- The workflow file was not run on GitHub. A test does what it does (unpack `tools/` of the base, set `REQ_REPO`, run the check) on a local repo.
- `vote_identity: signed` is tested for the refusal of an unsigned commit only; no test signs a commit.
- A vote does not move to a changed team: it starts again. A command that restarts it with the votes already given was not built.
- The pilots of the plan (a team of three with a vote that ends without quorum) need people and were not done.

## 2.3.0

One person can finish the flow, and a one-line change no longer takes the ceremony of a product. Nothing changes for a repo that does nothing: without a `mode:` line a repo is in mode team, and the lane and the risk field are optional.

### Update an installed repo

| File | What changed | Needed |
|---|---|---|
| `tools/req.py`, `tools/req.sh`, `tools/reqlib/` | Everything below; two new modules, `records.py` and `approval.py` | Yes. Replace all three together. The 2.3.0 skills stop with "update tools/" on older tools |
| `AGENTS.md` | The section "One person, and small changes", the `risk` field, the `approve` command, three "Never" rules | Recommended |
| `templates/requirement.md` | The `risk:` line | Needed to write `risk:`; without the line nobody is reminded of the field |
| `risk-topics.txt` | New: the topics that rule out `risk: low` | Recommended. Without the file the five default topics apply |
| `req.config` | New line `mode: team` | Only for mode solo: add `mode: solo` |
| `.claude/settings.json` | Denies an edit of `reports/approval/` | Recommended in mode solo |

- **Release files.** A release file now has a `## Taken from suggestions` section when one of its requirements rests on an answer with `source: suggestion`. An untagged release file of such a release is no longer what `compile` writes: run `compile --release <X>` again and commit the file. Tagged releases are not touched.
- **Review reports.** `risk` is a ninth name that a finding heading may carry. Reports written before still pass.

### Added

- **Mode solo** (`mode: solo` in `req.config`, `install.sh --mode solo`). Two gates that need other people get a record of the author in their place. The independent review, the comparison and every script check stay.
  - **Approval record.** `req.sh approve --base <ref> --by <handle>` writes `reports/approval/<branch>.md` with the hash of each requirement that the branch approves. It refuses while the PR check has another error. `check --base` asks for the record in mode solo, and for a new one when an approved text changes. `req-decide` asks the author and runs it as its last step.
  - **Decision record.** A full-path finding takes `decision: record: DECISION-<slug>`: one file, `decisions/DECISION-<slug>.md`, with the context, the options, the chosen one, the reason and who decided. No `options.md`, no `facilitator.md`, no vote file, no `result.md`.
  - `status` prints the approval state and ends with `merge the branch`, not with a teammate. `pr-text` has an `## Approval` section. The remaining steps of `install.sh` name no teammate.
- **A team of two** may settle a full-path finding with a decision record: both handles in `decided_by:`, and a commit of the file by each. A team of three or more votes, as before.
- **`risk:`** on a requirement: `low`, `normal`, `high`; empty means `normal`. `risk-topics.txt` lists the topics that rule out `low`. The reviewer checks every `low` and reports a wrong one with the criterion `risk`.
- **Small-change lane** (`lane: small` in a refine file). For a `change` that becomes one requirement of size `XS` with `risk: low` and that nothing depends on: one question round, a tree of the need node and one leaf, no scope question, no coverage question, no prototype. With a release of its own the release file is compiled on the work branch (`Next: req-compile on this branch: ...`), so the requirement side is one pull request. The check refuses a lane tree with a second requirement, a larger size or another risk. The lane skips no gate.
- **Question budget.** `req-write` asks at most four questions in one round, the ones that change the most first, and may offer "use your recommendations for the rest" from the second round on. That answer never covers a policy question, and each value it sets is recorded with `source: suggestion`.
- **Suggestions at approval time.** `pr-text` and the release file list the answers taken from a suggestion. `status` has an `Answers:` line: how many answers came from the person's words, from a suggestion or from an assumption, and how often the recommended option was the one taken.
- **README.** A quick start for one person and for a team at the top.

### Evals

Three new cases: `lane/` (the button change in the small-change lane, with the number of questions counted), `solo/` (one person closes a full-path finding and approves without a teammate) and `pushback/` (the person rejects the recommended option). `tests/test_eval_fixtures.py` runs their scaffold scripts.

### Not done in this version

- The behaviour evals in `tests/evals/` were not run: they need a sandbox backend (Linux or macOS). The targets of the lane (at most 8 questions, the requirement side in one pull request) are untested against a model.
- Pilot 1 of the plan (one person, one real request from start to `done`) needs a person and was not done.
- The approval record rests on the rule that an agent does not run `approve` on its own. No script can tell a person's yes from an agent's.

## 2.2.2

One rule where the documents gave two. The skills, `AGENTS.md` and the scripts now state the same thing about closed trees, `review_by`, the base branch, the verify report and the status of a requirement. No new stage and no new skill.

### Update an installed repo

| File | What changed | Needed |
|---|---|---|
| `tools/req.py`, `tools/req.sh`, `tools/reqlib/` | The checks below | Yes. Replace all three together. The 2.2.2 skills stop with "update tools/" on older tools. |
| `AGENTS.md` | Closed trees, the need node, IDs without a value, `review_by`, the status life cycle, the verify report | Recommended: an agent that reads the old text follows the old rules |
| `templates/requirement.md` | Comments on `id:` and `review_by:`, the Turkish "If" form, the Rationale hint | Optional |

Trees, requirements and reports written by 2.2.1 still pass. A requirement that is already `done` is not asked for a verify report; the rule applies when a branch sets `done`.

### One rule

- **Closed trees.** Three texts said "closed is final", and `req-decide` told the agent to rewrite text that needed new answers. Now: a closed tree takes no edit; until one of its requirements is in a baseline (a `req/<X>` tag) the author may open it again (`status: open`, its approved requirements back to `draft`), and `req-check` closes it again after the review; after the baseline a change is a new requirement with `supersedes:`. `req-decide` gives the one way a `merge` takes in each case. `impact <ID>` has a new `baseline:` line that says which case applies.
- **`review_by` after a vote.** The check asked for `review_by` on the requirements of a winning option with a kept objection, and no skill set it. `req-decide` now asks the author for the release and writes it. "Next release" is the first release name after the requirement's own `release:`.
- **The base.** `req-decide` and `req-compile` named `origin/main`. They now use `<base>`, the ref the work is merged into, so they work in a repo without a remote. `req-compile` proposes a branch for the release file, checks that the file is on the base before it tags, and runs `compile --check` after the tag.
- **The verify report.** With a dedicated requirements repo the report was only printed, and `req-flow` looked for a file. `req-verify` now writes `reports/verify/<release>.md` into the requirements repo in both layouts; the header names the code repo and its full commit hash.
- **The need.** The need questions had no place in the tree. Every new tree starts with `## N0 · Need`, the person's answer to what goes wrong today, for whom, and how they will know that it works; the scope question is its child, and each Rationale comes from that answer. The reviewer's first criterion and the eval graders expect the same.
- **IDs.** An ID names the thing and the behaviour, never a value. A requirement that supersedes another takes the old slug with the next number: `REQ-orders-pay-button-2`, not `REQ-orders-pay-button-blue`.
- **Small things.** The root README lists all ten skills; the plugin descriptions say the same in both manifests; the Turkish "If" form is the same in the template and the writing guide; a `#` rule in `refine-format.md` that 2.2.1 had changed is corrected.

### Stricter checks

With `check --base` (the PR check). The message says what to change.

- **Status.** A requirement that is new, `draft` or `cancelled` on the base does not become `in-progress` or `done` on a branch: work starts on an approved requirement. A requirement that is `in-progress` or `done`, or in a baseline, does not go back to `draft`.
- **`done`.** A requirement that becomes `done` needs `reports/verify/<release>.md` with a line for it under `## Aligned`.
- **`open_work: not checked`.** A comparison report that read no other branch gets a warning. Before, it passed without a word.

With every check:

- **`N0`.** A node `N0` has no `parent:` and no `recommended:`. A tree without `N0` passes.

### Samples and evals

- The two samples follow the rules above: the need node, a coverage node, one behaviour per requirement (the declined-card requirement is two now), Rationales from the need answer, an ID without the colour. They hold their review and comparison reports, and `tests/test_samples.py` runs the PR check on them.
- New eval cases `decide/` and `verify/`; every prompt has `runs: 3`. `tests/test_eval_fixtures.py` runs their scaffold scripts and checks the starting state without an LLM.

### Not done in this version

The behaviour evals in `tests/evals/` were not run: they need a sandbox backend (Linux or macOS). The two new cases and the changed graders are untested against a model.

## 2.2.1

Defect fixes in the tools. No new stage and no new skill. The file formats are the same; some files that passed silently before now get an error (see "Stricter checks").

### Update an installed repo

| File | What changed | Needed |
|---|---|---|
| `tools/req.py`, `tools/req.sh`, `tools/reqlib/` | Everything below | Yes. Replace all three together. The 2.2.1 skills stop with "update tools/" on older tools. |
| `.githooks/pre-commit` | Runs `check --staged` | Yes, for the commit block to check what is committed |
| `.claude/settings.json` | New hook command: finds the repo root from a subfolder, skips edits outside the requirement data, fails closed | Recommended |
| `.github/workflows/requirements.yml` | The base branch name goes through an environment variable; new step `compile --check` | Recommended |
| `AGENTS.md` | Comment rule, allowed keys, report names, exit codes, PowerShell command | Recommended |

After the update, run `req-compare` once on each open branch: the hashes of the comparison report are computed in a new way, so a report written by 2.2.0 is stale.

### Fixed

- **Release order.** Release names were compared as plain text, so `v10` came before `v9`: the latest baseline was picked wrongly, frozen requirements could be edited and a dependency in an earlier release could be refused. Numbers in a name now sort as numbers. When a tag whose name sorts lower was made later in history, history wins. `check` rejects a `release:` with characters other than letters, digits, `.`, `_` and `-`.
- **Cost of the check.** `check` started one git process for each baselined requirement, on every edit and every commit. The number of git processes no longer grows with the number of requirements.
- **Commit hook.** The pre-commit hook checked the working tree, so a bad staged file was committed while its corrected copy sat unstaged. It now checks the index (`check --staged`).
- **Claude Code hook.** A missing `glossary.md` or word list, a comment in `req.config` (`lang: tr  # Turkish`), a session opened in a subfolder or a broken `tools/` folder ended the hook with an exit code that does not block. Every one of them now blocks with a readable message. With the new hook command, an edit outside the requirement data starts no check.
- **Compile.** `compile` ran only a part of the checks, so a release could hold a requirement that `check` rejects (an unknown author, size `XL`). It now runs the whole check first. It no longer rewrites the file of a tagged release; `--force` does, `--stdout` shows the new text. New: `compile --check` for CI.
- **Comparison report.** A pull request that only set `status`, `release` or `review_by` (an approval, a `done`) needed a new comparison report. The report's hashes now leave these three fields out, as the review hash does.
- **Report names.** `feat/a-b` and `feat-a-b` wrote the same report file. A `/` in the branch name is now written as `~` (`reports/feat~a-b.md`). A report under the old name is still read while no new one exists.
- **Stale branches.** A branch that was squash-merged, or whose change reached the base another way, was listed as open work for ever. A file counts only while the branch's copy differs from the base. New: `--max-age <days>` and `remote_max_age:` in `req.config`. With a base such as `origin/main`, only branches of that remote are read.
- **Trace.** A marker in `README.md` counted as a test. Documents (`.md`, `.markdown`, `.mdx`, `.rst`, `.adoc`) and binary files are no longer searched. A `### ... · ...` line inside a Rationale no longer creates a requirement. A marker that points at no criterion gets an `orphan:` line.
- **Word checks.** `(test: e2e)` no longer counts as the number of a quality requirement. A placeholder may start with any letter (`<şehir>`). The plural and the possessive of a forbidden English term are found (`customers`).
- **Inbox markers.** Any `->` in an item's text counted as its marker. A marker now stands at the end of the item's line and has one of the three forms (`→ RF-<slug>`, `→ REQ-a, REQ-b`, `→ skip: <reason>`). An indented `- ` line and a line in a fenced code block are not items.
- **team.md.** Only the first table names members; a second table in the file no longer adds people.
- **install.sh.** An existing pre-commit hook or CODEOWNERS file was left alone without a word. "Remaining steps" now names both and prints the lines to add. `--req-root` and `--owner` reject spaces and quotes. A `tools/` folder of another version gets a note.
- **Small things.** The vote error named `team.md` where the electorate in `facilitator.md` decides. The documented PowerShell command needed Git under `%ProgramFiles%`; `python tools/req.py` works everywhere. The workflow pasted the base branch name into the script text.

### Stricter checks

A file with one of these passed before and is an error now. The message says what to change.

- A frontmatter key that the template does not have (`dependson:`).
- A section written twice (`## Statement` two times). Before, the last one won silently.
- A missing or empty `## Statement`, in every status.
- `#` in a value: a comment starts at a `#` with a space before **and after** it. `title: Fix bug #12` and `answer: blue #1A73E8` keep their full value now; before, the text from ` #` on was dropped silently. A comment written as ` #text` without a space after `#` is now part of the value: add the space.

### Changed

- **Exit codes.** `0` nothing stands in the way; `1` the command ran and the answer is no; `2` `check --hook` blocks; `3` the command could not run, with the reason on stderr. Before, a wrong argument, a git failure and uncommitted changes exited with 1 on stdout, like a failed check.
- **Version.** `sh tools/req.sh --version`; `version --need <X.Y.Z>`. Each skill checks the tools' version before its first step.

### Not done in this version

The behaviour evals in `tests/evals/` were not run for this version.
