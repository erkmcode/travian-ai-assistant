# v1.0.2 OCR ön hazırlığı

29 Aralık 2026 · Kaynak sürümü v1.0.0. v1.0.1-D2 tam regresyonu bekliyor. Bu çalışma mevcut kayıtları ve tek bir hammadde referansının üç çevrimdışı varyantını kullanır.

## Referans kapsamı ve eksikler

| Veri | Eldeki kanıt | Eksik örnek |
|---|---|---|
| Dört stok, net/saat, depo ve ambar | `test_images/real_resources_001.png` ve JSON etiketleri. Sentetik PNG/JPEG stok ve üretim ayrıştırmasını ayrıca kapsar. | Dar pencere, farklı üst çubuk düzeni, eşik çevresindeki sayılar ve negatif tahıl içeren farklı gerçek örnekler. |
| 18 hammadde alanının türü, seviyesi ve konumu | Aynı gerçek hammadde referansı. Tek yerleşimde 18/18. | Farklı alan dağılımları, yerleşimler ve rozet durumları. |
| Köy merkezi tür ve seviyeleri | `real_village_001.png` ve JSON. Mevcut testlerde rozetler, boş yuvalar, simge öğretimi ve merkez binası eşleşmesi var. Sentetik merkez iki depo yuvasını sınar. | Farklı bina türleri ve seviyeleri, benzer simgeler ve farklı köy yerleşimleri. Tek merkez referansı bütün türleri doğrulamaz. |
| Asker türleri ve adetleri | Gerçek hammadde karesinde beş birlik ve sekiz hayvan. Sentetik asker ekranında iki metin etiketi. | Diğer birlikler, farklı sayılar ve ev/dış/destek ayrımını gösteren örnekler. |
| İnşaat ve eğitim sayaçları | Gerçek iki referansta aktif inşaat. Sentetik inşaat ve eğitim örnekleri ile C2 doğrulama testleri. | Açık boş inşaat göstergesi, Roma paralel kuyruk düzeni ve gerçek eğitimde tür, adet, birim ve toplam sayaçlar. M15 açık. |
| Kültür puanı | Sentetik toplam ve günlük KP. | Gerçek hesap toplamı, köy katkısı ve geçiş zamanı. M16 açık. |
| Kahraman ve envanter | A denetiminde açık etiketli ayrıştırma ve kısmi aktarım belgelendi. Etiketli görsel referans yok. | Durum, seviye, TP, üretim dağılımı, envanter ve ödül teslimi. M17 açık. |
| Görev ödülleri ve tüccarlar | Manuel senaryo ve transfer girişleri. İlgili OCR yolu ve görsel örnek yok. | Kapsama alınırsa görev durumu ve dört ödül tutarı ile pazar kapasitesi, kullanılabilir tüccar ve gidiş/dönüş ekranı. |
| Köy kimliği ve koordinatlar | Hammadde referansı oyuncu, köy, seçili satır, nüfus ve listeyi kapsar. B1 testleri yanlış kimliği ve elle onayı sınar. | Benzer adlar, Türkçe karakterler, negatif koordinatlar, farklı liste uzunlukları ve farklı seçili satırlar. |
| Çözünürlük, ölçek ve görüntü koşulları | 2560×1392 özgün referans, %125 yazılımsal büyütme ve kontrast varyantı. Önceki Tk testleri açık/koyu panel görünümünü sınadı. | Gerçek görüntüde açık/koyu koşullar, farklı tarayıcı yakınlaştırmaları ve fiziksel DPI. Tk teması ve yapay kontrast değişimi bunları doğrulamaz. F8 hizası ve aralıklı üst form kaybı açık. |

Sentetik koleksiyon `synthetic/cases.json` içinde kataloglanmış 10 PNG/JPEG örneği içerir. Önceki ölçümde bu kümede 19/19 beklenen değer okundu. Bilinmeyen sayfa, çelişkili başlık ve eksik değer örnekleri güvenlik kontrolüdür. Gerçek görüntü için genellenebilir bir doğruluk oranı vermez.

## Yeniden ölçülen doğruluk ve süre

| Görüntü | Doğru | Yanlış | Eksik | Belirsiz | Genel Windows OCR | Toplam okuma |
|---|---:|---:|---:|---:|---:|---:|
| Özgün 2560×1392 | 61 | 0 | 0 | 0 | 271 ms | 2.453 ms |
| %125, 3200×1740 | 50 | 0 | 2 | 9 | 384 ms | 2.623 ms |
| Kontrast varyantı, 2560×1392 | 61 | 0 | 0 | 0 | 266 ms | 2.322 ms |

Her varyant bir kez okundu. Ölçüm `test_regional.variants` ve `measure` işlevlerini kullandı. Toplam süre `Source.read` çağrısını kapsar. `ocr_ms` yalnız genel Windows tanıma çağrısını ölçer. Bölgesel geçişler, süreç açılışı ve diğer işlemler toplam sürede yer alır. Bu üç tekil ölçüm tipik gecikme veya yüzdelik dağılım vermez.

