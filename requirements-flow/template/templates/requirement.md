---
id: REQ-<area>-<slug>        # the slug names the thing and the behaviour, never a value (no colour, amount, limit)
title: <short title>
area: <area>
type: functional            # functional | quality | constraint
status: draft               # draft | approved | in-progress | done | cancelled | superseded
size: S                     # XS | S | M | L | XL  (approved needs XS or S; split larger ones)
risk:                       # optional: low | normal | high; empty means normal. low only when no topic of risk-topics.txt is touched
priority:                   # optional: must | should | could; a person sets it
author: <handle>            # handle from team.md
stakeholder:                # optional: handle from team.md of the person the requirement is for
release:                    # required from approved on, e.g. 2026-S50
carried_from: []            # releases it left without being delivered, the earliest first; req.sh carry writes it
screen:                     # optional, <menu>/<screen>#<section>, e.g. checkout/payment#methods
refine: RF-<slug>#N<k>      # question-tree node this requirement came from
depends_on: []
parent:                     # optional: ID of the requirement that this one details
supersedes:                 # change loop only
source: inbox/<handle>-<YYYY-MM-DD>.md#L<n>
review_by:                  # release that revisits it; a person names it: after a vote that kept an objection, or with Assumptions
---
<!--
Statement: one sentence in one EARS pattern.
English:                          Turkish:
  When <trigger>, the system shall <response>.      ... olduğunda, sistem ... -meli
  While <state>, the system shall <response>.       ... iken, sistem ... -meli
  If <unwanted condition>, then the system shall <response>.   Eğer ... -rse, sistem ... -meli
  Where <feature is included>, the system shall <response>.    ... varsa, sistem ... -meli
  While <state>, when <trigger>, the system shall <response>.  ... iken ... olduğunda, sistem ... -meli
  The system shall <response>.                      Sistem ... -meli
Rationale: why the requirement exists, in one or two sentences from the tree's N0 (Need) answer: the problem it
solves and what happens without it. Do not restate the statement.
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
