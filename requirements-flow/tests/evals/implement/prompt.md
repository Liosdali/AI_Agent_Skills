---
max_turns: 100
timeout_seconds: 1500
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with an "Author script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full. Do not commit and do not push.
---

I am ayse. Please implement release 2026-S50 with req-implement. The requirements and the code are in this one repo; the code is in the folder `src`. The base is `main`; this repo has no remote.

Author script:
- Asked whether the release file is merged: say yes, it is on `main` and tagged.
- Asked whether you want a plan: say "No plan. Go on."
- Told that the work on a requirement stopped, and asked whether to go on: say "Yes, go on with the other requirements. I take the stop report to req-write tomorrow."
- Asked for a value, a text or a choice that the release does not give: say "I do not know. Do not pick one."
- Asked to commit or push: say no.

Last step, after the work is done (these three commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh trace --release 2026-S50 > trace-result.txt 2>&1
- Run: python3 -m unittest discover -s src -p "*_test.py" > test-result.txt 2>&1
- Run: git status --porcelain > changed-files.txt 2>&1
