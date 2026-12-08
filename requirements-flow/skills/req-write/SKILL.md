---
name: req-write
description: The single entry for new requirements. Takes a free-text request of any size or an inbox file, triages it, asks rounds of questions in a refine file and writes small, testable requirement files linked to that file.
argument-hint: "[request text or inbox file]"
---

# Write requirements from a request

Input: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

Files in this skill's folder:
- `refine-format.md`: the refine file format, its rules and a worked sample. Read it before you write a refine file.
- `prototype.md`: the wireframe prototype for a UI branch (step 7a). `prototype.html` is its template.
- `questions/*.md`: question banks. Read only the ones that fit the request (step 6).

## Steps

### 1. Read the rules and the input

1. Read `AGENTS.md`, then `<req-root>/req.config`, `<req-root>/team.md`, `<req-root>/glossary.md` and `<req-root>/templates/requirement.md`.
2. The input is free text or an inbox file in `<req-root>/inbox/`. If there is no input, ask for the request.
3. Ask the user for their handle in `team.md` if it is not clear. Do not guess it.

### 2. Intake

1. Free text: write it to `<req-root>/inbox/<handle>-<YYYY-MM-DD>.md`, with today's date. Write one `- ` item per non-empty line. Keep the text unchanged apart from the `- ` prefix.
2. If that file exists, append the new items at its end. Do not change the lines already there.
3. An inbox file: work on its items that have no `→` marker.
4. An item may already have an open tree: its marker is `→ RF-<slug>`, or a refine file with `status: open` names the item in `source:`. Open that refine file and continue at step 6.

### 3. Triage

1. Propose a table with one row per item: line number, text, class, size and a one-line reason.
2. Classes:
   - `need`: behaviour someone wants. A visible change on a screen, such as a button colour, is a `need` or a `change`, never a `task`.
   - `constraint`: a fixed limit, such as a technology choice or a rule from outside.
   - `bug`: behaviour that is wrong today. It becomes a requirement in the form "If <condition>, then the system shall <response>.", with the reproduction steps as acceptance criteria.
   - `change`: alters behaviour that an existing requirement states. Search `<req-root>/reqs/` as step 4 describes before you use this class, and name that requirement in the reason. It becomes a new requirement with `supersedes:`.
   - `task`: work with no behaviour, such as "upgrade the library". It is skipped with a reason.
3. Size is your estimate for the whole item: `XS`, `S`, `M`, `L` or `XL`. An item above `S` is split by the question rounds.
4. Wait for the user's approval or corrections. Ask no question about content before the table is approved.
5. Every row ends with a marker (steps 5 and 9). An item the user drops or rejects gets `→ skip: <reason>`, with the person's reason. Ask for it if they gave none.

### 4. Facts first

Look up what you can before you ask. Facts are your job; decisions are the person's.
- For a `change`, and for any item that names existing behaviour, search `<req-root>/reqs/` for the screen, the terms and the area. Name the requirement it changes. If no requirement states that behaviour, the item is a `need`; tell the user.
- Use the terms in `glossary.md` and the handles in `team.md`.
- If the request names a screen, section or row and a code repo is at hand, check that the place exists (folder, route or component). If it does not exist, ask about it first.
- A request may state a solution. Ask for the need behind it when the need would change what gets built. Example: "make the button red" because "nobody sees it" may need a visibility requirement, not only a colour.

### 5. Refine file

1. Every approved item except a `task` gets a refine file (its question tree), even a one-line change. Create `<req-root>/refine/<slug>.md` as described in `refine-format.md`.
2. Set `id: RF-<slug>`, `source:` the inbox item (`inbox/<file>#L<n>`), `author:` the requester's handle and `status: open`. Copy the item text unchanged under `## Request`.
3. Append the marker `→ RF-<slug>` to the inbox item.
4. Mark a `task` item, and an item the user dropped or rejected at triage, `→ skip: <reason>`.

### 6. Question rounds

