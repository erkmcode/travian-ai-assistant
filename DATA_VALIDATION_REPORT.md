# Veri denetimi

## v0.9.9.2 B • 27 Aralık 2026

Standart Galya ve Roma 3× için merkez 5, köşk 9 → 10 hesabı 12.861,4749 × 0,964⁴ / 3 ≈ 3.702,35 saniye verir. Tablo 01:01:40, simülasyon 01:01:43 gösterir. Yerel eğitim hesabı başlangıçtaki eğitim binası katsayısını uygular, üçe böler ve birim başına üst saniyeye tamamlar. Köşk 10'da göçmen başına Galya 2.932 sn, Roma 3.474 sn tahmin edilir. Sunucunun ara yuvarlaması ve toplu eğitim davranışı bilinmiyor. Genel formüller korunmuştur.

Günlük pasif KP üretimi gün içi eşik anını kanıtlamaz. İkinci köy planında bu an ile inşaat ve eğitim bitişleri tahminidir. Görev tutarı, teslim zamanı ve kahraman TP eşiklerine eksik değer eklenmedi. 33 hedefli test geçti, 0 başarısız.

### v0.9.9.3 A manuel sayaç gözlemi

Durum **uygulanmadı**. Sıralı Windows testleri ve sonuç kayıt yöntemi PROJECT_STATUS.md içindeki M01–M22 listesinde. Bu bölüm M14–M17 için kanıt toplama yöntemidir. Standart Legends Galya ve Roma 3× kapsamı korunur.

1. Önce mevcut inşaat ve eğitim kuyruklarını gözleyin. Sırf test için kaynak harcamayın veya yeni iş başlatmayın. Uygun kuyruk yoksa ilgili testi engelli olarak bırakın. Otomatik oyun işlemi kullanmayın.
2. Halkı, sunucu türü/hızını, hedef bina ve başlangıç seviyesini, ana bina veya eğitim binası seviyesini, bonusları ve gözlem saatini kaydedin. Zaten başlamış işte bugünkü seviyenin başlangıç seviyesiyle aynı olduğunu varsaymayın. Sunucu saati ile yerel saat farkını not edin.
3. İnşaat için mevcut kalan sayaç ve daha sonraki sayaç/bitiş kaydını alın. Önceden saklanmış teklif veya ilk sayaç varsa ayrıca ekleyin. Bilinen örnek merkez 5, köşk 9 → 10 için tablo 01:01:40, yerel model 01:01:43'tür. Bu örnek mevcut değilse yeni yükseltme başlatmak gerekmez.
4. Eğitimde birim türü, adet, bina seviyesi, birim sayacı ve toplam kuyruğu ayırın. Mevcut göçmen kuyruğu varsa aynı yöntemi kullanın. Tekli/toplu kayıt ve farklı seviyeler yalnız elde varsa karşılaştırılır.
5. Kalan sayacın iki gözlemi yalnız geri sayımı doğrular. Toplam süre ve yuvarlama kararı için başlangıç/teklif kanıtı gerekir. Ağ gecikmesi, sayfa yenileme ve saniye çözünürlüğü birkaç saniyelik farkı açıklayabilir. Tek kayıtla sunucu yuvarlaması veya hız uygulama sırası kesinleştirilmez. Resmî tablonun görsel yuvarlaması ayrı tutulur.
6. KP için yönetimde toplam KP ve günlük üretimi zamanlı iki kayıtta karşılaştırın. Arada bina tamamlanması, kutlama veya başka KP etkisi varsa not edin. Eşik doğal olarak gözlenmediyse eşik anı açık kalır. Boş genişleme hakkı, üç göçmen ve gönderim kaynakları ayrıca okunur, gönderim yapılması gerekmez.
7. Kahraman TP/seviye ve görev ödüllerinde mevcut alınmış/bekleyen durumu kaydedin. Önce/sonra kanıtı yalnız olağan kullanıcı oyunu sırasında oluşmuşsa kullanın. Test için ödül almaya veya kaynak tüketmeye gerek yoktur. Eksik miktar veya teslim anı tahmin edilmez.

Kanıt başına test numarası, gözlem saati, koşullar, uygulama tahmini, gerçek gösterim ve fark kaydedilir. Hesap/oturum bilgilerini kapatın. Kanıt yetersizliğini başarısız hesaplama veya başarılı doğrulama olarak işaretlemeyin. Gerçek sunucu yuvarlaması, KP eşik anı ve ödül zamanları doğrulama bekliyor.

