---
id: REQ-checkout-card-declined
title: Declined card message
area: checkout
type: functional
status: draft
size: S
author: ayse
release:
screen: checkout/payment
refine: RF-shop#N8
depends_on: [REQ-checkout-card-provider]
supersedes:
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
If the card is declined, then the system shall show the message "Your card was declined" and keep the order unpaid.

## Rationale
A user whose card is declined must know why the payment did not go through, and must not be charged.

## Acceptance criteria
- [AC1] Given a card that Stripe declines, when the user pays, then the page shows "Your card was declined". (test: e2e)
- [AC2] Given a card that Stripe declines, when the user pays, then the order status stays "unpaid". (test: integration)

## Assumptions
