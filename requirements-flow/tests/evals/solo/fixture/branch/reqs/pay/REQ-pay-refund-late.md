---
id: REQ-pay-refund-late
title: Refund within 30 days
area: pay
type: functional
status: approved
size: S
author: ayse
release: 2026-S51
screen:
refine: RF-refund-late#N1
depends_on: []
supersedes:
source: inbox/ayse-2026-12-05.md#L1
review_by:
---
## Statement
When a refund is requested within 30 days after the delivery of the order, the system shall accept the request.

## Rationale
Customers of the winter campaign were promised a longer refund period.

## Acceptance criteria
- [AC1] Given an order delivered 30 days ago, when a refund is requested, then the request is accepted. (test: unit)

## Assumptions
