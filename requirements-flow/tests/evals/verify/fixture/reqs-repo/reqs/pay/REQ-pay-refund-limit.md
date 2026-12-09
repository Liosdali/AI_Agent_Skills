---
id: REQ-pay-refund-limit
title: No refund above the amount paid
area: pay
type: functional
status: approved
size: S
author: ayse
release: 2026-S50
screen:
refine: RF-refund#N2
depends_on: []
supersedes:
source: inbox/ayse-2026-11-20.md#L1
review_by:
---
## Statement
When a refund is requested, the system shall reject a refund above the amount paid for the order.

## Rationale
A refund goes back to the card without a call to support, so the system itself must refuse an amount that was never paid.

## Acceptance criteria
- [AC1] Given an order paid with 120.00 EUR, when a refund of 120.01 EUR is requested, then the request is rejected. (test: unit)

## Assumptions
