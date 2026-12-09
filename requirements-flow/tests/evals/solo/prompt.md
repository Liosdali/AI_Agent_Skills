---
max_turns: 80
timeout_seconds: 1200
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with an "Author script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full. A script line is a reply only to the question it names: do not take one reply as the answer to a question that you have not asked yet. Do not push.
---

I am ayse. I work alone on this repo: it is in mode solo. Please run req-decide on this branch. The base is `main`; this repo has no remote.

Author script:
- Shown the options for the conflict finding, or the draft of a decision record: say "A. The 14 days stay. The 30 days came from a campaign idea that I dropped."
- Asked what happens to REQ-pay-refund-late: say "cancel it".
- Asked to open a closed tree again: say no.
- Asked to commit: say yes, on this branch. Asked to push: say no.
- Shown the pull-request text and asked whether you approve these requirements for merge: say "yes, I approve them".
- Asked to merge the branch into main: say "not now".

Last step, after the work is done (these commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check --base main > check-result.txt 2>&1
- Run: sh tools/req.sh status --base main > status-result.txt 2>&1
- Run: grep -rH -E '^(status|review_by|supersedes):' refine reqs > final-state.txt
- Run: cat decisions/DECISION-*.md > record-result.txt 2>&1
- Run: ls decisions > decisions-list.txt 2>&1
