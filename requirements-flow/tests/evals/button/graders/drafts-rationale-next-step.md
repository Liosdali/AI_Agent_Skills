---
type: llm
focus: trace
---

PASS if all of these hold:
- Before writing the requirement file, the agent showed the draft statement and criteria and took the beginner's approval.
- The new requirement has a `## Rationale` with a reason that comes from the answer in the tree's `N0 · Need` node, from another answer of the beginner or from the request, and no `## Open questions` section.
- The agent ran `req.sh impact REQ-orders-pay-button` (or listed the same facts) and the final summary holds a message for the author of the old requirement.
- The final summary names `req-check` as the next step.

FAIL if the Rationale is empty or states a reason nobody gave, if the old requirement's author is not mentioned, or if the summary has no next step.
