---
name: req-decide
description: Helps people settle comparison findings. Light findings get a decision from the PR author; a conflict takes only merge, cancel or a vote. Full findings get an options file and a vote run with the tally script; one person, or a team of two, uses a one-file decision record. Prints the pull-request description and, in mode solo, records the author's approval.
argument-hint: "[finding or CONFLICT-slug]"
---

# Settle findings

Target: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

Before the first step, run `sh tools/req.sh version --need 2.6.0`. If it fails, whatever it prints, stop: the `tools/` folder of this repo is older than this skill. Tell the user to update it (kit README, "Update an installed repo").

Language: `lang:` in `<req-root>/req.config` names the language of the requirement text. What you write into requirement files, refine files and reports is in that language. Keys, labels, statuses and commands stay as the kit writes them (`status: draft`, `[AC1]`, `(test: unit)`, `decision: merge`), and a quote is never translated. With `lang: tr`, read `writing-tr.md` in the `req-write` skill folder (next to this skill's folder) before you write Turkish text. Talk to the user in the language they write in.

The base is the branch this work will be merged into, as a ref that exists here: `origin/main` by default, the local `main` in a repo without a remote. If you cannot tell, ask the user. `<base>` below is that ref.

Read `mode:` in `<req-root>/req.config` (`team` when the line is missing) and count the members in `<req-root>/team.md`; a row with `role: stakeholder` is not counted. They decide how a full finding is settled (step 3) and who approves the pull request (step 12).

People with `role: stakeholder` in `team.md` answer questions and decide nothing here: they are not in the electorate of a vote, and their handle does not go into `decided_by:`, `decider:` or `approve --by`. When a decision needs what such a person knows, ask them through a refine node (`req-write`), and let the team decide with the answer.

## Steps

1. Read this branch's comparison report, `<req-root>/reports/<branch with / replaced by ~>.md` (an older one has `-` in place of `~`), and find the findings without a `decision:`. Other files in `reports/` are not this PR's report. A conflict in a refine team node has no report finding: it starts from the node (step 3), and `decision: vote: CONFLICT-<slug>` goes on that node in the refine file. Each finding has a `path:`; if in doubt, run `sh tools/req.sh path --kind <kind> <ID...>` again.
2. Light findings: show the quotes of the finding and explain the choices that its kind allows, with the consequence of each. Write the choice the author names into `decision:`. Do not choose for them.
   - `merge`: the two become one requirement. The author names the requirement that keeps the merged text. `sh tools/req.sh impact <ID>` says on its `baseline:` line whether a requirement is in a baseline (a `req/<X>` tag); that decides the way:
     - Neither is in a baseline: write the merged text into the file that keeps it, and set the other to `status: cancelled`.
     - Only the other one is in a baseline: write the merged text into the file that keeps it, add `supersedes: <the other ID>` there, and set the other to `status: superseded`.
     - The one that keeps the text is in a baseline: its file is frozen. The merged text is a new requirement that supersedes both. It goes through `req-write` as a `change`.

     The merged text uses only answers that the refine trees of the two already hold. If it needs another answer, the tree is opened again first (`req-check`, step 7.4). That works until a requirement of the tree is in a baseline; after that the question goes through `req-write` as a `change`. The merged text is new text: run `req-check`, then `req-compare`.
   - `cancel`: one of them gets `status: cancelled`. The author names which.
   - `depend`: both stay, and one lists the other in `depends_on`.
   - `accepted-difference`: both stay as they are. The team accepts that they differ.

   Which choices a kind allows:
   - `duplicate`, `overlap`, `dependency`, `term`: all four. For a `term` finding, `merge` means one name: the author names the term, the requirements are rewritten with it, and you propose the glossary row (`term`, `definition`, `forbidden`). Add the row only when the user agrees.
   - `conflict`: only `merge` or `cancel`, or a vote. Two requirements that cannot both be satisfied may not both stay, so the check rejects `depend` and `accepted-difference`. If the author says that both hold, the texts do not say when each applies: rewrite them with a condition that separates them (through `req-write` when they are baselined), then run `req-check` and `req-compare` again. The condition is an answer: when no tree holds it, it is asked first, as under `merge`.

   A finding with `elsewhere:` involves a requirement on another person's unmerged branch. The author here decides only about their own requirement. Write a message for the other author into the summary (Result 3); do not edit their branch.

   Any teammate can move a light finding to the full path: write its `options.md` (step 3), then set `decision: vote: CONFLICT-<slug>`.
3. Full findings. In mode solo a vote has nobody to count: write a decision record (step 3a). A team of two may write a decision record too, or vote. A team of three or more votes; a decision record is theirs only after a vote that ended without a winner (step 7a). For a vote, write `<req-root>/decisions/CONFLICT-<slug>/options.md` with options A, B, ... Each option lists facts only (affected requirements, quality issues). No scores, no recommendation. Use exactly this shape; `tally --start` reads the frontmatter and each section's `affects:` line, and the brackets are required:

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
   **3a. Decision record.** One file settles the finding: `<req-root>/decisions/DECISION-<slug>.md`. A light finding may take it too. Use exactly this shape:

   ```markdown
   ---
   decision: DECISION-<slug>
   date: 2026-12-09
   options: [A, B]
   chosen: A
   decided_by: [<handle>]
   ---
   ## Context
   F1: REQ-x and REQ-y give two limits for the same refund. Both cannot hold.

   ## A
   affects: [REQ-x]
   The order total stays the limit.

   ## B
   affects: [REQ-y]
   A fixed limit of 500.00 EUR.

   ## Result
   A. The order total is the amount the shop received.
   ```

   - You write `## Context` and one section per option, with facts only: no score, no recommendation. `affects:` lists the requirements that the option keeps or changes. Show them to the person.
   - The person names the option and gives the reason. Only then write `chosen:`, `decided_by:` and `## Result`, with their handle and in their words. Until then leave `chosen:` empty; the check fails on it.
   - Mode solo: `decided_by:` holds the one handle. A team of two: it holds both handles, and each of the two commits the file once with their `team.md` email; the second person adds a line under `## Result` and commits. The check fails until both commits exist.
   - Set `decision: record: DECISION-<slug>` on the finding. Ask to commit the record: the check reads the committed file.
   - Then do what the chosen option says, as for a light decision (step 2): the other requirement is cancelled, merged or rewritten by its author. A decision record keeps no objection and asks for no `review_by:`.

   Steps 4 to 9 are for a vote.
4. Run `sh tools/req.sh tally CONFLICT-<slug> --start`. It assigns the facilitator and writes `facilitator.md` with the electorate and the deadline of the round: five business days from today, or the `vote_days:` of `req.config`. The electorate is `team.md`, or the `electorate:` list when `options.md` has one (the facilitator comes from that list). Nobody edits `electorate:` or `deadline:`: the check works both out again, from `team.md` of the base branch, and fails when they differ. Tell the voters the deadline. Once `options.md` exists, set `decision: vote: CONFLICT-<slug>` on the finding, or on the refine node for a team-node conflict.
5. Explain the vote file. Each voter writes only their own `<req-root>/decisions/CONFLICT-<slug>/r1/<handle>.md` and commits it to the PR's own branch with their `team.md` email, or with an address in their `aliases` column. Read `vote_identity:` in `req.config` and tell the voters what it asks: `email` (the default) reads the author e-mail of the commit; `committer` reads the committer e-mail too, so each person makes the commit themselves; `signed` also needs a signature that Git verifies:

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
   - `--status` shows who voted, the quorum and the deadline. A round closes with two thirds of the electorate, after two business days or once everyone voted.
   - After the deadline a round closes with the votes it has. With at least half of the electorate, and at least two votes, the result stands and `result.md` says `quorum: reduced`. With fewer, the result is `no-quorum` (step 7a).
   - An option wins only with support: most voters graded it, and its median is 3 (can accept) or more. Without such an option round 1 opens round 2, and round 2 ends `undecided` (step 7a).
   - The facilitator edits `rejected:` by hand. The kit's Claude Code settings deny an agent this file, because its `electorate:` line says who counts.
7. After a `tied` result, the facilitator starts a new conflict folder (for example `CONFLICT-<slug>-2`) with a merged option. Help write its `options.md`, run `--start` for it and point the finding's decision to it.

   **7a. A vote without a winner.** `result.md` says `status: no-quorum` (too few people voted by the deadline) or `status: undecided` (no option had support, in round 2 too). The pull request does not wait for ever: one person decides. That is the facilitator of the vote, or the handle on the `decider:` line of `req.config`; `tally` and `status` name them.
   - They write a decision record as in step 3a, with one more frontmatter line, `after: CONFLICT-<slug>`, and their handle alone in `decided_by:`. They commit the file themselves, with their `team.md` email.
   - Set `decision: record: DECISION-<slug>` on the finding, in place of `vote: CONFLICT-<slug>`.
   - When that person is not in this session, stop and say who must act. Do not write `chosen:` for them.
   - The other way out: the team votes again in a new folder with other options, as after a tie.
8. After a decided result on a team node, copy the winner's `answer:` text from `options.md` into the node's `answer:` in the refine file, then resolve the node (`children:`, `reqs:`, `out_of_scope:` or `no_requirement:`). The check fails when they differ.
9. After a decided result, read `review_required:` in `result.md`. It lists the requirements of the winning option when an objection against that option was kept (`## Objections kept` in the same file). Each of them needs `review_by:`, the release in which the team reads the requirement again together with the kept objection.
   - Ask the author of each listed requirement for that release, and write it into the requirement's `review_by:`. Change nothing else in the file.
   - Show them the usual answer, the next release: the first release name after the requirement's own `release:` in the order of names (`2026-S51` after `2026-S50`). `sh tools/req.sh status` lists the releases in use. For a requirement without a `release:`, it is the release after the one the author plans for it. Do not pick it for them.
   - Until the field is set, the check fails with `kept objections; set review_by on <ID>`. `review_by` may change on a baselined requirement too, and it makes no review and no comparison stale.
10. Run `sh tools/req.sh check --base <base>` and report the result. In mode solo one error is expected on a branch that approves a requirement: `no approval record`. Step 12 writes that record; fix every other error first. The check recomputes `result.md` from the committed votes and `facilitator.md`; a result that does not match fails. A `result.md` that the base branch already holds is taken as it is: it was checked when it was merged, and after a squash merge its vote files no longer carry their voters' commits. A decision that changed a requirement's text (`merge`, a rewrite) makes the review and the comparison stale: run `req-check`, then `req-compare`.
11. When every finding has a decision and the check passes, run `sh tools/req.sh pr-text --base <base>` and give its output to the user as the pull-request description. It lists the requirements added and changed, the cuts, the skipped inbox items, the assumptions, the review findings the author kept and the comparison decisions. Do not open the pull request unless the user asks; how to open one depends on the Git host.
12. Mode solo only: the approval. Nobody else approves this pull request, so the author does, and the script records it.
    - Show the `pr-text` output and ask the author one question: do they approve these requirements for merge? Ask it alone, and do not take an earlier yes for it.
    - After a yes, run `sh tools/req.sh approve --base <base> --by <handle>`. It refuses while the check has another error. It writes `<req-root>/reports/approval/<branch with / replaced by ~>.md` with the hash of each approved text.
    - Ask to commit the record, then run `sh tools/req.sh check --base <base>` again.
    - A text that changes after the approval makes the record stale: the text is reviewed, compared and approved again.
    - A branch that approves no requirement needs no record; `approve` prints `nothing to approve`.

## Do not

- Write a vote or a grade for anyone, or write another person's vote file.
- Settle a `conflict` with `depend` or `accepted-difference`, or reword a requirement to make a finding go away without the author saying so.
- Edit another person's branch.
- Reject an objection yourself. The facilitator judges it; you may give a hint if asked.
- Set `review_by:` to a release the author did not name, or open a closed tree again without the author saying so.
- Run `approve`, or write `chosen:`, `decided_by:` or the `## Result` of a decision record, before the person said so in this session. Edit a file under `<req-root>/reports/approval/`.
- Edit `result.md`, `summary-*.md` or `<req-root>/releases/**`.
- Invent facts in `options.md`.
- Commit or push without asking the user.

## Result

Tell the user, in this order:
1. The decisions written, the conflicts opened, the decision records written and each `review_by:` set after a vote.
2. The tally status with its deadline, and what each person still has to do.
3. To tell others: for each finding with `elsewhere:`, a ready-to-send message to the author of that requirement, with both IDs, both quotes, the kind and the decision taken here.
4. The check result.
5. Next step: `req-check` and `req-compare` when a decision changed a requirement's text; the votes that are still open; otherwise open the pull request with the `pr-text` description and ask a teammate to approve it. In mode solo there is no teammate: once the approval record is committed, the author merges the branch, through a pull request or locally. After the merge, `req-compile` builds the release.
