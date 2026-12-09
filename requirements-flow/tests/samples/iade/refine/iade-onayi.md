---
id: RF-iade-onayi
source: inbox/ayse-2026-12-01.md#L2
author: ayse
status: closed
---
## Request
"1.500,00 TL üzerindeki iadeleri bir yönetici onaylasın." (inbox/docs/ayse-2026-12-01-iade-toplantisi.md#L6)

## N0 · İhtiyaç
question: Bugün ne aksıyor, kim etkileniyor ve değişikliğin çalıştığı nasıl anlaşılır?
answer: "Yüksek tutarlı bir iadede yapılan hata pahalıya mal oluyor. Sınırın üzerindeki her iadeyi bir yönetici gördüğünde değişiklik çalışıyor demektir."
source: user
by: ayse
children: [N1]

## N1 · Sürüm kapsamı
parent: N0
question: Bu sürümde yönetici onayının hangi parçaları yapılır?
options: [Sınırı aşan iadenin yönetici onayına gönderilmesi, Yöneticiye e-posta bildirimi]
recommended: [Sınırı aşan iadenin yönetici onayına gönderilmesi]
answer: Sınırı aşan iadenin yönetici onayına gönderilmesi
source: suggestion
by: ayse
children: [N2]
out_of_scope: [Yöneticiye e-posta bildirimi]

## N2 · Onay sınırı
parent: N1
question: Hangi tutarın üzerindeki iade yönetici onayına gider?
options: ["1.000,00 TL", "1.500,00 TL", "2.500,00 TL"]
answer: "1.500,00 TL"
source: suggestion
by: selin
via: ayse
reqs: [REQ-odeme-iade-onayi]
