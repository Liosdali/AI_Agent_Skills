---
id: RF-refund
source: inbox/ayse-2026-12-01.md#L1
author: ayse
status: closed
---
## Request
Refund a paid order to the card that paid it.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "Support refunds by bank transfer today, which takes a week. It works when a refund goes back to the card with no call to support."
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
children: [N2, N3]
out_of_scope: [partial refund of an order]

## N2 · Refund above the amount paid
parent: N1
question: Order 1042 was paid with 120.00 EUR. The user asks for a refund of 120.01 EUR. What must happen?
answer: "The system rejects the refund."
source: user
by: ayse
reqs: [REQ-pay-refund-limit]

## N3 · Refund window
parent: N1
question: Order 1042 was paid 30 days ago. The user asks for a refund. What must happen?
answer: "The system accepts it. Online orders can be refunded for 30 days."
source: user
by: ayse
reqs: [REQ-pay-refund-window]
