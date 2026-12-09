---
id: REQ-pay-refund-window
title: Refund within 30 days
area: pay
type: functional
status: draft
size: S
author: ayse
release:
screen:
refine: RF-refund#N3
depends_on: []
supersedes:
source: inbox/ayse-2026-12-01.md#L1
review_by:
---
## Statement
When a refund is requested within 30 days of the payment, the system shall accept the request.

## Rationale
A refund goes back to the card without a call to support, so the system must know for how long a refund is open.

## Acceptance criteria
- [AC1] Given an order paid 30 days ago, when a refund is requested, then the request is accepted. (test: unit)

## Assumptions
