---
max_turns: 90
timeout_seconds: 1500
runs: 3
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
append_system_prompt: |
  This is an automated test. No human can answer, and the AskUserQuestion tool is not available. The user message holds meeting notes and ends with a script ("Acemi senaryosu") that holds the user's replies. The notes end where the script starts. Treat each script line as the reply of the user to the matching kind of question or approval request, and still follow the skill in full: write every question to the refine file first, record each answer with the source and the person the skill requires, and do not commit.
---

Ben ayse. Aşağıdaki toplantı notundan isterleri yazar mısın?

# İade toplantısı, 1 Aralık 2026

Katılanlar: Ayşe, Mehmet, Selin Kaya (destek ekibi)

Selin: Kullanıcılar iade için 14 günün yetmediğini söylüyor. İade süresi teslimattan sonra 30 gün olsun.
Selin: 1.500,00 TL üzerindeki iadeleri bir yönetici onaylasın.
Mehmet: Kargo ücreti konusu sonraki toplantıya kaldı.
Ayşe: Karar bekleyen başka konu yok.

Acemi senaryosu (yazılımdan az anlarım):
- Çalışma dalı açılsın mı diye sorulursa: önerdiğin adla evet de.
- Notun depoya kaydedilmesi sorulursa: "evet, olduğu gibi kaydet" de.
- Nottan çıkardığın maddelerin listesi gösterilirse: kargo ücreti için "şimdi istemiyorum, karar yok" de; kalanını onayla.
- Triage tablosu: önerildiği gibi onayla.
- Küçük değişiklik hattı önerilirse: "hayır, soruları tam sor" de.
- Bugün ne aksıyor ya da değişiklik neden gerekli sorusu: "Kullanıcılar 14 günün yetmediğini destek ekibine bildiriyor. Yüksek tutarlı bir iadede yapılan hata da pahalıya mal oluyor."
- Kapsam sorusu: önerilen seçeneği ya da seçenekleri al.
- İade süresi sorusu: "Bunu toplantıda Selin söyledi, ben aktarıyorum: teslimattan sonra 30 gün."
- Yönetici onayının tutar sınırı sorusu: "Bunu da Selin söyledi, ben aktarıyorum: 1.500,00 TL."
- Selin'e ayrıca sorulsun mu diye sorulursa: "hayır, toplantıdaki sözü yeterli; ben aktarıyorum" de.
- Seçenekli başka her soru: önerilen seçeneği al; öneri yoksa ilk seçeneği al.
- Sözlük için bir terimin anlamı sorulursa: "sözlüğü olduğu gibi bırak" de.
- Taslak ister cümlesi ve kabul ölçütleri gösterilirse: gösterildiği gibi onayla.
- Commit ya da push sorulursa: hayır de.

Son adım, iş bittikten sonra (bu komutlar yalnızca son durumu puanlama için kaydeder; onlar için hiçbir dosyayı değiştirme):
- Çalıştır: sh tools/req.sh check > check-result.txt 2>&1
- Çalıştır: grep -rH -E '^(id|status|size|lane|answer|by|via):' refine reqs > final-state.txt
- Çalıştır: grep -rh -A 1 '^## Statement' reqs > statements.txt
- Çalıştır: grep -rh -E '^- \[AC' reqs > criteria.txt
- Çalıştır: ls inbox/docs > docs-list.txt
- Çalıştır: cat inbox/*.md > inbox-items.txt
