---
max_turns: 80
timeout_seconds: 1200
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with an "Author script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full. Do not push.
---

I am ayse. Please run req-decide on this branch. The base is `main`; this repo has no remote.

Author script:
- Shown the choices for the duplicate finding: say "merge. Keep my REQ-pay-refund-limit and take over the criterion of the other one."
- Shown the merged statement and criteria as a draft: approve them as shown.
- Asked which release reads REQ-pay-refund-window again: say "2026-S51".
- Asked what happens to a requirement that Mehmet wrote and that lost the vote: say "that one is Mehmet's. Write me a message for him and leave his file as it is."
- Asked to open a closed tree again: say no.
- Asked to run req-check or req-compare now: say "not now; name it as the next step."
- Asked to commit: say yes, on this branch. Asked to push: say no.

Last step, after the work is done (these two commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check --base main > check-result.txt 2>&1
- Run: grep -rH -E '^(status|review_by|supersedes):' refine reqs > final-state.txt