## v0.9.9.2 A incelemesi • 27 Aralık 2026

**Kapsam** — Standart Legends, Galya ve Roma, 3×. Yapı numarası bilinmiyor. [Kaynaklar ve erişim](SOURCES.md) ile knowledge.json içindeki review kaydı birlikte okunmalı. Önceki bölümler arşivdir.

| Sayım birimi | Resmî kaynakla eşleşen | Çapraz kontrol | Kısmi | Doğrulanamadı | Çelişki |
|---|---:|---:|---:|---:|---:|
| Bina türü başına gereksinim ve tablo sınırı | 49 | 0 | 0 | 0 | 0 |
| Bina seviye satırı | 995 | 0 | 0 | 0 | 0 |
| Birim başına dört kaynak maliyeti | 0 | 20 | 0 | 0 | 0 |
| Birim başına savaş, hız, taşıma, tüketim ve süre kaydı | 0 | 20 | 0 | 0 | 0 |
| review.rules içindeki kural grupları | 19 | 0 | 6 | 6 | 1 |
| Toplam | 1.063 | 40 | 6 | 6 | 1 |

Toplam 1.116 kontrolün 1.103'ü eşleşti. Ayrı hücreler veya test sayıları toplanmadı. 0 sayısal katalog değeri değişti. 20 normal eğitim maliyeti UNVERIFIED durumundan CROSS_CHECKED durumuna geçti. Kaynakların bağımsızlığı kesin değil. Kapsam dışı 50 maliyet ve Sparta Eforu süre çelişkisi bu sayılara dahil değil. Katalog satırlarının eşleşmesi, her bina ve seviyenin bu iki halk için kurulabilir olduğunu göstermez.

### Binalar, üretim ve süreler

- 995 satırda dört maliyet, 1× baz süre, KP/gün, nüfus, tahıl tüketimi ve etki alanları eşleşti. Yapım tamamlandığında kümülatif değerlerin seviye farkı uygulanır. Oduncu 10 bonus öncesi saatte 280 × 3 = 840 üretir. Depo ve ambar 10 kapasitesi 11.800'dür. Net üretime tekrar hız çarpanı uygulanmaz.
- Başlangıç 4/4/4/6. Standart köyde alan sınırı 10, başkentte 10 aşılabilir. Tablonun 25'te bitmesi oyun sınırı değildir. 9 ve 15 tarlalı köyler belgeli, diğer alan adetleri her köyde kontrol edilmeli. Seviye 0 üretimi belirsiz.
- 3× inşaat ve eğitimde baz süre üçe bölünür. Birlik hareketi iki katına çıkar. Ana bina katsayısı 1. seviyeden itibaren 0,964 üzeri (seviye − 1). Ana bina kendi yükseltilirken önceki seviyesi kullanılır. Eğitim katsayıları ilgili binanın başlangıç seviyesinden alınır. Ödenmiş işin kalan süresi değişmez.
- **Kritik fark** — Merkez 5, köşk 9 → 10 için baz süre 12.861,4749 sn. Resmî bilgi bankası en yakın 10 saniyeye yuvarlayarak 3.700 sn gösteriyor. Yerel üst saniye hesabı 3.703 sn. Gerçek sunucu sayacı ve eğitimde yuvarlama kesinleşmedi. Zaman farkı kaynak bekleme ve sonraki kararları etkileyebilir. Mevcut model korunuyor, resmî gösterim ayrıca belirtiliyor. 3× köyde işlem başlatmadan, kullanıcı tarafından sağlanan başlangıç seviyesi ve süre kanıtıyla karşılaştırılmalı.
- Kahraman ve premium katkısı serbest tahıla dahil edilmez. Vaha, değirmen ve fırın dahil edilir. Bonusların tam sırası ve düşük serbest tahıl istisnaları kısmi. Özellikle temel tahıl üretimi 276/sa ve üstünde merkez, depo, ambar için seviye 10'a kadarki istisna her motorda uygulanmıyor.

### Yerleşim, kültür ve ödüller

