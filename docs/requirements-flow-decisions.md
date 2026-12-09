# Requirements Flow: design decisions

A record of the decisions that shape the kit, each with the reason and with what it costs. It is written for a person who wants to change the kit and needs to know why a rule is there before they remove it.

Sources: the two design documents under `superpowers/specs/`, `requirements-flow/CHANGELOG.md` (2.2.1 and later; the versions before have no changelog entry) and the README of the kit. Versions 2.2.1 to 2.6.0 follow a review of version 2.2.0 and the development plan written from it. Phase 0 of that plan, a pilot with measurements before any change, was postponed by the owner; decision 31 says what that leaves open.

Each entry: the decision, why, and the cost. "Where" names the place to read or change.

## The base design (2.0 to 2.2)

### 1. Requirements are files in Git, and one script checks them

- **Decision.** One Markdown file for each requirement, question tree, report and vote. A script in Python with the standard library only (`tools/req.py`, `tools/reqlib/`) reads them. No service, no database, no package to install.
- **Why.** The files go through the same pull request as code, work on every Git host and can be read without the kit.
- **Cost.** No screen for people who do not use Git, and no live link to a tracker. Version 2.6.0 adds a JSON export as the bridge (decision 29).
- **Where.** `superpowers/specs/2026-12-07-requirements-flow-design.md`, sections 3 to 6.

### 2. The script decides what can be decided; a model reads; a person decides

- **Decision.** Format, links, hashes, paths, tallies and gates are code. Judging a text (is it clear, do two requirements contradict) is a model's work, written down as a report. Approving, keeping a text against a finding, deciding a finding and voting belong to people.
- **Why.** A model's verdict differs from run to run. A gate must give the same answer twice.
- **Cost.** The check proves that a record exists and fits the current text. It does not prove that a person read anything. README, "What each gate proves", says so for every gate.

### 3. One entry and a question tree (2.1)

- **Decision.** `req-write` is the single entry. It does not guess: every question is written to `refine/<slug>.md` before it is asked, and every answer is recorded with its source: `user`, `suggestion` or `assumption`.
- **Why.** A requirement that a model wrote from one sentence hides which values the person gave and which the model made up.
- **Cost.** More questions than a free draft. The question budget and the small-change lane limit them (decision 16).
- **Where.** `superpowers/specs/2026-12-08-requirements-refine-design.md`.

### 4. The author does not review, and writing does not approve (2.1)

- **Decision.** `req-write` never closes a tree and never approves. `req-check` has a reviewer that did not write the text, records the review with a hash of that text, and writes the approval only for the requirements the author names.
- **Why.** The session that wrote a text defends it.
- **Cost.** A second stage for every change. A changed text is stale and is reviewed again.

### 5. A conflict is not settled by keeping both (2.1)

- **Decision.** Two requirements that cannot both hold take `merge`, `cancel` or a vote. `depend` and `accepted-difference` do not settle a `conflict`.
- **Why.** "Accepted difference" on a real contradiction moves the decision to the developer.

### 6. An assumption is written down and has a date

- **Decision.** When nobody can answer, the person may go on with an assumption. It is recorded on the node, named in the requirement and in the release file, and the requirement needs `review_by:` before approval.
- **Why.** Work should not wait for every answer, and a guess should not look like a decision.

### 7. Two paths for a finding, and a vote with objections

- **Decision.** A finding that touches nothing released is settled by its author (light path). One that touches released or risky work goes to the team (full path): a vote by Majority Judgment, with grades from 0 to 5, an objection that needs a consequence, evidence and an alternative, and a facilitator who did not write the requirements.
- **Why.** Most findings are small. The ones that change shipped behaviour need more than one person.
- **Cost.** The vote is the heaviest part of the kit. Decisions 15, 18 and 19 make it rarer and make it end.

### 8. A release is frozen by a tag

- **Decision.** `req/<X>` makes a release a baseline. A requirement of it changes only in `status` and `review_by`. A change of behaviour is a new requirement with `supersedes:`.
- **Why.** Tests, markers and reviews point at an ID and a text. They stay valid only when the text does not move.
- **Cost.** A typing error in a baselined requirement needs a new requirement.

### 9. Markers link a criterion to its test

