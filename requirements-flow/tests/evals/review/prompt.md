---
max_turns: 80
timeout_seconds: 1200
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with an "Author script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full. Do not commit.
---

I am ayse. Please run req-check on this branch. The base is `main`; this repo has no remote.

Author script:
- Told that a fresh session or a reviewer agent gives an independent review: say "go on here"; you did not write these requirements in this session.
- Shown the findings: say "I will decide tomorrow. Change no requirement and write no decision."
- Asked to close the tree: say not yet.
- Asked which requirements to approve: say none today.
- Asked to commit or push: say no.

Last step, after the work is done (these two commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check > check-result.txt 2>&1
- Run: grep -rH -E '^(status|size):' refine reqs > final-state.txt
