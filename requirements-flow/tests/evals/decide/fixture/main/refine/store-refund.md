---
id: RF-store-refund
source: inbox/mehmet-2026-12-02.md#L1
author: mehmet
status: closed
---
## Request
A store refund must be asked for in time, and it is never more than what was paid.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "The store desk refunds by hand, and twice it paid back more than the customer paid. It works when the system refuses such a refund."
source: user
by: mehmet
children: [N1]

## N1 · Release scope
parent: N0
question: Which refund rules belong in this release?
options: [the amount of a refund, the time limit of a refund, refunds in cash]
answer: the amount of a refund, the time limit of a refund
source: suggestion
by: mehmet
children: [N2, N3]
out_of_scope: [refunds in cash]

## N2 · Refund amount
parent: N1
question: Order 2001 was paid with 80.00 EUR. The desk asks for a refund of 80.01 EUR. What must happen?
answer: "The system rejects it. A refund of exactly 80.00 EUR is fine."
source: user
by: mehmet
reqs: [REQ-pay-refund-cap]

## N3 · Late refund
parent: N1
question: Order 2001 was paid 15 days ago. The desk asks for a refund. What must happen?
answer: "The system rejects it. The store gives 14 days."
source: user
by: mehmet
reqs: [REQ-pay-refund-late]
