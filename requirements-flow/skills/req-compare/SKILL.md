---
name: req-compare
description: Compares the requirements changed on this branch with main and open pull requests, and writes the comparison report. The report advises; people decide.
argument-hint: "[base ref]"
---

# Compare requirements and write the report

Base ref: $ARGUMENTS (default: `origin/main`)

Run all commands from the repo root. Paths below are relative to the requirements root.

## Steps

1. Run `git fetch origin`. If the base ref is missing, stop and tell the user.
2. Run `sh tools/req.sh compare-hash --base <base>`. Keep the `base_hash` and `head_hash` lines.
3. Collect the changed requirement IDs (`git diff --name-only <base>...HEAD -- reqs`).
4. Narrow the candidates: requirements on the base in the same area, requirements sharing glossary terms, and `depends_on` neighbours.
5. Open PRs. If `gh` is available, run `gh pr list --json number,headRefOid`, then `git fetch origin pull/<n>/head` for each and add its changed requirements to the candidates. Record them as `open_prs: [#<n>@<sha>, ...]`. If `gh` is missing or fails, write `open_prs: not checked`.
6. Dispatch the `req-reviewer` agent with the changed IDs and the candidate IDs. It returns findings only.
7. For each finding, run `sh tools/req.sh path <ID...>` with the involved IDs and copy the result (`light` or `full`) into `path:`.
8. Write `reports/<branch with / replaced by ->.md`:

   ```markdown
   ---
   base_ref: origin/main
   base_hash: <from compare-hash>
   head_hash: <from compare-hash>
   open_prs: [#12@<sha>]       # or: not checked
   ---
   ## Compared set
   - changed: <IDs>
   - candidates: <IDs>

   ### F1 · duplicate | overlap | conflict | dependency
   ids: [<ID>, <ID>]
   <two-line explanation>
   path: light | full
   decision:
   ```

   Leave `decision:` empty.
9. Run `sh tools/req.sh check --base <base>` and report the result. A report is stale when the requirement files change afterwards; run this skill again then.

## Do not

- Fill `decision:` or pick a winner.
- Treat the report as complete: recall for multi-requirement conflicts is weak. Say so.
- Edit requirement files.
- Commit or push without asking the user.

## Result

Tell the user: the report path, the number of findings per category and path, whether open PRs were checked, and that every finding now needs a decision (`req-decide`).
