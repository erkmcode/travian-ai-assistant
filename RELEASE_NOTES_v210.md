# v2.1.0 sürüm notları • 30 Aralık 2026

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
