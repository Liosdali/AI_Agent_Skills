---
name: req-check
description: Runs the requirement check, has an independent reviewer judge the changed requirements and records that review, lists open refine nodes by owner, closes finished question trees and records which requirements the author approves for a release.
argument-hint: "[requirement IDs, or base ref]"
---

# Check, review and approve requirements

Scope: $ARGUMENTS (default: the requirements changed on this branch against `origin/main`)

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

Before the first step, run `sh tools/req.sh version --need 2.6.0`. If it fails, whatever it prints, stop: the `tools/` folder of this repo is older than this skill. Tell the user to update it (kit README, "Update an installed repo").

Language: `lang:` in `<req-root>/req.config` names the language of the requirement text. What you write into requirement files, refine files and reports is in that language. Keys, labels, statuses and commands stay as the kit writes them (`status: draft`, `[AC1]`, `(test: unit)`, `decision: merge`), and a quote is never translated. With `lang: tr`, read `writing-tr.md` in the `req-write` skill folder (next to this skill's folder) before you write Turkish text. Talk to the user in the language they write in.

The reviewer judges, the author decides, the script gates. You carry the findings between them. You do not judge your own drafts and you do not decide for the author.

## Steps

### 1. Script check

Run `sh tools/req.sh check`. Report every error and warning as printed. The script already fails on sizes, labels, refine links and closed trees. Do not repeat those checks in the review. Fix errors only after the user agrees. A warning that a row of `<req-root>/accepted.md` accepts is not printed; the last line counts them (step 5a).

### 2. What to review

The base is the branch this work will be merged into, as a ref that exists here: `origin/main` by default, the local `main` in a repo without a remote. If you cannot tell, ask the user.

Run `sh tools/req.sh review-hash --base <base>`, or `sh tools/req.sh review-hash <ID...>` for IDs the user named. Each line is `<ID> <hash>`: a requirement that is new, whose text changed, or that becomes approved on this branch, and an approved requirement that depends on one whose text changed here. The hash covers the requirement and the requirements it depends on, so a review does not outlive a change of what it rests on. Keep the lines. With `nothing to review`, go to step 6.

Read the existing report, if any: `<req-root>/reports/review/<branch with / replaced by ~>.md` (for the branch `feat/pay-refund`: `feat~pay-refund.md`). A report written by an older kit has `-` in place of `~`; when only that file exists, read it and write to it. A requirement whose hash is already under its `## Reviewed` needs no new review; its findings stand.

### 3. Independent review

Dispatch the `req-quality-reviewer` agent. Give it the requirements root, the IDs to review, the `check` warnings on those files, the rows of `<req-root>/accepted.md` that fit those requirements and, when a report exists, its findings with their decisions. With `lang: tr` in `req.config`, also give it the path of `writing-tr.md` in the `req-write` skill folder (next to this skill's folder): it reads the guide before it writes a `suggest:`. It judges each requirement, and once the requirements of each tree together: do they cover what the tree's `## Request` asks for (`coverage`)? It returns findings only.

The reviewer must not be the session that wrote the requirements: an author reads what they meant, not what the file says. If you have no subagent tool, tell the user that a fresh session gives an independent review. If they want to go on here, do the review yourself: read `req-quality-reviewer.md` in this skill's folder (or the plugin's `agents/req-quality-reviewer.md`), follow it with the same inputs and the same output, and write `reviewer: inline` in the report.

### 4. Write the report

Write `<req-root>/reports/review/<branch with / replaced by ~>.md`. It is the one review report of this branch: the check does not count another file that this branch adds, and a second report cannot take a finding of the first away. `reviewer:` and `round:` are required, and `pr-text` shows them to the person who approves. `reviewer:` is `subagent`, `session` (a fresh session reviewed) or `inline` (this session wrote the requirements and reviewed them). `model:` and `kit:` are optional; write them when you know them. Use exactly this shape; the check rejects any other `###` heading, and each `## Reviewed` line needs the ID and its hash from step 2:

```markdown
---
base_ref: origin/main
round: 1
reviewer: subagent          # or: session, inline
model: <the model that reviewed>
kit: <the line that sh tools/req.sh --version prints>
---
## Reviewed
- <ID>: <hash>

## Findings

### Q1 · singular · fix
id: <ID>
quote: "<exact words from the requirement>"
why: <one line>
suggest: <new wording>
decision:

### Q2 · complete · ask
id: <ID>
missing: <what is missing>
why: <one line>
ask: <the question>
decision:

## Warnings
- <ID> · <warning text> · invalid: <reason>

## Previous findings
- Q1 · <ID> · resolved
```

- The criterion is one of `necessary`, `singular`, `unambiguous`, `complete`, `verifiable`, `feasible`, `leaf`, `consistent`, `coverage` for a finding on the requirements of one tree together, or `risk` for the reviewer's check of a `risk: low` marking. The kind is `fix` or `ask`. A `coverage` finding names every requirement of its tree that was reviewed: `id: [<ID>, <ID>]`. It holds each of them until it has a decision.
- Copy the reviewer's findings unchanged. Do not drop, soften or add one.
- List every requirement of step 2 under `## Reviewed`, also one without findings. Keep the lines and the findings of requirements whose hash did not change.
- Write `None.` under `## Findings` when there are none. Leave out `## Warnings` and `## Previous findings` when they are empty.
- `decision:` stays empty until the author decides (step 5).

### 5. Settle each finding with the author

Show the findings, grouped by requirement. Each one ends in one of three ways, and the author picks:

- **`fix`: change the wording.** Show the suggested wording. Change the requirement only after the author agrees, and use only information that is in the file or its refine tree.
- **`ask`: answer the question.** The missing information is a decision. Add a node to the refine tree with the reviewer's question and an `owner:`; `req-write` asks it and then rewrites the requirement. Do not fill in a value yourself, and do not take the reviewer's wording as an answer.
- **Keep the text.** The author disagrees with the finding. Write `decision: keep: <reason>` with the author's reason, in their words. The reason is a sentence: the check rejects one word, such as `keep: ok`. Never write `keep:` on your own.

After the changes:
1. Run `sh tools/req.sh check`, then `review-hash` again. A requirement whose hash changed needs a new review. Apply all agreed changes first, then review once.
2. Run step 3 for those requirements only, with the earlier findings as input. Write the report again with `round:` one higher and the new hashes. A finding the author kept stays under `## Findings` with its decision. A finding that is resolved moves to `## Previous findings` as one line. A finding that is still there comes back as a new finding. Number new findings after the highest number in the report.
3. After round 3, stop the loop. Tell the author which findings are left. Each of them is kept with a reason, or goes to the team as a team question (`req-write` step 6a). The author picks.

### 5a. What stays accepted

A warning that the reviewer called `invalid`, and a finding that the author kept, comes back on the next branch that touches the requirement. When the author says that it holds beyond this branch, offer a row in `<req-root>/accepted.md`. Write it only after a yes, with the author's reason in their words. Create the file with this header when it does not exist:

```markdown
# Accepted warnings

| what | where | reason | by | date |
|---|---|---|---|---|
| vague word 'fast' | REQ-pay-fast-reply | "Fast reply" is the name of the feature | ayse | 2026-12-09 |
| review: verifiable | area: pay | the acquirer gives no test system; a person checks each release | mehmet | 2026-12-09 |
```

- `what`: the text of the check warning, at least up to the word it names. For a kept review finding: `review: <criterion>`.
- `where`: a requirement ID, `area: <area>` or `all`. Take the narrowest that is true.
- `by`: the handle of the person who accepted it. `date`: today.

The check then leaves that warning out for the requirements the row fits, and the reviewer does not raise that finding again for the same reason. A row never silences an error.

### 6. Open nodes

List the open refine nodes (in `<req-root>/refine/`), grouped by owner. Show a node as `RF-<slug>#N<k> · <question>`. A node without an owner goes under "no owner". `sh tools/req.sh status` prints the same facts; use it to cross-check.

An owner with `role: stakeholder` in `team.md` does not work in the repo. For each such owner, offer the text to send: `sh tools/req.sh questions --owner <handle>` prints their open questions with the options and an empty `Answer:` line. The user sends it; you send nothing. `sh tools/req.sh metrics` says how long each open node has been waiting.
- A team node (it has `audience:`) is listed under each audience member who has not answered, but only while the policy is not met. Do not list a member who is in `closed_with_missing`. Show its policy and deadline, for example `RF-pay#N3 · Which payment methods? · quorum-2 · deadline 2026-12-12`.
- List a team node as "past deadline" when its `deadline:` is earlier than today and the policy is not met. Name who is missing. Suggest `closed_with_missing:` only to the tree author, and do not write it.
- A node whose `closed_with_missing:` lists the whole audience has no answers and no `answer:`. It is settled once it has `out_of_scope:` or `no_requirement:`. List it as settled, not open.
- Once the policy is met, a node whose answers differ and that has no `decision: vote:` needs a vote. List it for `req-decide`.
- An unchecked `- [ ]` under `## Open questions` in an older requirement file is an open point too. Tell the user to move it into a refine node.

### 7. Close the trees

A tree can close when every node is answered and leads to children, requirements, cuts or a `no_requirement:` reason, and no finding on its requirements is without a decision.
1. Name the trees that can close and ask the author. A closed tree takes no new question and no other edit.
2. With their agreement, set the refine file's `status: closed`.
3. A tree with an open node, or with an undecided finding, stays open. Say what it waits for.
3a. **The person who asked.** The tree's `source:` names an inbox file, and that file's name starts with the handle of the person who asked. When that person is not the tree's `author:`, ask whether they read the finished statements against the `## Request`. Write `confirmed_by: <handle>` into the header of the refine file only when the user says that they did. Without the line `pr-text` says `not confirmed` for that tree, and the person who approves the pull request sees it.
4. **Opening a tree again.** A finding of this review or of `req-compare`, or a `merge` in `req-decide`, may need a new question or another answer in a tree that is already closed. `sh tools/req.sh impact <ID>` says on its `baseline:` line whether a requirement is in a baseline (a `req/<X>` tag).
   - No requirement of the tree is in a baseline: the author may open the tree again. With their agreement, set `status: open` on the refine file and set the tree's `approved` requirements back to `draft`; the check fails on an approved requirement whose tree is open. Leave their `release:` as it is: the compile of that release then fails until the requirement is approved again or the author clears the field. `req-write` asks the question and changes the text. Then this skill reviews the changed requirements, closes the tree and records the approval again.
   - A requirement of the tree is in a baseline: the check fails on every change of the refine file. The work is a `change`: `req-write` writes a new requirement with `supersedes:`, from a new tree.

### 8. Approve for a release

Approval is the author's statement that a requirement is ready. It takes effect when a teammate approves the pull request. In mode solo (`mode: solo` in `<req-root>/req.config`) nobody else approves: it takes effect when the author's approval record is committed (`req-decide`, last step).
1. List the reviewed requirements of this branch that are still `draft` and whose tree is closed.
2. Ask the author which of them are approved, and for which release. Show the release names already in use (`release:` fields and `<req-root>/releases/`). A name sorts in time order, for example `2026-S50`. Do not pick the requirements or the release. For a requirement from a tree with `lane: small`, say that there are two ways: the planned release, which is compiled later with the rest; or a release of its own, for example `2026-S50.1` after `2026-S50`, whose file is compiled on this branch and goes into the same pull request. The author picks.
3. For each one they name, set `status: approved` and `release: <X>`. Change nothing else.
4. A requirement with lines under `## Assumptions` needs `review_by:`. Ask the author for the release that revisits the assumption and write it.
5. Run `sh tools/req.sh check`. A requirement the author leaves as `draft` stays out of every release; say so.

## Do not

- Review requirements you wrote in this session while a reviewer agent or a fresh session is available.
- Change, drop or add a reviewer's finding, or give a score.
- Edit requirement text without the author's agreement, or fill a missing value yourself.
- Write `decision: keep:`, a row of `accepted.md` or `confirmed_by:`, close a tree, open a closed tree again or set `status: approved`, `release:` or `review_by:` without the author saying so.
- Change the check, the lists or the tools to make the check pass.
- Answer refine nodes yourself, or for anyone in an audience.
- Commit or push without asking the user.

## Result

Tell the user, in this order:
1. The check result: errors and warnings.
2. The review: the report path, the round, who reviewed (`subagent`, `session` or `inline`), the findings per requirement with their kind, and what the author decided for each.
3. The open nodes by owner and by missing audience member, and the past-deadline team nodes.
4. The trees closed, the trees opened again and the trees that stay open, with the reason.
5. The requirements approved with their release, and the ones left as `draft`.
6. Next step: `req-write` for `ask` findings and open nodes; otherwise commit the changes (ask first), then `req-compare`.
