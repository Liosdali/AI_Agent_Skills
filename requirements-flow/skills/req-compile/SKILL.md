---
name: req-compile
description: Compiles a release into one Markdown file from the requirements approved for it, shows what changed since the previous release and offers the release tag.
argument-hint: "[release name]"
---

# Compile a release

Release: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

## Steps

1. If no release name was given, ask for one. Names must sort in time order, for example `2026-S50`, and may hold only letters, digits, `.`, `_` and `-`. `sh tools/req.sh status` lists the releases that have approved requirements and no release file yet.
2. Show what the release will hold before you compile. Search `<req-root>/reqs/` for `release: <X>` and list the requirements by status.
   - A release holds only requirements that are `approved`, `in-progress` or `done`. Approval happens in `req-check` (its last step), on a branch, and takes effect through a merged pull request. This skill never approves.
   - If none is approved, stop and say so: the author approves the requirements in `req-check` first.
   - A `draft` with `release: <X>` makes the compile fail. Tell the user. The author approves it through `req-check`, or clears its `release:`.
3. Run `sh tools/req.sh compile --release <X>`. It refuses to run while `<req-root>/reqs`, `<req-root>/refine` or `<req-root>/decisions` has uncommitted changes; ask the user to commit them first. If it fails, report each error as printed. Fix the requirement files only with the user's agreement, then run it again.
4. On success it writes `<req-root>/releases/<X>.md`. Find the previous release file in `<req-root>/releases/` and show `git diff --no-index` between it and the new file. If there is no previous file, say so.
5. Read the new file's `## Assumptions` section, if it has one, to the user: the release is built on values that nobody confirmed. Each line names its requirement; its `review_by:` says when it is revisited.
6. Ask the user to review and merge the compiled file through a PR.
7. After the user says it is merged, offer to tag the merged main branch locally. Create the tag only after the user agrees, and tag `origin/main` after fetching it, never the PR branch:

   ```sh
   git fetch origin && git tag req/<X> origin/main
   ```

## Do not

- Set `status: approved` or `release:` to fill a release. The author does that in `req-check`.
- Edit the generated `<req-root>/releases/<X>.md`.
- Tag the PR branch or a local branch that may differ from `origin/main`.
- Push the tag. Pushing is the user's call.
- Commit or push without asking the user.
- Change a baselined requirement. A change goes through a new requirement with `supersedes:`.

## Result

Tell the user, in this order:
1. The release file path and the requirements in it.
2. A summary of the diff against the previous release. Say what the file adds for each requirement (`size` and `screen`) and name its `## Out of scope` section: the parts cut from scope, collected from the refine files of the included requirements.
3. The assumptions the release rests on, or "none".
4. Whether the tag was created.
5. Next step: merge the release file and tag it when that is still open; then `req-implement` for this release.