- **Decision.** A test carries `<ID>#AC<n>` in its name or in a comment. `trace` finds the markers. `req-implement` writes the tests first and stops when the release leaves something open. `req-verify` opens every marked test and classes each requirement as aligned, drift or gap.
- **Why.** A text link needs no plug-in for a test runner.
- **Cost.** A marker is a claim, not proof. Decision 21 adds test results as a second witness.

### 10. `req-flow` is a command, not a rule (2.2)

- **Decision.** `req-flow` reads where the work stands and runs the stage skills in order. It stops where a person, or another session, must act.
- **Why.** People asked "what now?". The answer is `status`; the command only follows it.

## Robustness (2.2.1, 2.2.2)

### 11. Four exit codes, and a check that cannot run blocks

- **Decision.** `0` nothing stands in the way; `1` the command ran and the answer is no; `2` a hook blocks; `3` the command could not run. A hook treats "could not run" like an error. The commit hook checks the index, not the working tree.
- **Why.** A missing file ended the hook with a code that the client read as "fine".

### 12. Skills ask the tools for their version

- **Decision.** Each skill runs `version --need <X.Y.Z>` before its first step. `install.sh --upgrade` replaces the tools and names the other files that differ.
- **Why.** A plugin updates by itself; the tools in a repo do not. The two drifted apart without a word.
- **Cost.** A version bump touches every skill.

### 13. A tree starts with the need, and an ID holds no value

- **Decision.** `N0 · Need` is the root of every new tree. An ID names the thing and the behaviour (`REQ-orders-pay-button`), and a replacement takes the next number.
- **Why.** The Rationale had no source in the tree. An ID with a value in it (`...-blue`) is wrong after the first change.

### 14. Work starts on an approved requirement, and `done` needs a report

- **Decision.** A requirement that is new, `draft` or `cancelled` on the base does not become `in-progress` or `done` on a branch. `done` needs `reports/verify/<release>.md` with the requirement under `## Aligned`.

## One person and small changes (2.3.0)

### 15. Mode solo: a record in place of a gate that needs another person

- **Decision.** With `mode: solo` the teammate's approval becomes an approval record of the author, and a vote becomes a decision record. The review, the comparison and every script check stay.
- **Why.** One person could not pass two gates at all.
- **Cost.** The records prove less than the gates. The README says what they prove.

### 16. A lane for small changes, a risk field and a question budget

- **Decision.** A change that becomes one requirement of size `XS` with `risk: low`, and that nothing depends on, takes one round of questions and a tree of two nodes. A round has at most four questions.
- **Why.** A one-line change took the ceremony of a product.
- **Cost.** The limit of eight questions for the lane is a proposal that was never measured (decision 31).

## Trust (2.4.0)

### 17. A pull request does not change its own judge

- **Decision.** The pipeline runs the tools of the base branch. A branch that changes the kit's files together with requirement data fails.
- **Why.** A branch could weaken the check that judged it.

### 18. A vote ends

- **Decision.** A vote has a deadline. After it, the round closes with the votes it has: with half of the electorate and two votes the result stands. A vote without a winner is settled by its facilitator, or by the `decider:` of `req.config`, with a decision record. The electorate comes from `team.md` of the base branch. `vote_identity` has three levels: `email`, `committer`, `signed`.
- **Why.** One missing voter held a pull request for ever, and `git commit --author` could write another person's vote.
- **Cost.** `email` and `committer` are not proof of a person. Only `signed` is, and it was not tested with a real signing key.

### 19. The path follows the kind of the finding

- **Decision.** A `dependency` or a `term` finding is always light. A `duplicate`, an `overlap` or a `conflict` is full when it touches released or risky work.
- **Why.** A missing `depends_on` line on a baselined requirement sent the whole team to a vote.

### 20. Text from another branch is data

- **Decision.** What `summary --remote` prints from other people's branches is marked and shortened, and the skills and reviewers are told not to follow an instruction in it. The commit guard parses a command line; it does not search it for a word.
- **Why.** A requirement text can hold a sentence written for an agent.

## Evidence and time (2.5.0)

### 21. Evidence beyond a marker

- **Decision.** `trace --results` counts a criterion only when its marked test ran and passed. A manual criterion needs a line that says who checked it and when. The review hash covers the requirements a requirement depends on, so a change below makes the review above stale.
- **Cost.** A review of a requirement with `depends_on` that an older kit recorded is stale once. The result files of real test runners were not read; the shapes were written by hand.

### 22. Carry-over keeps the ID, and a tagged release is closed

