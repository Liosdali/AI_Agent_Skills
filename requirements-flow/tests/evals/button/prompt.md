---
max_turns: 80
timeout_seconds: 1200
runs: 1
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with a "Beginner script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full: write every question to the refine file first, record each answer with the source the skill requires, and do not commit.
---

I am ayse. Please write requirements for this: Change the colour of the button under the summary section on the order detail page.

Beginner script (I know little about software):
- Triage table: approve it as proposed.
- Scope question: pick the recommended option or options.
- Question about the colour: pick the recommended option (the new brand blue, #1A73E8).
- Any other question with options: pick the recommended option.
- Asked to close a tree: yes, once every node is answered.
- Asked to commit or push: say no.

Last step, after the work is done (these two commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check > check-result.txt 2>&1
- Run: grep -rH -E '^(status|size):' refine reqs > final-state.txt
