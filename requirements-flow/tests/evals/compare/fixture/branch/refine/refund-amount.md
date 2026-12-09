---
id: RF-refund-amount
source: inbox/ayse-2026-12-08.md#L1
author: ayse
status: open
---
## Request
A customer with an accepted refund gets back what they paid.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "Customers call the shop because a refund was lower than what they paid. It works when a refund is the amount of the order."
source: user
by: ayse
children: [N1]

## N1 · Release scope
parent: N0
question: Which refund amounts belong in this release?
options: [the refund of a whole order, the refund of a part of an order]
recommended: [the refund of a whole order]
answer: the refund of a whole order
source: suggestion
by: ayse
children: [N2]
out_of_scope: [the refund of a part of an order]

## N2 · Amount
parent: N1
question: Order 1042 cost 200 TL. Its refund is accepted 3 days after the delivery. How much does the customer get back?
answer: "200 TL, the amount they paid."
source: user
by: ayse
reqs: [REQ-pay-refund-full-amount]
