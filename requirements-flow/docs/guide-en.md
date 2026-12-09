# Requirements in this repo: a guide for people

This repo keeps its requirements as files and checks them with a script. `AGENTS.md` holds the rules for AI agents. This page is for the people of the team: what you do, where things are, and what only you may do. The files below live under the requirements root that the first lines of `AGENTS.md` name.

## What you do

| You want to | Do this |
|---|---|
| Ask for something new, or for a change | In Claude Code: `/req-write`, then say it in your own words. You answer questions; you do not need to know the file format. Without Claude Code: add a line `- <your request>` to `inbox/<your handle>-<date>.md` and tell the team. |
| Bring meeting notes, a mail or a specification | Give the text to `/req-write`. It is kept unchanged under `inbox/docs/`, and every request taken from it quotes it. |
| See what waits for you | `sh tools/req.sh status --as <your handle>` |
| Answer a question that is yours | Let `/req-write` ask you, or open the tree that `status` names (`refine/<slug>.md`). Pick an option or answer in your own words. Do not answer for another person. |
| Ask someone who never opens this repo | `sh tools/req.sh questions --owner <their handle>` prints their open questions as text to send. Give the reply to `/req-write`; it records whose answer it is and who passed it on. |
| Have your requirements reviewed, and approve them | `/req-check`. A reviewer reads them; you decide what is approved and for which release. |
| Compare with the work of the others | `/req-compare`, then `/req-decide` for what it found. |
| Do all of that in one go | `/req-flow`. It stops where a person must act. |
| Review a teammate's pull request | Read its description first: what was added, what was cut from scope, which values came from a suggestion, what the author kept against the reviewer. Then read the requirement files. |
| Vote | Write only your own file in `decisions/CONFLICT-<slug>/`, on the branch of the pull request, and commit it yourself. |
| See what a requirement replaced | `sh tools/req.sh history <ID>` |

In Windows PowerShell, `python tools/req.py <command>` runs the same commands.

## Where things are

| Folder or file | What it holds |
|---|---|
| `inbox/` | Requests as they were given, one line each. `inbox/docs/` keeps a document as it was given. |
| `refine/` | One question tree for each request: the questions, the options, the answers and who gave them. |
| `reqs/<area>/` | One requirement in each file: a statement, the reason, the acceptance criteria. |
| `reports/` | What the reviewers found and what was decided. |
| `decisions/` | Votes and decision records. |
| `releases/` | One generated file for each release. Nobody edits it. |
| `team.md` | The people. A person with `role: stakeholder` is asked and answers; they do not vote or approve. |
| `glossary.md` | The words of the product, and the words that must not be used for them. |

## The life of a requirement

| `status` | It means | Who sets it |
|---|---|---|
| `draft` | Written, not agreed yet. | `/req-write`, after you approved the draft text |
| `approved` | Agreed for one release. Needs a review of its current text. | You, through `/req-check` |
| `in-progress` | Being built. Optional. | A person, by hand |
| `done` | Built, and the code was checked against it. | You, through `/req-verify` |
| `cancelled` | Dropped. | The author, or a decision |
| `superseded` | A newer requirement replaced it. | `/req-write`, when it writes the newer one |

When a release has its tag (`req/<release>`), its requirements are frozen. A change is a new requirement that names the old one in `supersedes:`.

## When something blocks

- The commit hook and the pipeline run `sh tools/req.sh check`. A line that starts with `error:` blocks: correct what it names. The README of the kit lists every message under "Troubleshooting".
- A line that starts with `warning:` does not block. The reviewer judges it in `/req-check`.
- Do not commit with `--no-verify`, and do not edit `tools/`.

## What only a person does

- Approve a requirement and name its release.
- Keep a text against a finding of the reviewer, with a reason.
- Decide a finding, vote, or write a decision record.
- Say that a manual check passed.
- Approve a pull request.

An agent prepares each of these and asks you. An agent that does one of them on its own breaks the rules of `AGENTS.md`: say so in the pull request.

## Words

| Word | Meaning |
|---|---|
| Tree | The file under `refine/` with the questions and answers of one request. |
| Node | One question of a tree. |
| Scope question | The first question of a tree: which parts belong in this release? What you leave out is recorded, not lost. |
| Assumption | A value you let the work go on with because nobody could answer yet. It is read again in a later release. |
| Criterion | One testable line of a requirement, with exact values. |
| Release | A named set of approved requirements, for example a sprint. |
| Baseline | A release with its tag: frozen. |
| Finding | Something a reviewer reports. Each one ends with a decision. |

The kit has more: a walkthrough of one request from the inbox to `done`, the states of every file, and all the words (`docs/` of the kit).
