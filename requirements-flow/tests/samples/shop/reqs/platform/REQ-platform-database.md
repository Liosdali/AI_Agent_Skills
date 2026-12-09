---
id: REQ-platform-database
title: Orders in PostgreSQL 16
area: platform
type: constraint
status: approved
size: S
author: ayse
release: 2026-S50
screen:
refine: RF-shop#N10
depends_on: []
supersedes:
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
The system shall store orders in PostgreSQL 16.

## Rationale
The team fixed one database for orders in the first release.

## Acceptance criteria
- [AC1] Given a new order, when it is saved, then a row exists in the orders table of a PostgreSQL 16 database. (test: integration)

## Assumptions
