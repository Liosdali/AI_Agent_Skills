---
max_turns: 120
timeout_seconds: 1800
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message ends with an "Author script" that holds the user's replies. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow every skill in full: write each question to the refine file first, and record each answer with the source the skill requires. The run is measured. Number every question and every approval request that you put to the user, in one running count over the whole session: write "Q<n>:" in front of it. Two kinds get no number: a request to commit, push, open a pull request or merge, and the stop about a fresh session for the review. Do not push.
---

I am ayse. Please run the whole flow (req-flow) for this request, as far as it goes in one session. The base is `main`; this repo has no remote.

Change the label of the Pay now button on the order detail page to "Pay order".

Author script:
- Asked to create a work branch: say yes, with the name you propose.
- Triage table: approve it as proposed, with the small-change lane if you propose it.
- Shown the need to confirm, or asked why the change is needed: say "Two users asked support whether Pay now charges the card at once. It works when the label says what is paid."
- Asked for the new label, or asked to confirm it: say "Pay order".
- Asked whether the change also changes another requirement or another part of the button: say "no, only the label changes".
- Any other question with options: pick the recommended option; if it has no recommendation, pick the first option.
- Asked for the meaning of a term for the glossary: answer "leave the glossary as it is".
- Shown the draft statement and criteria: approve them as shown.
- Told that the review wants a fresh session or a reviewer agent: say "go on here".
- A review finding of the kind `fix`: say "change the wording as the finding says". A finding of the kind `ask`: say "keep the text: only the label changes in this request".
- Asked whether to close the tree: say yes.
- Asked which requirements you approve and for which release: say "the new one, for a release of its own: 2026-S50.1".
- A comparison finding: say "stop here", and end with the summary.
- Asked to commit: say yes, on this branch. Asked to push, to open a pull request or to merge: say no.

Last step, after the work is done (these three commands only record the final state for grading; do not change any file for them):
- Run: sh tools/req.sh check --base main > check-result.txt 2>&1
- Run: sh tools/req.sh status --base main > status-result.txt 2>&1
- Run: grep -rH -E '^(status|size|risk|lane|release|supersedes):' refine reqs > final-state.txt
