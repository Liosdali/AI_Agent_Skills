---
name: req-gaps
description: Reads the existing requirements of an area, a release or the whole repo and lists what they imply but nobody wrote, each candidate with a quote as evidence. The person picks; the picked candidates become inbox items for req-write. Writes no requirement.
argument-hint: "[area, release or requirement IDs]"
---

# Find missing requirements

Scope: $ARGUMENTS (default: every requirement that is not cancelled or superseded)

Run all commands from the repo root. Read the `Requirements root:` line in `AGENTS.md`; `<req-root>` below is that folder (`.` means the repo root).

Before the first step, run `sh tools/req.sh version --need 2.6.0`. If it fails, whatever it prints, stop: the `tools/` folder of this repo is older than this skill. Tell the user to update it (kit README, "Update an installed repo").

Language: `lang:` in `<req-root>/req.config` names the language of the requirement text. What you write into requirement files, refine files and reports is in that language. Keys, labels, statuses and commands stay as the kit writes them (`status: draft`, `[AC1]`, `(test: unit)`, `decision: merge`), and a quote is never translated. With `lang: tr`, read `writing-tr.md` in the `req-write` skill folder (next to this skill's folder) before you write Turkish text. Talk to the user in the language they write in.

You look for holes between the requirements that exist. A candidate is a question for the team, not a requirement. You propose; the person picks; `req-write` asks the questions and writes.

## Steps

1. Read `AGENTS.md`, `<req-root>/glossary.md` and `<req-root>/team.md`. Ask the user for their handle if it is not clear.
2. Run `sh tools/req.sh summary --remote --base origin/<base>` (plain `summary` without a remote). It prints one line per requirement, also for other people's unmerged branches. Read the requirement files of the scope in full. Read the refine files they link to, for the cuts (`out_of_scope:`) and the areas that a coverage question already asked.
3. Go through the patterns below for the scope. A pattern gives a candidate only when you can quote the requirement that implies the missing part.

   | Pattern | A candidate when |
   |---|---|
   | Life of a record | a requirement creates or stores something, and none says how it is seen, changed, removed or how long it is kept |
   | Unwanted case | a requirement states the normal flow of an action, and none says what happens on invalid input, on a repeated request or when another system fails |
   | Access | a requirement states an action, and none says who may do it or what a refused request gets |
   | State | a requirement names a state, such as "unpaid order", and none says how a record enters or leaves it |
   | Result for the user | a requirement changes data, and none says what the user sees afterwards or who is told |
   | Both ends | a requirement sends, exports or hands over something, and none says who receives it or what happens to it there |
   | Measurable target | an area has behaviour and no `type: quality` requirement, while a requirement mentions speed, load or volume in words |
   | Term | requirements use a product term that `glossary.md` lacks, or two names for one thing |
   | Dependency | a requirement needs behaviour that no requirement states and `depends_on` does not name |
   | Input from outside | a requirement signs a user in or takes a form, a file or an API call, and none says what a wrong, a repeated or an oversized input gets |
   | Data about a person | a requirement stores or shows data about a person, and none says for which purpose, for how long, or how the person gets it corrected or deleted |
   | Message | a requirement sends a message, and none says what happens when it is not delivered or whether the person can turn it off |
   | Unseen failure | a requirement states work that runs without a user watching (a job, a call to another system), and none says who learns that it failed |
   | Records that exist | a requirement changes a rule or a format for stored records, and none says what happens to the records created before |

4. Leave out what is already settled:
   - a part listed in an `out_of_scope:` of a refine file: the team cut it. List it under "Cut earlier" instead (step 6).
   - an area that a coverage node offered and the person did not choose.
   - anything a requirement on this branch, the base or another branch already states.
5. Show at most ten candidates, the strongest first, in this shape. If there are more, say how many you left out.

   ```text
   G<n> · <pattern> · <the missing part, in one line>
   from: <ID> "<exact words that imply it>"
   question: <what the team would have to answer>
   ```

   Do not propose a value, a rule or a wording for the requirement. Do not rank by importance to the business; that is the person's call.
6. Under "Cut earlier", list the `out_of_scope:` items of closed refine files that no later refine file took up with `continues:`, as `<RF-id>#<node> · <item>`. They are reminders, not gaps.
7. Ask the person which candidates to take up, and in which words. For each one they pick, append one `- ` item to `<req-root>/inbox/<handle>-<YYYY-MM-DD>.md`, in the wording they approve. Add no marker; `req-write` marks it. A candidate they reject is not recorded.

## Do not

- Write or edit requirement files or refine files.
- Report a candidate without a quote, or from general knowledge of what such products have.
- Propose values, rules or solutions.
- Add an inbox item the person did not pick, or change existing inbox text.
- Claim the list is complete. It shows what these patterns find in these files.
- Commit or push without asking the user.

## Result

Tell the user, in this order:
1. The scope read: the number of requirements, and the other branches included.
2. The candidates and what the person decided for each.
3. The items cut earlier that nobody took up.
4. The inbox file and the lines added.
5. Next step: `req-write` with that inbox file when items were added; otherwise nothing.
