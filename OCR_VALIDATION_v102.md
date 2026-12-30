# v1.0.2 OCR doğrulaması • 29 Aralık 2026

**Kabul ölçümü geçti.** Özgün, %125 ve kontrast görüntülerinde 61/61 doğru, 0 yanlış. Aynı hammadde ekranının farklı işlemlerden geçirilmiş örnekleridir. Diğer köylerde, tarayıcı yakınlaştırmalarında veya fiziksel DPI ayarlarında aynı başarı beklenemez.

## Yöntem ve sonuçlar

`test_regional.measure` yerel PNG ve JSON referansını karşılaştırır. Alan türü, seviye ve ölçeğe göre geri çevrilen konum birlikte değerlendirilir. Hammadde alanında konum toleransı 4 pikseldir. İşaretlenmemiş satırları profilden tamamlayan bir adım yoktur. Görüntüler yerel kaldı.

| Görüntü | Piksel | Doğru | Yanlış | Eksik | Belirsiz | Hammadde alanları |
|---|---|---:|---:|---:|---:|---:|
| %75 | 1920×1044 | 37 | 0 | 6 | 18 | 18/18 |
| %100 | 2560×1392 | 61 | 0 | 0 | 0 | 18/18 |
| %125 | 3200×1740 | 61 | 0 | 0 | 0 | 18/18 |
| %150 | 3840×2088 | 55 | 0 | 1 | 5 | 18/18 |
| %175 | 4480×2436 | 60 | 0 | 0 | 1 | 18/18 |
| %200 | 5120×2784 | 57 | 0 | 0 | 4 | 18/18 |
| Kontrast | 2560×1392 | 61 | 0 | 0 | 0 | 18/18 |

%75'te üretim, kapasite, serbest tahıl, birlikler, hayvanlar, inşaat, kimlik ve para alanlarında kayıplar var. %150'de inşaat ve kimlik, %175'te kimlik, %200'de inşaat, kimlik ve para eksik kaldı. Uyuşmayan adaylar belirsiz sayısına dahildir.

| %125 geçmişi | Doğru | Yanlış | Eksik | Belirsiz |
|---|---:|---:|---:|---:|
| [A hazırlığı](OCR_PREP_v102.md) | 50 | 0 | 2 | 9 |
| B1 sonu | 53 | 0 | 2 | 6 |
| B2 ve son ölçüm | 61 | 0 | 0 | 0 |

Özgün ve kontrast tüm aşamalarda 61/61 kaldı. B1'de 85 mevcut ve 4 yeni test geçti. Depo 66.400, ambar 135.100 ve Tahıl Deposu 19/20 süreleri 00:57:09 ve 04:04:49 olarak ayrıldı.

## Değişiklikler

- **B2.** Seçili satırın arka planı dokuz noktadan örneklenir. Başarısız bölgelerde kırpma, özgün piksel üzerinden okuma ve yerel kontrast kullanılır. Köşeli ayraçlar ve koordinat ayıracı için biçim denetimi korunur. Geçerli çelişkilerde seçim yapılmaz. Türkçe ve benzer isimler, eksi işaretleri ve çoklu seçim ayrıca sınandı.
- **C1.** İlk denemede %75 ve %175'te farklı kart, %150'de hatalı tek isim adayı saptandı. Ölçek aramasında görüntü genişliği, kart boyutu ve merkez konumu birlikte kullanılıyor. Genel OCR büyük yerel görüntülerde küçültülürken bölgesel okuma özgün kaynağı kullanıyor. Eksik kırpma ve doğrulanmamış yerleşim geçerli köy ekranı sayılmıyor.
- **C2.** %75'te iki alanın 10 seviyesi için 20 adayları reddedildi. Küçük rozetlerde arka planı daha sıkı maskeleyen ek okumayla 16/18 → 18/18 elde edildi. Tür dağılımı sabitlenmedi. Merkez referansında özgün, %125 ve kontrast için 22 konumun beklenen seviyeleri ve iki boş yuva (28, 37) eşleşti. Özgün ekranda aktif merkez binası 18 ve iki hedef kontrol edildi. 33, 39, 40 için etiketli simge öğretimi sınandı. Merkez simgesi iki varyantta da eşleşti. Özel yuva, benzer simge, çift depo ve kalıcı öğretim denetimleri ayrı testlerdir. Bütün bina türlerinin otomatik tanındığı anlamına gelmez.
- **D1.** Güven, alana göre biçim, simge, tekrar sayısı, bağlam ve çelişki denetimlerinden gelir. Simge benzerliği istatistiksel doğruluk olasılığı değildir. Kaynak, profil ve gözlem zamanı değiştiğinde önbellek sıfırlanır. Yerleşim ve bölge özetleri değişen hücrelerin yeniden okunmasını sağlar. Aynı dosya içeriğinin tekrarı yeni gözlem üretmez. Okuma sırasında dosya değişirse sonuç reddedilir.

