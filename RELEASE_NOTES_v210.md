# v2.1.0 sürüm notları • 30 Aralık 2026

## PR #1 inceleme düzeltmeleri

- Acil durdurma ile sentetik işlem yazımı aynı kilit altında sıralanır. Yazımdan önce durdurulan işlem stok, kuyruk veya makbuzu değiştirmez.
- Tarayıcı sonuç ekranı hem hedef köyü hem işlem kimliğini doğrular. Kanıt eksikse veya uyuşmazsa işlem `Belirsiz` olarak kaydedilir ve oturum durur.
- İkinci Köy ve Dinamik Strateji, alınan her görev ödülünü kapsam ve görev kimliği başına bir `REWARD` adımı olarak aktarır. Koşullar, kaynak kazancı ve TP adımda saklanır.
- Aynı POST isteğinin tekrarına karşı yerel rota, stok, kuyruk ve makbuz denetimi regresyona eklendi.

Hedefli 112 test ve tam yerel regresyonda 544 test geçti. GitHub'da atlanan 19 özel OCR testi yerel örneklerle çalıştı ve geçti. Başarısız veya atlanan yerel test yok. Kullanıcı veritabanı ve mevcut Windows paketi SHA-256 özetleri eşleşti.

## İlk v2.1.0 kaynak kabulü

Robot Kontrol Merkezi çevrim dışı bellek ve yerel Chromium yürütücülerini kullanır. Gözlem, kullanıcı onayı ve yetkilendirilmiş yerel otomatik çalışma seçilebilir. Altın kullanımı varsayılan olarak kapalıdır.

| Yetenek | Kapsam |
|---|---|
| Bağlantı ve ekran | Uygulamanın açtığı çevrim dışı Chromium bağlamı, tek sekme, köy merkezi, hammadde alanları ve işlem sonucu |
| Etkileşim | Görünür tekil DOM öğesi, isteğe bağlı yerel piksel eşleşmesi, tıklama, form doldurma ve sayfa geçişi |
| Tarayıcı işlemleri | Hammadde alanı geliştirme, mevcut bina geliştirme, türü belirlenmiş boş konumda ilk seviye |
| İşlem sözleşmesi | 11 tür. Mevcut asker eğitimi bellek simülasyonunda çalışır. Diğer türlerin tarayıcı uygulaması bekliyor |
| Güvenlik | Köy ve gözlem sürümü, kaynak ve rezerv, tekilleştirme, işlem kanıtı, duraklatma ve acil durdurma |

Manuel müdahale algılaması beklenmeyen gezinti, yeni sekme, görünürlük değişimi, diyalog ve güvenlik doğrulamasını kapsar. Görsel doğrulama kontrollü öğe görüntüsüyle bire bir karşılaştırma yapar. Serbest ekran üzerinde görsel hedef arama, genel fare hareketlerini izleme ve gerçek sunucuda saha doğrulaması açık. Acil durdurma bekleyen gönderimi keser. Daha önce başlamış sentetik işlem, durum kaydında incelenebilir.

Gerçek oyun adaptörü için işletmecinin yazılı izni, izinli erişim yöntemi, hesap ve dünya kapsamı, erişim süresi, iptal ve mutabakat tasarımı gereklidir. [Canlı entegrasyon değerlendirmesi](LIVE_INTEGRATION_REVIEW.md)

Mevcut Windows x64 dağıtımı v2.0.0. v2.1.0, `BASLAT.bat` üzerinden kullanılabilen kaynak sürümüdür.

Tam regresyonda 541 test, ek kaynak koşusunda 12 test geçti. Yedi yeni kabul testi dahildir. Son kabul sonucunda başarısız veya atlanan test yok. Kullanıcı veritabanı ve Travian200.exe SHA-256 özetleri eşleşti. SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0.
