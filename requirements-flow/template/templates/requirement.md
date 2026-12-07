---
id: REQ-<area>-<slug>
title: <short title>
area: <area>
type: functional            # functional | quality | constraint
status: draft               # draft | approved | in-progress | done | cancelled | superseded
author: <handle>            # handle from team.md
release:                    # required from approved on, e.g. 2026-S50
depends_on: []
supersedes:                 # change loop only
source: inbox/<handle>-<YYYY-MM-DD>.md#L<n>
review_by:                  # set by a decision
---
<!--
Statement: one sentence in one EARS pattern.
English:                          Turkish:
  When <trigger>, the system shall <response>.      ... olduğunda, sistem ... -meli
  While <state>, the system shall <response>.       ... iken, sistem ... -meli
  If <unwanted condition>, then the system shall <response>.   Eğer ... ise, sistem ... -meli
  Where <feature is included>, the system shall <response>.    ... varsa, sistem ... -meli
  The system shall <response>.                      Sistem ... -meli
-->
## Statement
When <trigger>, the system shall <response>.

## Rationale

## Acceptance criteria
- Given ..., when ..., then ...

## Open questions
- [ ] <question> (owner: <handle>)

## Assumptions