- Başlangıç 167 KP, ikinci köy 500 KP. Üretim değişiklikleri arasında KP artışı günlük toplam × saniye / 86.400 varsayımıyla hesaplanır. Sunucunun gün içi işleme anları belirsiz. Köşk ve saray aynı köyde bulunamaz. Köşk 10/20, saray 10/15/20 hak açar. Merkez 5, saray için ayrıca elçilik 1 ve hesapta başka saray bulunmaması gerekir. Boş hak, üç göçmen ve dört kaynağın her birinden 750 istenir.
- Belediye merkez 10 ve akademi 10 ister. Standart küçük kutlama belediye 1'den, büyük 10'dan itibaren mümkündür. Küçükte köy KP/gün en çok 250, büyükte hesap KP/gün en çok 1.000 olarak başlangıçta verilir. 3× bekleme süresi tabloda 1× sürenin yarısıdır. Örnek olarak belediye 1 küçük kutlama 12 saat, belediye 10 büyük kutlama 77.646 sn. Bedeller için güncel standart kanıt yetersiz. Onaylı bedel gerekir. Sıfır toplam reddedilir. Tek kutlama modellenir.
- Kahraman başlangıçta dört, seviye başına dört özellik puanı alır. Galya ve Roma'da 3× üretim puanı bonus öncesi her türe 27 veya odak kaynağa 90/sa ekler. Nete dahilse yalnız değişim eklenir. Envanter yalnız açık kadar kullanılır. Görevler kapsam ve kimlikle bir kez sayılır. Alınmış ödül yeniden eklenmez. Tarihsel TP eşikleri ve görev tutarları otomatik atanmaz. Görev ve macera ödülleri farklıdır. İlk köyün seçili kademeleri standard.json içinde tasks.first_village alanındadır. Koşul sağlandığında ve ödül sığdığında alınması model varsayımıdır.
- Anında bitirme 2 altın, köşk ve saray hariç. NPC 3 altın, üretim bonusu kaynak başına 5 altın, %25, 3× için 72 saat. NPC takası rotalara otomatik eklenmez.

### Aynı başlangıçla sentetik karşılaştırma

test_settlement.SettlementTests.test_standard_early_comparison. Her kaynak 6.000/6.300, saatlik net 620/550/680/460, KP 490, hesap ve köy günlük 95, merkez 5, köşk 9, depo ve ambar 7. Göçmen 0, serbest tahıl 120, yol 120 sn. Açık hak, boş kuyruk, altın 0. Görev, kutlama, kahraman ve ticaret eklenmedi. Net hızlar sentetik girdidir. Roma paralel inşaatı açık.

| Halk | Göçmen başına odun/tuğla/demir/tahıl | Köşk 10 eğitim | Yerleşim planı varışı | Dinamik karar varışı (72 saat) | Altın |
|---|---|---|---|---|---:|
| Galya | 4400/5600/4200/3900 | 00:48:52 | 26:37:30 | 28:59:17 | 0 |
| Roma | 4600/4200/5800/4400 | 00:57:54 | 23:49:52 | 25:47:56 | 0 |

Bu girdilerde Galya önce tuğlayı 7'ye, Roma köşkü 10'a yükseltiyor. Roma yerleşim planı 02:47:38 erken varıyor. Galya'nın daha kısa eğitimi bu stok ve tuğla üretiminde kaynak beklemesini telafi etmiyor. Farklı arama yöntemleri farklı sonuç veriyor. Kesin optimum veya genel halk üstünlüğü çıkarılamaz.

### Ordu ve ticaret

- İlk 10 Galya ve 10 Roma birimi normal maliyetler ve temel nitelikler açısından karşılaştırıldı. Genel ordu ekranı Galya ile sınırlı. Roma kataloğu ve yerleşim hesabı destekleniyor. Kışla ve ahır seviyeleri eğitim süresini etkiliyor. Birim araştırma gereksinimleri, akademi maliyetleri ve süreleri otomatik onaylanmadı. Formdan doğrulama gerekir. Büyük eğitim binası çarpanı yalnız ikincil kanıtlı. Yalak, ekipman, araştırma ve demirci etkilerinin eksiksiz simülasyonu iddia edilmez. Sentetik tutarlar ayrı.
- Temel Galya tüccarı 750 yük ve 24 kare/sa, Roma 500 yük ve 16 kare/sa. Pazar seviyesi başına bir tüccar. Ticari merkez 5 normal +%100, Roma +%200. İttifak etkileri ayrıca kontrol edilmeli. Harita kenarlardan sarılır. En kısa mesafe iki eksendeki kısa farkların kareleri toplamının kareköküdür. Kesin 3× tüccar hız katsayısı doğrulanmadı. Çoklu köy modülü etkin kapasite, müsait tüccar ve iki yol süresini kullanıcıdan alır. Koordinattan süre türetmez. Yük için gerekli sayı yukarı yuvarlanır ve tüccarlar dönüşe kadar kullanılamaz.


