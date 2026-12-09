---
id: REQ-odeme-iade-suresi
title: Teslimattan sonra 30 gün iade süresi
area: odeme
type: functional
status: draft
size: S
risk:
priority: must
author: ayse
stakeholder: selin
release:
carried_from: []
screen:
refine: RF-iade-suresi#N2
depends_on: []
parent:
supersedes:
source: inbox/ayse-2026-12-01.md#L1
review_by:
---
## Statement
Kullanıcı teslimattan sonraki 30 gün içinde iade istediğinde, sistem iade isteğini kabul etmelidir.

## Rationale
Kullanıcılar 14 günlük sürenin yetmediğini destek ekibine bildiriyor. Süre teslimattan sayılınca kullanıcı ürünü görmeden süre işlemez.

## Acceptance criteria
- [AC1] Teslimatının üzerinden 30 gün geçmiş bir sipariş varken, kullanıcı iade istediğinde, sistem isteği kabul eder. (test: unit)
- [AC2] Teslimatının üzerinden 31 gün geçmiş bir sipariş varken, kullanıcı iade istediğinde, sistem isteği reddeder. (test: unit)

## Assumptions
