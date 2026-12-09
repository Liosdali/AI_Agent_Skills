---
name: req-compare
description: Compares the requirements changed on this branch with the base branch and with other people's unmerged branches, and writes the comparison report. Works on any Git host. The report advises; people decide.
argument-hint: "[base ref]"
---

# Compare requirements and write the report

Base ref: $ARGUMENTS (default: `origin/main`)

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

## Steps

1. Commit requirement changes first. `compare-hash` and `check --base` refuse to run while `<req-root>/reqs` has uncommitted changes, and `check --base` also while `<req-root>/refine` has. If `git status --porcelain -- <req-root>/reqs <req-root>/refine` prints anything, stop and ask the user to commit or discard those changes.
2. Run `git fetch origin`. It brings the base and every other branch on the remote, on any Git host. If the base ref is missing, stop and tell the user. If the fetch fails, go on and write `open_work: not checked` in step 6.
3. Run `sh tools/req.sh compare-hash --base <base>`. Keep the `base_hash` and `head_hash` lines.
4. Run `sh tools/req.sh candidates --base <base> --remote`. The script narrows the set, with the same result on every machine. It prints each changed requirement ID, and under it the requirements that share its area, its screen, a dependency, a glossary term or several words:
   - `  <ID> · <reasons>`: a requirement on the base or on this branch.
   - `  <branch>:<ID> · <reasons>`: a requirement that exists only on another unmerged branch. This is other people's open work, whether or not it has a pull request.

   Compare only these pairs. Do not add candidates of your own, and do not drop any.
5. Get the text of each candidate on another branch: `git show <branch>:<req-root>/reqs/<area>/<ID>.md`. Do not check that branch out.
6. Record the other branches. Run `sh tools/req.sh summary --remote --base <base>`; the lines that end with `[<branch>@<sha>]` name them. Write `open_work: [<branch>@<sha>, ...]`, or `open_work: none` when there are none.
7. Dispatch the `req-reviewer` agent with the requirements root, the changed IDs, the candidate IDs and the text of each candidate from another branch, with its branch name. It returns findings only, each with a quote from both requirements. If you have no subagent tool, do the comparison yourself: read `req-reviewer.md` in this skill's folder (or the plugin's `agents/req-reviewer.md`) and follow it, with the same inputs and the same output.
8. For each finding, run `sh tools/req.sh path <ID...>` with the IDs in its `ids:` line and copy the result (`light` or `full`) into `path:`.
9. Write `<req-root>/reports/<branch with / replaced by ->.md`. Use exactly this shape; the check rejects any other `###` heading. `ids:` needs the square brackets and only IDs that exist on this branch or the base. A requirement from another branch goes into `elsewhere:`; leave that line out when there is none.

   ```markdown
   ---
   base_ref: origin/main
   base_hash: <from compare-hash>
   head_hash: <from compare-hash>
   open_work: [origin/feat-y@<sha>]       # or: none, or: not checked
   ---
   ## Compared set
   - changed: <IDs>
   - candidates: <IDs>

   ### F1 · duplicate | overlap | conflict | dependency | term
   ids: [<ID>, <ID>]
   elsewhere: [<branch>:<ID>]
   <ID>: "<exact words from this requirement>"
   <ID>: "<exact words from the other requirement>"
   <one line: why they fall in this category>
   path: light | full
   decision:
   ```

   - Pick one kind and one path per finding. Copy the reviewer's quotes unchanged. Drop a finding that has no quote from both requirements.
   - When the report already exists, keep the decisions people made: a new finding with the same kind, the same set of IDs and the same `elsewhere:` as an old finding gets the old finding's `decision:` copied over unchanged. Only findings that are new leave `decision:` empty.
10. Run `sh tools/req.sh check --base <base>` and report the result. A report is stale when the requirement files change afterwards; run this skill again then.

## Do not

- Fill `decision:` for a new finding or pick a winner. Carrying over an existing decision as in step 9 is not deciding.
- Choose the candidates yourself. The script lists them.
- Treat the report as complete: recall for conflicts that involve three or more requirements is weak. Say so.
- Edit requirement files, or check out another person's branch.
- Commit or push without asking the user.

## Result

Tell the user, in this order:
1. The report path and the number of findings per category and path.
2. The decisions carried over.
3. The other branches that were compared (`open_work`), or that they were not checked.
4. To tell others: for each finding with `elsewhere:`, the branch, the requirement and its `author:`. That person does not see this report; the user tells them.
5. Next step: `req-decide` when a finding has no decision. Otherwise open the pull request; `sh tools/req.sh pr-text --base <base>` prints its description.
