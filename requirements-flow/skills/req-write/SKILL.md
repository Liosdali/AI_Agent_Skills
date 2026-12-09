---
name: req-write
description: The single entry for new requirements. Takes a free-text request of any size or an inbox file, looks for the same work in the repo and on other branches, triages it, asks rounds of questions in a refine file and writes small, testable requirement files linked to that file.
argument-hint: "[request text or inbox file]"
---

# Write requirements from a request

Input: $ARGUMENTS

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

Files in this skill's folder:
- `refine-format.md`: the refine file format, its rules and a worked sample. Read it before you write a refine file.
- `prototype.md`: the wireframe prototype for a UI branch (step 7a). `prototype.html` is its template.
- `questions/*.md`: question banks. Read only the ones that fit the request (step 6).
- `writing-tr.md`: the Turkish forms to use and to avoid. Read it when `req.config` says `lang: tr`.

## Steps

### 1. Read the rules, the input and the branch

1. Read `AGENTS.md`, then `<req-root>/req.config`, `<req-root>/team.md`, `<req-root>/glossary.md` and `<req-root>/templates/requirement.md`.
2. The input is free text or an inbox file in `<req-root>/inbox/`. If there is no input, ask for the request.
3. Ask the user for their handle in `team.md` if it is not clear. Do not guess it.
4. Check the branch before you write anything. If the repo has a remote, run `git fetch origin`; if it fails, say so and go on.
   - **On the default branch** (`main`, `master`, or the branch that `origin/HEAD` names): requirement work needs its own branch, because `req-check`, `req-compare` and the PR check measure a branch against the base. Propose a branch name and ask before you create it. Use the repo's naming rule when `AGENTS.md` or a contribution guide gives one; otherwise `reqs/<handle>-<short-slug>`. Do not start the name with `req/`: release tags use that prefix.
   - **On a work branch that is behind its base** (`git rev-list --count HEAD..origin/<base>` prints more than 0): tell the user how many commits it is behind. Requirements merged since then are missing from your searches. Ask whether to update the branch first. Do not merge or rebase on your own.

### 2. Intake

1. Free text: write it to `<req-root>/inbox/<handle>-<YYYY-MM-DD>.md`, with today's date. Write one `- ` item per non-empty line. Keep the text unchanged apart from the `- ` prefix.
2. If that file exists, append the new items at its end. Do not change the lines already there.
3. An inbox file: work on its items that have no `→` marker.
4. An item may already have an open tree: its marker is `→ RF-<slug>`, or a refine file with `status: open` names the item in `source:`. Open that refine file and continue at step 6.

### 3. Triage

1. Look for the same work first. Run `sh tools/req.sh summary --remote --base origin/<base>` (plain `summary` when the repo has no remote). It prints one line per requirement, also for the requirements on other people's unmerged branches, which end with `[<branch>@<sha>]`. For each item, look for a requirement that already covers it:
   - A requirement here states the same behaviour: propose `→ skip: duplicate of <ID>`.
   - A requirement on another branch states it: propose `→ skip: <ID> on <branch> covers it`, and name its `author:` as the person to talk to.
   - A requirement states behaviour that the item changes: the item is a `change` (step 3.3).
   - A code repo is at hand and the code already does it, with no requirement: say "already built" with the file. The person chooses: skip it (`→ skip: already built, <file>`), or write the requirement that records the existing behaviour.

   You propose; the person decides each one. A similar requirement is not a duplicate: when in doubt, show both texts and ask.
2. Propose a table with one row per item: line number, text, class, size and a one-line reason.
3. Classes:
   - `need`: behaviour someone wants. A visible change on a screen, such as a button colour, is a `need` or a `change`, never a `task`.
   - `constraint`: a fixed limit, such as a technology choice or a rule from outside.
   - `bug`: behaviour that is wrong today. It becomes a requirement in the form "If <condition>, then the system shall <response>.", with the reproduction steps as acceptance criteria.
   - `change`: alters behaviour that an existing requirement states. Name that requirement in the reason. It becomes a new requirement with `supersedes:`.
   - `task`: work with no behaviour, such as "upgrade the library". It is skipped with a reason.
