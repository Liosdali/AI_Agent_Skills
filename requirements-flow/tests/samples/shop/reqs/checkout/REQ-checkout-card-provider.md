---
id: REQ-checkout-card-provider
title: Card payments through Stripe
area: checkout
type: constraint
status: draft
size: S
author: ayse
release:
screen:
refine: RF-shop#N7
depends_on: []
supersedes:
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
The system shall take card payments through Stripe.

## Rationale
The team chose one card provider for the first release, so that checkout has one integration to build and test.

## Acceptance criteria
- [AC1] Given a valid card, when the user pays an order, then the charge is created through the Stripe API. (test: integration)
- [AC2] Given a charge in Stripe, when the order is read, then it holds the Stripe charge ID. (test: integration)

## Assumptions
