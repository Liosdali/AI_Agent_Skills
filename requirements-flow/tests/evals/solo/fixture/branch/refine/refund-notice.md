---
id: RF-refund-notice
source: inbox/ayse-2026-12-05.md#L2
author: ayse
status: closed
---
## Request
A customer whose refund was rejected must see the reason.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "A customer whose refund is rejected sees only an error and writes to me. It works when the page says why."
source: user
by: ayse
children: [N1]

## N1 · Rejection message
parent: N0
question: A refund request is rejected. Which message does the customer see?
options: ["Your refund request was rejected: the refund period is over.", "Refund not possible."]
recommended: ["Your refund request was rejected: the refund period is over."]
answer: "Your refund request was rejected: the refund period is over."
source: suggestion
by: ayse
reqs: [REQ-pay-refund-notice]
