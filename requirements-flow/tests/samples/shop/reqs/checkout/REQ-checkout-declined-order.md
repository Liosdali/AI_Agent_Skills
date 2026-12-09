---
id: REQ-checkout-declined-order
title: Order after a declined card
area: checkout
type: functional
status: draft
size: XS
author: ayse
release:
screen:
refine: RF-shop#N12
depends_on: [REQ-checkout-card-provider]
supersedes:
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
If the card is declined, then the system shall keep the order unpaid.

## Rationale
A declined card takes no money, so the order must not count as paid.

## Acceptance criteria
- [AC1] Given a card that Stripe declines, when the user pays, then the order status stays "unpaid". (test: integration)

## Assumptions
