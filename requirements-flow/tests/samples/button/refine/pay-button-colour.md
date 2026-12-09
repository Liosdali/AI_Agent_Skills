---
id: RF-pay-button-colour
source: inbox/ayse-2026-12-08.md#L1
author: ayse
status: closed
---
## Request
Change the colour of the button under the summary section on the order detail page to the new brand blue.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "The Pay now button is grey, and users with an unpaid order do not see it as the next step. It works when the button has the brand blue of the other main buttons."
source: user
by: ayse
children: [N1]

## N1 · Release scope
parent: N0
question: Which Pay now buttons change colour in this release?
options: [Pay now button on the order detail page, Pay now button on the order list page]
recommended: [Pay now button on the order detail page]
answer: Pay now button on the order detail page
source: suggestion
by: ayse
children: [N2]
out_of_scope: [Pay now button on the order list page]

## N2 · Button colour
parent: N1
question: Which background colour should the Pay now button have?
options: ["#1A73E8", "#174EA6"]
recommended: ["#1A73E8"]
answer: "#1A73E8"
source: suggestion
by: ayse
reqs: [REQ-orders-pay-button-2]
