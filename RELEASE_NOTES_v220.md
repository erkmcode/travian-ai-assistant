# v2.2.0 sürüm notları • 30 Aralık 2026

Robot Kontrol Merkezi’ndeki **Yerel gözlem** bölümünde kaynak ve 1–3600 saniye aralık seçilir. **Başlat / Devam**, **Duraklat**, **Durdur** ve **Şimdi oku** gözlem işçisini yönetir. Aralık yeni oturumda uygulanır. Son gözlem saati, güncellik, eksik alan sayısı ve hata aynı bölümde görünür. Robotun acil durdurması gözlem işçisini de iptal eder.

| Kaynak | Gözlem kapsamı |
|---|---|
| Yerel simülatör | Köy, stok, üretim ve kapasite, tarla ve bina seviyeleri, inşaat kuyruğu, kültür puanı ve varsa oturumda eğitilen birlikler |
| Sentetik HTML (DOM) | İki doğrulanmış köy sayfası, stok, üretim, kapasite, seviyeler, inşaat, kültür, kahraman durumu, kısmi asker sayıları ve sentetik görev durumu |
| Sentetik OCR | Sabit yerel üreticinin hammadde ekranı. Yalnız okunabilen alanlar kaydedilir. Güven seviyesi OCR taslağıdır |

Her gözlem köy kimliği, kaynak, UTC zaman damgası, güven seviyesi ve eksik alanlarla saklanır. Sıfır, yalnız okunan değer sıfırsa kaydedilir. Yanlış köy, geçmiş tarihli veya çelişkili veri, güvenlik uyarısı ve bağlantı kopması gözlemi durdurur. Son kabul edilen örnek korunur. Aynı kaynaktan ardışık özdeş okumalar, tek SQLite satırının son görülme zamanını yeniler. Sentetik kayıtlar ve onaylı yerel gerçek kayıtlar ayrı veri alanlarına sahiptir. Gözlemler onaylı planlama kayıtlarına aktarılmaz.

Robot Kontrol Merkezi’ndeki gözlem oturumu ayrı bir sentetik örnek kullanır. Gözlem bir oyun işlemi başlatmaz veya simülasyon saatini ilerletmez. Sürekli gerçek pencere yakalama, canlı sunucu adaptörü, gerçek sunucuda saha doğrulaması ve tam birlik, kahraman ve görev envanteri okumaları açık. Canlı erişim için işletmecinin yazılı izni, izinli erişim yöntemi, kapsam ve iptal koşulları ayrıca değerlendirilmelidir. [Canlı entegrasyon değerlendirmesi](LIVE_INTEGRATION_REVIEW.md)

Windows dağıtımı `Travian200.exe` v2.0.0 olarak korunur. v2.2.0 kaynak sürümü `BASLAT.bat` ile açılır.

Tam yerel regresyonda 554 test ve mevcut kaynak paketi denetiminde 12 test geçti. İlk hedefli koşu 38/38, son gözlem koşusu 9/9. Başarısız veya atlanan test yok. Kullanıcı DB ve Travian200.exe SHA-256 özetleri eşleşti.