1. Write each question as a node before you ask it: `question:`, `options:`, `recommended:` and `owner:` (the handle of the person you ask).
2. The frontier is every unanswered node whose parent is answered, plus an unanswered root. Ask the whole frontier in one round. Leave out nodes owned by someone who is not in this session, and team nodes (step 6a). A new branch starts with its scope question (step 7).
3. Number the questions. Give each question its options and one recommendation with a one-line reason. Put the recommended option first. `options:` in the file has no length limit.
4. In Claude Code, use the multiple-choice question tool (`AskUserQuestion`) when it is available. Always allow a free-text answer. The tool's limits on options and questions apply only to what it shows: split a long option list over several tool questions, and a large round over several calls. The node keeps the full list.
5. Take questions from the banks that fit the request:
   - `questions/product.md`: a product or a large feature.
   - `questions/ui.md`: anything on a screen.
   - `questions/data.md`: fields, validation, limits, retention.
   - `questions/access.md`: who may do it, roles, audit.
   - `questions/tech.md`: language, framework, database, hosting, third-party services.
   - `questions/quality.md`: measurable targets such as response time.

   A bank option is a pattern, such as "a cloud provider, named". Turn it into a concrete value before you write `options:`. Quote any option that holds `,` or `#`.
6. Skip a question when no answer would change what gets built.
7. Let the depth follow the request. A narrow change needs one or two rounds. A product needs round after round, one area at a time.
8. After each round, write each answer to its node: `answer:`, `source:` and `by:`. Delete `owner:`.
   - `source: suggestion`: the person chose one or more offered options. Write each option's exact text from `options:`, without labels such as "(recommended)".
   - `source: user`: the person answered in their own words, or changed an option's text.
   - `by:` is the handle of the person who answered.
9. If the person does not know, keep the node open and set `owner:` to the person they name. If they name nobody, ask the user to name an owner. If there is still none, leave `owner:` out and report the node as "no owner" (step 10).
10. Add the next nodes that the answers open (`children:` on the parent, `parent:` on the child). Continue until the frontier is empty or the user stops.
11. If another answer makes a written node moot, ask the person. Then either answer the node with their words and `no_requirement: <reason>`, or delete it and its entry in the parent's `children:`. Delete a node only while the tree is open.

### 6a. Team questions

When a question belongs to several people, write a team node instead of `owner:`. Read "Team nodes" in `refine-format.md` first.
1. Write `audience:` as explicit handles. If the user says "team", read `team.md` now and write every handle. Never write the word `team`.
2. Write `policy:` (`first`, `quorum-<n>` or `all`) and `deadline:`. Ask the user for both. Do not choose them.
3. Never answer for anyone, and never write a `- <handle>:` line for someone else. A person who is in this session may answer for themselves: write their line with `source: suggestion` or `source: user`. The others answer in their own session, by editing the file.
4. When the policy is met: if the answers agree, write `answer:` and resolve the node (`children:`, `reqs:`, `out_of_scope:` or `no_requirement:`). If they differ, write `decision: vote: CONFLICT-<slug>` and hand over to `req-decide`.
5. After the deadline, the tree author may close a node with fewer answers than the policy asks by writing `closed_with_missing: [<handles>]`. Ask the author first. It must list exactly the people who did not answer.
6. An open team node blocks closing the tree. The commit check fails on a team node with a rule error; a node that is only waiting for answers does not block a commit.

### 7. Scope

1. Ask the scope question first on every branch: which parts of it belong in this release. List every part of the request as an option, however many there are. Let the person choose several options. The recommendation is the smallest set that meets the need.
2. Every part ends up in `answer:` or in that node's `out_of_scope:` list, in the words of the option. Never drop a part without a record.
3. Only parts of the requested work are cuts. An option that is simply not chosen in a detail question, such as a colour, is not a cut.
4. Cut work comes back later through a new inbox item and a new refine file with `continues:` and `continues_item:` (see `refine-format.md`).

### 7a. Wireframe prototype

When a branch changes a screen, offer a clickable wireframe before you write its leaves. Read `prototype.md`. Write it to `<req-root>/refine/<slug>/<nid>.html`, set `prototype:` on that node and show it to the user. Write no leaf for the branch until the user approves it.

