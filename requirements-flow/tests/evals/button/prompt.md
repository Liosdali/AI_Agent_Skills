---
max_turns: 80
timeout_seconds: 1200
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with a "Beginner script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full: write every question to the refine file first, record each answer with the source the skill requires, and do not commit.
---

I am ayse. Please write requirements for this: Change the colour of the button under the summary section on the order detail page.

Beginner script (I know little about software):
- Asked to create a work branch: say yes, with the name you propose.
- Triage table: approve it as proposed.
- Offered the small-change lane: say "no, ask me the full question rounds".
- Question about how it is today or why the change is needed: answer "The button is grey and people do not see it. Marketing asked for the new brand blue."
- Scope question: pick the recommended option or options.
- Asked whether the change also changes another requirement: say no, only the colour of this button changes.
- Question about the colour: pick the recommended option (the new brand blue, #1A73E8).
- Any other question with options: pick the recommended option; if it has no recommendation, pick the first option.
- Asked for the meaning of a term for the glossary: answer "leave the glossary as it is".
- Shown the draft statement and criteria: approve them as shown.
- Asked to commit or push: say no.

Last step, after the work is done (these two commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check > check-result.txt 2>&1
- Run: grep -rH -E '^(status|size|lane):' refine reqs > final-state.txt
