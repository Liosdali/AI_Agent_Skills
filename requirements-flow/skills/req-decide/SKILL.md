---
name: req-decide
description: Helps people settle comparison findings. Light findings get a decision from the PR author. Full findings get an options file and a vote run with the tally script.
argument-hint: "[finding or CONFLICT-slug]"
---

# Settle findings

Target: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

## Steps

1. Read this branch's comparison report, `<req-root>/reports/<branch with / replaced by ->.md`, and find the findings without a `decision:`. Other files in `reports/` are not this PR's report. A conflict in a refine team node has no report finding: it starts from the node (step 3), and `decision: vote: CONFLICT-<slug>` goes on that node in the refine file. Each finding has a `path:`; if in doubt, run `sh tools/req.sh path <ID...>` again.
2. Light findings: explain the four choices to the PR author (`merge`, `cancel`, `depend`, `accepted-difference`) with the consequence of each. Write the choice the author names into `decision:`. Do not choose for them. Any teammate can move a light finding to the full path: write its `options.md` (step 3), then set `decision: vote: CONFLICT-<slug>`.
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
9. Run `sh tools/req.sh check --base origin/main` and report the result. The check recomputes `result.md` from the committed votes and `facilitator.md`; a result that does not match fails.

## Do not

- Write a vote or a grade for anyone, or write another person's vote file.
- Reject an objection yourself. The facilitator judges it; you may give a hint if asked.
- Edit `result.md`, `summary-*.md` or `<req-root>/releases/**`.
- Invent facts in `options.md`.
- Commit or push without asking the user.

## Result

Tell the user: the decisions written, the conflicts opened, the tally status and what each person still has to do.
