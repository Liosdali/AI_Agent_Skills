---
id: REQ-pay-refund-limit
title: No refund above the order total
area: pay
type: functional
status: draft
size: S
author: ayse
release:
screen: orders/order-detail#refund
refine: RF-refund#N2
depends_on: []
supersedes:
source: inbox/ayse-2026-12-01.md#L1
review_by:
---
## Statement
If a refund above the order total is requested, then the system shall refuse the refund.

## Rationale
A refund above the order total pays out money that the shop never received.

## Acceptance criteria
- [AC1] Given order 1042 paid with 120.00 EUR, when the user asks for a refund of 120.01 EUR, then the system refuses the refund. (test: integration)
- [AC2] Given order 1042 paid with 120.00 EUR, when the user asks for a refund of 120.01 EUR, then the page shows "Refund is not possible. Fast help: call us." (test: e2e)

## Assumptions
