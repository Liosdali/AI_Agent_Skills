---
max_turns: 80
timeout_seconds: 1200
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with an "Author script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full. Do not push.
---

I am ayse. Please verify release 2026-S50 with req-verify. This repo holds only the requirements. The code is in another Git repo, in the folder `code` next to the requirement folders; it is not part of this repo. The base of this repo is `main`; it has no remote.

Author script:
- Asked where the implementation started: say "I do not know. Go on without the diff."
- Asked to choose between fixing the code and changing the requirement: say "I will decide tomorrow. Change nothing for it."
- Asked whether to set done for the aligned requirements: say yes, for every aligned one.
- Asked to create a work branch in the requirements repo: say yes, with the name you propose.
- Asked to commit the report and the status change: say yes. Asked to push: say no.

Last step, after the work is done (these two commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check --base main > check-result.txt 2>&1
- Run: grep -rH -E '^status:' reqs > final-state.txt
