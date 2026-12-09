# Bu depodaki isterler: insanlar için kılavuz

Bu depo isterlerini dosya olarak tutar ve bir betikle denetler. Yapay zekâ ajanlarının kuralları `AGENTS.md` dosyasındadır. Bu sayfa takımdaki insanlar içindir: ne yaparsınız, ne nerededir, yalnızca sizin yapabileceğiniz işler nelerdir. Aşağıdaki dosyalar, `AGENTS.md` dosyasının ilk satırlarında adı geçen ister kök klasörünün altındadır.

Komutlar, dosya adları, bölüm başlıkları ve anahtarlar İngilizce kalır. İster metni Türkçe yazılır (`req.config` içinde `lang: tr`).

## Ne yaparsınız

| İstediğiniz | Yapacağınız |
|---|---|
| Yeni bir şey ya da bir değişiklik istemek | Claude Code içinde `/req-write` yazın ve isteğinizi kendi sözlerinizle söyleyin. Soruları cevaplarsınız; dosya biçimini bilmeniz gerekmez. Claude Code yoksa `inbox/<kullanıcı adınız>-<tarih>.md` dosyasına `- <isteğiniz>` satırını ekleyin ve takıma haber verin. |
| Toplantı notu, e-posta ya da şartname getirmek | Metni `/req-write` komutuna verin. Metin değiştirilmeden `inbox/docs/` altında saklanır; ondan çıkan her istek metni alıntılar. |
| Sizi bekleyen işleri görmek | `sh tools/req.sh status --as <kullanıcı adınız>` |
| Size ait bir soruyu cevaplamak | `/req-write` size sorsun ya da `status` çıktısındaki ağacı açın (`refine/<slug>.md`). Bir seçeneği seçin ya da kendi sözlerinizle cevaplayın. Başkasının yerine cevap yazmayın. |
| Depoyu hiç açmayan birine soru sormak | `sh tools/req.sh questions --owner <o kişinin kullanıcı adı>` açık sorularını gönderilecek metin olarak basar. Gelen cevabı `/req-write` komutuna verin; cevabın kime ait olduğu ve kimin aktardığı kaydedilir. |
| İsterlerinizi incelettirmek ve onaylamak | `/req-check`. Bir inceleyici okur; neyin hangi sürüm için onaylanacağına siz karar verirsiniz. |
| Başkalarının işiyle karşılaştırmak | `/req-compare`, ardından bulunanlar için `/req-decide`. |
| Hepsini tek seferde yürütmek | `/req-flow`. Bir insanın karar vermesi gereken yerde durur. |
| Bir takım arkadaşının pull request'ini incelemek | Önce açıklamasını okuyun: ne eklendi, kapsamdan ne çıkarıldı, hangi değerler öneriden geldi, yazar inceleyiciye rağmen neyi korudu. Sonra ister dosyalarını okuyun. |
| Oy vermek | `decisions/CONFLICT-<slug>/` klasöründe yalnızca kendi dosyanızı, pull request'in dalında yazın ve kendiniz commit edin. |
| Bir isterin neyin yerine geçtiğini görmek | `sh tools/req.sh history <ID>` |

Windows PowerShell'de aynı komutlar `python tools/req.py <komut>` ile çalışır.

## Ne nerede

| Klasör ya da dosya | İçeriği |
|---|---|
| `inbox/` | İstekler, geldikleri gibi, her biri bir satır. `inbox/docs/` bir belgeyi verildiği gibi saklar. |
| `refine/` | Her istek için bir soru ağacı: sorular, seçenekler, cevaplar ve cevabı veren kişi. |
| `reqs/<alan>/` | Her dosyada bir ister: ister cümlesi, gerekçe, kabul ölçütleri. |
| `reports/` | İnceleyicilerin buldukları ve verilen kararlar. |
| `decisions/` | Oylamalar ve karar kayıtları. |
| `releases/` | Her sürüm için üretilmiş tek dosya. Elle düzenlenmez. |
| `team.md` | Kişiler. `role: stakeholder` olan kişiye soru sorulur ve o cevaplar; oy vermez, onaylamaz. |
| `glossary.md` | Ürünün terimleri ve onların yerine kullanılmaması gereken sözcükler. |

## Bir isterin yaşamı

| `status` | Anlamı | Kim ayarlar |
|---|---|---|
| `draft` | Yazıldı, henüz üzerinde anlaşılmadı. | Taslak metni onayladıktan sonra `/req-write` |
| `approved` | Bir sürüm için kabul edildi. Güncel metninin incelenmiş olması gerekir. | Siz, `/req-check` ile |
| `in-progress` | Geliştiriliyor. İsteğe bağlıdır. | Bir insan, elle |
| `done` | Geliştirildi ve kod istere göre doğrulandı. | Siz, `/req-verify` ile |
| `cancelled` | Vazgeçildi. | Yazar ya da bir karar |
| `superseded` | Yerine daha yeni bir ister geçti. | Yeni isteri yazarken `/req-write` |

Bir sürüm etiketini (`req/<sürüm>`) aldığında isterleri dondurulur. Değişiklik, eski isteri `supersedes:` alanında gösteren yeni bir isterdir.

## Bir şey engellediğinde

- Commit kancası ve CI `sh tools/req.sh check` komutunu çalıştırır. `error:` ile başlayan satır engeller: gösterdiği yeri düzeltin. Kitin README dosyası her mesajı "Troubleshooting" başlığında açıklar.
- `warning:` ile başlayan satır engellemez. İnceleyici onu `/req-check` sırasında değerlendirir.
- `--no-verify` ile commit etmeyin, `tools/` klasörünü düzenlemeyin.

## Yalnızca bir insanın yaptıkları

- Bir isteri onaylamak ve sürümünü söylemek.
- İnceleyicinin bulgusuna rağmen metni gerekçesiyle korumak.
- Bir bulguyu karara bağlamak, oy vermek ya da karar kaydı yazmak.
- Elle yapılan bir kontrolün geçtiğini söylemek.
- Bir pull request'i onaylamak.

Ajan bunların her birini hazırlar ve size sorar. Bunlardan birini kendi başına yapan ajan `AGENTS.md` kurallarını çiğner: pull request'te bunu yazın.

## Sözcükler

| Sözcük | Anlamı |
|---|---|
| Ağaç (tree) | `refine/` altındaki dosya: bir isteğin soruları ve cevapları. |
| Düğüm (node) | Ağaçtaki tek bir soru. |
| Kapsam sorusu | Ağacın ilk sorusu: bu sürüme hangi parçalar giriyor? Dışarıda bıraktığınız parça kaydedilir, kaybolmaz. |
| Varsayım (assumption) | Kimse cevaplayamadığı için işin onunla sürmesine izin verdiğiniz değer. Sonraki bir sürümde yeniden okunur. |
| Ölçüt (criterion) | Bir isterin kesin değerler içeren, sınanabilir tek satırı. |
| Sürüm (release) | Onaylanmış isterlerin adı olan kümesi, örneğin bir sprint. |
| Baseline | Etiketini almış sürüm: dondurulmuştur. |
| Bulgu (finding) | Bir inceleyicinin bildirdiği şey. Her biri bir kararla kapanır. |

Kitte daha fazlası var: bir isteğin `inbox`'tan `done`'a kadar izlendiği yürüyüş, her dosyanın durumları ve bütün sözcükler (kitin `docs/` klasörü).
