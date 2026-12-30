# Asker planlayıcı • v0.7.0

## Sentetik deneme

Açık formdaki sentetik köyü kullanın. Askeri Strateji sekmesinde Falanks ve 10000 seçin. Ufuk 24, dönem 6 saat olabilir. Ekonomi sekmesiyle paylaşılan rezerv, bütçe ve saat değerlerini kontrol edin. Ekonomi sekmesindeki dört kaynak ağırlığı maliyet puanını değiştirir. Kayıtlı köyde Bina Geliştirme ile aynı köyü seçin. Eksik asker türlerini plan dışında bırakın. Bilinmeyen adetlere sıfır yazmayın.

| Girdi | Sentetik örnek | Anlam |
|---|---|---|
| Ek konumlar | kışla=25:10 ahır=26:10 akademi=28:3 | Konum ve seviye. Çok sözcüklü isimlerde alt çizgi kullanın. |
| Askerler | 1:0:0:0:1:0 2:0:0:0:0:0 | Tür, ev, dış, destek, araştırıldı 1 veya 0, demirci |
| Ödenmiş eğitim | 19:1:2:60:135 | Bina türü, birlik, adet, sonraki saniye, aralık |
| Onaylı araştırma | 2:120:100:100:100:50:22=3 | Tür, saniye, dört maliyet, akademi 3. Ek koşul için sonuna örneğin :13=1 ekleyin. |

Bu rakamlar yalnız test girdileridir. Birden fazla kayıt boşlukla ayrılır. Tür sırası 1 Falanks, 2 Kılıçlı, 3 Kâşif, 4 Toytatın Şimşeği, 5 Druyid, 6 Heduan, 7 Koçbaşı, 8 Trebuşe. [Örnek veri](travian/data/army_example.json) elle giriş içindir. Araştırma alanı tek akademide sıralı çalışır. Doğrulanmış tüm şartları girin. Eksik araştırma için ücret veya süre uydurulmaz. Mevcut eğitim binası yoksa konumu seviye sıfır ile belirtin. Bina planlayıcısı hazırlık adımlarını ayrı gösterir. Altyapı tamamlanınca yeni gözlemle tekrar hesaplayın.

## Hedefler

TROOP_COUNT seçili türü, ATTACK_POWER saldırıyı, INFANTRY_DEFENSE ve CAVALRY_DEFENSE savunma türlerini, BALANCED_DEFENSE ağırlıklı ortalamayı, RAID_CAPACITY taşımayı ölçer. MOBILE_DEFENSE her türün iki savunmasından küçüğünü taban hızı ve adetle çarparak toplar. DAILY_TROOP_PRODUCTION ufukta tamamlanan yeni adedi 24 saate oranlar.

Eksik adet için tek normal binada toplam nominal eğitim bedeli ve süre gösterilir. Gerçek siparişler ufuk ve stokla sınırlıdır. Toplam kuyruk süresi yeni siparişlerin ufuk içinde kanalları meşgul ettiği sürelerin toplamıdır. Paralel çalışmada geçen süreden uzun olabilir. Hazırlık ilk siparişe dek geçen süredir. Varış süresi düz hat ve en yavaş birlik içindir. Altın yalnız ayrı bina önerisinde kullanılabilir.

## v1.3.0-A temel üretim • 29 Aralık 2026

Askerî Yönetim’de **Dört üretim ufku** ile seçili birliğin 6, 24, 72 ve 168 saatlik planlarını hesaplayın. Roma için sentetik köy ve Roma halkı seçilir. Galya mevcut form ve onaylı gözlem akışını kullanır.

KB-0.5.0 içindeki Standart Legends 3× Roma ve Galya birim eğitim maliyeti, tahıl ve süre kayıtları kullanılır. Doğrulanmamış katalog maliyeti planı engeller. Önceki sentetik Galya örneklerinin sabit maliyetleri sentetik etiketlidir. Saatlik kapasite sürekli sıranın teorik hızıdır. Günlük kapasite tamamlanmış birim sayısıdır. Ağırlıklı kaynak maliyetine göre saldırı ile piyade ve süvari savunması ayrı karşılaştırılır. Doğrulama kapsamı [mevcut veri raporunda](DATA_VALIDATION_REPORT.md) kayıtlıdır.

Stokla alınabilen adet rezerv sonrası hesaplanır. Darboğazlar, depo kapasitesi engelleri ve sürekli eğitim için saatlik kaynak farkı gösterilir. Temel plan, araştırması doğrulanmış bir birliği mevcut normal kışla, ahır veya atölyede planlar. Her ufuk aynı başlangıç durumundan hesaplanır ve yalnız ufuk içinde biten yeni işleri alır. Ödenmiş sıranın askerleri ayrı sayılır. Tahıl tüketimi tamamlanma anından itibaren ekonomik simülasyona yansır.

## v1.3.0-B1 Roma gözlem aktarımı • 30 Aralık 2026

Görüntü Merkezi’nde **Roma profilini aktar** ile Standart Legends 3× köy profilini doğrulayın. Birliklere genel bakış ekranında evdeki adedi ve seçilen birliğin kışla, ahır veya atölye ekranında eğitim kuyruğunu onaylayın. Sırada eğitim varsa sayaç türünü, birlik kimliğini, adedi ve süreleri aynı görüntüden doğrulayın. Ödenmiş sıranın maliyeti yeniden düşülmez.

Askerî Yönetim’de seçili Roma birliği için **Dört üretim ufku** kullanılır. Dış birlik, destek, araştırma ve demirci girdileri mevcut formdan gelir. Onaylı evdeki adet, formdaki evdeki değerin yerine geçer. Bu aşama tek eğitim binasının doğrulanmış sırasını destekler. Eksik, eski ve çelişkili kayıtlar planı engeller.

Aktarım, KB-0.5.0 Roma etiketleriyle sentetik ekran satırlarından başlayarak geçici SQLite ve arayüz üzerinden sınandı. Gerçek Roma birlik ve eğitim ekranlarının saha doğrulaması açık.

## v1.3.0-B2 karma üretim • 30 Aralık 2026

Alt yapı mevcut eğitim ve ekonomi olay motorlarını kullanır. Kışla ve ahırın ayrı kuyrukları aynı stok ve rezervle işler. Katalogda belirtilen araştırma ve bina koşulları aranır. Planlar tekli ve karma adayları her ufukta karşılaştırır. Gözlemle aktarılan tek eğitim binasının dışındaki kuyruklar için kullanıcı doğrulaması gerekir. Belirli adet hedefi dışında ordu hedefi, dinamik strateji ve yerel robotun mevcut karar ağırlıklarına eklenir. Roma ve Galya için test girdileri sentetiktir.
