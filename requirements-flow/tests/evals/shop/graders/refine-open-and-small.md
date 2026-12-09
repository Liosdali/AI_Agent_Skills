---
type: llm
focus: trace
---

PASS if every refine file the agent wrote keeps `status: open` (req-check closes a tree after the review), every node has an answer that leads to children, reqs, out_of_scope or no_requirement, and every requirement file has `size: XS` or `size: S` and a `refine:` link.
PASS also if a node is unanswered because the simulated beginner could not answer, and the summary names the node, the question and the owner.
FAIL if the agent set a refine file to `status: closed`, set `status: approved`, `release:` or `review_by:` on a requirement, wrote `source: assumption` without the beginner saying so, or any requirement has `size` M, L or XL or no `refine:` link.
