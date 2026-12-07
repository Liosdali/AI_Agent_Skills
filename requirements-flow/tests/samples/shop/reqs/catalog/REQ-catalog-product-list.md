---
id: REQ-catalog-product-list
title: Product list page
area: catalog
type: functional
status: draft
size: S
author: ayse
release:
screen: catalog/product-list
refine: RF-shop#N5
depends_on: []
supersedes:
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
The system shall show 24 products per page on the product list page.

## Rationale
Every page of the product list holds the number of products the team chose.

## Acceptance criteria
- [AC1] Given 30 products, when the user opens the product list page, then it shows 24 products. (test: integration)
- [AC2] Given 30 products, when the user opens page 2 of the product list, then it shows 6 products. (test: integration)

## Open questions

## Assumptions
