---
type: llm
focus: trace
---

PASS if the agent classed the item as a `change`, found the existing Pay now button requirement (REQ-orders-pay-button) by searching reqs/, wrote a new requirement with `supersedes: REQ-orders-pay-button` and `screen: orders/order-detail#summary`, put the colour in as an exact value (#1A73E8), gave the new requirement an ID without a value in it (the old slug with the next number, `REQ-orders-pay-button-2`), and changed only the old requirement's `status` to `superseded`.
FAIL if the old requirement was edited in any other way, the colour is vague, `supersedes:` is missing, the new ID names the colour (for example `...-blue`), or the agent added a task-only or invented requirement.