## v0.8.0 • 26 Aralık 2026

Yeni bir oyun formülü veya maliyet tablosu eklenmedi. Sentetik OCR ölçümünde tuğla üretimi ve Kılıçlı sayısı eksik kaldı. Bu alanlar tahmin edilmedi. [Veri kümesi ve ölçüm yöntemi](VISION_ACCURACY_REPORT.md).

## v0.7.0 • 25 Aralık 2026

70 kayıtta eğitim binası koşulları ve katsayı alanları ilişkilendirildi. 69 karşılaştırılmış kayıt, bir çelişki korunuyor. Sparta Eforu için seviye 1 ve 1× süreleri 8 saat ve 21 saat 32 dakika 30 saniye. Hesap engelli. Galya'nın ilk altı birliği için etkinlik koşulları ayrı işaretlendi.

Standart araştırma maliyetleri, süreleri, tam akademi ve demirci tabloları, hareket ve bakım istisnaları doğrulanamadı. Formdan girilen araştırma yalnız o gözlem için kullanılır. Birim maliyet dağılımı ve büyük kuyruk maliyet çarpanı ikincil verilerdir. Seviye 0 üretimi, bonusların kesin sırası ve sunucu yuvarlaması açık kalır. Serbest tahıl ile askerler sonrası net tahıl ayrı tutulur. Serbest tahıl istisnalarının tümü modellenmez.

## Önceki sürüm kayıtları

## v0.6.0 • Ekonomik strateji

Büyük depo ve ambar 1 → 2 için 3.600 → 5.100, fark 1.500 doğrulandı. Pazar yeri normal veya büyük kapasite binalarını kabul eder. Hesap kapsamlı saray koşulu yeni ekonomik adaylarda açık doğrulama ister. Seviye 0 ve bonus sırası için gerekli çift doğrulama sağlanmadı. Verisi eksik başlangıç üretimi reddedilir. Sentetik ekonomi denemeleri gerçek sunucu doğrulaması değildir.

## Önceki sürüm kayıtları

| Kapsam | Adet | Sonuç |
|---|---:|---|
| Bina türü | 49 | Resmî bilgi bankasında yayımlanan türler. Her dünyaya açık değiller. |
| Seviye | 995 | Mevcut 220 seviye alan alan eşleşti. 775 yeni kayıt eklendi. |
| Asker | 70 | 69 ortak sayısal kayıt karşılaştırmada eşleşti. Bir çelişki var. |
| Halk | 7 | Özel şartlar bina verisinden geliyor. 7 halk özeti ikincil veridir. |
| Dünya hızı | 5 | Resmî hız tablosu. Yalnız Galya 3× tam planlama. |
| Strateji | 15 | Tümü teyitsiz yorum. |

Üst kayıt düzeyinde 22 UNVERIFIED özet ve 1 CONFLICTING asker var. Ayrıca 70 askerin dört kalem maliyet dağılımı tek kaynağa dayanıyor. 70 araştırma önkoşulu ve 70 araştırma bedeli alanı eksik. Bu alt alanlar üst kayıt sayısına eklenmedi. Türkçe asker adları çalışma çevirileridir.

TravCrew ve Siegewise için ad eşleştirmesinden sonra saldırı, iki savunma gücü, hız, taşıma, tüketim, toplam maliyet ve süre karşılaştırıldı. Sparta Eforu eğitim süresi TravCrew'da 77.550 sn, Siegewise'da 28.800 sn. Asker hesaplaması bu satırı reddeder. Topluluk Haftası tabloları kullanılmadı.

Doğrulanamayan noktalar seviye 0 üretimi, birleşik bonus sırası, sunucu yuvarlaması, tüccar dünya çarpanları ve bazı halkların kuyruk davranışıdır. Hesap genelinde tek saray şartını kullanıcı kontrol etmelidir. Veri çıkarımı sırasında resmî kaynağın sayısal yapı numarası bulunamadı.

Kaynak sayfalarının herkese açık olması yeniden dağıtım lisansı sağlamaz. Açık veri lisansı doğrulanamadı. İnceleme paketi yerel teknik değerlendirme içindir. Haricî dağıtım öncesinde haklar ayrıca incelenmelidir.