## Yerel süreler

Windows OCR, beş tur, her turda sırasıyla özgün, %125 ve kontrast. 15 ayrı dosya okumasının tamamı 61/61. Aşağıdaki üçlüler **en düşük / medyan / en yüksek** değerleri milisaniye cinsinden gösterir.

| Görüntü | Genel tanıma | Bölgesel tanıma | Toplam Source.read |
|---|---:|---:|---:|
| Özgün | 81 / 81 / 111 | 169 / 171 / 192 | 2434 / 2505 / 2735 |
| %125 | 206 / 207 / 208 | 216 / 216 / 218 | 2895 / 2942 / 2977 |
| Kontrast | 79 / 80 / 98 | 179 / 180 / 195 | 2506 / 2534 / 2684 |

Genel ve bölgesel sütunlar Windows tanıma çağrılarını ölçer. Önceki ortak sayaç her iki çağrıyı içeriyordu. Toplamda süreç açılışı, dosya okuma, geometri, ön işleme, kodlama ve Python değerlendirmesi de var. A'daki yaklaşık 2320–2620 ms ve B1'deki 2680/3032/2568 ms tekil ölçümlerdi. Yeni medyanlar iki saniyeyi aşıyor. Bu ölçümlerden genel hızlanma çıkarılamaz.

| Dizi kaynağı | Boş önbellek, tek okuma | Dört birebir tekrar, min / medyan / maks |
|---|---:|---:|
| Özgün | 2564 | 1,49 / 1,55 / 1,68 |
| %125 | 3031 | 2,41 / 2,47 / 2,51 |
| Kontrast | 2516 | 1,47 / 1,51 / 1,60 |

Bu önbellek uygulamanın yerel dizi önbelleğidir. Sıcak tekrarda OCR süresi 0 ms, yeni kare sayısı 0. Dört tekrar sonrasında tam okuma zorunludur. Değişmiş görüntüler ve manuel okuma için bu süreler geçerli değildir. Ölçüm günlükleri `build/perf102.log` ve `build/hot102.log` dosyalarındadır.

## Gereken gerçek ekran kanıtları

1. Birim ve toplam süreleri ayrı gösteren gerçek göçmen ve asker eğitimi, sıra başı ve birim bitimi (M15).
2. Kültür puanı eşiğinden hemen önce ve sonra saatli ekranlar (M16), kahraman ödülünün teslim öncesi ve sonrası (M17).
3. Açık boş inşaat kuyruğu göstergesi, aktif bina ve alan yükseltmesi, Roma paralel sıraları.
4. Farklı dağılımlı hammadde ekranları ve merkez yerleşimleri. Bina türü, seviye ve birim adını doğrulayacak açık etiketli görünümler, benzer simgeler ve boş yuvalar.
5. Görev ödülü ayrıntıları, tüccar kapasitesi, hareket ve dönüş ekranları.
6. Ölçek, çözünürlük ve tarayıcı yakınlaştırması belirtilmiş tam pencere ve karşılık gelen F8 kareleri. Üst form kaybı tekrarlanırsa aynı pencerenin sağlam ve eksik çifti. Fiziksel DPI ve hizalama ayrıca cihaz üzerinde kontrol edilmeli.

Oturum bilgileri ve kişisel ayrıntılar paylaşılmamalı. Yeni canlı veri toplanmadı.
