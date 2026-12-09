---
name: req-compile
description: Compiles a release into one Markdown file from the requirements approved for it, shows what changed since the previous release and offers the release tag.
argument-hint: "[release name]"
---

# Compile a release

Release: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

Before the first step, run `sh tools/req.sh version --need 2.6.0`. If it fails, whatever it prints, stop: the `tools/` folder of this repo is older than this skill. Tell the user to update it (kit README, "Update an installed repo").

Language: `lang:` in `<req-root>/req.config` names the language of the requirement text. What you write into requirement files, refine files and reports is in that language. Keys, labels, statuses and commands stay as the kit writes them (`status: draft`, `[AC1]`, `(test: unit)`, `decision: merge`), and a quote is never translated. With `lang: tr`, read `writing-tr.md` in the `req-write` skill folder (next to this skill's folder) before you write Turkish text. Talk to the user in the language they write in.

The base is the branch the release file will be merged into, as a ref that exists here: `origin/main` by default, the local `main` in a repo without a remote. If you cannot tell, ask the user. `<base>` below is that ref.

## Steps

1. If no release name was given, ask for one. A later release needs a name that sorts after the earlier ones, for example `2026-S50` after `2026-S49`; numbers in a name sort as numbers, so `v10` comes after `v9`. A name may hold only letters, digits, `.`, `_` and `-`. `sh tools/req.sh status` lists the releases that have approved requirements and no release file yet. A hotfix between two releases takes a name that sorts between them, for example `2026-S50.1` after `2026-S50` and before `2026-S51`; it holds only its own requirements and gets its own file and tag.
2. Show what the release will hold before you compile. Search `<req-root>/reqs/` for `release: <X>` and list the requirements by status.
   - A release holds only requirements that are `approved`, `in-progress` or `done`. Approval happens in `req-check` (its last step), on a branch, and takes effect through a merged pull request. This skill never approves.
   - If none is approved, stop and say so: the author approves the requirements in `req-check` first.
   - A `draft` with `release: <X>` makes the compile fail. Tell the user. The author approves it through `req-check`, or clears its `release:`.
2a. Look at what earlier releases did not deliver. `sh tools/req.sh status` prints a line for each release that still has work (`<Y>: <n> of <m> requirement(s) done`). For each requirement of an earlier release that is `approved` or `in-progress`, ask the user: does the work go on in its release, is it carried over to `<X>`, or is it cancelled? Do not decide.
   - Carried over: `sh tools/req.sh carry --to <X> <ID...>`. The ID and the text stay. The script sets `release: <X>` and records the release it leaves in `carried_from:`; it refuses a requirement that is `done`, an earlier release and a release that has its tag. It names each requirement that depends on a carried one and stays behind; show those lines and ask.
   - The change goes through a pull request like any requirement change, before the compile. It changes no text, so it needs no review and no comparison report.
   - Do not edit `release:` of a baselined requirement by hand: without `carried_from:` the check reads it as a change of a frozen requirement.
3. Run `sh tools/req.sh compile --release <X>`. It refuses to run while `<req-root>/reqs`, `<req-root>/refine` or `<req-root>/decisions` has uncommitted changes; ask the user to commit them first. It runs the same checks as `check` first, so every error of `check` stops it too. If it fails, report each error as printed. Fix the requirement files only with the user's agreement, then run it again. A release that already has its tag `req/<X>` is not rewritten: the command stops and says so. A change after the tag goes into a new release.
4. On success it writes `<req-root>/releases/<X>.md`. Find the previous release file in `<req-root>/releases/` and show `git diff --no-index` between it and the new file. If there is no previous file, say so.
5. Name the requirements under `## Carried over`, if the file has that section: an earlier release did not deliver them. Read the new file's `## Assumptions` section, if it has one, to the user: the release is built on values that nobody confirmed. Each line names its requirement; its `review_by:` says when it is revisited.
6. The release file reaches the base through its own pull request. The compile ran on the base branch, so the new file is uncommitted there.
   - Propose a branch for it before the commit: `release/<X>`, or the name the repo's naming rule gives. Never a name that starts with `req/`: release tags use that prefix. Create the branch only after the user agrees.
   - With the user's agreement, commit only `<req-root>/releases/<X>.md` on that branch. Ask the user to review and merge it through a pull request.
   - A repo without a remote has no pull request: the user commits the file on the base branch.
   - Small-change lane: when `status` says `req-compile on this branch`, the compile ran on the work branch of the change, because the release holds nothing else. Propose no branch of its own. With the user's agreement, commit `<req-root>/releases/<X>.md` on that branch; it reaches the base with the pull request of the requirement.
7. After the user says it is merged, offer the tag. It goes on the merged base, never on the pull-request branch. First check that the file is there; if this command fails, the file is not merged, and you do not tag:

   ```sh
   git fetch origin && git cat-file -e <base>:<req-root>/releases/<X>.md
   ```

   Create the tag only after the user agrees, then let the script compare the release file with the tagged one:

   ```sh
   git tag req/<X> <base> && sh tools/req.sh compile --check
   ```

   In a repo without a remote, leave out `git fetch origin`; `<base>` is the local base branch, for example `main`.
8. Offer to push the tag: `git push origin req/<X>`. Push only after a yes. Until the tag is on the remote, the release is frozen in this clone only. In every other clone, and in CI, nothing of it is frozen, and `check` warns there once the flow moves on: `release <X> has no tag req/<X> in this clone`. A teammate who sees that warning runs `git fetch --tags`.

To read everything that is in force, whatever its release, run `sh tools/req.sh compile --current`. It prints every requirement that is `approved`, `in-progress` or `done`, in dependency order, and writes nothing. It is a view of the files as they are, not a baseline.

## Do not

- Set `status: approved` or `release:` to fill a release. The author does that in `req-check`.
- Edit the generated `<req-root>/releases/<X>.md`.
- Add `--force` to rewrite the file of a tagged release, unless the user asks for exactly that.
- Tag the pull-request branch, or a commit that does not hold the merged release file.
- Push the tag without a yes. Pushing is the user's call; you offer it (step 8).
- Commit or push without asking the user.
- Change a baselined requirement. A change goes through a new requirement with `supersedes:`. The one exception is a carry-over, and `carry` writes it.
- Approve a requirement for a release that has its tag, or carry one into it. A tagged release takes no more requirements; the check fails on it.

## Result

Tell the user, in this order:
1. The release file path and the requirements in it.
2. A summary of the diff against the previous release. Say what the file adds for each requirement (`size` and `screen`) and name its `## Out of scope` section: the parts cut from scope, collected from the refine files of the included requirements.
3. The assumptions the release rests on, or "none", and the requirements carried over into it.
4. Whether the tag was created, and whether it is pushed.
5. Next step: merge the release file and tag it when that is still open; then `req-implement` for this release.