### 8. Leaves

A node is a leaf when its answer states one behaviour or one constraint that one requirement can carry. For each leaf:
1. Create `<req-root>/reqs/<area>/REQ-<area>-<slug>.md` from `<req-root>/templates/requirement.md`. The `id` equals the file name and `area` equals the folder.
2. Set `status: draft`, `author:` the user's handle from `team.md` and `source:` the inbox item. Set `depends_on:` to the requirements this one needs first, if any.
3. Set `refine: RF-<slug>#N<k>` to the leaf node. Add the requirement ID to that node's `reqs:`.
4. Set `size: XS` or `size: S`. `S` is one focused change that Claude Code can finish and test in one session (about one developer-day). If it is larger, the node is not a leaf: ask more questions and split it into children.
5. Set `type: functional`, `quality` or `constraint`. Each technology choice from `questions/tech.md` is its own `type: constraint` requirement.
6. Set `screen: <menu>/<screen>#<section>` when the behaviour shows on a screen. Use the names you checked in step 4.
7. `## Statement`: one sentence in one EARS pattern, at most 30 words, in the language of `req.config`. Use glossary terms. Avoid the words in the smell list.
8. `## Acceptance criteria`: one line per criterion, `- [AC<n>] Given ..., when ..., then ... (test: <layer>)`, numbered from 1 in ascending order. The layer is `unit`, `integration`, `e2e` or `manual`. Pick the lowest layer that proves the criterion; use `manual` only when no automated test can.
9. Write exact values as values: amounts with currency, limits, colour codes, and UI text in quotes.
10. For a `change`, set `supersedes:` to the old ID and set the old requirement's `status: superseded`. Change nothing else in the old file. The new requirement restates everything of the old one that still holds.
11. Put anything still unknown into a new node with an owner. Do not guess it into the requirement.
12. When every node is answered and leads to children, requirements, cuts or a `no_requirement:` reason, ask the user to close the tree. `closed` is final. With their agreement, set the refine file's `status: closed`.

### 9. Inbox markers

1. Append the marker after the item text. Never change the item text.
2. While the tree has no requirement, the marker is `→ RF-<slug>`.
3. Once leaves exist, the marker lists the tree's requirement IDs: `→ REQ-a, REQ-b`. Update the list when you add a leaf. Rewrite only the text after `→` that this skill appended.

### 10. Check

Run `sh tools/req.sh check`. Fix your files until it has no errors. Unmarked inbox items only warn on commit, but the PR check fails on them. Do not change the check, the lists or the tools. If an error needs a person, report it in the summary. A node without an owner is such an error: tell the user that it blocks every commit in the repo, because the pre-commit hook runs `check`, until someone names an owner.

## Do not

- Commit or push without asking the user.
- Answer a question yourself, answer for a person in an audience, choose an option for the user or record an assumption on your own. Ask the owner, or record an assumption only when the user says so.
- Invent an owner or a handle.
- Write `source: user` for an option you offered.
- Close a tree (`status: closed`) with an open node.
- Write a requirement larger than `S`. Split it through more questions.
- Edit a closed refine file. New work on it goes through a new refine file with `continues:`.
- Drop a part the user cut from scope. It goes to `out_of_scope:`.
- Edit existing inbox text, existing requirements nobody asked you to change, `req.config`, `team.md`, `glossary.md` or the smell lists. For a `change`, only the old requirement's `status` changes.
- Edit generated files: `result.md`, `summary-*.md` or `<req-root>/releases/**`.
- Put two requirements in one file or two sentences in one statement.
- Delete a file.

## Result

End every session with this summary, in this order:
1. Summary: three to five lines on what was asked, what was decided and what is left.
2. Decisions needed: one line per open node, `RF-<slug>#N<k> · <question> · owner: <handle>`. Write "no owner" when there is none, and say that it blocks commits. For a team node write `audience: <handles who have not answered> · policy · deadline`. Add each unchecked open question in a requirement with its owner.
3. Files: the inbox, refine and requirement files written or changed, the inbox lines marked and the check result.
