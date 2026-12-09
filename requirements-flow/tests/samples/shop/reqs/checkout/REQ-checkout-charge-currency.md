---
id: REQ-checkout-charge-currency
title: Card charges in EUR
area: checkout
type: constraint
status: draft
size: S
author: ayse
release:
screen:
refine: RF-shop#N11
depends_on: []
supersedes:
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
The system shall charge every card payment in EUR.

## Rationale
The team voted on the charge currency (CONFLICT-charge-currency); one currency keeps prices and charges equal.

## Acceptance criteria
- [AC1] Given an order of 19.99 EUR, when the user pays by card, then the charge is created for 19.99 EUR. (test: integration)
- [AC2] Given a created charge, when the order is read, then its currency is EUR. (test: integration)

## Assumptions