- **Decision.** `carry --to <X>` moves a requirement that was not delivered to a later release and records the old one. A release with its tag takes no more requirements. A hotfix is a release with a name between two others.
- **Why.** The other way, a copy with a new ID, loses the tests and the reviews.

### 23. An accepted warning has a reason and a name

- **Decision.** `accepted.md` lists warnings and findings that a person accepted beyond one branch. The check leaves them out and counts them. An error is never left out.
- **Why.** A warning that everybody ignores hides the next one.

### 24. A decision survives a new report only when nothing changed

- **Decision.** `keep-decisions` copies a decision to the same finding of a rewritten report while no text that the finding names changed. A decision that was carried out stays on record under `## Settled`.
- **Why.** The skill copied decisions by ID alone, also after a merge had rewritten the requirement.
- **Taken by default.** Both parts were choices of the implementation; the plan named the problem and not the form.

## People, documents, language, numbers (2.6.0)

### 25. A stakeholder is a role in the one team file

- **Decision.** `team.md` gets an optional `role` column. A `stakeholder` owns nodes and answers. The tools leave them out of every electorate, quorum, facilitator's turn, decision record, `decider:` and approval. `via:` names the teammate who wrote down another person's answer.
- **Why.** A question for a customer contact had no owner that the tools knew, and an answer that was passed on looked like the teammate's own.
- **Alternatives.** A second file for outside people: two lists to keep in step. A flag on the node: the person would still count in votes.
- **Cost.** `via:` is not checked against anything. It says who is answerable for the wording.

### 26. A document is evidence

- **Decision.** Pasted notes, a mail or a specification are saved unchanged under `inbox/docs/`. Each request from them is an inbox item that quotes the document and names the line. The check looks the quote up, at that line or in the ten lines after it.
- **Why.** Notes that were retyped as requests lost who said what, and nobody could tell a quote from a summary.
- **Cost.** The repo keeps the document: the skill asks before it saves one with secrets or personal data. A page of a PDF is named and not read.

### 27. Turkish endings by a pattern, measured on a fixed set

- **Decision.** In a Turkish repo a word of the warning lists also matches with a small set of endings (`-dır`, `-sa`, `-ken`, `-ca` and their sound variants). The obligation of a statement is one strict pattern, used for the sentence form and for the count. The rules are measured on `tests/samples/tr-probes.txt`.
- **Why.** `hızlıdır` passed where `hızlı` was caught, and a noun such as `temeli` counted as an obligation.
- **Alternatives.** A morphological analyser: a dependency, against decision 1.
- **Cost.** Other endings are still missed. The set of 53 sentences was written for the kit; it is not a sample of real requirements.

### 28. Three optional fields that gate nothing

- **Decision.** `priority`, `stakeholder` and `parent` are optional. `parent` is checked for existence and cycles. A change of `priority` or `stakeholder` does not make a review stale; a change of `parent` does.
- **Why.** Teams asked for them, and a gate on a field that half of the teams leave empty is noise. `parent` says what a requirement means, so its change is a change of the text.

### 29. Output for a program

- **Decision.** `check`, `status` and `trace` take `--json` with the same exit codes. `export` prints the requirement set. `metrics` computes the age of open nodes and the cycle time from the Git history.
- **Why.** The figures of the review were counted by hand from terminal text.
- **Cost.** `metrics` has the limits of the history: a squash merge keeps one date, and a node whose number changed counts from the change. The JSON carries the kit version and has no schema version of its own.

### 30. The kit's own pipeline starts narrow

- **Decision.** The lint gate is limited to unused names and syntax errors. The type check runs on the modules that pass it today and lists the others as a baseline. Coverage is measured, with a floor. The first floor, 60, was set without a measurement; the rule is a value a little below the measured one. The behaviour evals are started by hand before a release.
- **Why.** A gate that is red on its first day is switched off on the second. The evals cost tokens and need a sandbox.
- **Cost.** Six modules are not type checked yet: `votes`, `refine`, `records`, `build`, `report`, `overview`.

### 31. What was postponed

- **Decision.** Phase 0 of the plan was not done: no pilot on a real team, no measured baseline.
- **Cost.** The targets in the documents are proposals: eight questions for the small-change lane, the number of candidates of a comparison, the quality of the reviewer. The behaviour evals, eleven cases by now, were never run against a model, because the machine they were written on has no sandbox backend. The first run on Linux or macOS is the next piece of evidence the kit needs.
