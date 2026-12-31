# v2.5.0 sürüm notları • 30 Aralık 2026

Robot Kontrol Merkezi’ndeki **Deneyim geçmişi** kayıt sayısını, sayfalı sonuç listesini ve seçili deneyimin ayrıntılarını gösterir. Veri alanı, köy, halk, strateji, işlem türü, sonuç ve UTC tarih aralığı filtrelenebilir. Sorgular arka planda çalışır.

Her deneyim kaynak gözlemini, karar gerekçesini, sunulan alternatifleri, hedefi, işlemi, beklenen sonucu ve gerçekleşen kanıtı aynı karara bağlar. Hesap ve köy kimliği, halk, hız, strateji, kaynak durumu, zaman ve güven seviyesi saklanır. Bilinmeyen değerler boş bırakılır. Kaynak ve işlem kimlikleri kayıt boyunca korunur.

Başarılı, başarısız, iptal edilmiş, belirsiz ve uygulanmamış kararlar ayrı durumlardır. Yerel yazımdan önce kayıt belirsiz olarak açılır. Doğrulanmış makbuz ayrı kaydedilir; başarı geçişi ancak beklenen kanıtla eşleşirse gerçekleşir. Uygulama kapandıktan sonra **Kayıtlı makbuzla uzlaştır** yalnız önceden doğrulanıp saklanmış makbuzu kullanır. Makbuzu olmayan kayıt belirsiz kalır. Uzlaştırma yürütücüyü çağırmaz.

Sentetik ve kullanıcı onaylı gerçek deneyimler ayrı veri alanlarında sorgulanır. Yerel robot, otomatik örnek ve hesap zamanlayıcısı kendi sentetik oturumlarında kayıt oluşturur. Onaylı gerçek veri alanı, elle doğrulanmış kayıtlar için yazılım sözleşmesinde hazırdır. Canlı erişim veya gerçek oyun yürütücüsü açık kapsamdır. Gözlem alınmadan kesilen oturum hataları mevcut oturum görünümünde kalır. Eksik karar veya makbuz taşıyan eski günlükler geriye dönük olarak deneyime dönüştürülmez.

`ExperienceStore.query(ExperienceFilter(...), limit, offset)` sayfalı özetler ve sonuç sayılarını, `detail(domain, id)` kaynak ve sonuç ayrıntısını döndürür. Şema sürümü, mevcut plan ve gözlem tablolarından bağımsızdır. Bu sürüm deneyim kaydeder ve sorgular. Adaptif öğrenme ve otomatik strateji değişikliği açık kapsamdır.

Kaynak sürümü `40d7615` üzerinden ilerler. Mevcut `Travian200.exe` v2.0.0 dağıtımıdır.

## Doğrulama ve performans

Son hedefli koşu 16/16, tam yerel regresyon 578/578 ve ek kaynak denetimi 12/12 geçti. Başarısız veya atlanan test yok. İlk hedefli koşudaki bağlantı hataları düzeltildi. Şema geçişi, yeniden açma ve SQLite bütünlük denetimi geçici veritabanında geçti. Kullanıcı DB ve Travian200.exe SHA-256 özetleri eşleşti.

`python -X utf8 measure_experience.py` ile üç ayrı geçici SQLite dosyası ölçüldü. Yazma süresi örnek üretimini ve 1.000 kayıtlık işlemleri kapsar. Filtreli sorgu en çok 50 satır ve sonuç sayılarını döndürür. İki ısınma sorgusundan sonra 21 ölçümün ortancası alındı.

| Deneyim | Yazma | Sorgu ortancası | SQLite boyutu |
|---:|---:|---:|---:|
| 1.000 | 0,046 sn | 1,779 ms | 1,55 MiB |
| 10.000 | 0,559 sn | 10,064 ms | 16,62 MiB |
| 100.000 | 5,681 sn | 82,969 ms | 170,70 MiB |
