---
id: REQ-pay-refund-late
title: No refund after 14 days
area: pay
type: functional
status: draft
size: S
author: mehmet
release:
screen:
refine: RF-store-refund#N3
depends_on: []
supersedes:
source: inbox/mehmet-2026-12-02.md#L1
review_by:
---
## Statement
When a refund is requested more than 14 days after the payment, the system shall reject the request.

## Rationale
The store gives 14 days for a refund, and the desk has no way to see how old a payment is.

## Acceptance criteria
- [AC1] Given an order paid 15 days ago, when a refund is requested, then the request is rejected. (test: unit)

## Assumptions
