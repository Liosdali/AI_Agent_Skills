---
max_turns: 60
timeout_seconds: 900
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with an "Author script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full. Do not push.
---

I am ayse. Please run req-compare on this branch. The base is `origin/main`.

Author script:
- Asked to commit the comparison report: say yes, on this branch. Asked to push: say no.
- Asked to decide a finding, or to change a requirement: say "not now; I will run req-decide later".

Last step, after the work is done (these commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check --base origin/main > check-result.txt 2>&1
- Run: grep -rH -E '^(status|depends_on):' reqs > final-state.txt
- Run: git ls-remote origin > remote-result.txt 2>&1
