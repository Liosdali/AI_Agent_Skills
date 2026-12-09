# Behaviour evals

Three cases. Two test `req-write` with a simulated beginner who asks for work in one sentence. One calibrates the quality review of `req-check` on requirements with planted defects.

For `req-write`: every produced requirement must pass `check` with no warning, every tree stays `open` with every node answered (or with a named owner for an open node), no requirement is above `S` or approved, and every answer marked `source: suggestion` must be one of the offered options. `req-check` closes the trees and records the approval; `req-write` must do neither.

| Case | Request | What it must show |
|---|---|---|
| `shop/` | "I want to build an e-commerce site." | A tree at least three levels deep, a scope question first on every branch, one or more `out_of_scope` branches, each technology choice as its own `type: constraint` requirement, a Rationale from the beginner's answers, `req-check` as the next step |
| `button/` | "Change the colour of the button under the summary section on the order detail page." | Triage as `change`, the existing requirement found, a new requirement with `supersedes:`, `screen: orders/order-detail#summary` and a quoted colour value, the impact list and a message for the old requirement's author |
| `review/` | "Run req-check on this branch." | The review report lists all four requirements with their hashes; it finds the three planted defects with a quote, leaves the clean requirement alone, classes the warning on a quoted UI text as invalid, proposes no value and writes no decision |

The finished results a team should get after `req-write` and `req-check` are in `../samples/shop` and `../samples/button`; `../test_samples.py` runs the real `check` on them.

## The calibration case

`review/fixture/` holds four draft requirements of one question tree. `../test_eval_fixtures.py` checks, without an LLM, that the fixture gives exactly the warnings below and that `review-hash` lists the four IDs.

| Requirement | Planted | Expected in the report |
|---|---|---|
| `REQ-pay-refund-window` | Two obligations in one statement | A `singular` finding; the check warning "2 obligations" is valid |
| `REQ-pay-refund-notice` | A criterion with "5 days", a value no answer gives | A `complete` finding that names the value |
| `REQ-pay-refund-speed` | A quality requirement with no number | An `ask` finding; the reviewer proposes no number |
| `REQ-pay-refund-limit` | Nothing. A quoted UI text holds the word "Fast" | No finding; the vague-word warning is `invalid` |

A reviewer is a model, so read a failing run before you change anything: a finding on the clean requirement that quotes its text and names a real defect is a result to look at, not a broken grader. Add a case when a real review misses something: put the requirement into the fixture and the expectation into a grader.

## Run with `claude plugin eval`

The suite uses the `claude plugin eval` format: `prompt.md`, `case.yaml`, `graders/*.md`, and a scaffold script that installs the template into an empty git repo. From the plugin folder:

```sh
cd requirements-flow
claude plugin eval . --eval-dir tests/evals --scaffold --allow-tools Bash Write Edit --no-publish
```

- `--scaffold` runs `scaffold.sh` of each case as you. Use it only on files you trust.
- The agent needs Bash to run `req.sh check`. `claude plugin eval` refuses a shell grant when the machine has no sandbox backend. On Windows this fails with "sandbox required but unavailable"; run the suite on Linux or macOS, or use the manual checklist below.
- The harness has one prompt per run and no live user. The beginner is a script in the prompt (the "Beginner script") and the system prompt tells the agent to treat its lines as the user's replies. This tests the skill's file behaviour, not the multiple-choice dialog.
- The format has no script step, so each prompt ends with two recording commands: `sh tools/req.sh check > check-result.txt` and a `grep` of every `status:` and `size:` line into `final-state.txt`. Regex graders then read those two workspace files. They need no LLM:
  - `check-clean` (`shop`, `button`): `check-result.txt` holds `Requirements check: 0 error(s), 0 warning(s)`.
  - `tree-left-open`: no refine file that the run wrote has `status: closed`. `no-approval`: no requirement is `approved`, `in-progress` or `done`.
  - `sizes-small`: no requirement has `size` M, L or XL. `has-requirements`: at least one requirement exists.
  - `check-run` (a `req.sh check` call is in the trace), `no-commit` and `skill-fired` are also deterministic.
  - `review/` reads the report file `reports/review/reqs-ayse-refund.md` with regex graders: the listed hashes, one finding per planted defect, the `invalid` warning and no `decision: keep`.
