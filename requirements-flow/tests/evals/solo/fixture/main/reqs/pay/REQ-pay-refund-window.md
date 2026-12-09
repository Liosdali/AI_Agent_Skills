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
refine: RF-refund-window#N2
depends_on: []
supersedes:
source: inbox/ayse-2026-11-20.md#L1
review_by:
---
## Statement
If a refund is requested more than 14 days after the delivery of the order, then the system shall reject the request.

## Rationale
The supplier takes goods back for 14 days only, so a later refund is a loss for the shop.

## Acceptance criteria
- [AC1] Given an order delivered 15 days ago, when a refund is requested, then the request is rejected. (test: unit)
- [AC2] Given an order delivered 14 days ago, when a refund is requested, then the request is accepted. (test: unit)

## Assumptions
