---
id: RF-order-pay
source: inbox/mehmet-2026-11-02.md#L1
author: mehmet
status: closed
---
## Request
Users must be able to pay an unpaid order.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "A user with an unpaid order has no place to pay it, so support takes the payment by phone. It works when the user pays from the order detail page alone."
source: user
by: mehmet
children: [N1]

## N1 · Release scope
parent: N0
question: Where can the user pay an unpaid order in this release?
options: [on the order detail page, from a reminder email]
recommended: [on the order detail page]
answer: on the order detail page
source: suggestion
by: mehmet
children: [N2]
out_of_scope: [from a reminder email]

## N2 · Pay button
parent: N1
question: Where on the order detail page does the user start the payment?
options: [a button under the summary section, a button in the page header]
recommended: [a button under the summary section]
answer: "A grey button, #5F6368, under the summary section, labelled Pay now"
source: user
by: mehmet
reqs: [REQ-orders-pay-button]
