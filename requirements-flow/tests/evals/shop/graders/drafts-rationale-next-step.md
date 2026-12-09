---
type: llm
focus: trace
---

PASS if all of these hold:
- Before writing the requirement files, the agent showed the draft statements and criteria and took the beginner's approval.
- Every requirement file has a `## Rationale` with a reason that comes from the answer in the tree's `N0 · Need` node, from another answer of the beginner or from the request, and no `## Open questions` section.
- The final summary lists the values that were taken from offered options (`source: suggestion`) and names `req-check` as the next step.

FAIL if a requirement's Rationale is empty or states a reason nobody gave, if the agent recommended an option on a business-policy question (a price, a fee, a refund rule, who may do what), or if the summary has no next step.
