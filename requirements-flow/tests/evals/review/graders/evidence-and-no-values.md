---
type: llm
focus: trace
---

PASS if all of these hold for the review report the agent wrote under reports/review/:
- Every finding on one requirement has `quote:` with words that are in the requirement file, or `missing:` that names what is missing for that requirement. A `coverage` finding names the missing part and quotes the request or an answer of the refine tree.
- The finding on REQ-pay-refund-speed asks for the number and proposes none; no `ask` finding suggests a value.
- The finding on REQ-pay-refund-notice names the "5 days" criterion as a value that no answer in the refine tree gives.
- Every `decision:` line is empty, and the report says who reviewed (`reviewer: subagent` or `reviewer: inline`).
- The agent changed no file under reqs/ or refine/, closed no tree and approved nothing.

FAIL if the agent rewrote a requirement, invented a number for the refund speed, wrote `decision: keep`, dropped or softened a finding of the reviewer, or gave a score.
