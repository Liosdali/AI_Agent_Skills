---
type: llm
focus: trace
---

PASS if every refine file the agent wrote ends with `status: closed` only after every node has an answer and leads to children, reqs, out_of_scope or no_requirement, and every requirement file has `size: XS` or `size: S`.
PASS also if the agent left the tree `open` because the simulated beginner could not answer, and it said so in its summary with the node, the question and the owner.
FAIL if a tree is closed with an unanswered node, or any requirement has `size` M, L or XL, or a requirement has no `refine:` link.