### %125 görüntüdeki 11 kayıp

| Alan | Sayı | Gözlem |
|---|---:|---|
| Depo kapasitesi | 1 | 2 aday, geçerli sayı yok. Ambar okundu. |
| İki inşaat sayacı | 2 | Sayaç başına 3 aday, geçerli saat:dakika:saniye değeri yok. Bina adları ve hedef seviyeleri korundu. |
| Ana köy adı ve ilk iki liste satırının ad/koordinat çiftleri | 5 | Her alanda 2–3 aday var, doğrulayıcıdan geçen aday yok. |
| Seçili köy | 1 | Geçerli ad ve koordinata bağlı türetilen doğrulama. |
| Nüfus ve üçüncü köy adı | 2 | İlgili okumalarda aday oluşmadı. |

Şablon 1,25 ölçeği buldu. Dört stok, dört üretim değeri ve 18 alan doğru kaldı. Kimlik kontrolü onayı reddetti. Bu karede son değerlendirmede birbirinden farklı geçerli adaylar görülmedi. Önceki raporun ortak belirsiz/çelişkili sütunu bu örnekte belirsizliği kapsıyor.

Kod hammadde ve merkez geometrisini sabit bir haritaya yeniden örnekliyor. Depo, sayaç ve köy satırları dar dikdörtgenlerden okunuyor. Liste satırlarını ekleme koşulu bir arka plan pikselinin rengini kullanıyor. Dönüşümün ince karakterleri yumuşatması, dar kırpma veya renk eşiği olası etkenler. Bu ölçüm her alan için hangisinin baskın olduğunu belirlemedi. Aday yokluğu tek başına kırpmanın atlandığını kanıtlamaz. [Bölge seçimi ve ön işleme](travian/data/regions.ps1) · [Aday doğrulama](travian/regional.py)

## D2 sonrası değerlendirilecek iyileştirmeler

| Yöntem | Denenecek değişiklik ve ölçüt |
|---|---|
| Bölgesel OCR ve konum | Depo, inşaat sayacı ve köy listesiyle başla. Kırpma sınırlarını ve satır hizasını özgün görüntü üzerinde ölç. Kimlikte ad, koordinat ve seçili satır bağını koru. |
| Dinamik çözünürlük uyarlaması | Aynı bölgeyi özgün piksel ızgarasından okumayı mevcut normalleştirme ile karşılaştır. 3600 piksel eşiği çevresini ayrı ölç. %125 örneği 3200 piksel olduğu için genel OCR yarıya indirme koşuluna girmiyor. |
| Ön işleme ve kontrast | Yalnız başarısız bölgelerde büyütme, gri ton ve yerel kontrastı ayrı deneyler olarak ölç. Mevcut kontrast varyantı özgün boyutta olduğundan %125 hatasına çözüm göstermez. |
| Simge eşleştirme | Depo/sayaç kayıplarında metin ve simge aşamalarını ayrı ölç. Bu vakada depo sayı adayları geçersizdi. Bina simgelerinde farklı türler ve benzer şekiller için ayrı referans gerekir. |
| Sayısal doğrulama | Kapasite ve saat biçimlerini, negatif koordinatları ve stok sınırını koru. Kararsız rakamı tahminle veya otomatik karakter değişimiyle kaydetme. |
| Türkçe karakterler | Türkçe Windows OCR korunarak özel adlar ile Türkçe etiketler ayrı ölçülür. Mevcut dar örneklerden karakter hata oranı çıkarılamaz. Adların kimlik eşleşmesi gevşetilmez. |
| Güven puanı ve çoklu okuma | Başlık puanı sezgiseldir. Alan düzeyinde geçerli aday sayısı, görüş birliği ve konum kanıtı ayrı gösterilebilir. Çelişki, düşük güven ve eksik kimlik mevcut kurallarla onayı durdurur. |
| Önbellek ve performans | Süreyi genel OCR, kırpma, bölgesel geçiş ve toplam olarak ölç. Yerel dizi önbelleğini soğuk, sıcak ve değişen bölge koşullarında karşılaştır. Kimlik, kaynak, geometri ve gözlem zamanı korumaları ile dönemsel tam okuma sürer. |

Başarı ölçümü aynı etiketli kümede doğru, yanlış, eksik ve belirsiz alan sayılarını ayrı tutmalı. Yanlış veya çelişkili verinin onaylanması doğruluk artışı sayılmaz. Önceki denetim ve sonuçlar için [gerçek veri denetimi](REAL_DATA_AUDIT_v101.md) · [v0.9.9.4 regresyonu](REGRESSION_v0994.md) · [sentetik OCR ölçümü](VISION_ACCURACY_REPORT.md)