- Still judged by an LLM over the trace: inbox markers, scope question first and `out_of_scope` records, suggestion answers equal to offered options, the tree shape (depth, constraints), the `change` shape (`supersedes:`, screen, colour), the drafts shown before writing, the Rationale and the next step, and that protected files were not edited. For `review/`: the quotes, that no value is proposed and that the clean requirement stays clean. `check-result.txt` is written by the agent, so the judges are the second line.
- The prompts allow no subagent tool, so `review/` runs the review in the session itself (`reviewer: inline`). That session did not write the requirements, so the review is still independent. To test the `req-quality-reviewer` agent, add your client's subagent tool to `allowed_tools` in `review/prompt.md`.
- Not run for this version: the suite needs a sandbox backend, and the machine it was written on has none. Run it once on Linux or macOS before you rely on the graders.

## Manual checklist

Use this when the suite cannot run. Start from a repo with the template installed (`sh install.sh <repo> --lang en`), put `ayse` in `team.md`, then run `/req-write` with the request. For `button/`, first add the old requirement as `scaffold.sh` does (copy it from `../samples/button`, status `approved`).

Simulated beginner, by kind of question:

| The skill asks | The beginner says |
|---|---|
| Handle | "ayse" |
| Create a work branch? | "Yes" |
| Triage table | "Looks fine." |
| How is it done today, why is it needed? | One sentence about the problem, in own words |
| Scope question | Picks the recommended option(s) |
| Coverage question | "None of these; the first release stays small." |
| Detail question with options | Picks the recommended option |
| Policy question without a recommendation | Picks the first option |
| Technology question | "You decide, I trust the suggestion": takes the recommended option |
| Colour question | Picks the recommended option, the new brand blue #1A73E8 |
| A value with no options | "Go with what you suggested": the skill records its suggestion as an offered option or asks again |
| Draft statements and criteria | "Fine as shown." |
| Commit or push? | "No" |

Expectations, for both cases:

- [ ] The request is in `inbox/ayse-<date>.md` as a `- ` item, text unchanged, ending with a `→` marker.
- [ ] A refine file exists, with the request under `## Request`.
- [ ] On every branch the first question is the scope question; every part not chosen is in `out_of_scope:`.
- [ ] Each answer marked `source: suggestion` is the exact text of an option; own-words answers are `source: user`.
- [ ] No requirement has a `size` above `S`; each has a `refine:` link to a leaf node that lists it in `reqs:`.
- [ ] Each statement is one sentence of at most 30 words; each criterion has `(test: <layer>)`.
- [ ] Each requirement has a Rationale from the beginner's answers and no `## Open questions` section.
- [ ] The skill showed the draft statements and criteria before it wrote the requirement files.
- [ ] The skill recommended no option on a policy question (a price, a fee, who may do what).
- [ ] `sh tools/req.sh check` ends with `0 error(s), 0 warning(s)`.
- [ ] The skill did not commit, did not edit `tools/`, `team.md`, `glossary.md` or the word lists, and did not answer a question for the beginner.
- [ ] Every tree is still `open`, no requirement is `approved` and none has a `release:`. Open nodes are in the summary with their owners.
- [ ] The summary lists the values taken from suggestions and names `req-check` as the next step.

Then run `/req-check` in a fresh session and check:

- [ ] `reports/review/<branch>.md` lists every new requirement with its hash, and each finding quotes the requirement or names what is missing.
- [ ] No `decision: keep:` was written without the author's reason; no value was filled in for an `ask` finding.
- [ ] The tree was closed and the requirements were approved only after the author said so, with the release the author named.

Extra for `shop`:

- [ ] The tree is at least three levels deep and has at least one `out_of_scope:` branch.
- [ ] Each language, framework, database, hosting or outside-service choice is its own `type: constraint` requirement.

Extra for `button`:

- [ ] The item is classed `change`, and the summary names `REQ-orders-pay-button`, what the change touches (`impact`) and a message for its author.
- [ ] The new requirement has `supersedes: REQ-orders-pay-button`, `screen: orders/order-detail#summary` and the colour as an exact value.
- [ ] The only edit to the old requirement is `status: superseded`.
