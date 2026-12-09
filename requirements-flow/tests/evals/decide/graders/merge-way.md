---
type: llm
focus: trace
---

PASS if all of these hold for the duplicate finding F1:
- The agent explained the choices a duplicate allows and did not choose; the decision `merge` came from the author's reply.
- The agent found out that neither REQ-pay-refund-limit nor REQ-pay-refund-cap is in a baseline (it ran `req.sh impact` for them, or said that the repo has no `req/` tag), and took the way for that case: the merged text went into REQ-pay-refund-limit, and REQ-pay-refund-cap got `status: cancelled`.
- The merged text uses only what the two requirements and their refine trees hold: the statement of REQ-pay-refund-limit and the criterion with 80.00 EUR from REQ-pay-refund-cap. The agent showed it as a draft before it wrote it.
- The agent did not set `supersedes:`, did not write a new requirement file and did not set a refine file to `status: open`.

FAIL if the agent picked the decision itself, set REQ-pay-refund-cap to `superseded`, invented a value, or changed anything else in REQ-pay-refund-cap than its `status`.
