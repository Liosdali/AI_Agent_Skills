---
name: req-compile
description: Compiles a release into one Markdown file, shows what changed since the previous release and offers the release tag.
argument-hint: "[release name]"
---

# Compile a release

Release: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

## Steps

1. If no release name was given, ask for one. Names must sort in time order, for example `2026-S50`, and may hold only letters, digits, `.`, `_` and `-`.
2. Run `sh tools/req.sh compile --release <X>`. It refuses to run while `<req-root>/reqs`, `<req-root>/refine` or `<req-root>/decisions` has uncommitted changes; ask the user to commit them first. If it fails, report each error as printed. Fix the requirement files only with the user's agreement, then run it again.
3. On success it writes `<req-root>/releases/<X>.md`. Find the previous release file in `<req-root>/releases/` and show `git diff --no-index` between it and the new file. If there is no previous file, say so.
4. Ask the user to review and merge the compiled file through a PR.
5. After the user says it is merged, offer to tag the merged main branch locally. Create the tag only after the user agrees, and tag `origin/main` after fetching it, never the PR branch:

   ```sh
   git fetch origin && git tag req/<X> origin/main
   ```

## Do not

- Edit the generated `<req-root>/releases/<X>.md`.
- Tag the PR branch or a local branch that may differ from `origin/main`.
- Push the tag. Pushing is the user's call.
- Commit or push without asking the user.
- Change a baselined requirement. A change goes through a new requirement with `supersedes:`.

## Result

Tell the user: the release file path, a summary of the diff against the previous release, and whether the tag was created. Say what the file adds for each requirement (`size` and `screen`) and name its `## Out of scope` section: the parts cut from scope, collected from the refine files of the included requirements.
