---
id: REQ-pay-refund-full-amount
title: Refund of the amount paid
area: pay
type: functional
status: draft
size: S
author: ayse
release:
screen:
refine: RF-refund-amount#N2
depends_on: []
supersedes:
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
When a refund request is accepted within the refund period, the system shall return the amount paid for the order to the customer.

## Rationale
Customers call the shop because a refund was lower than what they paid. A refund of the amount paid ends those calls.

## Acceptance criteria
- [AC1] Given an order of 200 TL with a refund request accepted 3 days after the delivery, when the refund is paid, then the customer receives 200 TL. (test: unit)

## Assumptions
