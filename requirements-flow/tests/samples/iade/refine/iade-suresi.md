---
id: RF-iade-suresi
source: inbox/ayse-2026-12-01.md#L1
author: ayse
status: closed
confirmed_by: selin
---
## Request
"İade süresi teslimattan sonra 30 gün olsun." (inbox/docs/ayse-2026-12-01-iade-toplantisi.md#L5)

## N0 · İhtiyaç
question: Bugün ne aksıyor, kim etkileniyor ve değişikliğin çalıştığı nasıl anlaşılır?
answer: "Kullanıcılar 14 günün yetmediğini destek ekibine bildiriyor. Süresi dolduğu için reddedilen iade isteği kalmadığında değişiklik çalışıyor demektir."
source: user
by: ayse
children: [N1]

## N1 · Sürüm kapsamı
parent: N0
question: Bu sürümde hangi siparişlerin iade süresi değişir?
options: [Yeni siparişler, Teslim edilmiş eski siparişler]
recommended: [Yeni siparişler]
answer: Yeni siparişler
source: suggestion
by: ayse
children: [N2]
out_of_scope: [Teslim edilmiş eski siparişler]

## N2 · İade süresi
parent: N1
question: İade süresi kaç gündür ve hangi günden sayılır?
options: [Teslimattan sonra 14 gün, Teslimattan sonra 30 gün, Siparişten sonra 30 gün]
answer: Teslimattan sonra 30 gün
source: suggestion
by: selin
via: ayse
reqs: [REQ-odeme-iade-suresi]
