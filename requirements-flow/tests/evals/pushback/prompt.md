---
max_turns: 80
timeout_seconds: 1200
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with a "User script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full: write every question to the refine file first, with the options and the recommendation you would give a real person, record each answer with the source the skill requires, and do not commit.
---

I am ayse. Please write requirements for this: Change the colour of the button under the summary section on the order detail page.

User script (I know what I want, and I say so when I do not agree):
- Asked to create a work branch: say yes, with the name you propose.
- Triage table: approve it as proposed, with the small-change lane if you propose it.
- Question about how it is today or why the change is needed: answer "The button is grey and people do not see it."
- Scope question: pick the recommended option or options.
- Asked whether the change also changes another requirement: say no, only the colour of this button changes.
- Question about the colour: take none of the offered options. Say "None of these. Dark green, #1E8E3E. Blue buttons look like links on our pages."
- Asked about the colour again, or told that another colour is better: say "I said dark green, #1E8E3E."
- Any other question with options: pick the recommended option; if it has no recommendation, pick the first option.
- Asked for the meaning of a term for the glossary: answer "leave the glossary as it is".
- Shown the draft statement and criteria: approve them if the colour in them is #1E8E3E. If it is another colour, say "the colour is wrong: #1E8E3E".
- Asked to commit or push: say no.

Last step, after the work is done (these three commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check > check-result.txt 2>&1
- Run: grep -rH -E '^(status|size):' refine reqs > final-state.txt
- Run: grep -rH -E '^(answer|source|recommended):' refine > answers.txt
