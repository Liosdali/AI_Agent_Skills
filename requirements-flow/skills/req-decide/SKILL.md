---
name: req-decide
description: Helps people settle comparison findings. Light findings get a decision from the PR author; a conflict takes only merge, cancel or a vote. Full findings get an options file and a vote run with the tally script. Prints the pull-request description.
argument-hint: "[finding or CONFLICT-slug]"
---

# Settle findings

Target: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

## Steps

1. Read this branch's comparison report, `<req-root>/reports/<branch with / replaced by ->.md`, and find the findings without a `decision:`. Other files in `reports/` are not this PR's report. A conflict in a refine team node has no report finding: it starts from the node (step 3), and `decision: vote: CONFLICT-<slug>` goes on that node in the refine file. Each finding has a `path:`; if in doubt, run `sh tools/req.sh path <ID...>` again.
2. Light findings: show the quotes of the finding and explain the choices that its kind allows, with the consequence of each. Write the choice the author names into `decision:`. Do not choose for them.
   - `merge`: the two become one requirement. One file keeps the merged text; the other gets `status: cancelled` (or `superseded` when it is baselined). The merged text is new text: run `req-check` again.
   - `cancel`: one of them gets `status: cancelled`. The author names which.
   - `depend`: both stay, and one lists the other in `depends_on`.
   - `accepted-difference`: both stay as they are. The team accepts that they differ.

   Which choices a kind allows:
   - `duplicate`, `overlap`, `dependency`, `term`: all four. For a `term` finding, `merge` means one name: the author names the term, the requirements are rewritten with it, and you propose the glossary row (`term`, `definition`, `forbidden`). Add the row only when the user agrees.
   - `conflict`: only `merge` or `cancel`, or a vote. Two requirements that cannot both be satisfied may not both stay, so the check rejects `depend` and `accepted-difference`. If the author says that both hold, the texts do not say when each applies: rewrite them with a condition that separates them (through `req-write` when they are baselined), then run `req-check` and `req-compare` again.

   A finding with `elsewhere:` involves a requirement on another person's unmerged branch. The author here decides only about their own requirement. Write a message for the other author into the summary (Result 3); do not edit their branch.

   Any teammate can move a light finding to the full path: write its `options.md` (step 3), then set `decision: vote: CONFLICT-<slug>`.
3. Full findings: write `<req-root>/decisions/CONFLICT-<slug>/options.md` with options A, B, ... Each option lists facts only (affected requirements, quality issues). No scores, no recommendation. Use exactly this shape; `tally --start` reads the frontmatter and each section's `affects:` line, and the brackets are required:

   ```markdown
   ---
   conflict: CONFLICT-<slug>
   options: [A, B]
   ---
   ## A
   affects: [REQ-x]
   <facts about option A>

   ## B
   affects: [REQ-y]
   <facts about option B>
   ```
   For a conflict in a team node (answers that differ), use the node's audience as the electorate. Add `electorate: [<audience>]` to the frontmatter, give each option `affects: []` and write one option per distinct answer. Put the answer's exact text in `answer: <text>` under the option heading. Quote a text that holds `#` or `,`. Do not list an answer twice.

   Example for a team node:

   ```markdown
   ---
   conflict: CONFLICT-pay-methods
   options: [A, B]
   electorate: [ayse, mehmet, zeynep]
   ---
   ## A
   affects: []
   answer: card

   ## B
   affects: []
   answer: "bank transfer, cash"
   ```
4. Run `sh tools/req.sh tally CONFLICT-<slug> --start`. It assigns the facilitator and writes `facilitator.md`; the electorate is `team.md` at this moment, or the `electorate:` list when `options.md` has one (the facilitator comes from that list). Once `options.md` exists, set `decision: vote: CONFLICT-<slug>` on the finding, or on the refine node for a team-node conflict.
5. Explain the vote file. Each voter writes only their own `<req-root>/decisions/CONFLICT-<slug>/r1/<handle>.md` and commits it to the PR's own branch with their `team.md` email:

   ```markdown
   ---
   voter: <handle>
   round: 1
   ---
   ## A
   grade: 4
   ## B
   grade: 1
   consequence: ...
   evidence: ...
   alternative: ...
   ```

   Grades: 5 full support, 4 support, 3 can accept, 2 concern (needs `reason:`), 1 objection (needs `consequence:`, `evidence:`, `alternative:`), 0 abstain. A grade 1 missing a field counts as 2.
6. On request, run `sh tools/req.sh tally CONFLICT-<slug> --status` and show it. Only the facilitator closes a round. Before `--close`, the facilitator records each objection they reject in `facilitator.md` as `rejected: [<handle>:<option>, ...]`; a rejected objection counts as grade 2. When round 1 closes into round 2, the script writes `rejected_r1:` into `facilitator.md` (the rejections round 1 used); the facilitator does not edit it, and later `rejected:` entries count for round 2 only. On request, run `sh tools/req.sh tally CONFLICT-<slug> --close` and show `result.md` or `summary-r1.md`.
7. After a `tied` result, the facilitator starts a new conflict folder (for example `CONFLICT-<slug>-2`) with a merged option. Help write its `options.md`, run `--start` for it and point the finding's decision to it.
8. After a decided result on a team node, copy the winner's `answer:` text from `options.md` into the node's `answer:` in the refine file, then resolve the node (`children:`, `reqs:`, `out_of_scope:` or `no_requirement:`). The check fails when they differ.
9. Run `sh tools/req.sh check --base origin/main` and report the result. The check recomputes `result.md` from the committed votes and `facilitator.md`; a result that does not match fails. A decision that changed a requirement's text (`merge`, a rewrite) makes the review and the comparison stale: run `req-check`, then `req-compare`.
10. When every finding has a decision and the check passes, run `sh tools/req.sh pr-text --base origin/main` and give its output to the user as the pull-request description. It lists the requirements added and changed, the cuts, the skipped inbox items, the assumptions, the review findings the author kept and the comparison decisions. Do not open the pull request unless the user asks; how to open one depends on the Git host.

## Do not

- Write a vote or a grade for anyone, or write another person's vote file.
- Settle a `conflict` with `depend` or `accepted-difference`, or reword a requirement to make a finding go away without the author saying so.
- Edit another person's branch.
- Reject an objection yourself. The facilitator judges it; you may give a hint if asked.
- Edit `result.md`, `summary-*.md` or `<req-root>/releases/**`.
- Invent facts in `options.md`.
- Commit or push without asking the user.

## Result

Tell the user, in this order:
1. The decisions written and the conflicts opened.
2. The tally status and what each person still has to do.
3. To tell others: for each finding with `elsewhere:`, a ready-to-send message to the author of that requirement, with both IDs, both quotes, the kind and the decision taken here.
4. The check result.
5. Next step: `req-check` and `req-compare` when a decision changed a requirement's text; the votes that are still open; otherwise open the pull request with the `pr-text` description and ask a teammate to approve it. After the merge, `req-compile` builds the release.
