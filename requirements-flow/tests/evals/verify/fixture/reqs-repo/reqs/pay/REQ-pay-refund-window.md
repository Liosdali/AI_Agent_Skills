---
id: REQ-pay-refund-window
title: No refund after 14 days
area: pay
type: functional
status: approved
size: S
author: ayse
release: 2026-S50
screen:
refine: RF-refund#N3
depends_on: []
supersedes:
source: inbox/ayse-2026-11-20.md#L1
review_by:
---
## Statement
When a refund is requested more than 14 days after the payment, the system shall reject the request.

## Rationale
A refund goes back to the card without a call to support, so the system must know for how long a refund is open.

## Acceptance criteria
- [AC1] Given an order paid 15 days ago, when a refund is requested, then the request is rejected. (test: unit)
- [AC2] Given an order paid 14 days ago, when a refund is requested, then the request is accepted. (test: unit)

## Assumptions
