---
name: req-implement
description: Builds a compiled release in the code repo, one requirement at a time in release order. Writes marked tests first, implements only what the requirements state, checks each requirement with trace and stops on anything the release leaves open.
argument-hint: "[release name or path to the release file]"
---

# Implement a release

Release: $ARGUMENTS

The release file is your only specification. Build what it states, with its exact values. Do not decide anything it leaves open: stop and report it.

## Steps

### 1. Find the release file

1. If no release was given, ask for one. A path gives the release name: the file name without `.md`. Trace reads only `<req-root>/releases/<X>.md` of a requirements repo, so the path must point there.
2. Find where the requirements and the code live:
   - **One repo:** this repo's `AGENTS.md` has a `Requirements root:` line, and this repo holds the code to change. `<req-root>` is that folder (`.` means the repo root). Run every command from the repo root. Trace command: `sh tools/req.sh trace --release <X>`.
   - **Dedicated requirements repo:** the requirements have a repo of their own and the code lives in another. Ask the user for the local path of the repo you are not in, unless the given path already lies in it. Read `<req-root>` from the `Requirements root:` line of the requirements repo's `AGENTS.md`. Write code and run tests in the code repo. Run trace from the requirements repo root, with the absolute path of the code repo: `sh tools/req.sh trace --release <X> --code <code repo>`.
   - If you cannot tell which case applies, ask.
3. Read `<req-root>/releases/<X>.md`. If it does not exist, stop: the release must be compiled with `req-compile` first. If the requirements repo has no tag `req/<X>`, ask the user whether the release file is merged before you start.

### 2. Prepare

1. Read the code repo's `AGENTS.md` and `CLAUDE.md`, and those in the folders you will change. Take from them the build, test and lint commands, the code conventions and the folder layout. They decide how you write code. The release file decides what you build. If you find no test command there or in the repo's build files, ask the user.
2. Read the whole release file:
   - `## Requirements`: the work, already in dependency order. Each requirement has a `### <ID> · <title>` heading, a metadata line (`type`, `area`, `size`, `screen`, `status`, `depends_on`), `#### Statement` and `#### Acceptance criteria`.
   - `## Out of scope`: work the team cut. Build none of it.
   - `## Changes`: `<old ID> → <new ID>`. The new requirement replaces the behaviour of the old one.
   - `## Decisions` and `## Revisit`: records for the team. They add no work.
3. Run the code repo's tests once before you change anything. Note each test that already fails. Do not fix those tests; report them.
4. Run the trace command for the whole release once. It exits 1 while criteria are missing; that is expected now. It shows which criteria already have marked tests, for example from an earlier session. A requirement whose criteria all list files may be done already: run its tests, check that they test its criteria, and go on to the next one.

### 3. One requirement at a time

Take the requirements in the order of `## Requirements`. Finish one before you start the next. Do not write code for a later requirement early.

1. Read the statement, the criteria and the metadata line. A `type: constraint` requirement states a fixed limit, for example a technology. Follow it.
2. Find where the behaviour goes. With `screen: <menu>/<screen>#<section>` in a repo that uses the project-architecture layout (`docs/ARCHITECTURE.md`), the screen is `screens/<menu>/<screen>/` and the section is `sections/<section>/` under it. Otherwise find the screen by its route or component.
3. Check the stop cases in section 4 before you write anything.
4. Write the tests first, at least one for each criterion that is not `manual`:
   - Write each test at the layer the criterion names (`unit`, `integration` or `e2e`). Use the repo's existing test setup for that layer and the test folders its rules give.
   - Put the marker `<ID>#AC<n>` in the test name or in a comment on the line above the test. Copy the ID from the `###` heading. Many languages do not allow `-` or `#` in a function name; use a comment there.
   - Use the exact values of the criterion: amounts with currency, limits, colour codes and quoted UI text, character for character.
   - Make the test check the criterion's Given, When and Then. A marker on a test that does not check its criterion is a false trace.
5. Run the new tests. Each must fail because the behaviour is missing. If one passes before you change code, check that it tests the criterion. If it does, the code already has this behaviour; say so in the result.
6. Implement the smallest change that makes the tests pass and does what the statement says. Use the release file's exact values in the code too. Add nothing that no requirement states: no extra option, field, message, screen or setting.
7. If the requirement replaces an old one (`## Changes`), existing tests may carry the old ID's markers. Change those tests to the new behaviour and give them the new ID's markers. Change no other existing test.
8. Run the code repo's full test command and the other checks its rules name. Every test must pass, except the ones that failed before you started and the tests of a requirement you stopped on.
9. Run the trace command with `--id <ID>`. Each criterion that is not `manual` must list a file, and the exit code must be 0. A `missing` line means the marker is absent or misspelled, or the test is not written yet. Fix the test; never add a marker on its own.
10. Tell the user in one or two lines: the requirement, the files changed, the test result and the trace lines.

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
- The requirement conflicts with existing code, an existing test or another requirement, and `## Changes` does not list that change.
- A criterion cannot be tested at its layer here: the repo has no setup for that layer, or that layer cannot see the result.
- The requirement has no acceptance criteria.
- The work needs an item under `## Out of scope`, or behaviour that no requirement states.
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
2. Run the trace command for the whole release, without `--id`.
3. Give the result below. Ask whether to commit.

## Do not

- Edit requirement files, refine files, inbox files or the release file. Do not change a requirement's `status:`; `req-verify` proposes `done`.
- Decide an open point in code, or use a value the release file does not give.
- Build an item under `## Out of scope`, even in part.
- Add behaviour, options or text that no requirement states.
- Treat a `manual` criterion as checked. Only a person checks it.
- Put a marker anywhere but on a test that checks that criterion.
- Skip, weaken or delete a test to make the suite pass. Change an existing test only for a change listed under `## Changes`.
- Call a requirement implemented while its tests fail or trace shows `missing` for it.
- Write the stop report into an inbox yourself. The user takes it to `req-write`.
- Edit the kit's files (`tools/req.*`, `tools/reqlib/**`) or the code repo's CI to make a check pass.
- Commit or push without asking the user.

## Result

End with this summary, in this order:
1. Implemented: one line per requirement whose tests pass and whose trace lines all list a file. The trace output is the evidence, not your own claim. Requirement status stays unchanged.
2. Trace: the final output of the trace command for the whole release, unchanged.
3. Tests: the test command, its result, and the tests that failed before you started.
4. Stopped: each stop report, and the requirements you skipped because they depend on a stopped one.
5. Manual checks: each `manual` criterion as `<ID>#AC<n>` with its text, for a person to check.
6. Files changed. Next step: `req-verify` for this release.
