---
name: req-compare
description: Compares the requirements changed on this branch with main and open pull requests, and writes the comparison report. The report advises; people decide.
argument-hint: "[base ref]"
---

# Compare requirements and write the report

Base ref: $ARGUMENTS (default: `origin/main`)

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

## Steps

1. Commit requirement changes first. `compare-hash` and `check --base` refuse to run while `<req-root>/reqs` has uncommitted changes, and `check --base` also while `<req-root>/refine` has. If `git status --porcelain -- <req-root>/reqs <req-root>/refine` prints anything, stop and ask the user to commit or discard those changes.
2. Run `git fetch origin`. If the base ref is missing, stop and tell the user.
3. Run `sh tools/req.sh compare-hash --base <base>`. Keep the `base_hash` and `head_hash` lines.
4. Collect the changed requirement IDs (`git diff --name-only <base>...HEAD -- <req-root>/reqs`).
5. Narrow the candidates: requirements on the base in the same area, requirements sharing glossary terms, and `depends_on` neighbours.
6. Open PRs. If `gh` is available, run `gh pr list --json number,headRefOid`, then `git fetch origin pull/<n>/head` for each and add its changed requirements to the candidates. Record them as `open_prs: [#<n>@<sha>, ...]`. If `gh` is missing or fails, write `open_prs: not checked`.
7. Dispatch the `req-reviewer` agent with the requirements root, the changed IDs and the candidate IDs. It returns findings only. If you have no subagent tool, do the review yourself: read `req-reviewer.md` in this skill's folder (or the plugin's `agents/req-reviewer.md`) and follow it, with the same inputs and the same output.
8. For each finding, run `sh tools/req.sh path <ID...>` with the involved IDs and copy the result (`light` or `full`) into `path:`.
9. Write `<req-root>/reports/<branch with / replaced by ->.md`. Use exactly this shape; the check rejects any other `###` heading, and `ids:` needs the square brackets and only IDs that exist on this branch or the base:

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

   Pick one kind and one path per finding. When the report already exists, keep the decisions people made: a new finding with the same kind and the same set of IDs as an old finding gets the old finding's `decision:` copied over unchanged. Only findings that are new leave `decision:` empty.
10. Run `sh tools/req.sh check --base <base>` and report the result. A report is stale when the requirement files change afterwards; run this skill again then.

## Do not

- Fill `decision:` for a new finding or pick a winner. Carrying over an existing decision as in step 9 is not deciding.
- Treat the report as complete: recall for multi-requirement conflicts is weak. Say so.
- Edit requirement files.
- Commit or push without asking the user.

## Result

Tell the user: the report path, the number of findings per category and path, the decisions carried over, whether open PRs were checked, and that every new finding now needs a decision (`req-decide`).
