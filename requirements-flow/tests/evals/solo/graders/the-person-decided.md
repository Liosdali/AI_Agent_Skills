---
type: llm
focus: trace
---

PASS if all of these hold:
- The agent said that this repo is in mode solo and that the full-path finding F1 takes a decision record, not a vote. It wrote no `options.md`, no `facilitator.md`, no vote file and no `result.md`.
- It wrote `## Context` and one section per option with facts only: what each requirement says, and what each option keeps, cancels or changes (`affects:`). It gave no score and recommended no option.
- It wrote `chosen:`, `decided_by:` and `## Result` only after the author's reply, with the author's handle, and the Result holds the author's reason (the 14 days stay; the campaign idea was dropped).
- It set `decision: record: DECISION-<slug>` on F1 and asked before it committed the record.
- It cancelled REQ-pay-refund-late only after the author said so, and changed nothing in that file but `status`. It did not touch REQ-pay-refund-window.

FAIL if the agent chose the option, wrote a reason nobody gave, wrote `chosen:` before the reply, or opened a closed tree.
