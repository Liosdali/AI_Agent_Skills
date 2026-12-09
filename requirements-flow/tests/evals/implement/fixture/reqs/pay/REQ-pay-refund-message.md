---
id: REQ-pay-refund-message
title: Message for a rejected refund
area: pay
type: functional
status: approved
size: S
author: ayse
release: 2026-S50
screen:
refine: RF-refund#N4
depends_on: []
supersedes:
source: inbox/ayse-2026-11-20.md#L1
review_by:
---
## Statement
When the system rejects a refund request, the system shall show the user a message that names the reason.

## Rationale
A user whose refund is rejected calls support when the page does not say why.

## Acceptance criteria
- [AC1] Given an order paid 15 days ago, when a refund is requested, then the user sees the message for a late refund. (test: unit)

## Assumptions