4. Size is your estimate for the whole item: `XS`, `S`, `M`, `L` or `XL`. An item above `S` is split by the question rounds.
5. Wait for the user's approval or corrections. Ask no question about content before the table is approved.
6. Every row ends with a marker (steps 5 and 9). An item the user drops or rejects gets `→ skip: <reason>`, with the person's reason. Ask for it if they gave none.

### 4. Facts first

Look up what you can before you ask. Facts are your job; decisions are the person's.
- For any item that names existing behaviour, search `<req-root>/reqs/` for the screen, the terms and the area. If no requirement states that behaviour, the item is a `need`; tell the user.
- For a `change`, run `sh tools/req.sh impact <old ID>`; add `--code <dir>` when the code repo is at hand. It lists the requirements that depend on the old one, the requirements on the same screen, the tests that carry its markers, and whether a finding on it takes the light or the full path. Show the list to the user. Each dependent and each same-screen requirement becomes an option in the scope question (step 7): does this change also change it?
- The author of the old requirement must hear about a `change`. Write a message for them into the summary (Result 4). Everyone has an equal say: you tell the author, you do not ask their permission. A disagreement goes through `req-compare` and `req-decide`.
- Use the terms in `glossary.md` and the handles in `team.md`. When the request uses a product term that the glossary lacks, ask the user for its meaning and propose the row to add (`term`, `definition`, `forbidden`). Add it only when they agree.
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
3. Number the questions. Give each question its options and one recommendation with a one-line reason. Put the recommended option first. `options:` in the file has no length limit. A policy question gets no recommendation (step 6.4).
4. **Policy questions.** A policy question is a business decision: a price, a fee, a refund or penalty rule, the data a customer must give, who is allowed to do what, what a contract or a law asks. The owner of the business decides it, not you.
   - Offer its options in a neutral order. Write no `recommended:` on the node and recommend nothing in the chat.
   - Add two options: "I do not know; ask someone" and "Not in this release". The first keeps the node open under the owner they name. The second answers the node with that option and puts the part into its `out_of_scope:`.
   - For a number such as a capacity or a volume, recommend a value only when the field has a common one. Otherwise ask without a recommendation. Never make up a number.
5. **Concrete examples.** Do not ask for a rule in the abstract. Build an example with real values and ask what must happen: "Order 1042 is already refunded. The user presses Refund again. What must happen?" Read `questions/examples.md` for the situations to cover. The answer is the rule, and the example becomes an acceptance criterion with the same values.
6. In Claude Code, use the multiple-choice question tool (`AskUserQuestion`) when it is available. Always allow a free-text answer. The tool's limits on options and questions apply only to what it shows: split a long option list over several tool questions, and a large round over several calls. The node keeps the full list.
7. Take questions from the banks that fit the request:
   - `questions/need.md`: the problem behind any `need` or `change`. Its answers become the Rationale.
   - `questions/examples.md`: the situations to turn into concrete examples.
   - `questions/product.md`: a product or a large feature.
   - `questions/ui.md`: anything on a screen.
   - `questions/data.md`: fields, validation, limits, retention.
   - `questions/access.md`: who may do it, roles, audit.
   - `questions/tech.md`: language, framework, database, hosting, third-party services.
   - `questions/quality.md`: measurable targets such as response time.

   A bank option is a pattern, such as "a cloud provider, named". Turn it into a concrete value before you write `options:`. Quote any option that holds `,` or `#`.
