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
If the card is declined, then the system shall show the message "Your card was declined".

## Rationale
A user who pays from home has nobody to ask, so the page says why the payment did not go through.

## Acceptance criteria
- [AC1] Given a card that Stripe declines, when the user pays, then the page shows "Your card was declined". (test: e2e)

## Assumptions
