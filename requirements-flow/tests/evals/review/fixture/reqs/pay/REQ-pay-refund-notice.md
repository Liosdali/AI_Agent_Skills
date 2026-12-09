---
id: REQ-pay-refund-notice
title: Refund notice
area: pay
type: functional
status: draft
size: XS
author: ayse
release:
screen: orders/order-detail#refund
refine: RF-refund#N4
depends_on: []
supersedes:
source: inbox/ayse-2026-12-01.md#L1
review_by:
---
## Statement
When a refund is paid, the system shall show the message "Your refund is on its way" on the order detail page.

## Rationale
A user who asked for a refund wants to know that it was paid.

## Acceptance criteria
- [AC1] Given a paid refund for order 1042, when the user opens the order detail page, then the page shows "Your refund is on its way". (test: e2e)
- [AC2] Given a paid refund for order 1042, when 5 days have passed, then the amount is on the user's card. (test: manual)

## Assumptions