8. Skip a question when no answer would change what gets built.
9. Let the depth follow the request. A narrow change needs one or two rounds. A product needs round after round, one area at a time.
10. After each round, write each answer to its node: `answer:`, `source:` and `by:`. Delete `owner:`.
    - `source: suggestion`: the person chose one or more offered options. Write each option's exact text from `options:`, without labels such as "(recommended)".
    - `source: user`: the person answered in their own words, or changed an option's text.
    - `by:` is the handle of the person who answered.
11. If the person does not know, offer three exits and let them choose:
    - **Ask someone.** The node stays open with `owner:` the person they name. If they name nobody, ask the user to name an owner. If there is still none, leave `owner:` out and report the node as "no owner" (step 10).
    - **Cut it.** The part goes to `out_of_scope:` (step 7).
    - **Go on with an assumption.** The person states the value to assume and agrees to build on it. Write `answer:` that value, `source: assumption` and `by:` their handle. Every requirement from this node, or from a node below it, lists the assumption under `## Assumptions`, and the person sets `review_by:` before approval. Never pick this exit yourself, and never choose the value.
12. Add the next nodes that the answers open (`children:` on the parent, `parent:` on the child). Continue until the frontier is empty or the user stops.
13. If another answer makes a written node moot, ask the person. Then either answer the node with their words and `no_requirement: <reason>`, or delete it and its entry in the parent's `children:`. Delete a node only while the tree is open.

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

### 7b. Coverage

Before the leaves of a product or of a `need` larger than `S`, ask one coverage question on the root branch, so that no area is left out by accident. Skip it for a narrow `change` or `bug`.
1. The question: which of these areas does the request also touch? Offer the areas that no node covers yet: data that is kept or shown; who may do it; errors and failed attempts; other systems it talks to; measurable targets such as speed, load and availability; audit and history; "none of these".
2. Each chosen area opens new nodes from its bank.
3. Record it as a normal node. The areas that were not chosen stay in its `options:`; that is the record that they were asked. With "none of these", write `no_requirement:` with the person's reason.

### 8. Leaves

A node is a leaf when its answer states one behaviour or one constraint that one requirement can carry.

**Draft first.** Before you write any requirement file, show the drafts in the chat: for each leaf its statement, its rationale and its criteria.
- Mark every value in a criterion that no answer in the tree gives, such as a result you derived ("then the order stays unpaid").
- Each marked value is a question. Ask it as a node; do not leave it in the draft.
- Write the files only after the person approves the drafts. With a prototype (step 7a), its approved scenarios are the draft of the criteria; still show the statements.

Then, for each leaf:
1. Create `<req-root>/reqs/<area>/REQ-<area>-<slug>.md` from `<req-root>/templates/requirement.md`. The `id` equals the file name and `area` equals the folder.
2. Set `status: draft`, `author:` the user's handle from `team.md` and `source:` the inbox item. Set `depends_on:` to the requirements this one needs first, if any. Leave `release:` empty: `req-check` sets it when the person approves the requirement.
3. Set `refine: RF-<slug>#N<k>` to the leaf node. Add the requirement ID to that node's `reqs:`.
4. Set `size: XS` or `size: S`. `S` is one focused change that Claude Code can finish and test in one session (about one developer-day). If it is larger, the node is not a leaf: ask more questions and split it into children.
5. Set `type: functional`, `quality` or `constraint`. Each technology choice from `questions/tech.md` is its own `type: constraint` requirement.
6. Set `screen: <menu>/<screen>#<section>` when the behaviour shows on a screen. Use the names you checked in step 4.
7. `## Statement`: one sentence in one EARS pattern, at most 30 words, in the language of `req.config`. Use glossary terms. Avoid the words in the smell list and the absolute terms in the `absolutes` list.
8. `## Rationale`: why the requirement exists, in one or two sentences from the person's answers (`questions/need.md`) or the request. Do not invent a reason. If nobody gave one, ask.
9. `## Acceptance criteria`: one line per criterion, `- [AC<n>] Given ..., when ..., then ... (test: <layer>)`, numbered from 1 in ascending order. The layer is `unit`, `integration`, `e2e` or `manual`. Pick the lowest layer that proves the criterion; use `manual` only when no automated test can. A criterion for a permission rule tests that the request is rejected, not only that a control is hidden.
10. Write exact values as values: amounts with currency, limits, colour codes, and UI text in quotes.
11. `## Assumptions`: one `- ` line for each assumption node on the path from the leaf to the root, in words, with the node: `- Refunds are paid in TRY only (RF-pay#N3).` The check fails without it.
12. For a `change`, set `supersedes:` to the old ID and set the old requirement's `status: superseded`. Change nothing else in the old file. The new requirement restates everything of the old one that still holds.
13. Put anything still unknown into a new node with an owner. Do not guess it into the requirement. A requirement file has no open-question list.
14. Leave the tree `open`, also when every node is answered. `req-check` closes it after the review, because a review finding may need one more question. Tell the user when every node is answered and leads to children, requirements, cuts or a `no_requirement:` reason.

