---
id: REQ-orders-pay-button
title: Pay now button on the order detail page
area: orders
type: functional
status: superseded
size: S
author: mehmet
release: 2026-S50
screen: orders/order-detail#summary
refine: RF-order-pay#N2
depends_on: []
supersedes:
source: inbox/mehmet-2026-11-02.md#L1
review_by:
---
## Statement
While an order is unpaid, the system shall show a Pay now button with background colour #5F6368 under the summary section of the order detail page.

## Rationale
A user with an unpaid order needs a place to start the payment.

## Acceptance criteria
- [AC1] Given an unpaid order, when the user opens the order detail page, then the summary section shows a button labelled "Pay now". (test: e2e)
- [AC2] Given an unpaid order, when the Pay now button is shown, then its background colour is #5F6368. (test: unit)
- [AC3] Given a paid order, when the user opens the order detail page, then the summary section shows no Pay now button. (test: e2e)

## Assumptions
