---
id: REQ-odeme-iade-onayi
title: Yüksek tutarlı iadede yönetici onayı
area: odeme
type: functional
status: draft
size: S
risk:
priority: should
author: ayse
stakeholder: selin
release:
carried_from: []
screen:
refine: RF-iade-onayi#N2
depends_on: []
parent:
supersedes:
source: inbox/ayse-2026-12-01.md#L2
review_by:
---
## Statement
İade tutarı 1.500,00 TL'yi aştığında, sistem iade isteğini yönetici onayına göndermelidir.

## Rationale
Yüksek tutarlı bir iadede yapılan hata pahalıya mal oluyor. Destek ekibi bu iadeleri bir yöneticinin görmesini istiyor.

## Acceptance criteria
- [AC1] 1.500,01 TL tutarında bir iade isteği varken, kullanıcı isteği gönderdiğinde, sistem isteği "Yönetici onayı bekliyor" durumuna alır. (test: unit)
- [AC2] 1.500,00 TL tutarında bir iade isteği varken, kullanıcı isteği gönderdiğinde, sistem isteği yönetici onayına göndermez. (test: unit)

## Assumptions
