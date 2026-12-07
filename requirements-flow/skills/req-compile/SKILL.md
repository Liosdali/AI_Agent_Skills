---
name: req-compile
description: Compiles a release into one Markdown file, shows what changed since the previous release and offers the release tag.
argument-hint: "[release name]"
---

# Compile a release

Release: $ARGUMENTS

Run all commands from the repo root. Paths below are relative to the requirements root.

## Steps

1. If no release name was given, ask for one. Names must sort in time order, for example `2026-S50`.
2. Run `sh tools/req.sh compile --release <X>`. If it fails, report each error as printed. Fix the requirement files only with the user's agreement, then run it again.
3. On success it writes `releases/<X>.md`. Find the previous release file in `releases/` and show `git diff --no-index` between it and the new file. If there is no previous file, say so.
4. Ask the user to review and merge the compiled file through a PR.
5. After the user says it is merged, offer to create the tag locally: `git tag req/<X>`. Create it only after the user agrees.

## Do not

- Edit the generated `releases/<X>.md`.
- Push the tag. Pushing is the user's call.
- Commit or push without asking the user.
- Change a baselined requirement. A change goes through a new requirement with `supersedes:`.

## Result

Tell the user: the release file path, a summary of the diff against the previous release, and whether the tag was created.