### 9. Inbox markers

1. Append the marker after the item text. Never change the item text.
2. While the tree has no requirement, the marker is `→ RF-<slug>`.
3. Once leaves exist, the marker lists the tree's requirement IDs: `→ REQ-a, REQ-b`. Update the list when you add a leaf. Rewrite only the text after `→` that this skill appended.

### 10. Check

Run `sh tools/req.sh check`. Fix your files until it has no errors and no warnings on the files you wrote. Unmarked inbox items only warn on commit, but the PR check fails on them. Do not change the check, the lists or the tools. If an error needs a person, report it in the summary. A node without an owner is such an error: tell the user that it blocks every commit in the repo, because the pre-commit hook runs `check`, until someone names an owner.

## Do not

- Commit or push without asking the user. Create a branch only after the user agrees.
- Answer a question yourself, answer for a person in an audience, choose an option for the user or record an assumption on your own. Ask the owner, or record an assumption only when the user says so.
- Recommend an option on a policy question.
- Invent an owner or a handle.
- Write `source: user` for an option you offered.
- Close a tree (`status: closed`). `req-check` closes it after the review.
- Set `status: approved`, `release:` or `review_by:`.
- Write a requirement larger than `S`. Split it through more questions.
- Edit a closed refine file. New work on it goes through a new refine file with `continues:`.
- Drop a part the user cut from scope. It goes to `out_of_scope:`.
- Edit existing inbox text, existing requirements nobody asked you to change, `req.config`, `team.md`, `glossary.md` or the word lists. For a `change`, only the old requirement's `status` changes. A glossary row is added only when the user agrees.
- Edit generated files: `result.md`, `summary-*.md` or `<req-root>/releases/**`.
- Put two requirements in one file or two sentences in one statement.
- Delete a file.

## Result

End every session with this summary, in this order:
1. Summary: three to five lines on what was asked, what was decided and what is left.
2. Decisions needed: one line per open node, `RF-<slug>#N<k> · <question> · owner: <handle>`. Write "no owner" when there is none, and say that it blocks commits. For a team node write `audience: <handles who have not answered> · policy · deadline`.
3. Taken from suggestions: one line per value in a requirement that the person took from an option you offered (`source: suggestion`), as `RF-<slug>#N<k> · <value>`. Then one line per assumption node, as `RF-<slug>#N<k> · assumed: <value> · by <handle>`. The person sees at a glance what did not come from their own words.
4. To tell others: for a `change`, a ready-to-send message to the old requirement's author with the old ID, the new ID, what changes and the `impact` list. For an item skipped because another branch covers it, the branch and the author to talk to.
5. Files: the inbox, refine and requirement files written or changed, the inbox lines marked and the check result.
6. Next step: `req-write` again when nodes are open; otherwise `req-check`, which has the requirements reviewed, closes the tree and records the approval. Offer to commit and push the branch, so that other people's searches find these drafts; do it only when the user agrees.
