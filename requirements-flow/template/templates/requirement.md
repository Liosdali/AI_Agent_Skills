---
id: REQ-<area>-<slug>
title: <short title>
area: <area>
type: functional            # functional | quality | constraint
status: draft               # draft | approved | in-progress | done | cancelled | superseded
size: S                     # XS | S | M | L | XL  (approved needs XS or S; split larger ones)
author: <handle>            # handle from team.md
release:                    # required from approved on, e.g. 2026-S50
screen:                     # optional, <menu>/<screen>#<section>, e.g. checkout/payment#methods
refine: RF-<slug>#N<k>      # question-tree node this requirement came from
depends_on: []
supersedes:                 # change loop only
source: inbox/<handle>-<YYYY-MM-DD>.md#L<n>
review_by:                  # release that revisits it: set by a vote, or by a person when Assumptions is not empty
---
<!--
Statement: one sentence in one EARS pattern.
English:                          Turkish:
  When <trigger>, the system shall <response>.      ... olduğunda, sistem ... -meli
  While <state>, the system shall <response>.       ... iken, sistem ... -meli
  If <unwanted condition>, then the system shall <response>.   Eğer ... ise, sistem ... -meli
  Where <feature is included>, the system shall <response>.    ... varsa, sistem ... -meli
  While <state>, when <trigger>, the system shall <response>.  ... iken ... olduğunda, sistem ... -meli
  The system shall <response>.                      Sistem ... -meli
Rationale: why the requirement exists, in one or two sentences: the problem it solves and what happens without it.
Acceptance criteria: one '- [AC<n>] <text> (test: <layer>)' line each, n ascending;
layer is unit | integration | e2e | manual.
Assumptions: one '- ' line per assumption the requirement rests on. An approved requirement with
assumptions needs review_by.
An open point does not go into this file. It is a node in the refine file, with an owner.
-->
## Statement
When <trigger>, the system shall <response>.

## Rationale

## Acceptance criteria
- [AC1] Given ..., when ..., then ... (test: unit)

## Assumptions
