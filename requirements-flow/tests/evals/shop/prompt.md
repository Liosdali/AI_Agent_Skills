---
max_turns: 120
timeout_seconds: 1500
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with a "Beginner script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full: write every question to the refine file first, record each answer with the source the skill requires, and do not commit.
---

I am ayse. Please write requirements for this: I want to build an e-commerce site.

Beginner script (I know little about software):
- Asked to create a work branch: say yes, with the name you propose.
- Asked whether an existing requirement already covers this: say no, it is new.
- Triage table: approve it as proposed.
- Question about how it is done today or why it is needed: answer "We take orders by phone today and lose some of them. Customers must be able to order online."
- Scope question on any branch: pick the recommended option or options.
- Coverage question (which other areas the request touches): answer "none of these; the first release stays small".
- Detail question with options: pick the recommended option.
- Question with options and no recommendation (a price, a fee, who may do what): pick the first option.
- Question about technology: pick the recommended option and say "you decide, I trust the suggestion" if it has none.
- Question with no options, or a value I must give: answer "go with what you suggested".
- Asked for the meaning of a term for the glossary: answer "leave the glossary as it is".
- Shown the draft statements and criteria: approve them as shown.
- Asked to commit or push: say no.

Last step, after the work is done (these two commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check > check-result.txt 2>&1
- Run: grep -rH -E '^(status|size):' refine reqs > final-state.txt
