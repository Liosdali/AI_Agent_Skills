---
name: req-implement
description: Builds a compiled release in the code repo, one requirement at a time in release order. Writes marked tests first, implements only what the requirements state, checks each requirement with trace and stops on anything the release leaves open.
argument-hint: "[release name or path to the release file]"
---

# Implement a release

Release: $ARGUMENTS

The release file is your only specification. Build what it states, with its exact values. Do not decide anything it leaves open: stop and report it.

Language: the headings and keys of the implementation log stay as this skill writes them; `req-verify` reads them. The sentences under them are in the language of `lang:` in `<req-root>/req.config`; with `lang: tr`, read `writing-tr.md` in the `req-write` skill folder (next to this skill's folder) first. Copy requirement text, values and UI text from the release file unchanged: a Turkish release gives Turkish UI text, and you do not translate it. Code, test names and markers follow the rules of the code repo. Talk to the user in the language they write in.

## Steps

### 1. Find the release file

1. If no release was given, ask for one. A path gives the release name: the file name without `.md`. Trace reads only `<req-root>/releases/<X>.md` of a requirements repo, so the path must point there.
2. Find where the requirements and the code live:
   - **One repo:** this repo's `AGENTS.md` has a `Requirements root:` line, and this repo holds the code to change. `<req-root>` is that folder (`.` means the repo root). Run every command from the repo root. Trace command: `sh tools/req.sh trace --release <X>`.
   - **Dedicated requirements repo:** the requirements have a repo of their own and the code lives in another. Ask the user for the local path of the repo you are not in, unless the given path already lies in it. Read `<req-root>` from the `Requirements root:` line of the requirements repo's `AGENTS.md`. Write code and run tests in the code repo. Run trace from the requirements repo root, with the absolute path of the code repo: `sh tools/req.sh trace --release <X> --code <code repo>`.
   - If you cannot tell which case applies, ask.
   - Then run `sh tools/req.sh version --need 2.6.0` from the root of the requirements repo. If it fails, whatever it prints, stop: its `tools/` folder is older than this skill. Tell the user to update it (kit README, "Update an installed repo").
3. Read `<req-root>/releases/<X>.md`. If it does not exist, stop: the release must be compiled with `req-compile` first. If the requirements repo has no tag `req/<X>`, ask the user whether the release file is merged before you start.

### 2. Prepare

1. Read the code repo's `AGENTS.md` and `CLAUDE.md`, and those in the folders you will change. Take from them the build, test and lint commands, the code conventions and the folder layout. They decide how you write code. The release file decides what you build. If you find no test command there or in the repo's build files, ask the user.
2. Read the whole release file:
   - `## Requirements`: the work, already in dependency order. Each requirement has a `### <ID> · <title>` heading, a metadata line (`type`, `area`, `size`, `screen`, `status`, `depends_on`), `#### Statement` and `#### Acceptance criteria`.
   - `## Out of scope`: work the team cut. Build none of it.
   - `## Assumptions`: values that nobody confirmed, each with its requirement. Build them as the requirement states them. Do not harden them: keep such a value in one place, so that a later change stays small. An assumption that the code shows to be false is a stop case (section 4).
   - `## Changes`: `<old ID> → <new ID>`. The new requirement replaces the behaviour of the old one.
   - `## Decisions` and `## Revisit`: records for the team. They add no work.
2a. Start the log before you change anything: `<req-root>/reports/implement/<X>.md` in the requirements repo. `req-verify` reads it, in a later session, so what it needs must be in the file and not in this conversation. When the file exists, this is a later session of the same work: keep its `started at:` line and go on in it.

   ```markdown
   # Implement <X>

   release: <req-root>/releases/<X>.md · code: <code repo> · started at: <full commit hash of the code repo before the first change> · date: <YYYY-MM-DD>

   ## Requirements

   - <ID> · implemented | stopped | skipped: depends on <ID> | not started · tests: <file:line, ...>

   ## Stopped

   <each stop report of section 4, unchanged; or None>

   ## Changed tests

   - <file:line> · <old assertion> → <new assertion> · <ID>

   ## Failed before the start

   - <test, or None>
   ```

   Take `started at:` from `git rev-parse HEAD` in the code repo. Update the file after each requirement (step 3.10) and at each stop. An empty section says `None`.
2b. A plan is optional. Write one when the release has more than five requirements, or when the user asks: `<req-root>/reports/plan/<X>.md`. For each requirement in the order of the release: the files it will touch, the test file and layer for each criterion, and each stop case you can already see. A plan decides nothing that the release leaves open: an open point in it is a stop report, not a choice. Show the plan to the user and go on after they agree.
3. Run the code repo's tests once before you change anything. If they cannot run at all (the build fails, a tool is missing), stop and ask the user before you write anything. Note each test that already fails, except tests that carry a marker of this release: those are this release's own work (step 2.4). Do not fix the noted tests; report them.
4. Run the trace command for the whole release once. It exits 1 while criteria are missing; that is expected now. Tests that already carry this release's markers are this release's own work, for example from an earlier session. For each requirement with such tests, run them and check that each one tests its criterion. If every non-manual criterion is covered and its tests pass, go on to the next requirement. Otherwise the requirement is not done: do step 3 for it, and keep the marked tests that check their criterion. A drift entry from a `req-verify` report, which the person chose to fix in code, reopens step 3 for its requirement even when its marked tests pass. For a release-level entry, remove the code that no requirement states. This never applies to tests: for a test the entry names as changed or weakened, restore its old assertion.

### 3. One requirement at a time

Take the requirements in the order of `## Requirements`. Finish one before you start the next. Do not write code for a later requirement early.

1. Read the statement, the criteria and the metadata line. A `type: constraint` requirement states a fixed limit, for example a technology. Follow it. A `depends_on` ID that is not in this release must already be in the code: search for its markers (`<that ID>#AC`), or read its file in `<req-root>/reqs/` and find its behaviour.
2. Find where the behaviour goes. With `screen: <menu>/<screen>#<section>` in a repo that uses the project-architecture layout (`docs/ARCHITECTURE.md`), the screen is `screens/<menu>/<screen>/` and the section is `sections/<section>/` under it. Otherwise find the screen by its route or component.
3. Check the stop cases in section 4 before you write anything.
4. Write the tests first, at least one for each criterion that is not `manual`:
   - Write each test at the layer the criterion names (`unit`, `integration` or `e2e`). Use the repo's existing test setup for that layer and the test folders its rules give.
   - Put the marker `<ID>#AC<n>` in the test name or in a comment on the line above the test. Copy the ID from the `###` heading. Many languages do not allow `-` or `#` in a function name; use a comment there.
   - Use the exact values of the criterion: amounts with currency, limits, colour codes and quoted UI text, character for character.
   - Make the test check the criterion's Given, When and Then. A marker on a test that does not check its criterion is a false trace.
5. Run the new tests. Each must fail because the behaviour is missing. If one passes before you change code, check that it tests the criterion. If it does, the code already has this behaviour; say so in the result. For a requirement that a drift entry reopened, first write a test that fails on the drift the entry names, for example a value the statement covers when the code is hard-coded to the test's values. A marked test that already passes does not close a drift.
6. Implement the smallest change that makes the tests pass and does what the statement says. Use the release file's exact values in the code too. Add nothing that no requirement states: no extra option, field, message, screen or setting.
7. Existing tests are tests that this release's work did not write. Tests that carry this release's markers (step 2.4) are your own work; you may fix them so that each checks its own criterion. Change an existing test only in these cases:
   - It carries no requirement marker and asserts the exact old behaviour that this requirement's statement or a criterion replaces: the same element, the old value. Example: a test that checks the old button colour.
   - It carries another requirement's marker, and `## Changes` lists `<that ID> → <ID>`. If the test now checks one of this requirement's criteria, replace the old marker with this requirement's marker. Otherwise remove the old marker: the superseded requirement loses that coverage, as expected.
   Change the test's assertion to the new behaviour. Give it this requirement's marker if it now checks one of its criteria. Note each changed test with its old and new assertion. Change no other existing test.
8. Run the code repo's full test command and the other checks its rules name. Every test must pass, except the ones that failed before you started and the tests of a requirement you stopped on.
9. Run the trace command with `--id <ID>`. Each criterion that is not `manual` must list a file, and the exit code must be 0. A `missing` line means the marker is absent or misspelled, or the test is not written yet. Fix the test; never add a marker on its own. An `orphan:` line names a marker that points at no criterion (a wrong ID or a wrong `AC` number): correct the marker. Markers in documents (`.md`, `.rst`, `.adoc`) and in binary files do not count; a marker belongs in a test.
10. Update the log (step 2.2a): the requirement's line, each test you changed and each stop. Tell the user in one or two lines: the requirement, the files changed, the test result and the trace lines. Add each existing test you changed, with its old and new assertion.

Marker examples (the ID is a sample):

```text
it("REQ-example-refund#AC1 rejects a refund above the order total", ...)   test name, JavaScript
# REQ-example-refund#AC1                                                    comment above the test, Python
// REQ-example-refund#AC1                                                   comment above the test, Java, Kotlin, Go, C#
```

### 4. Stop cases

Stop work on the requirement when any of these is true. Do not decide it in code, and do not pick the answer that looks obvious.
- A value the code needs is not in the requirement: a limit, a text the user sees, a colour, a format, a time-out, an order.
- The statement and a criterion, or two criteria, say different things.
- The requirement conflicts with another requirement, or with a test that carries another requirement's marker, and `## Changes` does not list `<that ID> → <ID>`.
- The requirement conflicts with existing code or an unmarked existing test on behaviour that the requirement does not itself change.
- A criterion cannot be tested at its layer here: the repo has no setup for that layer, or that layer cannot see the result.
- The requirement has no acceptance criteria.
- A `depends_on` requirement is not in this release and its behaviour is not in the code. Do not build it.
- The work needs an item under `## Out of scope`, or behaviour that no requirement states.
- An item under `## Assumptions` is false in the code or the systems you can see, for example the provider's interface returns another currency.
- The work needs a new runtime dependency, service or data store that no requirement names.
- The place in the code is unclear: the screen, section or module does not exist, and the requirement does not say it is new.

Choices that nobody outside the code can see are yours: internal names, helper functions and how you split files within the repo's rules.

A point about the code repo only, such as adding a test setup for a layer, the user may settle in this session. A point about behaviour or values always goes through `req-write`. Do not build it from a chat answer.

When you stop:
1. Leave the work on this requirement as it is. Note the files you changed for it.
2. Report it in this shape:

   ```text
   Stopped: <ID> · <the problem in one line>
   Release says: "<the exact words from the release file>"
   Code says: <file:line and what it does> (only for a conflict)
   Decision needed: <the question a person must answer>
   Request for req-write: "<one or two sentences a person can give to req-write>" (not for a code-repo-only point)
   ```

   A released requirement is frozen, so `req-write` treats the request as a `change` of `<ID>`: a new requirement with `supersedes:`. With a dedicated requirements repo, the user runs `req-write` there.
3. Ask the user whether to go on. Skip every requirement that depends on the stopped one, directly or through another requirement (`depends_on`).

### 5. End of the release

1. Run the code repo's full test command.
2. Run the trace command for the whole release, without `--id`. When the test command can write its results as JUnit XML (pytest `--junitxml=<file>`, Jest with `jest-junit`, Maven and Gradle write it for every run, Go through `gotestsum --junitfile <file>`), write them and add `--results <file or folder>`: then a criterion counts as covered only when its marked test ran and passed, and a test that was skipped or is not in the results shows on its line.
3. Give the result below. Ask whether to commit.

## Do not

- Edit requirement files, refine files, inbox files or the release file. The log and the plan under `<req-root>/reports/` are the only files you write in the requirements repo. Do not change a requirement's `status:`; `req-verify` proposes `done`.
- Decide an open point in code, or use a value the release file does not give.
- Build an item under `## Out of scope`, even in part.
- Add behaviour, options or text that no requirement states.
- Treat a `manual` criterion as checked. Only a person checks it.
- Put a marker anywhere but on a test that checks that criterion.
- Skip, weaken or delete a test to make the suite pass. Change an existing test only as step 3.7 allows, or restore one as step 2.4 says.
- Call a requirement implemented while its tests fail or trace shows `missing` for it.
- Write the stop report into an inbox yourself. The user takes it to `req-write`.
- Edit the kit's files (`tools/req.*`, `tools/reqlib/**`) or the code repo's CI to make a check pass.
- Commit or push without asking the user.

## Result

End with this summary, in this order:
1. Implemented: one line per requirement whose tests pass and whose non-manual trace lines all list a file. The trace output is the evidence, not your own claim. Requirement status stays unchanged.
2. Trace: the final output of the trace command for the whole release, unchanged.
3. Tests: the test command, its result, and the tests that failed before you started.
4. Changed tests: each existing test you changed, with its old and new assertion and the requirement that replaced the behaviour.
5. Stopped: each stop report, and the requirements you skipped because they depend on a stopped one.
6. Manual checks: each `manual` criterion as `<ID>#AC<n>` with its text, for a person to check.
7. Files changed, and the path of the log.
8. Next step: `req-write` for each stop report (the user takes it there); otherwise `req-verify` for this release, in a fresh session, so that the check does not rest on what this session believes it built.
