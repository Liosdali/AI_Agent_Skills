---
name: req-write
description: Turns an inbox file into requirement files. Proposes a triage of each line, waits for approval, writes one EARS requirement per file and marks the inbox lines.
argument-hint: "[inbox file]"
---

# Write requirements from an inbox file

Inbox file: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

## Steps

1. Read `AGENTS.md`, then `<req-root>/req.config`, `<req-root>/team.md`, `<req-root>/glossary.md` and `<req-root>/templates/requirement.md`. Read the inbox file (in `<req-root>/inbox/`). If none was given, ask which one.
2. Triage. Propose a table with one row per list item (`- ` line): line number, the text, class (need, constraint, bug or task) and a one-line reason. Needs and constraints become requirements. Bugs and tasks are skipped. Wait for the user's approval or corrections.
3. For each approved need or constraint, create `<req-root>/reqs/<area>/REQ-<area>-<slug>.md` from `<req-root>/templates/requirement.md`:
   - `id` equals the file name, `area` equals the folder, `status: draft`, `author` is a handle from `team.md`, `source: inbox/<file>#L<n>` (relative to `<req-root>`).
   - `## Statement`: one sentence in one EARS pattern, in the language of `req.config`. Use glossary terms. Avoid the words in the smell list.
   - `## Acceptance criteria`: at least one testable Given/When/Then.
   - Anything unknown or ambiguous goes to `## Open questions` as `- [ ] <question> (owner: <handle>)`, with an owner from `team.md`. If no owner is clear, ask the user.
4. Append a marker to each inbox line: `→ REQ-<id>` or `→ skip: <reason>`. Append only; keep the original text.
5. Run `sh tools/req.sh check`. Fix your requirement files until it has no errors (unmarked inbox items only warn on commit, but the PR check fails on them). Do not change the check, the lists or the tools.

## Do not

- Commit or push without asking the user.
- Answer open questions yourself or record an assumption on your own. Ask the owner, or record an assumption only when the user says so.
- Edit existing inbox text, existing requirements nobody asked you to change, `req.config`, `team.md`, `glossary.md` or the smell lists.
- Put two requirements in one file or two sentences in one statement.
- Delete a file.

## Result

Tell the user: the files written, the inbox lines marked, the check result and the open questions grouped by owner.
