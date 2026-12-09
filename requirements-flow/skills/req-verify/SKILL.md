---
name: req-verify
description: Checks the code against a compiled release after req-implement. Runs the tests and trace, opens every marked test and the code behind it, and classes each requirement as aligned, drift or gap with file:line evidence. Writes the report into the requirements repo and sets status done only when the user agrees.
argument-hint: "[release name or path to the release file]"
---

# Verify a release

Release: $ARGUMENTS

Check the code against the release file. Trust no claim on its own: not an implementer's summary, not a marker, not a trace line. Each finding needs evidence that you saw in this session: a file and line, a test result or a trace line. You report; you do not fix. Code, tests and requirement text stay as they are.

Language: the headings and keys of the verify report stay as this skill writes them (`## Aligned`, `## Manual checks`, `checked:`); the check reads them. The sentences under them are in the language of `lang:` in `<req-root>/req.config`; with `lang: tr`, read `writing-tr.md` in the `req-write` skill folder (next to this skill's folder) first. Quote requirement text and code unchanged, never translated. Talk to the user in the language they write in.

## Steps

### 1. Find the release and the code

1. If no release was given, ask for one. A path gives the release name: the file name without `.md`. Trace reads only `<req-root>/releases/<X>.md` of a requirements repo, so the path must point there.
2. Find where the requirements and the code live:
   - **One repo:** this repo's `AGENTS.md` has a `Requirements root:` line, and this repo holds the code. `<req-root>` is that folder (`.` means the repo root). Run every command from the repo root. Trace command: `sh tools/req.sh trace --release <X>`.
   - **Dedicated requirements repo:** the requirements have a repo of their own and the code lives in another. Ask the user for the local path of the repo you are not in, unless the given path already lies in it. Read `<req-root>` from the `Requirements root:` line of the requirements repo's `AGENTS.md`. Run the tests in the code repo. Run trace from the requirements repo root, with the absolute path of the code repo: `sh tools/req.sh trace --release <X> --code <code repo>`.
   - If you cannot tell which case applies, ask.
   - Then run `sh tools/req.sh version --need 2.6.0` from the root of the requirements repo. If it fails, whatever it prints, stop: its `tools/` folder is older than this skill. Tell the user to update it (kit README, "Update an installed repo").
3. Read `<req-root>/releases/<X>.md`. If it does not exist, stop: there is no compiled release to verify. If the requirements repo has no tag `req/<X>`, ask the user whether the release file is merged.
4. In the code repo, note the commit (`git rev-parse HEAD`) and the uncommitted files (`git status --short`). The tests and trace read the working tree, so the report names both.
5. Find where the implementation started. Read `<req-root>/reports/implement/<X>.md` when it exists: its `started at:` line names the commit, and it lists the stop reports and the tests that were changed. They are leads, not evidence. Without the file, ask the user: a commit, a branch or the base of a PR. Step 4 needs the diff from there. If nobody knows, go on without it and say so in the summary.

### 2. Run the checks

1. Read the code repo's `AGENTS.md` and `CLAUDE.md`. Take from them the test command for each layer (`unit`, `integration`, `e2e`) and the test folders. If you find no test command there or in the repo's build files, ask the user.
2. Run the full test command and keep the output. If the tests cannot run at all, stop and ask the user. Note each failing test and each skipped test.
3. Run the trace command for the whole release. When the test command can write its results as JUnit XML (pytest `--junitxml=<file>`, Jest with `jest-junit`, Maven and Gradle write it for every run, Go through `gotestsum --junitfile <file>`), write them in step 2 and add `--results <file or folder>`: each line then says whether the marked test `passed`, was `skipped`, `failed` or has `no result`, and only `passed` counts. That is a second witness for step 3.2, not a replacement. A line `<ID>: carried over to release <Y>` names a requirement that left this release: do not check it, and list it in the summary. Keep the output unchanged. It exits 1 while a criterion is `missing`; go on. An `orphan:` line names a marker that points at no criterion of any requirement; list each one in the report. Exit code 3 means the command could not run: stop and report its message.

### 3. Check each requirement

Take the requirements in the order of `## Requirements`. Do every check yourself. An implementer's result is a lead, not evidence.

1. Read the statement, the criteria and the metadata line. Read the requirement's file in `<req-root>/reqs/` for its `author:`, who owns decisions on it. If that file now says `status: superseded` or `status: cancelled`, check nothing more for it. List it in the summary, with the ID whose `supersedes:` names it. It is not a gap and gets no `done`.
2. For each criterion that is not `manual`, open every file its trace line lists and find the marker in it. A marked test is evidence only when all of these hold:
   - The marker is in the test's name or in a comment on the line above the test. A marker in production code, a helper or a document proves nothing.
   - The test sets up the Given, does the When and asserts the Then. A test that asserts nothing, only checks that no error occurs, or mocks the code under test does not check the criterion.
   - It uses the criterion's exact values: amounts with currency, limits, colour codes and quoted UI text, character for character.
   - It runs at the criterion's layer. Tell the layer from the test's folder and runner, as the repo's rules give them.
   - It ran in step 2.2 and passed. If the output does not name it, run it alone. None of these counts as passing: a skipped test, an expected failure (`xfail`), a `todo` or `fixme` test, a test that skips itself inside its body, or a test that no test command runs.

   Note each test as `file:line` with its result. A marker that fails one of the first three checks is a false trace: it does not mark a test of its criterion.
3. Read the code that the tests reach. Find where the code does what the statement says, and note it as `file:line`. The statement must hold for every case it names, not only for the criterion's example values. Code that is hard-coded to the test's values does not meet the statement. For `type: constraint`, check that the code and the build files keep the limit.
4. Put the requirement in a class (section 5). Every finding names its evidence.

### 4. Check the release as a whole

1. `## Changes`: for each `<old ID> → <new ID>`, search the code for `<old ID>#AC`. A test or code that still does the replaced behaviour is drift of the new requirement.
2. Read the diff from step 1.5. It shows what this release changed; behaviour that existed before the release is not this release's drift. Without a diff, skip this step.
   - `## Out of scope`: search the diff for each item. An item that is built, even in part, is drift of the release.
   - An existing test that the diff changes or deletes needs a reason in this release: it asserted old behaviour that a statement, a criterion or a `## Changes` entry replaces. Note its old and new assertion. A test changed for any other reason, skipped or weakened is drift.
   - Behaviour, options, fields, texts or settings that no requirement of the release states are drift of the release.
3. List each failing test that carries no marker of this release in the summary.
4. `## Assumptions`: for each item, say whether the code or the systems you can see confirm it, contradict it or do not show it, with `file:line`. A contradicted assumption goes to Decisions needed, with the requirement's `author:` as owner. Do not class the requirement as drift for it: the code follows the release.

### 5. Classes

Put each requirement in one class. Drift comes before gap: a requirement with both is drift, and its entry lists the gaps too.

- **Aligned:** the statement holds in the code (`file:line`). Every criterion that is not `manual` has at least one marked test that passes every check of step 3.2. No marked test of the requirement fails, is a false trace or is one that step 3.2 does not count as passing. Nothing in the code contradicts the requirement. Its `manual` criteria go to Manual checks.
- **Drift:** code for the requirement exists and does something other than the release says: another value, text, colour, order or limit, or only the example values. A marked test that checks its criterion and fails is drift when the code has the behaviour with other values. Release-level findings of section 4 are drift too.
- **Gap:** evidence or behaviour is missing: a `missing` trace line, a false trace, a test at another layer, a test that step 3.2 does not count as passing or that cannot run here, behaviour of the statement that is not in the code, or `<ID>: no acceptance criteria`. A marked test that checks its criterion and fails because the behaviour is absent is a gap.

Every drift has two exits. A person picks one; you do not.
- **The code is wrong:** the user gives the drift entry to `req-implement`, which fixes the code to the release. For code that no requirement states, the fix is that `req-implement` removes it. For an existing test that was changed, skipped or weakened without a reason, the fix is that `req-implement` restores its old assertion.
- **The requirement is wrong and the code is right:** a request for `req-write`. A released requirement is frozen, so the request becomes a `change` of `<ID>`: a new requirement with `supersedes:`. Behaviour that no requirement states becomes a new requirement.

A requirement is never edited to match the code. Each drift goes to Decisions needed. Its owner is the requirement's `author:`; for a release-level finding, ask the user who owns it.

A gap goes back to `req-implement`. A gap in the requirement itself, such as no criteria or a criterion that no test can check at its layer, needs a request for `req-write` and goes to Decisions needed. So does a requirement that `req-implement` stopped on: name its stop report if the user has it.

### 6. Write the report

Use this shape. An empty section says `None`.

```markdown
# Verify <X>

release: <req-root>/releases/<X>.md · code: <code repo> at <full commit hash> · uncommitted: <files or none> · date: <YYYY-MM-DD>

## Summary

- Aligned <n> · Drift <n> · Gaps <n> · Manual checks <n>
- Tests: `<test command>`: <n> passed, <n> failed, <n> skipped. Failing without a marker of this release: <tests or none>
- Trace: <the last line of the trace output>
- Diff: <start>..<commit>, or not checked: <why>
- Superseded or cancelled since the release: <ID → the ID that supersedes it, ID cancelled, or none>
- Carried over: <ID → the release it moved to, or none>
- Assumptions: <ID · the assumption · confirmed, contradicted or not shown, with file:line; or none>

## Decisions needed

- <ID, or release> · <the question> · owner: <handle> · fix the code, or change the requirement through `req-write`

## Drift

### <ID> · <title>

- Release says: "<the exact words from the release file>"
- Code does: <file:line and what it does>
- Tests: <file:line and result>
- Gaps: <its gap lines, in the form used under Gaps, or none>
- Fix the code: `req-implement` for <ID>
- Or change the requirement: "<one or two sentences a person can give to req-write>"

### release · <the Out of scope item, the changed test or the behaviour no requirement states>

- Release says: "<the Out of scope line>", or: no requirement of this release states it
- Code does: <file:line in the diff and what it does>
- Fix the code: `req-implement` removes it; for a changed or weakened test, `req-implement` restores its old assertion
- Or change the requirements: "<a request for req-write: a new requirement that states it>"

## Gaps

### <ID> · <title>

- <ID>#AC<n>: <missing | false trace: file:line and why | other layer: file:line | failed: file:line | not run: why>
- Next: `req-implement` for <ID>, or "<a request for req-write>" for a gap in the requirement

## Aligned

- <ID> · <title> · code: <file:line> · <ID>#AC<n>: <file:line>, passed

## Manual checks

- <ID>#AC<n> · "<criterion text>" · where: <screen, route or file> · do: <the steps> · expect: <the exact values to see> · checked: not yet
```

A manual check is closed by a person, and the report says who: the line ends with `· checked: <handle> <YYYY-MM-DD> pass` or `· checked: <handle> <YYYY-MM-DD> fail`. Write `checked: not yet` until the user tells you who checked it, on which day and with which result. A failed check makes the requirement a gap.

Where the report goes: into the requirements repo, as `<req-root>/reports/verify/<X>.md`, in both layouts. It is the record that `status: done` rests on: the PR check fails on a requirement that becomes `done` unless this file lists it under `## Aligned`.
- Replace the file of an earlier run for the same release. The subfolder keeps it apart from the comparison reports `reports/<branch>.md`.
- Keep the `## Aligned` lines in the shape above: each starts with `- <ID>`.
- Trace skips `<req-root>`, so the markers in the report never count as coverage.
- **Dedicated requirements repo:** the code is not in this repo, so the header's `code:` names the code repo and the full hash of the commit that was verified. Write nothing into the code repo.
- The file reaches the base through a pull request, together with the `status: done` changes of step 7. If you are on the base branch of the requirements repo, propose a work branch first (`verify/<X>`, or the name the repo's naming rule gives; never a name that starts with `req/`) and create it only after the user agrees.

### 7. Propose `done`

1. Propose `status: done` for each aligned requirement. If it has `manual` criteria, ask the user first who checked each one, on which day and with which result, and write that at the end of its `## Manual checks` line: `· checked: <handle> <YYYY-MM-DD> pass`. The handle is a person of `team.md`. Write it only from what the user says: a "yes, it works" without a name is no record, and you never check a manual criterion yourself. Propose `done` only when every manual criterion of the requirement has a `pass`; the PR check fails on `done` without it.
2. Never propose `done` for drift or a gap.
3. Set `done` only for the requirements the user agrees to. Change only the `status:` line in `<req-root>/reqs/<area>/<ID>.md`. On a baselined requirement only `status` and `review_by` may change. With a dedicated requirements repo, the file is in that repo.
4. Run `sh tools/req.sh check` in the requirements repo. The change goes through a PR like any requirement change. Commit it first, on a branch and with the user's agreement: `check --base` and `compare-hash` refuse to run while `<req-root>/reqs` has uncommitted changes. A change of `status` alone needs no comparison report: `sh tools/req.sh status --base <base>` then says `comparison: not needed`, and the next step is the pull request. Commit the verify report in the same pull request: without it the PR check fails with `status done needs a verify record`.

## Do not

- Change code, tests, requirement text, refine files, inbox files or the release file. Only `status:` changes, and only after the user agrees.
- Take a marker, a trace line or an implementer's claim as proof on its own.
- Class a requirement as aligned while a test of it fails, is skipped or is a false trace, or while the statement does not hold in the code.
- Choose between fixing the code and changing the requirement. The person decides.
- Edit a requirement to match the code.
- Treat a `manual` criterion as checked, or write its `checked:` record from your own run. Only a person checks it.
- Write a request for `req-write` into an inbox yourself. The user takes it there.
- Edit the kit's files (`tools/req.*`, `tools/reqlib/**`) or the code repo's CI to make a check pass.
- Commit or push without asking the user.

## Result

Tell the user, in this order:
1. Where the report is: the file path.
2. The summary counts and the trace output, unchanged.
3. The decisions needed, with their owners.
4. The requirements you propose for `done`, and the manual checks a person must confirm first. Ask which to set.
5. Next step: `req-implement` for gaps and for drift fixed in code, `req-write` for requirement changes, then `req-verify` again. With no drift and no gap: the pull request that carries the report and the `status: done` changes; a change of `status` alone needs no comparison report. Ask whether to commit the report.
