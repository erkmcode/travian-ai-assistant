# v2.6.0 sürüm notları • 30 Aralık 2026

Robot Kontrol Merkezi’ndeki **Deneyim geçmişi → Karar analizi**, seçili filtrelerde yürütme oranını, ölçülebilen karar hedeflerini, hata dağılımını ve iyileştirme önerilerini gösterir. Köy, halk, sunucu hızı, strateji ve işlem türü grupları ayrı karşılaştırılır. Sentetik ve onaylı gerçek veri alanları ayrı analiz edilir.

| Ölçüt | Başarı koşulu |
|---|---|
| Kaynak maliyeti | Her kaynak kaleminde gerçekleşen harcama plan üst sınırını aşmaz |
| Gelişim süresi | Makbuzla ölçülen işlem süresi plan süresini aşmaz. Transferde tüccar dönüşü dahildir |
| Kültür puanı | Doğrulanmış ödül veya günlük KP artışı kendi plan hedefini karşılar |
| Üretim | Saatlik net üretim farkı kaynak kalemi başına beklenen değişimi karşılar |
| Askerî hedef | Doğrulanmış birlik adedi planlanan adedi karşılar |
| Rezerv | Yazım sonrası stok, her kaynak kalemi için kayıtlı plan rezervini karşılar |

Yürütme oranı doğrulanmış başarıları ve başlatılmış başarısız denemeleri kapsar. İşlemden önce reddedilen, iptal edilmiş, belirsiz ve uygulanmamış kayıtlar bu oranın paydasına girmez. Karar ölçümü doğrulanmış ve karşılaştırılabilir sonuçları kullanır. Eksik ölçüm sıfır kabul edilmez. Her oran örneklem sayısı ve Wilson %95 güven aralığıyla gösterilir. 10’dan az ölçülebilir kayıt yetersiz örneklem olarak işaretlenir.

Hata sınıfları kaynak yetersizliği, yanlış öncelik, eksik önkoşul, eski veri, zamanlama, bağlantı ve yürütmedir. Varsa kayıtlı gerekçe kullanılır. Tanınmayan gerekçeler ayrı kalır. İyileştirme önerileri düşük ölçütlere ve hata dağılımına dayanır.

**Alternatifleri simüle et**, aynı kayıtlı sentetik ekonomi başlangıcından uygun tek seviye inşaatları mevcut ekonomi motorunda hesaplar. Bitirme zamanı, maliyet, altın, saatlik üretim farkı ve KP/gün tahmini ekranda ayrı görünür. Eksik başlangıç verisi, gerçek alan ve desteklenmeyen adaylar için tahmin sonucu üretilmez. Tahminler deneyim veritabanına yazılmaz.

`decision_analysis.Report` sözleşme sürümü 1, `Assessment`, `Metric` ve `Rate` tipleriyle okunabilir. Veri alanı, kanıt yeterliliği ve örneklem sayısı korunur. Adaptif ağırlıklandırma, otomatik strateji değişikliği ve canlı bağlantı açık kapsamdır.

Kaynak sürümü `ec145b7` üzerinden ilerler. Mevcut `Travian200.exe` v2.0.0 dağıtımıdır.

## Yerel doğrulama ve analiz performansı

Son hedefli koşu 7/7, tam yerel regresyon 585/585 ve ek kaynak denetimi 12/12 geçti. Son koşularda başarısız veya atlanan test yok. İlk hedefli koşudaki Türkçe öncelik eşleşmesi düzeltildi. Kullanıcı DB ve Travian200.exe SHA-256 özetleri eşleşti.

`python -X utf8 measure_decision_analysis.py` ile geçici SQLite dosyaları kullanıldı. Her dosyada 64 doğrulanmış başarı, 64 başlatılmış başarısız girişim ve kalan sayıda uygulanmamış sentetik karar bulunur. Bir ısınma turundan sonra beş koşu ölçüldü. Süre SQLite okuması ve grup istatistiklerini kapsar. Veri yazımı ve alternatif simülasyonu ölçüme dahil edilmedi.

| Deneyim | Analiz ortancası | En uzun |
|---:|---:|---:|
| 1.000 | 11,16 ms | 11,51 ms |
| 10.000 | 95,90 ms | 97,09 ms |
| 100.000 | 942,89 ms | 944,81 ms |
