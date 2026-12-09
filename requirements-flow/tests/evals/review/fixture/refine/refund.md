---
id: RF-refund
source: inbox/ayse-2026-12-01.md#L1
author: ayse
status: open
---
## Request
Refund a paid order to the card that paid it.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "Support refunds by bank transfer today, which takes a week, and people complain. It works when a refund goes back to the card with no call to support."
source: user
by: ayse
children: [N1]

## N1 · Release scope
parent: N0
question: Which refunds belong in this release?
options: [full refund of an order, partial refund of an order]
recommended: [full refund of an order]
answer: full refund of an order
source: suggestion
by: ayse
children: [N2, N3, N4, N5]
out_of_scope: [partial refund of an order]

## N2 · Refund above the order total
parent: N1
question: Order 1042 was paid with 120.00 EUR. The user asks for a refund of 120.01 EUR. What must happen?
answer: "The system refuses the refund and the page shows the message: Refund is not possible. Fast help: call us."
source: user
by: ayse
reqs: [REQ-pay-refund-limit]

## N3 · Late refund
parent: N1
question: Order 1042 was paid 31 days ago. The user asks for a refund. What must happen?
answer: "After 30 days the system refuses the refund, and the user gets an e-mail about it."
source: user
by: ayse
reqs: [REQ-pay-refund-window]

## N4 · Refund notice
parent: N1
question: The refund of order 1042 is paid. What does the user see?
answer: "The order detail page shows the message: Your refund is on its way"
source: user
by: ayse
reqs: [REQ-pay-refund-notice]

## N5 · Refund speed
parent: N1
question: How long may the system take to process a refund?
answer: "It must be quick. People complain when it takes long."
source: user
by: ayse
reqs: [REQ-pay-refund-speed]
