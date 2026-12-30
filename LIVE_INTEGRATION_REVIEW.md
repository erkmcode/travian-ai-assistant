# Canlı entegrasyon değerlendirmesi • v0.9.0

AGENTS.md canlı oyun işlemi, oturum bilgisi ve otomatik veri toplamayı kapsam dışında tutar. İşletmecinin otomatik veri erişimi veya işlem için yazılı izni belgelenmemiştir. Yerel testler bu iznin veya sunucu uyumunun kanıtı değildir.

Yeni bir entegrasyon değerlendirilmeden önce proje kapsamı, işletmecinin izin verdiği resmî erişim yöntemi, dünya ve hesaplar, kullanıcı rızası, erişim süreleri, sıklık sınırları ve iptal şartları belirlenmelidir. Gerekli gözlemler kimlik, zaman, konum, seviye, stok, üretim, kapasite, kuyruk ve izinli maliyetlerle sınırlandırılmalıdır. Saklama, silme, yetki sınırları ve hata sonrası mutabakat ayrıca incelenmelidir.

VillageState alan zamanları ve çelişkileri, planlayıcılar adayları, Controller aşamaları, Executor yerel işlem sözleşmesini ve RobotJournal denetim izini sağlar. Katalog kapsamı, kaynak doğruluğu ve sunucu tarafında onay kanıtı canlı kullanım için doğrulanmamıştır. Erişim istemcisi, gerçek işlem sağlayıcısı, hesap girişi ve oturum aktarımı bulunmaz. Mevcut LocalExecutor yalnız yalıtılmış sentetik bağlam içindir.
