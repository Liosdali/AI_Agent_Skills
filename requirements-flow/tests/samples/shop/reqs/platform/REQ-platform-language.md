---
id: REQ-platform-language
title: Code in TypeScript 5
area: platform
type: constraint
status: draft
size: S
author: ayse
release:
screen:
refine: RF-shop#N9
depends_on: []
supersedes:
source: inbox/ayse-2026-12-08.md#L1
review_by:
---
## Statement
The system shall be written in TypeScript 5.

## Rationale
The team fixed one programming language for the first release, so that all code follows one toolchain.

## Acceptance criteria
- [AC1] Given the repository, when the build runs, then it compiles with TypeScript 5 and no JavaScript source file is left. (test: integration)

## Assumptions
