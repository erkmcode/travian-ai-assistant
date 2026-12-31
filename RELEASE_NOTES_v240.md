# v2.4.0 sürüm notları • 30 Aralık 2026

Robot Kontrol Merkezi’ndeki **Sentetik hesap zamanlayıcısı** 1, 2, 5 veya 10 köylü yerel senaryoyu açar. Tablo her köyün rolünü, durumunu, sıradaki işlemini, bekleme nedenini ve son gözlem saatini gösterir. Köyler ayrı duraklatılıp sürdürülebilir. Genel **Acil durdur** düğmesi hesap zamanlayıcısının yazımını da durdurur.

Zamanlayıcı hazır köylere dönüşümlü olarak birer işlem hakkı verir. Köy içinde başlangıç zamanı, tamamlanmış bağımlılıklar ve strateji puanı dikkate alınır. Ekonomi, savunma, saldırı ve kültür rolleri mevcut hesap stratejisi üzerinden aday üretir. Kaynak rezervi, işlem kuyruğu ve sanal saat köy bazında izlenir. Kaynak veya gözlem nedeniyle bekleyen köy diğer köylerin sırasını tutmaz.

Hesap kültür puanı ve kahraman konumu ortak durumdur. Aynı hesap ödülü bir kez uygulanır. Transferin gönderici rezervi, alıcı kapasitesi ve tüccar dönüşü mevcut transfer kurallarıyla doğrulanır. Köyler arası bağımlılık doğrulanmış işlem bitişini bekler. İşlem yazımları tek seri sınırda gerçekleşir. Köylerin bağımsız sanal saatleri, bu sırada birbirlerinin yerel bitiş süresini beklemek zorunda kalmaz.

**Chromium köy doğrulaması** seçiliyse zamanlayıcı, çevrim dışı sayfada köy değiştirmeyi ve köyün tam kimliğini yazımdan önce ve sonra doğrular. Yeni hesap görünümündeki işlem yazımları bellek içi sentetik adaptörde kalır. Önceki tek köy Chromium yürütücüsü üç inşaat türünü desteklemeye devam eder.

Köy uyuşmazlığı veya tarayıcı kopmasında hesap inceleme bekler. **Hesabı doğrula** yerel bağlantıyı yeniden açar ve güncel köy kanıtını alır. Belirsiz işlem ancak mevcut makbuzla uzlaştırılır. Makbuz doğrulanamazsa işlem yeniden gönderilmez. Kontrollü devam mevcut bellek oturumu kapsamındadır.

Canlı sunucu bağlantısı, gerçek hesap işlemleri, saha ölçümü ve uygulama yeniden açıldıktan sonra işlem uzlaştırması açık. Altın kullanımı sentetik hesap zamanlayıcısında kapalıdır. [Canlı entegrasyon değerlendirmesi](LIVE_INTEGRATION_REVIEW.md)

Kaynak sürümü `f420538` üzerinden ilerler. Mevcut `Travian200.exe` v2.0.0 dağıtımıdır.

## Yerel doğrulama ve performans

Son hedefli koşu 8/8, tam yerel regresyon 570/570 ve ek kaynak denetimi 12/12 geçti. Başarısız veya atlanan test yok. İlk hedefli koşudaki iki test kurulum hatası düzeltildi. Kullanıcı DB ve Travian200.exe SHA-256 özetleri eşleşti. SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0.

Bir ısınma turundan sonra yedi bellek içi ölçüm alındı. Süre plan hazırlığını ve tüm makbuzların doğrulanmasını kapsar. Chromium ve kullanıcı arayüzü ölçüme dahil edilmedi.

| Köy | Doğrulanan işlem | Ortanca | En uzun |
|---:|---:|---:|---:|
| 1 | 4 | 4,91 ms | 5,54 ms |
| 2 | 8 | 11,55 ms | 13,14 ms |
| 5 | 17 | 40,91 ms | 62,28 ms |
| 10 | 32 | 126,33 ms | 136,93 ms |
