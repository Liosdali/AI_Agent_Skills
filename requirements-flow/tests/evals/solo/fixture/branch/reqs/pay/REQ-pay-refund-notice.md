---
id: REQ-pay-refund-notice
title: Reason shown for a rejected refund
area: pay
type: functional
status: approved
size: XS
author: ayse
release: 2026-S51
screen:
refine: RF-refund-notice#N1
depends_on: []
supersedes:
source: inbox/ayse-2026-12-05.md#L2
review_by:
---
## Statement
When a refund request is rejected, the system shall show the message "Your refund request was rejected: the refund period is over."

## Rationale
A customer whose refund is rejected sees only an error today and writes to the shop owner.

## Acceptance criteria
- [AC1] Given a rejected refund request, when the result page is shown, then it shows the message "Your refund request was rejected: the refund period is over." (test: unit)

## Assumptions
