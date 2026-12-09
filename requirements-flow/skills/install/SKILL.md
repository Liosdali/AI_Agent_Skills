---
name: install
description: Installs the Requirements Flow kit into the open Git repository. Adds the requirement template, the check script, hooks, CI and AI agent rules.
argument-hint: "[req root, team or language]"
disable-model-invocation: true
---

# Install the Requirements Flow kit

Extra information from the user: $ARGUMENTS

The kit files are in this folder: `${CLAUDE_PLUGIN_ROOT}`

## Steps

1. Read `${CLAUDE_PLUGIN_ROOT}/README.md`.
2. Confirm that the working folder is a Git repository. If it is not, stop and ask the user whether to run `git init`.
3. Look at the repository and choose the `install.sh` options:
   - `--req-root`: The folder that holds the requirements. `.` for a dedicated requirements repo (default), or a folder such as `requirements` inside a code repo.
   - `--host`: `github` (default) or `other`. Read `git remote -v`. A remote on github.com means `github`. Any other host (Bitbucket, GitLab, Gitea, an internal server) means `other`: the `.github/` files are not copied, and the team adds the check to its own pipeline (README, "Other Git hosts"). With no remote, ask the user.
   - `--owner`: GitHub user or team for CODEOWNERS, for example `@org/requirements`. Only with `--host github`. If you are not sure, ask the user. Do not guess.
   - `--lang`: `tr` or `en`, the language of the requirement text. If you are not sure, ask the user.
   - `--agents-skills`: also copies the `req-*` skills to `.agents/skills/` for teammates who use other agent tools. Add it when teammates use other agent tools. Claude Code does not read that folder, so it costs nothing there. The copies go stale after a kit update; to refresh, delete `.agents/skills/req-*` and install again.
4. Show the values you chose and the command you will run. Wait for the user's approval.
5. After approval, install the kit:

   ```sh
   sh "${CLAUDE_PLUGIN_ROOT}/install.sh" "<repo root>" --req-root <dir> --host <github|other> [--owner <team>] --lang <tr|en> [--agents-skills]
   ```

   If Windows PowerShell does not recognize `sh`, use the PowerShell command in `README.md`.
6. Tell the user the "Remaining steps" list from the command's output. Remind them to fill in `<req-root>/team.md` (one line per person, in facilitator order; `AGENTS.md` names the root on its `Requirements root:` line) and to run `sh tools/req.sh check` once. With `--host other`, show them the pipeline command and the "Other Git hosts" section of the README; do not write a pipeline file unless they ask.

## Do not

- Commit or push without asking the user.
- Overwrite or change an existing `AGENTS.md`, `CLAUDE.md` or `.claude/settings.json` without asking the user.
- Invent team members, handles or emails for `team.md`.
- Change existing requirements or inbox files.

## Result

Tell the user: the values used, the files added, the check result and the remaining steps. Next step: `req-write` with the first request.

The plugin does not protect the repository by itself. Point out that the files that bind the team and other AI tools must be committed and that the merge rule of the Git host must be turned on.
