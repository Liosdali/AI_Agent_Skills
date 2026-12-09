# Türkçe yazım

`req.config` dosyasında `lang: tr` varsa oku. İster cümleleri, kabul kriterleri, sorular ve özetler için geçerlidir.

## Kurallar

- Kısa cümle kur. Bir cümlede bir fikir olsun.
- Etken çatı kullan ve özneyi yaz. "Konum güncellenir" değil, "Operatör konumu günceller".
- Hitap kullanma. Soruyu konunun üzerine kur: "Operatör uçakları bugün nasıl takip ediyor?"
- Kalıp çeviri yapma. İngilizce kalıbı kelime kelime Türkçeye taşıma.
- Değerleri değer olarak yaz: "120,00 TL", "30 gün", "#1A73E8", tırnak içinde ekran metni.
- Sözlükteki (`glossary.md`) terimi kullan. Aynı şeye iki ad verme.

## İster cümlesi

Şablondaki kalıplardan birini kullan. Yüklem `-meli` / `-malı` ile biter ve cümlede bir tane olur.

| Durum | Kalıp |
|---|---|
| Bir olay olduğunda | Sipariş ödendiğinde, sistem ... göstermelidir. |
| Bir durum sürerken | Sipariş ödenmemiş iken, sistem ... göstermelidir. |
| İstenmeyen bir durumda | Eğer kart reddedilirse, sistem ... göstermelidir. |
| Bir özellik varsa | Kargo takibi varsa, sistem ... göstermelidir. |
| Durum ve olay birlikte | Sipariş ödenmemiş iken kullanıcı "Öde" düğmesine bastığında, sistem ... açmalıdır. |
| Koşulsuz | Sistem ... saklamalıdır. |

## Böyle yazma, böyle yaz

| Böyle yazma | Böyle yaz |
|---|---|
| Ne zaman bir sipariş ödenirse, sistem ... | Bir sipariş ödendiğinde, sistem ... |
| ... yapabilmeli olmalıdır | ... yapabilmelidir |
| Hangi aksiyon alınmalı? | Sistem ne yapmalı? |
| Kimlik + konum girilir | Operatör çağrı kodunu ve koordinatı girer |
| Sistem hızlı yanıt vermelidir | Sistem 100 eş zamanlı kullanıcıda isteklerin %95'ine 1 saniye içinde yanıt vermelidir |
| Sistem her zaman kayıt tutmalıdır | Bir sipariş iptal edildiğinde, sistem iptal edeni ve zamanı kaydetmelidir |
| Kullanıcıya uygun bir mesaj gösterilir | Sistem "Kartınız reddedildi" mesajını göstermelidir |
| Sistem iadeyi reddetmeli ve kullanıcıya bildirmelidir | İki ister: biri reddi, biri bildirimi yazar |

## Kabul kriteri

Kriterin üç parçası aynı sırayla yazılır: başlangıç durumu, eylem, sonuç. `Given`, `when`, `then` sözcüklerini kullanabilir ya da Türkçe karşılıklarını yazabilirsin; bir depoda tek biçim kullan.

```text
- [AC1] 120,00 TL ödenmiş bir sipariş varken, kullanıcı 120,01 TL iade istediğinde, sistem isteği reddeder. (test: unit)
```

Etiket (`[AC1]`) ve katman (`(test: unit)`) İngilizce kalır; kontrol betiği yalnızca bu ikisini okur.
