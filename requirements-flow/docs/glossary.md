# Words of the kit

The words that the skills, the tools and the README use, each in one or two sentences. `glossary.md` in an installed repo is another thing: the terms of the team's own product. [`walkthrough.md`](walkthrough.md) shows most of these words at work, and [`states.md`](states.md) draws the states.

| Word | Meaning |
|---|---|
| Acceptance criterion | One line under `## Acceptance criteria`: `- [AC<n>] Given ..., when ..., then ... (test: <layer>)`. It has exact values and says at which layer it is tested: `unit`, `integration`, `e2e` or `manual`. |
| `accepted.md` | Warnings and review findings that a person accepted beyond one branch, each with a reason. The check leaves an accepted warning out and counts it. |
| Approval record | Mode solo only: `reports/approval/<branch>.md`, written by `req.sh approve`. It says that the author approved the current text. |
| Assumption | A value that the person let the work go on with, because nobody could answer yet. It is recorded on the node (`source: assumption`), named in the requirement, and read again in the release that `review_by:` names. |
| Audience | The people a team node asks: `audience: [ayse, mehmet]`. Each writes their own answer line. |
| Baseline | A release that has its tag `req/<X>`. Its requirements are frozen: a change is a new requirement. |
| Carry-over | Moving a requirement that its release did not deliver to a later release, with `req.sh carry`. The ID and the text stay. |
| Check | `sh tools/req.sh check`: the script that reads every file and reports errors (they block) and warnings (they do not). With `--base` it also checks the gates of a pull request. |
| Comparison report | `reports/<branch>.md`, written by `req-compare`: the findings between the requirements of a branch and the others, each with a decision. |
| Constraint | A requirement of `type: constraint`: a choice that limits the solution, such as a language, a database or an outside service. |
| Coverage | Two uses. The coverage question of `req-write` asks which areas a request also touches. The `coverage` criterion of the review asks whether the requirements of a tree together state what the request asked for. |
| Decision record | `decisions/DECISION-<slug>.md`: one file with the context, the options, the chosen one and the reason. It settles a full-path finding in mode solo and in a team of two, and a vote that ended without a winner. |
| Document | A text that was given as the source of requests, such as meeting notes or a mail. It is kept unchanged under `inbox/docs/`, and each inbox item quotes it with the line. |
| EARS | The sentence forms of a statement: "When <event>, the system shall <response>", "While <state>, ...", "If <condition>, then ...". One sentence, one `shall`. |
| Electorate | The people who may vote: the non-stakeholders of `team.md` on the base branch, or the audience of a team node. |
| Facilitator | The person who starts and closes a vote. `tally --start` names the next handle of `team.md` that wrote none of the requirements in question. |
| Finding | Something a reviewer reports. A review finding (`Q<n>`) is about one requirement or one tree; a comparison finding (`F<n>`) is about two or more requirements: `duplicate`, `overlap`, `conflict`, `dependency` or `term`. |
| Full path | The way a finding is settled when it touches released or risky work: a vote, or a decision record. |
| Gate | A rule that the check enforces before a merge. README, "What each gate proves", says what each gate does not prove. |
| Inbox | `inbox/<handle>-<date>.md`: requests as they were given, one `- ` item each. An item ends with a marker `→` that says what it became. |
| Kit | This project: the skills, the two reviewer agents, the tools and the files that `install.sh` copies into a repo. |
| Lane (small-change lane) | A shorter way for a one-line change with `size: XS` and `risk: low`: one round of questions and a tree of two nodes (`lane: small`). |
| Leaf | A node with `reqs:`: the question whose answer became one requirement. |
| Light path | The way a finding is settled when nothing released is touched: its author writes the decision. |
| Marker | `<ID>#AC<n>` in the name of a test or a comment next to it. `trace` finds markers and so links a criterion to its test. |
| Mode | `mode:` in `req.config`. `team`: a teammate approves the pull request. `solo`: one person, with an approval record and decision records in place of a teammate and a vote. |
| Need node | `N0`, the root of a tree: what goes wrong today, for whom, and how one will know that it works. In the person's own words. |
| Node | One question of a tree, `## N<k> · <title>`, with its options, its answer, the source of the answer and who gave it. |
| Out of scope | A part of the request that the person cut for now: `out_of_scope:` on the scope node. The release file lists it. |
| Owner | The person an open node waits for: `owner: <handle>`. |
| Policy | When a team node counts as answered: `first`, `quorum-<n>` or `all`. |
| Refine file | See tree. |
| Release | A named set of approved requirements, for example a sprint: `2026-S51`. `req-compile` writes its file `releases/<X>.md`. |
| Requirement | One file `reqs/<area>/REQ-<area>-<slug>.md`: one behaviour, with a statement, a rationale, acceptance criteria and assumptions. |
| Requirements root | The folder that holds `inbox/`, `refine/`, `reqs/` and the others: the repo root, or a folder of a code repo (`install.sh --req-root`). Written `<req-root>`. |
| Review report | `reports/review/<branch>.md`: which requirements a reviewer read, the hash of each text, and the findings with their decisions. |
| Scope question | The first question after the need on every branch of a tree: which parts belong in this release? |
| Source | Where something came from. Of an answer: `user`, `suggestion` or `assumption`. Of a requirement or a tree: the inbox item, `inbox/<file>#L<n>`. |
| Stakeholder | A person in `team.md` with `role: stakeholder`: they are asked and they answer, and they do not vote, decide or approve. |
| Statement | The one sentence under `## Statement` that says what the system shall do. |
| `supersedes:` | The field of a requirement that replaces another one. The old requirement becomes `superseded`. `req.sh history <ID>` prints the chain. |
| Tally | `req.sh tally`: starts a vote, shows who voted, closes a round and writes the result. |
| Trace | `req.sh trace`: finds the markers of a release in the code and says which criteria have a test; with `--results`, whether that test ran and passed. |
| Tree | A question tree, `refine/<slug>.md` with the ID `RF-<slug>`: the request, the need and the questions that led to the requirements. |
| Triage | The step of `req-write` that classes each inbox item as `need`, `constraint`, `bug`, `change` or `task`, after it looked for the same work elsewhere. |
| Verify report | `reports/verify/<release>.md`, written by `req-verify`: each requirement of the release as aligned, drift or gap, with file and line. |
| `via:` | On a node: the teammate who wrote down an answer that another person gave. `by:` names that other person. |
| Vote | A folder `decisions/CONFLICT-<slug>/` with the options, one vote file for each person and the result. |
