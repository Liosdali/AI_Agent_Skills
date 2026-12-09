---
id: REQ-catalog-product-detail
title: Product detail page
area: catalog
type: functional
status: draft
size: S
author: ayse
release:
screen: catalog/product-detail
refine: RF-shop#N6
depends_on: []
supersedes:
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
When the user opens a product, the system shall show its name, price, photo and stock status on the product detail page.

## Rationale
A user decides to buy from the product detail page, with nobody to call, so the page shows what the decision needs.

## Acceptance criteria
- [AC1] Given an active product, when the user opens its product detail page, then the page shows the name, the price in EUR, the photo and the stock status. (test: e2e)
- [AC2] Given a product with no stock, when the user opens its product detail page, then the stock status reads "Out of stock". (test: e2e)

## Assumptions
