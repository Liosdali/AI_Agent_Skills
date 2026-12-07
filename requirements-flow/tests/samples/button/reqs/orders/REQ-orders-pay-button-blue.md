---
id: REQ-orders-pay-button-blue
title: Brand blue Pay now button on the order detail page
area: orders
type: functional
status: draft
size: XS
author: ayse
release:
screen: orders/order-detail#summary
refine: RF-pay-button-colour#N2
depends_on: []
supersedes: REQ-orders-pay-button
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
While an order is unpaid, the system shall show a Pay now button with background colour #1A73E8 under the summary section of the order detail page.

## Rationale
The button uses the new brand blue.

## Acceptance criteria
- [AC1] Given an unpaid order, when the user opens the order detail page, then the summary section shows a button labelled "Pay now". (test: e2e)
- [AC2] Given an unpaid order, when the Pay now button is shown, then its background colour is #1A73E8. (test: unit)
- [AC3] Given a paid order, when the user opens the order detail page, then the summary section shows no Pay now button. (test: e2e)

## Open questions

## Assumptions
