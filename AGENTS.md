# Geliştirme ilkeleri

- Kullanıcı metinlerini Türkçe tut. Küçük ve bağımsız değişikliklerde yalnız değiştirilen ve doğrudan bağlantılı modüllerin testlerini çalıştır.
- Temel mimari, simülasyon motoru, SQLite şeması, robot işlem motoru değişikliklerinde ve kararlı ana sürümlerde tam regresyon testi uygula.
- Kritik veya nedeni belirsiz hatalarda gerektiğinde tam sistem testi uygula.
- Mevcut testleri koru. Test geçsin diye doğrulama koşullarını zayıflatma. Yerel yorumlayıcı yolu README içinde.
- travian/storage.py dosya ve SQLite erişimini, engine.py tek senaryo simülasyonunu, advice.py karşılaştırmayı, __main__.py komut satırını yönetir. Hesaplama katmanına ağ veya veritabanı bağımlılığı ekleme.
- Kaynak sırasını, süre birimlerini ve kuyruk davranışını değiştirirken örnek veriyi, README ve sınır testlerini birlikte güncelle.
- Eksik girdilere tahmini oyun değeri atama. Doğrulanmış formüller için kaynak, tarih, sunucu türü ve hız kapsamını belgele. Sentetik verileri açıkça etiketle.
- Oyun içi işlem, oturum bilgisi veya otomatik veri toplama ekleme. Yeni bağlantı tasarımlarında resmî izin ve teknik değerlendirmeyi belgele.
- Süre ve altını ayrı raporla. Yeni strateji modüllerini deterministik örneklerle test et.
- Her geliştirme aşamasında PROJE_YOL_HARITASI.txt dosyası güncellenmelidir. Tamamlanan işlemler kısa şekilde kaydedilmeli, mevcut sürüm, mevcut aşama ve sıradaki görev güncellenmelidir. Her aşamada yeni yol haritası dosyası oluşturulmamalıdır. Mevcut dosya korunarak düzenlenmelidir. Tamamlanmamış özellikler tamamlanmış olarak gösterilmemelidir.
