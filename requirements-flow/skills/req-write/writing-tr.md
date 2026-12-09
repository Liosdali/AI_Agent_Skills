# Türkçe yazım

`req.config` dosyasında `lang: tr` varsa oku. İster cümleleri, kabul kriterleri, sorular, özetler ve inceleyicinin `suggest:` satırları için geçerlidir.

## Kurallar

- Kısa cümle kur. Bir cümlede bir fikir olsun.
- Etken çatı kullan ve özneyi yaz. "Konum güncellenir" değil, "Operatör konumu günceller".
- Hitap kullanma. Soruyu konunun üzerine kur: "Operatör uçakları bugün nasıl takip ediyor?"
- Kalıp çeviri yapma. İngilizce kalıbı kelime kelime Türkçeye taşıma.
- Değerleri değer olarak yaz: "120,00 TL", "30 gün", "#1A73E8", tırnak içinde ekran metni.
- Sözlükteki (`glossary.md`) terimi kullan. Aynı şeye iki ad verme.
- Anahtarları, etiketleri ve durumları çevirme: `status: draft`, `[AC1]`, `(test: unit)`, `source: user`. Kontrol betiği bunları okur.
- Alıntıyı çevirme. Gelen metin hangi dildeyse alıntı o dilde kalır.
- Düğüm başlığını ve soruyu Türkçe yaz: `## N0 · İhtiyaç`, `## N1 · Sürüm kapsamı`. Düğüm numarası (`N0`) ve bölüm adları (`## Request`, `## Statement`, `## Rationale`, `## Acceptance criteria`, `## Assumptions`) olduğu gibi kalır.

## Tutar, sayı ve tarih

- Tutar: binlik ayırıcı nokta, ondalık ayırıcı virgül, sonra boşluk ve para birimi: `1.500,00 TL`, `120,00 TL`, `0,50 TL`. Kuruşu hep yaz; "1500 lira" ya da "1,5 bin TL" yazma.
- Refine dosyasında virgül liste ayırıcıdır. Tutarı her yerde çift tırnak içine al: `options: ["1.000,00 TL", "1.500,00 TL"]`, `answer: "1.500,00 TL"`.
- Yüzde işareti sayıdan önce gelir: `%95`. Aralık: `1-5 arası`, `en az 8, en çok 64 karakter`.
- Süre ve sınır: sayı ve birim, `30 gün`, `2 saniye içinde`, `en çok 3 deneme`. "Hemen", "derhal", "kısa sürede" yazma; süreyi yaz.
- Tarih `2026-12-09`, saat `14:30` biçiminde yazılır. Saat dilimi önemliyse yaz: `14:30 (Türkiye saati)`.

## Kimlik ve dosya adı

Kimlik (`REQ-<alan>-<slug>`, `RF-<slug>`), alan adı ve dosya adı yalnızca küçük ASCII harf, rakam ve `-` içerir. Türkçe harfi karşılığıyla yaz: `ı → i`, `İ → i`, `ğ → g`, `ü → u`, `ş → s`, `ö → o`, `ç → c`.

| Konu | Kimlik |
|---|---|
| İade süresi | `REQ-odeme-iade-suresi` |
| Şifre sıfırlama | `REQ-giris-sifre-sifirlama` |
| Çağrı kodu girişi | `REQ-ucus-cagri-kodu-girisi` |

Kimlik bir şeyi ve davranışı adlandırır, değer taşımaz: `REQ-odeme-iade-suresi`, `REQ-odeme-iade-30-gun` değil. Başlık (`title:`) Türkçe harflerle yazılır.

## İster cümlesi

Şablondaki kalıplardan birini kullan. Yüklem `-meli` / `-malı` ile biter ve cümlede bir tane olur.

| Durum | Kalıp |
|---|---|
| Bir olay olduğunda | Sipariş ödendiğinde, sistem ... göstermelidir. |
| Bir durum sürerken | Sipariş ödenmemiş iken, sistem ... göstermelidir. |
| İstenmeyen bir durumda | Eğer kart reddedilirse, sistem ... göstermelidir. (Ad cümlesinde: Eğer stok boş ise, sistem ... göstermelidir.) |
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
| Sistem bildirimi derhal göndermelidir | Sistem bildirimi 5 saniye içinde göndermelidir |
| Sistem ilgili kayıtları göstermelidir | Sistem siparişe ait iade kayıtlarını göstermelidir |
| Sistem gerekli alanları doğrulamalıdır | Sistem ad, e-posta ve telefon alanlarını doğrulamalıdır |
| Sistem bazen uyarı göstermelidir | Stok 5'in altına düştüğünde, sistem "Stok azaldı" uyarısını göstermelidir |

Kontrol betiği listedeki sözcüğü ekiyle de bulur: "hızlıdır", "uygunsa", "gerekliyse", "basitçe". Sözcüğü ek değiştirerek geçirmeye çalışma; yerine ölçüyü ya da koşulu yaz. Türetilmiş sözcük başka sözcüktür ve uyarı almaz: "sağlamalıdır", "etkinlik", "uygulama".

## Kabul kriteri

Kriterin üç parçası aynı sırayla yazılır: başlangıç durumu, eylem, sonuç. Türkçe depoda kriteri Türkçe kalıpla yaz: `... varken` ya da `... iken`, `... -dığında`, `sistem ... -r`. `Given`, `when`, `then` sözcüklerini kullanma.

Depoda bu sözcüklerle yazılmış eski kriterler varsa onlara dokunma; kimse istemeden bir isteri yeniden yazma. Aynı isterin kriterlerinde iki biçimi karıştırma: eski bir istere kriter ekliyorsan onun biçimini sürdür.

```text
- [AC1] 120,00 TL ödenmiş bir sipariş varken, kullanıcı 120,01 TL iade istediğinde, sistem isteği reddeder. (test: unit)
```

Etiket (`[AC1]`) ve katman (`(test: unit)`) İngilizce kalır; kontrol betiği yalnızca bu ikisini okur.

Sonuç geniş zamanla yazılır ("reddeder", "gösterir"), `-meli` ile değil: kriter olması gerekeni değil, test anında olanı söyler. Tutarı, sınırı ve ekran metnini kriterde de değer olarak yaz.

## İnceleme ve öneri

İnceleyici bulgunun `why:`, `ask:` ve `suggest:` satırlarını Türkçe yazar; `quote:` satırı isterden olduğu gibi kopyalanır. `suggest:` satırındaki yeni cümle bu kılavuzdaki her kurala uyar: tek cümle, sonda tek `-meli` / `-malı` yüklemi, etken çatı, adı yazılmış özne, değer olarak yazılmış değerler, sözlükteki terimler. İnceleyici bilmediği bir değeri öneriye koymaz; eksik bilgi `ask` bulgusudur.
