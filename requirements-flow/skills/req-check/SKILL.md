---
name: req-check
description: Runs the requirement check, has an independent reviewer judge the changed requirements and records that review, lists open refine nodes by owner, closes finished question trees and records which requirements the author approves for a release.
argument-hint: "[requirement IDs, or base ref]"
---

# Check, review and approve requirements

Scope: $ARGUMENTS (default: the requirements changed on this branch against `origin/main`)

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

The reviewer judges, the author decides, the script gates. You carry the findings between them. You do not judge your own drafts and you do not decide for the author.

## Steps

### 1. Script check

Run `sh tools/req.sh check`. Report every error and warning as printed. The script already fails on sizes, labels, refine links and closed trees. Do not repeat those checks in the review. Fix errors only after the user agrees.

### 2. What to review

The base is the branch this work will be merged into, as a ref that exists here: `origin/main` by default, the local `main` in a repo without a remote. If you cannot tell, ask the user.

Run `sh tools/req.sh review-hash --base <base>`, or `sh tools/req.sh review-hash <ID...>` for IDs the user named. Each line is `<ID> <hash>`: a requirement that is new, whose text changed, or that becomes approved on this branch. Keep the lines. With `nothing to review`, go to step 6.

Read the existing report, if any: `<req-root>/reports/review/<branch with / replaced by ->.md`. A requirement whose hash is already under its `## Reviewed` needs no new review; its findings stand.

### 3. Independent review

Dispatch the `req-quality-reviewer` agent. Give it the requirements root, the IDs to review, the `check` warnings on those files and, when a report exists, its findings with their decisions. It returns findings only.

The reviewer must not be the session that wrote the requirements: an author reads what they meant, not what the file says. If you have no subagent tool, tell the user that a fresh session gives an independent review. If they want to go on here, do the review yourself: read `req-quality-reviewer.md` in this skill's folder (or the plugin's `agents/req-quality-reviewer.md`), follow it with the same inputs and the same output, and write `reviewer: inline` in the report.

### 4. Write the report

Write `<req-root>/reports/review/<branch with / replaced by ->.md`. Use exactly this shape; the check rejects any other `###` heading, and each `## Reviewed` line needs the ID and its hash from step 2:

```markdown
---
base_ref: origin/main
round: 1
reviewer: subagent          # or: inline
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

- The criterion is one of `necessary`, `singular`, `unambiguous`, `complete`, `verifiable`, `feasible`, `leaf`, `consistent`. The kind is `fix` or `ask`.
- Copy the reviewer's findings unchanged. Do not drop, soften or add one.
- List every requirement of step 2 under `## Reviewed`, also one without findings. Keep the lines and the findings of requirements whose hash did not change.
- Write `None.` under `## Findings` when there are none. Leave out `## Warnings` and `## Previous findings` when they are empty.
- `decision:` stays empty until the author decides (step 5).

### 5. Settle each finding with the author

Show the findings, grouped by requirement. Each one ends in one of three ways, and the author picks:

- **`fix`: change the wording.** Show the suggested wording. Change the requirement only after the author agrees, and use only information that is in the file or its refine tree.
- **`ask`: answer the question.** The missing information is a decision. Add a node to the refine tree with the reviewer's question and an `owner:`; `req-write` asks it and then rewrites the requirement. Do not fill in a value yourself, and do not take the reviewer's wording as an answer.
- **Keep the text.** The author disagrees with the finding. Write `decision: keep: <reason>` with the author's reason, in their words. Never write `keep:` on your own.

After the changes:
1. Run `sh tools/req.sh check`, then `review-hash` again. A requirement whose hash changed needs a new review. Apply all agreed changes first, then review once.
2. Run step 3 for those requirements only, with the earlier findings as input. Write the report again with `round:` one higher and the new hashes. A finding the author kept stays under `## Findings` with its decision. A finding that is resolved moves to `## Previous findings` as one line. A finding that is still there comes back as a new finding. Number new findings after the highest number in the report.
3. After round 3, stop the loop. Tell the author which findings are left. Each of them is kept with a reason, or goes to the team as a team question (`req-write` step 6a). The author picks.

### 6. Open nodes

List the open refine nodes (in `<req-root>/refine/`), grouped by owner. Show a node as `RF-<slug>#N<k> · <question>`. A node without an owner goes under "no owner". `sh tools/req.sh status` prints the same facts; use it to cross-check.
- A team node (it has `audience:`) is listed under each audience member who has not answered, but only while the policy is not met. Do not list a member who is in `closed_with_missing`. Show its policy and deadline, for example `RF-pay#N3 · Which payment methods? · quorum-2 · deadline 2026-12-12`.
- List a team node as "past deadline" when its `deadline:` is earlier than today and the policy is not met. Name who is missing. Suggest `closed_with_missing:` only to the tree author, and do not write it.
- A node whose `closed_with_missing:` lists the whole audience has no answers and no `answer:`. It is settled once it has `out_of_scope:` or `no_requirement:`. List it as settled, not open.
- Once the policy is met, a node whose answers differ and that has no `decision: vote:` needs a vote. List it for `req-decide`.
- An unchecked `- [ ]` under `## Open questions` in an older requirement file is an open point too. Tell the user to move it into a refine node.

### 7. Close the trees

A tree can close when every node is answered and leads to children, requirements, cuts or a `no_requirement:` reason, and no finding on its requirements is without a decision.
1. Name the trees that can close and ask the author. `closed` is final: after it, a change to a requirement of the tree is a `change` with `supersedes:`.
2. With their agreement, set the refine file's `status: closed`.
3. A tree with an open node, or with an undecided finding, stays open. Say what it waits for.

### 8. Approve for a release

Approval is the author's statement that a requirement is ready. It takes effect when a teammate approves the pull request.
1. List the reviewed requirements of this branch that are still `draft` and whose tree is closed.
2. Ask the author which of them are approved, and for which release. Show the release names already in use (`release:` fields and `<req-root>/releases/`). A name sorts in time order, for example `2026-S50`. Do not pick the requirements or the release.
3. For each one they name, set `status: approved` and `release: <X>`. Change nothing else.
4. A requirement with lines under `## Assumptions` needs `review_by:`. Ask the author for the release that revisits the assumption and write it.
5. Run `sh tools/req.sh check`. A requirement the author leaves as `draft` stays out of every release; say so.

## Do not

- Review requirements you wrote in this session while a reviewer agent or a fresh session is available.
- Change, drop or add a reviewer's finding, or give a score.
- Edit requirement text without the author's agreement, or fill a missing value yourself.
- Write `decision: keep:`, close a tree or set `status: approved`, `release:` or `review_by:` without the author saying so.
- Change the check, the lists or the tools to make the check pass.
- Answer refine nodes yourself, or for anyone in an audience.
- Commit or push without asking the user.

## Result

Tell the user, in this order:
1. The check result: errors and warnings.
2. The review: the report path, the round, who reviewed (`subagent` or `inline`), the findings per requirement with their kind, and what the author decided for each.
3. The open nodes by owner and by missing audience member, and the past-deadline team nodes.
4. The trees closed and the trees that stay open, with the reason.
5. The requirements approved with their release, and the ones left as `draft`.
6. Next step: `req-write` for `ask` findings and open nodes; otherwise commit the changes (ask first), then `req-compare`.
