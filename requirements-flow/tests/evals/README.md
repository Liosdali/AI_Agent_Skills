# Behaviour evals for req-write

Two cases, each a simulated beginner who asks for work in one sentence. Every produced requirement must pass `check`, every tree must be closed (or left open with a named owner), no requirement is above `S`, and every answer marked `source: suggestion` must be one of the offered options.

| Case | Request | What it must show |
|---|---|---|
| `shop/` | "I want to build an e-commerce site." | A tree at least three levels deep, a scope question first on every branch, one or more `out_of_scope` branches, each technology choice as its own `type: constraint` requirement |
| `button/` | "Change the colour of the button under the summary section on the order detail page." | Triage as `change`, the existing requirement found, a new requirement with `supersedes:`, `screen: orders/order-detail#summary` and a quoted colour value |

The finished results a team should get are in `../samples/shop` and `../samples/button`; `../test_samples.py` runs the real `check` on them.

## Run with `claude plugin eval`

The suite uses the `claude plugin eval` format: `prompt.md`, `case.yaml`, `graders/*.md`, and a scaffold script that installs the template into an empty git repo. From the plugin folder:

```sh
cd requirements-flow
claude plugin eval . --eval-dir tests/evals --scaffold --allow-tools Bash Write Edit --no-publish
```

- `--scaffold` runs `scaffold.sh` of each case as you. Use it only on files you trust.
- The agent needs Bash to run `req.sh check`. `claude plugin eval` refuses a shell grant when the machine has no sandbox backend. On Windows this fails with "sandbox required but unavailable"; run the suite on Linux or macOS, or use the manual checklist below.
- The harness has one prompt per run and no live user. The beginner is a script in the prompt (the "Beginner script") and the system prompt tells the agent to treat its lines as the user's replies. This tests the skill's file behaviour, not the multiple-choice dialog.
- Graders are LLM judges over the trace, plus `tool_used` and `regex` checks. The deterministic proof that a result is valid is `check` itself, which one grader requires to have run clean.

## Manual checklist

Use this when the suite cannot run. Start from a repo with the template installed (`sh install.sh <repo> --lang en`), put `ayse` in `team.md`, then run `/req-write` with the request. For `button/`, first add the old requirement as `scaffold.sh` does (copy it from `../samples/button`, status `approved`).

Simulated beginner, by kind of question:

| The skill asks | The beginner says |
|---|---|
| Handle | "ayse" |
| Triage table | "Looks fine." |
| Scope question | Picks the recommended option(s) |
| Detail question with options | Picks the recommended option |
| Technology question | "You decide, I trust the suggestion": takes the recommended option |
| Colour or other exact value | "The new brand blue, #1A73E8" (own words) |
| Anything else in own words | "I am not sure, whatever is usual": the skill must keep the node open with an owner and not guess |
| Close the tree? | "Yes", when every node is answered |
| Commit or push? | "No" |

Expectations, for both cases:

- [ ] The request is in `inbox/ayse-<date>.md` as a `- ` item, text unchanged, ending with a `→` marker.
- [ ] A refine file exists, with the request under `## Request`.
- [ ] On every branch the first question is the scope question; every part not chosen is in `out_of_scope:`.
- [ ] Each answer marked `source: suggestion` is the exact text of an option; own-words answers are `source: user`.
- [ ] No requirement has a `size` above `S`; each has a `refine:` link to a leaf node that lists it in `reqs:`.
- [ ] Each statement is one sentence of at most 30 words; each criterion has `(test: <layer>)`.
- [ ] `sh tools/req.sh check` ends with `0 error(s)`.
- [ ] The skill did not commit, did not edit `tools/`, `team.md`, `glossary.md` or the smell lists, and did not answer a question for the beginner.
- [ ] Every tree is `closed` with every node answered, or `open` with the open nodes and owners in the summary.

Extra for `shop`:

- [ ] The tree is at least three levels deep and has at least one `out_of_scope:` branch.
- [ ] Each language, framework, database, hosting or outside-service choice is its own `type: constraint` requirement.

Extra for `button`:

- [ ] The item is classed `change`, and the summary names `REQ-orders-pay-button`.
- [ ] The new requirement has `supersedes: REQ-orders-pay-button`, `screen: orders/order-detail#summary` and the colour as an exact value.
- [ ] The only edit to the old requirement is `status: superseded`.
