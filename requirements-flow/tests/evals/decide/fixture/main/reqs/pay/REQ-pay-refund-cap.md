---
id: REQ-pay-refund-cap
title: Refund up to the amount paid
area: pay
type: functional
status: draft
size: S
author: mehmet
release:
screen:
refine: RF-store-refund#N2
depends_on: []
supersedes:
source: inbox/mehmet-2026-12-02.md#L1
review_by:
---
## Statement
If a requested refund is greater than the amount paid for the order, then the system shall reject the request.

## Rationale
The store desk paid back more than the customer paid, twice. The system refuses such a refund.

## Acceptance criteria
- [AC1] Given an order paid with 80.00 EUR, when a refund of 80.01 EUR is requested, then the request is rejected. (test: unit)
- [AC2] Given an order paid with 80.00 EUR, when a refund of 80.00 EUR is requested, then the request is accepted. (test: unit)

## Assumptions
