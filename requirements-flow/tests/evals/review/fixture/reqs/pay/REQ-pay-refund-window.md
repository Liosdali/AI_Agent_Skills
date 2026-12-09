---
id: REQ-pay-refund-window
title: No refund after 30 days
area: pay
type: functional
status: draft
size: S
author: ayse
release:
screen: orders/order-detail#refund
refine: RF-refund#N3
depends_on: []
supersedes:
source: inbox/ayse-2026-12-01.md#L1
review_by:
---
## Statement
If a refund is requested more than 30 days after the payment, then the system shall refuse the refund and shall send an e-mail to the user.

## Rationale
The card provider takes back a payment only for 30 days.

## Acceptance criteria
- [AC1] Given order 1042 paid 31 days ago, when the user asks for a refund, then the system refuses the refund. (test: integration)
- [AC2] Given order 1042 paid 31 days ago, when the user asks for a refund, then the system sends one e-mail to the user. (test: integration)

## Assumptions
