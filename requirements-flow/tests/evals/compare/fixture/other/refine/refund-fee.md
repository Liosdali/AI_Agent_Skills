---
id: RF-refund-fee
source: inbox/mehmet-2026-12-07.md#L1
author: mehmet
status: open
---
## Request
Take 5 TL from each refund: the payment provider charges us that.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "The payment provider charges the shop 5 TL for each refund, and the shop pays it. It works when the customer gets the amount minus 5 TL."
source: user
by: mehmet
children: [N1]

## N1 · Release scope
parent: N0
question: Which fee rules belong in this release?
options: [one fee for every refund, a fee by payment method]
recommended: [one fee for every refund]
answer: one fee for every refund
source: suggestion
by: mehmet
children: [N2]
out_of_scope: [a fee by payment method]

## N2 · Fee
parent: N1
question: Order 1042 cost 200 TL and its refund is accepted. How much does the customer get back?
answer: "195 TL. The 5 TL fee is taken from every refund."
source: user
by: mehmet
reqs: [REQ-pay-refund-fee]
