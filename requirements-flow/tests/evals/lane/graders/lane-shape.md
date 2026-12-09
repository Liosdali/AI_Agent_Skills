---
type: llm
focus: trace
---

PASS if all of these hold:
- The agent classed the item as a `change` to REQ-orders-pay-button, ran `req.sh impact` for it before it proposed the lane, and named the small-change lane in the triage table together with what the lane shortens.
- The new refine file has `lane: small` and exactly two nodes: `N0 · Need` and one leaf that lists the new requirement in `reqs:`.
- The need is recorded in the user's words with `source: user`. The label "Pay order" is the user's own value from the request: its node has `source: user`, or `source: suggestion` only if "Pay order" was an offered option that the user picked.
- The agent asked no scope question, no coverage question and offered no prototype.

FAIL if the tree has a scope node or a third node, if the agent asked a question whose answer the request already gave without showing that answer, or if it set `lane: small` without running `impact`.
