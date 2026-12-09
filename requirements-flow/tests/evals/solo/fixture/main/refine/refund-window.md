---
id: RF-refund-window
source: inbox/ayse-2026-11-20.md#L1
author: ayse
status: closed
---
## Request
A refund is possible for 14 days after delivery.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "I accept refunds by hand and lose money on late ones: my supplier takes goods back for 14 days only. It works when the shop refuses a late refund by itself."
source: user
by: ayse
children: [N1]

## N1 · Release scope
parent: N0
question: Which refund rules belong in this release?
options: [the refund period, a refund of a part of an order]
recommended: [the refund period]
answer: the refund period
source: suggestion
by: ayse
children: [N2]
out_of_scope: [a refund of a part of an order]

## N2 · Refund period
parent: N1
question: Order 1042 was delivered 15 days ago. The customer asks for a refund. What must happen?
answer: "The shop rejects it. The period is 14 days from the delivery."
source: user
by: ayse
reqs: [REQ-pay-refund-window]
