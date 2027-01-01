# Travian AI Assistant

## v3.4.0 final

Windows x64 için `dist/Travian340/Travian340.exe` dosyasını `_internal` klasörüyle birlikte kullanın. **Robot Kontrol Merkezi → Çoklu Köy → Başlat**, seçilen sentetik hesabı açar. Aynı hesap yeniden açıldığında doğrulanmış işlemler ve duraklatılan köyler kurtarılır. **Hesabı doğrula** komutu bağlantı ve makbuz incelemesini başlatır. [Final paket ve çalışma sınırları](RELEASE_NOTES_v340.md)

## Kaynak sürümü v3.2.0

Robot Kontrol Merkezi’nin **İşlem Motoru** sekmesinde **Yerel Chromium** seçeneğini açın. **Çoklu Köy** sekmesindeki **Yerel Chromium işlemleri** seçeneği sentetik hesap zamanlayıcısında aynı doğrulama akışını kullanır. İşlem hedefi, sonuç ve doğrulanmış sayım ekranda görünür. [İşlem kapsamı, makbuz ve ortam sınırları](RELEASE_NOTES_v320.md)

## Kaynak sürümü v3.1.0

Görüntü Merkezi’nde köyü açın. Kullanıcının sağladığı ekranı OCR ile veya şeması açık yerel HTML’i **HTML gözlemi** ile okuyun. Kaynağı, etkin köyü, gözlem zamanını ve eksik alanları gözden geçirip taslağı onaylayın. **Planlara aktar** ile doğrulanmış profili seçin. [HTML sözleşmesi ve v3.1.0 sürüm notları](RELEASE_NOTES_v310.md)

## v3.0.1 Windows paketi

Robot Kontrol Merkezi’nde durum kartları, temel kontroller ve acil durdurma sabit üst bölümde bulunur. Robot ayarları, oturum sonucu, gözlem, işlem motoru, çoklu köy ve deneyim ayrı sekmelerde açılır. **Deneyim ve öğrenme → Deneyim geçmişini aç → Adaptif öğrenme** yoluyla kontrollü sınamayı çalıştırın ve 24, 72 ve 168 saatlik sonuçları inceleyin. Doğrulanmış aday ağırlıkları etkinleştirmek için ayrı onay gerekir. [v3.0.1 sürüm notları](RELEASE_NOTES_v301.md)

Windows x64 paketini `dist/Travian301/Travian301.exe` ile açın. EXE ve `_internal` klasörünü birlikte taşıyın. Normal açılış uygulamanın yerel verilerini `%LOCALAPPDATA%/TravianBeta` altında tutar.

## v2.7.0 adaptif öğrenme

Robot Kontrol Merkezi’nde **Deneyim geçmişi** içinden bir kayıt seçin ve **Adaptif öğrenme → Durum** menüsünü açın. **Kontrollü sınamayı çalıştır** seçilen köy, halk, hız, strateji ve hedef için doğrulanmış sentetik inşaatları karşılaştırır. **Doğrulanmış ağırlıkları aç** seçeneği sonraki uygun yerel robot oturumunda kullanılır. İlk çalışma modu kontrollü testtir. [v2.7.0 sürüm notları](RELEASE_NOTES_v270.md)

## v2.6.0 karar analizi

Robot Kontrol Merkezi’nde **Deneyim geçmişi → Karar analizi** ile filtrelenmiş deneyimlerin yürütme oranını, karar ölçütlerini ve hata nedenlerini açın. **Alternatifleri simüle et** seçili sentetik inşaat kararının kaydedilmiş bağlamını kullanır. [v2.6.0 sürüm notları](RELEASE_NOTES_v260.md)

## v2.5.0 deneyim veritabanı

Robot Kontrol Merkezi’ndeki **Deneyim geçmişi** ile yerel kararları, sonuç sayılarını ve makbuz ayrıntılarını inceleyin. Veri alanı, köy, halk, strateji, işlem türü, sonuç ve UTC tarih aralığına göre süzün. **Kayıtlı makbuzla uzlaştır** bir belirsiz kaydın doğrulanmış yerel makbuzunu arar. [v2.5.0 sürüm notları](RELEASE_NOTES_v250.md)

## v2.4.0 çoklu köy otomasyonu

Robot Kontrol Merkezi’nde **Sentetik hesap zamanlayıcısı** ile 1, 2, 5 veya 10 köy seçip **Başlat** düğmesine basın. Bir köyü duraklatırken diğer köyler işlemeye devam eder. **Chromium köy doğrulaması** seçilirse hedef köy çevrim dışı tarayıcıda da doğrulanır. [v2.4.0 sürüm notları](RELEASE_NOTES_v240.md)

## v2.3.0 otomatik işlem

Robot Kontrol Merkezi’nde **Otomatik işlem • Sentetik kabul senaryosu** ile gözlem, kullanıcı onayı veya yetkilendirilmiş yerel otomatik çalışma seçin. Oturum, işlem gerekçesini ve yerel makbuzla doğrulanan sonucu gösterir. [v2.3.0 sürüm notları](RELEASE_NOTES_v230.md)

## v2.2.0 yerel gözlem

Robot Kontrol Merkezi’nde **Yerel gözlem** kaynağını ve saniye cinsinden aralığı seçin. **Başlat / Devam** periyodik okumayı açar. **Şimdi oku** tek gözlem alır. **Duraklat** yeni periyodik okumaları bekletir. Gözlem ayrı bir sentetik örnek kullanır ve son geçerli okuma ile güncellik bilgisini gösterir. [v2.2.0 sürüm notları](RELEASE_NOTES_v220.md)

## v2.1.0 tarayıcı denetimi

`BASLAT.bat` ile açın. Robot Kontrol Merkezi’nde **Yerel Chromium (Playwright)** seçeneği, uygulamanın oluşturduğu çevrim dışı test sekmesini kullanır. **Manuel** ve **Danışman** gözlem modudur. **Onay gerekli** seçeneğinde bekleyen işlem ekrandan onaylanır. **Otonom yerel simülasyon** seçeneğiyle işlemler, seçilen yerel yürütücüde ve oturum sınırları içinde uygulanır.

Tarayıcıda hammadde alanı, mevcut bina ve türü önceden tanımlanmış boş bina konumu için tek seviye işlemi desteklenir. Çalışma modu ve bağlantı durumu, bekleyen ve aktif işlem ile son sonuç Robot Kontrol Merkezi’nde görünür. Güvenlik doğrulaması, sekme müdahalesi veya bağlantı kesintisinde yerel oturumu inceleyin. İşlem kanıtı eksikse geçmişi kontrol edip yeni bir oturum açın.

Ekonomi, askerî strateji, ikinci köy, çoklu köy ve dinamik strateji çıktıları için ortak işlem tanımı `travian.operations` modülündedir. Kaynak, rezerv, süre, koşullar, altın ve beklenen sonuç ayrı alanlardır. Canlı erişim için proje kapsamı, işletmeci izni ve teknik değerlendirme gereklidir. [Sürüm notları](RELEASE_NOTES_v210.md)

v2.0.0 Windows x64 dağıtımının yolu `dist/Travian200/Travian200.exe` idi.

## v2.0.0 özellikleri

**v2.0.0** için kaynak klasöründeki `BASLAT.bat` dosyasını çalıştırın. Yerel görüntülerde kaynağı, köy kimliğini ve özgün gözlem zamanını doğrulayın. Stok ve net üretimi aynı anda gözlemleyin. Eksik yerleşim uyarısında kaynak çubuğu ve köy listesi görünür şekilde tam pencereyi yeniden alın. Onaydan önce seçili köyü, koordinatları ve sayaçları kontrol edin.

### Kahraman ilerlemesi ve geniş yerel eğitim

İkinci köy formunda kahramanın mevcut TP, seviye, toplam ve üretim puanları ile doğrulanmış gelişim eşiklerini girin. Hesap stratejisinde seçili köy için **Kahraman, görev ve kutlama formunu uygula** seçeneğiyle ortak çizelgeye bağlayın. Bir görev ödülü stok kapasitesine sığdığında bir kez işlenir ve TP kazandırır. Eşik aynı olayda geçilirse girilen yeni üretim dağılımı o andan itibaren uygulanır. Gerçek köyde formun kimliği ve başlangıçtaki kahraman üretimi gözlemle uyuşmalıdır. Seviye eşiği veya puan bilgisi eksikse motor varsayım üretmez.

Yerel robotun genişletilmiş eğitim seçeneği Roma ve Galya’nın normal kışla, ahır ve atölyesindeki kataloğa kayıtlı birlikleri kapsar. Sentetik köyde araştırma varsayımı açıkça belirtilir. Her işlem başlamadan bina, maliyet, süre, tahıl ve rezerv yeniden denetlenir. Tek köyde mevcut robot yürütücüsü bir iş seçer. Bağımsız paralel sıralar için hesap robotunun ortak zaman çizelgesi kullanılır.

### Bütünleşik yerel robot

Robot Kontrol Merkezi’nde **Yerel hesap robotunu çalıştır** seçili süre ve yetkilerle hesap oturumunu açar. Hesap stratejisinde **Yalnız seçili köy** seçeneğiyle tek köy aynı çizelgede hesaplanır. Duraklat ve Devam et, olaylar arasındaki ilerlemeyi denetler. Durdur, bekleyen oturumu iptal eder. Hedef seçimini değiştirince veya Yeniden değerlendir seçilince sonraki olayda öncelikler güncellenir. Kaydedilen son 200 kararın bir bölümü Robot Kontrol Merkezi’nde gösterilir. Alternatiflerin maliyeti, beklemesi, süresi ve gerekçesi okunabilir.

Kaynak ve tahıl rezervi, bina ve eğitim sıraları, ortak altın ve transferler aynı çizelgede işlenir. Yerleşim hazırlığı doğrulanmış KP, rota, göçmen, boş genişleme hakkı ve yol verisi gerektirir. Onaylı hesap planına yeni gözlem gelirse hesaplanmakta olan plan yeniden kurulur. Gerçek gözlem ve sentetik örnek ayrı tutulur. Hedef değişmişse transferli ve transfersiz farkı karşılaştırmak için ortak hedefle yeni bir koşu gerekir.

İkinci köy formunda doğruladığınız görev ve kutlama verisini seçili köye bağlayabilirsiniz. Bekleyen görev için bina koşulu ve teslim anı aranır. Ödül, kapsam ve görev kimliği başına bir kez, depoda yer varsa eklenir. Kültür, yerleşim ve özel hedeflerde doğrulanmış kutlama aynı rezervden ödenir ve KP katalog kuralındaki anda yazılır. Kahraman üretim dağılımı aynı puanla karşılaştırılır. Görev TP kaydı ve kahraman önerisi sonucu açıklamada yer alır. Gerçek gözlemin oyuncu ve köy kimliği form ile eşleşmelidir.

Arama sınırlıdır. Gerçek Roma ekranları, M15–M17 sayaçları, fiziksel DPI ve F8 saha doğrulamaları açık. [Proje durumu](PROJECT_STATUS.md)

### Gelişmiş çoklu köy hesabı

**Strateji Merkezi → Hesap stratejisi** bölümünde hesabı, altın sınırını ve hedefi seçin. **Dört ufuk • Hesap planı** aynı başlangıçtan 6, 24, 72 ve 168 saat hesaplar. Ekonomi, savunma, saldırı, dengeli gelişim, tahıl, öncelikli köy, yerleşim ve özel ağırlık hedefleri kullanılabilir. Öncelikli köyü Köy rolleri bölümünde seçin. Burada kaydedilen rol yerinde kalır. Alternatif rol önerileri doğrulanmış üretim, başkent ve birlik verilerine dayanır.

Her köyün stoku, kapasitesi, inşaatı, eğitimi ve tahılı ortak saat üzerinde ayrı tutulur. Roma için bir alan ve bir bina paralel planlanabilir. Başlangıçta ödenmiş işlerin bedeli yeniden düşülmez. Göçmen hareketi için kullanıcı tarafından doğrulanmış genişleme hakkı, hesap KP, göçmen, rota ve yol gerekir. Gönderim yükü hareket anında ayrılır. Altın hesap genelinde tek bütçedir. Ekonomik Strateji’de girilen rezerv her köye uygulanır. Arama, olay başına uygun adayları yeniden sıralar ve en iyi bulduğu yerel planı gösterir. Karar sınırı veya veri engeli sonuçta açıklanır.

**Hızla transfer öner** alıcının mevcut önerisini kullanır. Etkin hızın birimi kare/saat, genişliğin birimi karedir. Girilen hız gidiş ve dönüşte aynı kabul edilir. Farklı etkilerde ayrı gidiş ve dönüş süreleri girilen mevcut transfer formunu kullanın. Hız ve kapasite oyuncu tarafından doğrulanır. Harita sarımı girilen genişlik üzerinden hesaplanır. Yük varışa kadar alıcıya eklenmez. Tüccar dönüşe kadar meşguldür. Başlangıçta meşgul girilen tüccarlar öneriye ayrılmaz. Dört ufukta transferli ve transfersiz adayların işlem ve askerî güç farkı gösterilir.

**Robot Kontrol Merkezi → Yerel hesap robotunu çalıştır** ortak çizelgeyi robotun izinleri, rezervi ve seçili süresiyle sentetik hesapta çalıştırır. Onaylı hesap için hesap stratejisinde bütün köylerin aynı stok anı ve ekonomi bileşenleri gerekli. Eksik bileşenler, karışık kaynak, eski sayaç, bilinmeyen birlik durumu ve çelişkili gözlem işlemi engeller. Gerçek ekran aktarımında bir eğitim binasının doğrulanmış kuyruğu kullanılabilir. Roma ekranları ve önceki saha doğrulamaları açık. [Mevcut oyun verisi kapsamı](DATA_VALIDATION_REPORT.md)

### Çok birlikli askerî strateji

Askerî Yönetim’de **Ordu hedefi** ve **Çok birlikli plan** ile 6, 24, 72 ve 168 saatlik tekli ve karma adayları karşılaştırın. Piyade savunması, süvari savunması, dengeli savunma, saldırı gücü, hızlı üretim, kaynak verimliliği, tahıl verimliliği ve birlik adet hedefleri desteklenir. Adet hedefi için örneğin `1:20 5:4` girin. İlk sayı seçili halkın birlik sırası, ikinci sayı evde hedeflenen adettir. Kaynak ve tahıl verimliliği yeni kuvvetin ağırlıklı savunmasına göre ölçülür.

Paralel kışla ve ahır eğitimleri doğrulanmış ayrı sıralarla aynı köy stokundan ödenir. Formda her sıra kendi bina, birlik, adet ve süre bilgisiyle girilir. Onaylı ekran akışı tek eğitim binasıyla sınırlıdır. Gerçek Roma ekran doğrulaması açık. Eğitim, araştırma ve varsa ekonomik yatırım aynı plan stoku ve rezervi üzerinden değerlendirilir. Önceden ödenmiş eğitim yalnız tamamlanma ve tahıl hesabına girer. Planlayıcı desteklenen KB-0.5.0 kayıtlarını kullanır. Arama sınırlıdır. [Askerî planlama ve ön koşullar](ARMY_PLANNER.md)

Dinamik Strateji, sentetik hesap simülasyonu ve eğitim yetkili çevrimdışı robot desteklenen ordu hedefini mevcut karar motorunda kullanır. Bu akışlar kendi güncel stokları üzerinden yeniden karar verir. Robot mevcut yerel örnek birlikleri ve eğitim izinleriyle sınırlıdır. Belirli adet hedefleri dört ufuklu askerî hesapta kullanılır.

### Gelişmiş ekonomik strateji

Strateji Merkezi → Ekonomik Strateji’de köyü, hedefi ve ufku seçin. **Hesapla** seçili ufku, **Dört ufuk** 6, 24, 72 ve 168 saati aynı başlangıç verisiyle hesaplar. En iyi bulunan altınsız ve ücretli adaylar ayrı satırlardadır. Ücretli aday bulunursa sonuç listesine girer. Altınsız gelişim hedefinde bütçe sıfır uygulanır. Savunma ve saldırı hazırlığı için hedef kaynak miktarlarını odun, tuğla, demir, tahıl sırasıyla girin. Hedef değişince açık sekmede arama yeniden başlar. Onaylı gözlem değişince veri yeniden doğrulanır. İnşaat sayacı veya stok geçerliliği bittiğinde eski öneri kaldırılır ve güncel gözlem gerekir.

Son stok, net üretim, yatırım, kültür kazanımı ve altın ayrı sütunlardadır. Kaynak tablosu ilk işlemin beklemesini, dolum süresini, kapasite engelini ve negatif üretimde rezerv sınırına kalan süreyi gösterir. Geri dönüş hesabı, yatırım sonrası ağırlıklı net üretim farkının sabit kalacağı varsayımıyla raporlanır. Kahraman dağılımları onaylı kataloğa uyan aynı puan toplamıyla karşılaştırılır. Bu karşılaştırma planı otomatik değiştirmez. Ufuk sonunda bekleyen yatırımların etkileri henüz üretime eklenmez. Arama sınırlıdır ve kaynak taşmasını ayrı raporlar. Beklemek bazen kaçınılmaz taşmaya yol açabilir.

Ekonomik simülasyonda Roma için bir alan ve bir bina aynı anda yürüyebilir. Galya’da tek inşaat sırası kullanılır. Yerel form halkını ayrı seçin. Ekrandan alınan birden fazla etkin inşaat için konum ve sayaç doğrulama kapsamı bu sürümde tek kuyrukla sınırlıdır. Robot Kontrol Merkezi’ndeki **Ekonomik Strateji hedefini kullan** seçeneği hedefi, ağırlıkları ve talebi yerel karar motoruna aktarır. Robotun mevcut Galya, rezerv, izin ve altın sınırları uygulanır.

Süre ve üretim hesabı 29 Aralık 2026 tarihli yerel doğrulama kapsamında Standart Legends 3× için mevcut KB-0.5.0 değerlerini kullanır. Arama puanları ve fırsat maliyeti tahminleri planlayıcıya aittir. [Veri ve kaynak kapsamı](DATA_VALIDATION_REPORT.md)

### Gelişmiş ikinci köy araması

**Strateji Merkezi → İkinci köy • Roma / Galya** altında mevcut formu, onaylı köyü veya **Yeni hesap • Sentetik** örneğini açın. **18 alan** sekmesine konum sırasıyla tür ve seviye girin. 4/4/4/6, 3/3/3/9 ve 1/1/1/15 desteklenir. Eski tür seviyeleri konum tablosu boşsa kullanılır. Konumlu planda alan koşulları ilgili türün en yüksek tamamlanmış seviyesini kullanır. Aktif alan birden fazla konuma uyuyorsa inşaat satırını ve konumu girin. İkisi de 1’den başlar.

**Gelişmiş ara** seçili halkın planını üretir. **Roma ve Galya** aynı bağımsız girdiyi iki kez değerlendirir. Karşılaştırma için birim maliyeti, yeni asker ve kuyruk listeleri boş olmalı. Onaylı gözlemin halkı karşılaştırma için otomatik değiştirilmez. Roma paralelliği açık, Galya tek inşaat sıralıdır. Konumlu formda **Planları karşılaştır** da gelişmiş aramayı kullanır. Eski konumsuz formun hızlı hesabı korunur.

Aday sınırı halk başınadır. Arama arka planda çalışır. **İptal** aramayı durdurur. Gelişim planında halk ve altın satırı seçerek adımları değiştirin. Ayrıntılar sekmesinde KP çizelgesi, hareket, varış, göçmenlerin hazır olma zamanı ve altın başına kazanılan saniye bulunur. Kaynak bekleme toplamı, bir sonraki olaya kadar en az bir işlemin yetersiz stok nedeniyle beklediği süreyi kapsar. Paralel inşaatla örtüşebilir. Adımın bekleme sütunu ilgili kuyruğun boş kaldığı süreyi gösterir.

Arama, kapasite için gerekli zincirleri, katmanlı alan geliştirmelerini, görev ve kutlama seçeneklerini, yeni kahraman puanlarını üretime ayırmayı ve izinli anında bitirmeleri dener. Son stok ve üretim darboğazına göre alanları sıralar. Sınırlı ışın aramasında önce varış, sonra altın, ardından KP ile göçmenlerin hazır olma farkı küçültülür. Sonuç en iyi bulunan geçerli plandır. Kesin optimum kanıtı yoktur. Görevde en erken teslim, başlangıçtan geçen süredir. Koşul ve kapasite sağlanana kadar ödül bekler. Ödül kimliği ve kapsamı başına tek teslim yapılır.

**Veri kapsamı • 29 Aralık 2026.** Standart Legends 3× Roma ve Galya için KB-0.5.0 ve [kayıtlı doğrulamalar](DATA_VALIDATION_REPORT.md) kullanılır. [Resmî alan istatistikleri](https://support.travian.com/en/articles/33-buildings-and-resource-fields-statistics) ve [kaynak rehberi](https://support.travian.com/en/articles/214-guide-resources-explained) incelendi. Seviye 0 brüt üretimi kesinleştirilemedi. Konumlu sıfır seviyelerde odun, tuğla, demir, tahıl sırasıyla birer alanın 3× saatlik brüt üretimini doğrulayın. İlk depo ve ambar artışı katalogdaki ilk kapasite ile girilen başlangıç kapasitesi farkıdır. Bu model tek depo ve tek ambar içindir. Yeni hesap örneğindeki alan başına 9, stok 750, kapasite 800, günlük 2 KP ve 120 saniye yol sentetiktir. Canlı sayaç, teslim zamanı ve yuvarlama belirsizlikleri sürüyor.

Genel Bakış’ta **Onaylı köy** ve **Form planı** ayrı kaynaklardır. Formdaki değişiklikler onaylı gözlemlere yazılmaz. Dolum tahmini girilen net üretimin sabit kaldığını varsayar. Eksik veya eski gözlemleri yenileyin. Strateji Merkezi’nde ikinci köyün gelişim planını ve Ayrıntılar sekmesini birlikte inceleyin. Görüntü Merkezi’nde Sığdır seçimini kaldırarak özgün piksel boyutuna dönün. Robot yalnız çevrimdışı simülasyon yapar.

Özgün, %125 büyütülmüş ve kontrastı değiştirilmiş yerel hammadde referansında 61/61 alan doğru okundu. Diğer ölçeklerde eksikler var. [OCR ölçümleri](OCR_VALIDATION_v102.md) · [Sonuç raporu](RELEASE_NOTES_v103.md) · [Arayüz ve ekranlar](UI_VALIDATION_v103.md) · [Tam regresyon](REGRESSION_v103.md)

Windows x64 için `dist/Travian200/Travian200.exe` dosyasını açın. EXE ile `_internal` klasörünü birlikte taşıyın. Paket yerel verilerini `%LOCALAPPDATA%/TravianBeta/panel.sqlite3` dosyasında tutar. Windows OCR için Türkçe OCR dil bileşeni gerekir. [v2.0.0 sürüm notları](RELEASE_NOTES_v200.md) · [Regresyon kaydı](REGRESSION_v200.md) · [Eski Windows paketi](RELEASE_NOTES_v100.md)

Göçmenleri göndermeden önce sayaçları ve güncel KP değerini kontrol edin. Standart Legends Galya ve Roma 3× için [doğrulama raporu](DATA_VALIDATION_REPORT.md) ve [kaynak kayıtları](SOURCES.md) güncellendi. Bilgi bankasındaki 3× bina süresi karşılaştırma değeridir. Resmî tablo 10 saniyeye yuvarlar, yerel motor üst saniyeye tamamlar. Gerçek sunucunun yuvarlaması açık olduğu için sonuçlar tahminidir.

- İkinci köy formundaki birim maliyetine `{}` girildiğinde çapraz kontrol edilen temel maliyet kullanılır. Özel etkiler varsa yalnız doğruladığınız tutarları girin. Askerî strateji ekranı Galya içindir.
- Standart kutlama için `tür` alanına `küçük` veya `büyük`, `maliyet` alanına doğruladığınız dört tutarı girin. KP ve süreyi program hesaplar. Kutlama yoksa `null` kullanın. Sentetik örnekteki tutarlar ve ödül zamanlaması test girdisidir.
- Alınmış görevi `alındı` olarak işaretleyin. Aynı ödülü hem stok hem envantere eklemeyin. Kahramanın üretimi net değere dahilse ilgili seçeneği açık tutun.
- Transferde ekranda geçerli kapasiteyi, müsait tüccar sayısını ve gidiş/dönüş saniyelerini kullanın. Tüccar hızına otomatik 3× uygulanmaz.

## v0.9.9.1 • 27 Aralık 2026

Hesap stratejisi ekranında sentetik çoklu köy simülasyonu arka planda çalışır. Hareketli çubuk hesabın sürdüğünü gösterir. **İptal** bekleyen sonucu kaldırır. Hesabı yenilemek veya değiştirmek de çalışmayı iptal eder. Tabloları yatay ve dikey kaydırabilirsiniz.

Sonuçlarda süreler saat:dakika:saniye biçimindedir. Örneğin 90.061 saniye 25:01:01 olarak görünür. Saniye veya saat etiketi taşıyan girişlerin birimi değişmedi. Altın ayrı gösterilir.

Bilgi bankasındaki doğrulanmamış asker maliyetleri yalnız inceleme içindir. Gerçek ordu planı doğrulanmış maliyet gerektirir. İkinci köy formunda yalnız doğruladığınız dört kaynak tutarını odun, tuğla, demir, tahıl sırasıyla girin. Dört sıfır geçersizdir. Sentetik eğitim örnekleri gerçek maliyet kanıtı değildir.

## v0.9.9 • 27 Aralık 2026

Çoklu köy simülasyonunda başlangıçtaki inşaatın maliyeti önceden ödenmiş kabul edilir. Örneğin sentetik Kuzey köyünde orman 6 → 7 için 200 saniye kaldığında Güney hemen gelişebilir. Kuzey 200. saniyede güncel seviyeyle yeniden planlanır. Örnek ve stok kontrolü `test_multi_village.py` içindedir.

## v0.9.7 • 27 Aralık 2026

Genel Bakış’taki hesap seçicisinden onaylı bir hesap veya sentetik örnek seçin. Köy Yönetimi → Köy rolleri bölümünde köyün rolünü kaydedin. Kapsama sayıları her toplamda kaç köyün güncel veri verdiğini gösterir. Hesap KP ve altın göstergeleri son uyuşan hesap gözleminden bir kez alınır.

Strateji Merkezi → Hesap stratejisi bölümünde hesap önerilerini açın. Alıcı köyün önerilen maliyetine göre yük önermek için yük alanını boş bırakın. Tüccar kapasitesi, adedi, gidiş, dönüş ve gönderen rezervini girin. Transfer listesi yereldir. Gönderim ve varış anında stok, kapasite ve müsait tüccar yeniden denetlenir. Kuyruklar arasında kaynak iki kez harcanmaz.

Robot Kontrol Merkezi → Çoklu köy simülasyonu, sentetik çift köyde 6, 24, 72 ve 168 saat çalışır. Köyler birbirinden bağımsız ilerler. Mevcut yerel yürütücü her köyde aynı anda tek işlemi doğrular. Eğitim Falanks ve Kılıçlı ile sınırlıdır. Onaylı hesap önerileri altınsız hesaplanır. Ortak altın sınırı sentetik robotta kullanılır. Yerleşim hesabı öneri olarak gösterilir.

## v0.9.6 • 27 Aralık 2026

**Strateji Merkezi → Dinamik Strateji** bölümünde kaynak, hedef, süre ve altın bütçesini seçin. Yedi ağırlık 0–100 arasındadır. Özel hedefte ağırlıkları tek başına kullanabilir veya örneğin `depo 9` yazabilirsiniz. Süreler başlangıca göredir. Stok sırası odun, tuğla, demir ve tahıldır.

Sentetik örnek Galya 3× için kurgulanmıştır. Onaylı köy Genel Bakış’taki seçimi kullanır. Eksikse serbest tahılı elle doğrulayın. Görev, kahraman, eğitim veya Roma paralelliği için İkinci köy formunu doldurup kaynak olarak seçin. Kuyruk satırları önceden ödenmiştir. Asker listesindeki her kod bir yeni eğitim isteğidir. Yeni gözlemde eski form kopyasını yeniden alın. Sonuçlar yerel tahmindir. Bir kaynak türü için tek alan modellenir.

Puanlamada net üretim artışı, doluluğa göre kapasite, yerleşim adımları, asker gücü, KP ve görev kazanımları ağırlıklandırılır. Tahıl sıkıntısı ve özel hedef ek öncelik alır. Bekleme, kuyruk süresi, kaynakların yeniden birikmesi ve altın puanı düşürür. Üretimle geri kazanım belirsizse bölen 6 artırılır. Bunlar sıralama tercihidir. Sınırlı arama en iyi sonucu garanti etmez.

**Robot Kontrol Merkezi** içinde Dinamik Strateji seçeneğini açın. Robot kendi süresini, izinlerini, altın ve rezerv sınırlarını kullanır. Sentetik kışla eğitimi yalnız bellekteki örnek köyde açılabilir. Araştırması açık varsayılan Falanks ve Kılıçlı için örnek maliyetler kullanılır. Robot işlemleri tek tek doğrular. Görev, kutlama ve göçmen yolculuğu Dinamik Strateji planında hesaplanır.

## v0.9.5 • 27 Aralık 2026

Görüntü Merkezi içinde **Yerel test dizisi** veya **Sentetik** kaynağını seçip Başlat kullanın. Analiz aralıkları 5, 10, 15, 30 ve 60 saniyedir; pozitif özel süre de girilebilir. Duraklat, Devam et ve Durdur kontrolleri aynı diziyi yönetir. Yeni kare kullanıcı onayını veya taslağın silinmesini bekler. Aynı anda tek OCR çalışır. Durdur ve pencereyi kapatma çalışan yerel OCR görevini iptal eder. Manuel F8 tek kare okur.

Yerel dosya dizilerinde aynı kare atlanır; doğrulanmış yerleşimde stok, üretim, bina/alan seviyeleri, birlik ve kuyruk hücreleri ayrı karşılaştırılır. Değişmeyen hücrelerin OCR sonuçları yeniden kullanılır. Ekran türü, çözünürlük, yerleşim veya köy değişince önbellek kullanılmaz. En fazla dört önbellekli okumadan sonra tam OCR yapılır. Genel ekran OCR'ı, değişen karelerde ekran türünü denetlemek için çalışmaya devam eder.

Durum, son başarılı analiz, ortalama süre, OCR süresi, toplam/atlanan/hatalı analizler ve onaylı veri güncelliği görüntülenir. Üç ardışık hatada dizi durur. Aynı kare ve başarısız okuma onaylı verileri veya gözlem zamanlarını yenilemez. Farklı dosyaların gözlem zamanı varsayılan olarak dosya zamanıdır. Ham görüntüler kalıcı saklanmaz. Bölgesel hızlanma yalnız tanınan hammadde ve merkez yerleşimlerinde uygulanır; diğer ekranlar genel OCR kullanır.

## v0.9.4 • 26 Aralık 2026

BASLAT.bat ile açın. Strateji Merkezi → İkinci köy • Roma / Galya yolunu izleyin. Formdan veya onaylı köyden anlık kopya alın. Köy Durumu ekranında aynı plana doğrudan geçebilirsiniz. Roma için halkı ve sunucunun paralel inşaat iznini doğrulayın. Eksik birim maliyetlerini oyun ekranından elle girin. Yapı, eğitim, kahraman ve ödül satırlarını Düzenle ile açın. İç formlarda ve ana formda Uygula ile kaydedin. Sentetik örnekteki değerler oyun kuralı değildir.

Hesap KP/gün değeri köy katkısını zaten içerir. Yalnız tamamlanan geliştirmelerin farkları eklenir. Net üretimin kahramanı içerip içermediğini belirtin. Her simülasyonda görev başına tek ödül alınır. Hesap görevlerinde köy değiştirirken güncel alınmış durumunu elle taşıyın. Simülasyon kayıtları değiştirmez. Gerçek kuruluş ve hedefin boş kalması garanti edilmez.

## v0.9.3 • 26 Aralık 2026

BASLAT.bat ile kaynak sürümünü açın. Sol menüde Köy Yönetimi altında bina planı, Strateji Merkezi altında ekonomik strateji yer alır. Görüntü Merkezi’nde onaylanan kayıtları Genel Bakış’tan seçebilirsiniz. İkinci köy hesabı form verilerini kullanır. Ayarlar → Görünüm seçimi sonraki açılışta uygulanır. Küçük ekranlarda yatay kaydırma için Shift ve fare tekerleğini kullanabilirsiniz.

## v0.9.0 • Robot Kontrol Merkezi

Windows için BASLAT.bat veya dist/Travian090/Travian090.exe kullanın. _internal klasörünü EXE yanında tutun. Kaynak inceleme paketinden Windows uygulamasını oluşturmak için PAKETLE.bat çalıştırın. Yalnız çevrimdışı sentetik köy desteklenir.

1. Robot Kontrol Merkezi sekmesini açın. Manuel ile köyü inceleyin. Danışman tek öneri üretir.
2. Onay gerekli modunda hedefe 21:6 yazın ve Başlat seçin. Merkez 5 → 6 maliyet ve zamanını kontrol edip İşlemi onayla veya İşlemi reddet seçin.
3. Sürekli ekonomi denemesi için hedefi silin. Otonom yerel simülasyon modunu seçip 6, 24, 72 veya 168 saat girin. Hızlandırılmış saat bekleme ve tamamlanma olaylarına ilerler.
4. Yerel Chromium seçeneği kurulu Playwright Chromium ile sentetik sayfadaki düğmeleri kullanır. Varsayılan yürütücü bellekte çalışır. Gerçek pencere veya hesap bağlantısı yoktur.

Kaynak ve rezerv sırası odun, tuğla, demir, tahıl. Girdi süresi saat, günlüğün simülasyon süresi saniyedir. Altın ayrı tutulur. Her Başlat yeni bir sentetik köy ve bütçeyle başlar. Canlı ekranlardan gelen gözlemler robota aktarılmaz.

[Kontrol](ROBOT_CONTROLLER.md) · [Durumlar](ROBOT_STATE_MACHINE.md) · [Yetkiler](ROBOT_PERMISSIONS.md) · [Yürütme](ACTION_EXECUTOR.md) · [Simülatör](LOCAL_GAME_SIMULATOR.md) · [Doğrulama](EXECUTION_VERIFICATION.md) · [Ölçümler](ROBOT_SIMULATION_REPORT.md) · [Canlı kapsam](LIVE_INTEGRATION_REVIEW.md)

## Geçmiş sürümler

## v0.8.0 • Görüntü Merkezi ve Köy Durumu

[Köy durumu](VILLAGE_STATE.md) · [OCR düzeltme](OCR_ENGINE.md) · [Ekran türleri](SCREEN_CLASSIFICATION.md) · [Veri yaşı](DATA_FRESHNESS.md) · [Gözlem akışı](OBSERVATION_PIPELINE.md) · [Ölçüm](VISION_ACCURACY_REPORT.md) · [Entegrasyon](INTEGRATION_REPORT.md)

Kaynak inceleme arşivinde BASLAT.bat kullanın. Windows EXE ayrı olarak PAKETLE.bat ile oluşturulur. Yeniden ölçüm için python -m measure_vision çalıştırın. Sentetik örnekler synthetic dizinindedir. Anahtar gerekmez. Harici görüntü aktarımı kapalıdır.

BASLAT.bat veya dist/Travian080/Travian080.exe ile başlatın. EXE yanında _internal klasörünü koruyun. Ekran Yakala içinde sunucu, oyuncu ve köy girip Köyü aç seçin. Görüntü Merkezi üzerinden yerel PNG veya JPEG seçin. Dosya zamanı gözlemden farklıysa düzeltin. F8 yalnız seçili pencereyi bir kez okur. Sayfayı, kimliği ve değerleri inceleyip Onayla ve birleştir veya Taslağı sil seçin.

Sentetik deneme için ayrı bir test köyü açın. Görüntü Merkezi içinde Sentetik → Başlat ile dört kareyi deneyin. Test dizisi, seçilen yerel dosyaları ada göre sıralar. Aralık saniye cinsinden 5, 10, 15, 30, 60 veya pozitif özel değerdir. Önceki taslak kapanmadan sonraki kare alınmaz. Duraklat ve Durdur yürüyen tek okumayı tamamlatır. Tekrar oynat başa döner.

Köy Durumu içinde gözlem yaşını ve değişiklikleri inceleyin. Geçerlilik süreleri saniye cinsindendir. Planlayıcılarda aynı kimlikli, eksiksiz formu seçip yeniden hesaplayın. [Kullanım ve sınırlar](VISION_ENGINE.md) · [Canlı kaynak değerlendirmesi](LIVE_CAPTURE_REVIEW.md).

## Önceki sürüm kayıtları

## v0.7.0 • Askeri Strateji

Windows'ta BASLAT.bat veya dist/Travian070/Travian070.exe dosyasını açın. EXE ile _internal birlikte kalmalı. Yeniden paketlemek için PAKETLE.bat kullanın. Örnek köy sentetiktir. Bina Geliştirme ve Ekonomik Strateji sekmelerinde aynı köyü seçin, konumları ve saatlik değerleri doğrulayın. Askeri Strateji sekmesinde **Hesapla** ile 10.000 Falanks senaryosunu deneyin. Eşik ufukta sağlanmazsa gerçekleşen sayıyı ve kalan ihtiyacı ayrı okuyun.

[Form ve hedefler](ARMY_PLANNER.md) · [Eğitim ve tahıl](MILITARY_ENGINE.md) · [Profiller](STRATEGY_PROFILES.md) · [Kayan ufuk](ROLLING_HORIZON.md) · [Testler](TEST_REPORT.md)

Tam planlama Standart Legends Galya 3× içindir. Kaynak sırası odun, tuğla, demir, tahıl. Zamanlar saniye, ufuk ve dönem saat, altın ayrı bütçedir. Gönderme veya otomatik oyun işlemi yapılmaz. Asker maliyetleri ikincil kaynaklardan gelir. Araştırma verisi doğrulanmamışsa eğitim açılmaz. Önceki sürümlerin davranışları aşağıda tarihsel kayıt olarak korunmuştur.

## Önceki sürüm kayıtları

## v0.6.0 • Ekonomik strateji

BASLAT.bat veya dist/Travian060/Travian060.exe ile başlatın. _internal klasörünü yanında tutun. Bina Geliştirme içinde konumları doğrulayıp Ekonomik Strateji sekmesine geçin. [Kılavuz](ECONOMIC_ENGINE.md) ve [ölçüm sonuçları](PERFORMANCE_REPORT.md). Kaynak sırası odun, tuğla, demir, tahıl. Süreler saniye, ufuk saat. Süren inşaat ve eğitim önceden ödenmiştir. Yeni asker eğitimi başlatılmaz. Örnek girdi travian/data/economy_example.json içindedir.

## Önceki sürüm kayıtları

## v0.5.0 • Travian Bilgi Bankası

BASLAT.bat veya dist/Travian050/Travian050.exe kullanın. EXE için yanındaki _internal klasörünü koruyun. Bilgi bankası çevrimdışı çalışır. [Kullanım](GAME_KNOWLEDGE.md) · [Veri denetimi](DATA_VALIDATION_REPORT.md) · [Stratejiler](STRATEGY_KNOWLEDGE.md). Aşağıdaki eski sürüm talimatları tarihsel kayıttır.


## v0.4.0 • Genel hedefler ve Bina Geliştirme

Kaynak sürümü için `BASLAT.bat`, hazır paket için `dist\Travian040.zip` dosyasını tamamen çıkarıp `Travian040\Travian040.exe` kullanın. Bina Geliştirme sekmesinde örnek merkez 5 → 20 hedefi için konum 21, bütçe 2 ve rezerv `0 0 0 0` ile **Hesapla** seçin. Örnek veriler sentetiktir. Yeni sekme yerel plan kaydeder. Oyun işlemi yapmaz.

[Uygulama kılavuzu](BUILDING_PLANNER.md) · [Mimari](ARCHITECTURE.md) · [Testler](TEST_REPORT.md) · [Değişiklikler](CHANGELOG.md)

Bina hedefleri inşaat bittiğinde, yerleşim hedefi yolculuk tamamlandığında gerçekleşir. Süreler saniye, stok ve rezerv sırası odun, tuğla, demir, tahıl şeklindedir. Yeni bina hesabı tek inşaat kuyruğunu izler. Süren eğitimin etkisi belirsizse güncel veri ister. İkinci köyün çift kuyruk davranışı korunur. Kayıtlı köyü açtıktan sonra harita konumlarını doğrulayın. Eski paket adları aşağıdaki tarihsel sürümlere aittir.

## v0.3.1 · Konumla eşleştirme

F8 ile yakalanan tek karedeki kelimelerin koordinatları ve boyutları kullanılır. Aynı rakamı içeren farklı kutular ayrı tutulur. Üretim başlığı altındaki kaynaklar ve üst çubuktaki stoklar ayrı değerlendirilir. Etiket ve değer yan yana veya alt alta olabilir. Türkçe ve İngilizce birlik adları desteklenir. “1 Kahraman” yalnız adet bilgisidir. “Kâşif” ve “Pathfinder” mevcut Casus alanına kaydedilir.

**Simge ve alanlar** sekmesinde mavi kutu içinde okunan sayıya tıklayın. Stok, saatlik üretim veya alan ile kaynak türünü seçin. Sayının yakınındaki ayırt edici simgeyi fareyle çerçeveleyin. Uygulama bu örneği sayı yüksekliğine oranlayıp aynı karede ve sonraki F8 yakalamalarında karşılaştırır. Tanıtım için oyun içinde işlem gerekmez. Çerçeve içine rakam veya geniş arka plan almayın. Aynı simge iki farklı türe benziyorsa eşleştirme yapılmaz. Örnekler okuma penceresi kapandığında veya **Örnekleri sil** ile temizlenir. Görüntü taslak silindiğinde veya onaylandığında bellekten bırakılır.

**Sayıya ata** yalnız seçili kutuyu işaretler. **Atamayı kaldır** o kutudaki simge eşleştirmesini iptal eder. Yeşil kutular simge veya kullanıcı eşleştirmesidir. Türler için sıralama yukarıdan aşağıya, eşit yükseklikte soldan sağadır. Haritadaki 18 konum dört türe tam dağılmadan otomatik seviye listesi aktarılmaz. **Eşleştirme nedenleri** sekmesi okunamayan başlıkları, çakışmaları ve kısmi sonuçları açıklar. Tek başına bir sayı dizisinden kaynak sırası çıkarılmaz. Hazır oyun simgesi arşivi yoktur. Simgelerin yerleşimi veya ölçek değiştiğinde yeniden tanıtmak gerekebilir.

Saha bildirimindeki üretim ve birlik değerleri sentetik 2560×1392 Windows OCR testiyle denetlenir. Ölçek testleri %75, %100, %125 ve %150 sentetik kelime geometrisi kullanır. Gerçek oyun görüntüsünde simge, tarayıcı yakınlaştırması ve alan başarısı ayrıca doğrulanmalıdır.

### Kullanıcı kontrollü ekran okuma

Windows sürümünde `BASLAT.bat` veya `dist\Travian031\Travian031.exe` kullanın. ZIP içindeki klasörün tamamını çıkarın. Windows PowerShell 5.1 ve Windows Türkçe OCR dil bileşeni gerekir. OCR ücretsiz ve yereldir. PowerShell betiği kurum politikası nedeniyle engellenirse okuma yapılamaz. Uygulama yürütme ilkesini değiştirmez.

1. **Ekran Yakala** ile okuma penceresini açın. Sunucu, oyuncu, köy adlarını yazıp **Köyü aç** seçin. Daha önce kaydedilen köyler listeden açılır. Adların ve seçtiğiniz pencerenin doğru olduğunu kontrol edin. Otomatik köy tanıma yoktur.
2. Pencereleri yenileyin ve oyun penceresini seçin. Etkin sekmeyi kendiniz açın. Giriş veya özel mesaj sayfasını yakalamayın. **F8** veya **Ekran Yakala** seçili pencerenin istemci alanını bir kez okur. F5–F11 arasından kullanılmayan bir tuş seçilebilir. Kısayol yalnız okuma penceresi açıkken sistem genelinde ayrılır. Kapatınca serbest bırakılır. Giriş, otomatik gezinme, tıklama veya sürekli görüntü alma yoktur.
3. Sağdaki geçici metni ve **Yeni** satırları kontrol edin. Örneğin “Odun 1.250”, “Köşk seviye 9”, “Köşk 10 00:01:15” gibi etiketli satırlar tanınabilir. Tanıtılmamış simgeler ve etiketsiz sütunlar için konum tek başına yeterli olmayabilir. Böyle bir durumda tabloda satırı, sağdaki metinde karşılık gelen değeri seçip **Seçili metni ata** düğmesini kullanın. Çift tıklayarak düzeltme yapabilirsiniz. Kontrol satırları çelişkili veya geçersiz okumayı gösterir. OCR makul görünen yanlış bir sayı üretebilir.
4. **Onayla ve birleştir** ile yalnız doğruladığınız yeni değerleri kaydedin. Farklı oyun sayfalarında tekrarlayın. **Taslağı sil** kaydedilmemiş okumayı temizler. Ham metin ve görüntü veritabanına yazılmaz. Köy bazlı `screen_values` tablosu her alanın son değerini ve UTC zamanını tutar. Bir türe ait seviye listesi birlikte güncellenir. Eski manuel ve sentetik kayıtlar otomatik karıştırılmaz.
5. Alan seviyelerini tür başına boşluklarla ayrılmış bir liste olarak doğrulayın. Toplam 18 alan gerekir. Depo kapasitesi ilk üç kaynak için ortaktır. Net üretim kahraman dahil olmalıdır. İnşaat ve göçmen sürelerini saniye veya saat:dakika:saniye biçiminde girin. İş yoksa inşaat için Yok, süreler için 0 girin. Köşk veya saray rotası, genişleme hakkı, 3× hız, yol süresi ve bütçe gibi ekranda bulunmayan girdileri çift tıklayarak belirtin. Çalışma kapsamı standart Galya 3× ve tek köydür.
6. **Eksik** veya **Eski** zorunlu alanlar tamamlanınca öncelikli öneri ile 24 saatlik plan ayrı okuma penceresinde otomatik yenilenir. Stok, üretim, kuyruk, kültür, kahraman ve birlikler 15 dakika, diğer bilgiler 24 saat sonunda eski sayılır. Bunlar uygulama tercihidir. Kalan süre geçen zaman kadar azaltılır. Süre bitince yeni kare gerekir. Stok ve kültür puanları kareler arasında tahmini ilerletilmez. Bu nedenle farklı zamanlarda alınan ekranlar yaklaşık bir başlangıç durumu oluşturur. Bu mod Telegram’a veri göndermez.

**Test ve paketleme.** `BASLAT.bat --ocr-test` 1280×720, 1920×1080 ve 2560×1440 boyutlarında sekizer satırlık sentetik Türkçe metin kullanır. Birim testleri değerleri de karşılaştırır. Ayrı bir test kendi 800×450 penceresini yakalar. Bunlar gerçek oyun ekranında başarı oranı vermez. Bazı donanım hızlandırmalı pencereler boş dönebilir. `PAKETLE.bat` mevcut `dist\Travian100` klasörünü hedefler. v1.0.0 paketini korumak için bu dizinde yeniden paketleme yapmayın. Derleme, Playwright 1.66.1 ile eşleşen yerel Chromium bileşenlerini kullanır. Kaynak sürümü proje kökündeki `panel.sqlite3` dosyasını kullanır.

## Aşama 5 · v0.2 Beta

**Başlatma.** Kaynak klasöründe `BASLAT.bat` çalıştırın. Windows x64 dağıtımı için yukarıdaki v2.0.0 paket konumunu kullanın. Chromium, Windows dağıtımında çevrimdışı HTML testi için paketle gelir. Kaynak ortamında yerel Chromium kurulumu kullanılır. Manuel planlama için oyun oturumu gerekmez.

**18 alanla hesaplama.** Hesap Bağlantısı sekmesinde manuel giriş açın veya sentetik deneme için Örneği aç seçeneğini kullanın. Seviyeler sekmesinde her türe ait seviyeleri boşlukla ayırın. Aşağıdaki tablo yalnız sentetik bir denemedir.

| Alan | Seviyeler |
|---|---|
| Orman | 6 5 4 5 |
| Tuğla | 6 5 5 4 |
| Demir | 5 5 4 4 |
| Tarla | 5 4 4 4 4 3 |

Dört türde toplam 18 değer gerekir. Örnekteki ikinci tuğla alanı yükseltiliyorsa Kuyruk ve kültür sekmesinde tuğla, kalan saniye ve alan sıra numarası 2 girilir. Alan numarası kendi türü içinde 1’den başlar. Tek değerli eski kayıtlar Alfa aramasını kullanmaya devam eder. 18 alan modunda +1 seçimleri uygulanmaz. Depo ve ambar kapasitelerini doğrulayın. Yeni isteğe bağlı depo ve ambar yükseltmeleri bu aramaya dahil değildir.

**Öneriler.** Hesapla ve kaydet ile ilk planı oluşturun. Genel durumda ilk işlem ve nedeni gösterilir. **24 saat ve alanlar** penceresi hesaplama anından itibaren ilk 24 saat içinde başlayan işleri, devam edenleri ve tek alan seçeneklerini gösterir. Pencere açıldığı anın sonuçlarını korur. Girdiler değişirse panel 700 ms sonra kaydetmeden yeniden hesaplar. Bildirimler durur. Güncel sonucu kaydetmek ve hatırlatmaları yenilemek için tekrar Hesapla ve kaydet kullanın.

**Kahraman.** Varsayılan girdi kahraman dahil net üretimdir. Yalnız hariç giriyorsanız ve kahraman katkısı bu köye uygulanıyorsa “Kahraman hariç girdim” seçeneğini işaretleyin. Hayatta durumu, puan ve odak zorunludur. Galya 3× için bonus öncesi katkı bir kez eklenir. Ödüller, yeniden canlanma vakti ve bonus değişiklikleri modellenmez.

**Eski form planının arama sınırları.** Aynı tür ve seviyedeki alanlar eşdeğer kabul edilir. Her alan için tek yükseltme seçeneği raporlanır. Her derinlikte en çok dört aday tutulur. En çok üç ayrı alanda birer yükseltme ve toplam en fazla 2 altın denenir. Bütçe daha düşükse ücretli seçenek yalnız karşılaştırma içindir. Zorunlu başlangıç planları eski arama korumasından geçer. Alan kombinasyonları için 10.000 sıralamayı önceden üretmek gerekmez. Seviye 0 için doğrulanmış başlangıç üretimi bulunmadığından ve seviye 10 sınır olduğundan bu yükseltmeler elenir. En kısa süre, eşitlikte en az altın seçilir. Sonuç taranan adaylar içindeki tahmini varıştır. Küresel optimum ve kuruluş başarısı garanti edilmez.

Yerel testteki sentetik 18 alanlı köyde 2 altın sınırıyla 25:55:23, ücretsiz seçenekte 25:58:07 elde edilir. Yerel test sekmesi önceki Alfa sonucunu ayrıca karşılaştırma için gösterir. Veri okuma `collector.py`, oturum koordinasyonu `session.py`, hesaplama ve öneriler `optimizer.py` ve `planning.py` içindedir.

### İsteğe bağlı Telegram

Varsayılan olarak kapalıdır. Botu Telegram’da başlatın. Panelde **Telegram** penceresine bot anahtarını ve sayısal sohbet kimliğini yazıp gönderimi etkinleştirin. Yalnız kaydedilerek hesaplanan manuel planların tahmini başlangıç ve tamamlanma hatırlatmaları [Telegram Bot API](https://core.telegram.org/bots/api#sendmessage) üzerinden gönderilir. Başlangıç mesajı kaynakların yeterli olabileceği anı belirtir. Oyun durumu doğrulanmaz. Mesajlar iş adını içerir. Anahtar ve sohbet kimliği SQLite veya dosyaya yazılmaz. Pencerenin X düğmesi gönderimi durdurmaz. **Kapat ve anahtarı unut** seçeneğini kullanın veya uygulamadan çıkın. Uygulama kapalıyken bildirim yoktur. 60 saniyeden eski olaylar atlanır. Ağ sınaması taklit bağlantı ile yapılmıştır.

### Windows paketini yeniden oluşturma

`BASLAT.bat --kur` ardından `BASLAT.bat --exe` çalıştırın. Paketleme PyInstaller 6.22.3 kullanır. Paket testi için PowerShell üzerinden `Start-Process -FilePath .\dist\Travian031\Travian031.exe -ArgumentList --test -WindowStyle Hidden -Wait -PassThru` komutunun ExitCode alanını kontrol edin. Başarı değeri 0’dır. Bu test oyun sunucusuna veya Telegram’a bağlanmaz.

## Aşama 4 · Yerel Chromium testi

**Gerçek hesap bağlantısı yoktur.** Playwright, iki sentetik HTML sayfasını çevrimdışı tarayıcıda açar. Oturum, ekran görüntüsü veya kullanıcı girişi gerekmez. Mevcut manuel panel bağımsız çalışır.

Windows için bir kez `.\BASLAT.bat --kur` çalıştırın. Bu seçenek aşağıda belirtilen Python 3.15 yolunu kullanır. Başka bir kurulumda `python -m pip install -r requirements.txt` ve `python -m playwright install chromium` komutlarını kullanın. Kurulum internet gerektirir. Ücretli API yoktur.

1. **BASLAT.bat → Yerel test → Tarayıcıyı Aç** ile geçici Chromium penceresini açın. Kod yalnız `travian/data/koy.html` ve `alan.html` belgelerini yerel içerikle yanıtlar. Betikler ve dış ağ erişimi kapalıdır.
2. **Veri Toplamayı Başlat** hemen okur ve her okuma tamamlandıktan 30 saniye sonra yineler. **Şimdi Güncelle** tek okuma başlatır. Önceden etkin izleme devam eder. **Durdur** pencereyi kapatır. Süren hesaplamanın bitmesi gerekebilir.
3. Son başarılı okuma, saat ve öneriler aynı sekmede görünür. Her başarılı sonuç panel.sqlite3 içindeki local_readings tablosuna UTC zamanıyla eklenir. Aynı değerlerde plan korunur, tahmini varış saati yenilenir. Eksik zorunlu alan, köy uyuşmazlığı veya testte tanımlanan doğrulama işaretleri okumayı durdurur. Önceki başarılı sonuç ekranda kalabilir.

Test sözleşmesi 4 odun, 4 tuğla, 4 demir ve 6 tahıl alanı, altı bina, falanks, kılıçlı ve göçmen sayılarını içerir. Her seviye saklanır. Beta tüm alanları değerlendirir. Alfa karşılaştırması tür başına ilk alanı ve net üretimi en düşük üç uygun türü kullanır. Köşk rotası ve en fazla 2 altın test tercihidir. Bakiye düşükse ücretli karşılaştırma bütçe dışı işaretlenir. Süre kazancı aynı bütçeyle alan yükseltmesiz plana göredir. Kültür bekleyişi sabit günlük hız varsayımıdır. Gerçek sunucu, tüm birlikler ve tüm binalar doğrulanmadı.

Görünmez Chromium ile uçtan uca testi de çalıştırmak için PowerShell komutları

~~~powershell
$env:TRAVIAN_BROWSER_TEST = "1"
python -X utf8 -m unittest -v
python -X utf8 -m travian --detail
.\BASLAT.bat --test
~~~

## Aşama 4 · v0.1 Alfa · Hesap Bağlantısı

**BASLAT.bat → Hesap Bağlantısı → Yeni manuel giriş** ile boş form açın. Sunucunun kısa adını, hızı (3), oyuncu adını ve kahraman durumunu seçin veya yazın. Yalnız standart Legends 3× Galya ve tek köy için kullanın. Profil kullanıcı beyanına dayanır.

1. Aşağıdaki dört giriş sekmesini oyunda gördüğünüz değerlerle doldurun. İnşaat yoksa Yok seçin. Boş kuyruk için 0 saniye yazın. Bilinmeyen stok veya seviyeyi sıfırla doldurmayın.
2. Kahraman puanı ve odak seçimi bonus öncesi potansiyeli gösterir. Durum bilgisi kayıtta tutulur. Ölü veya canlandırılan kahramanın etkisini ayrıca hesaplamıyoruz. Motora yalnız girdiğiniz güncel net üretim gider.
3. **Hesapla ve kaydet** doğrulanan formu yerel geçmişe ekler ve ikinci köy aramasını çalıştırır. Kaydet tek başına aramayı başlatmaz. Son yerel güncelleme bilgisayarın saat diliminde kayıt zamanıdır. Yeniden kaydetmek zamanı yeniler. Oyun verileri otomatik yenilenmez.
4. **Örneği aç** sentetik moda döner. Örneği düzenlemek modu değiştirmez. Önceki sürümün kayıtları **Eski kayıt** olarak açılır. Manuel kayıt anahtarı sunucu, oyuncu ve köy adlarını içerir. Köy ve profil sekmesinden son sürümü yükleyebilirsiniz.

SQLite içindeki villages son sürümü, village_history her panel kaydını UTC zamanı ve moduyla tutar. Geçmiş için ayrı görüntüleyici yoktur. Yerel dosya şifrelenmez. Yalnız oyun adlarını girin. Parola, çerez veya oturum anahtarı girmeyin. Oyun oturumu açılmaz. Telegram yalnız açıkça etkinleştirilirse ağ kullanır.

### Erişim değerlendirmesi · 19 Aralık 2026

[Resmî map.sql açıklaması](https://support.travian.com/en/articles/156-what-is-mapsql) manuel girdileri ve günlük harita verisini kullanan araçlara izin verilen bir örnek verir ve özel hesap verilerine erişim izni sağlamaz. Sunucu gece yarısı kesiti oyuncu, köy ve koordinat içerir. Özel stok, üretim, kuyruk ve kahraman bilgilerini sağlamaz. Bu sürüm harita dosyası indirmez. [Resmî bot ve betik rehberi](https://support.travian.com/en/articles/122-how-can-i-remove-a-bot-script-from-my-browser) tarayıcı araçlarının risklerini açıklar. Tam oyun kuralları sayfasına doğrudan erişim doğrulanamadı.

Canlı mod kapalıdır. Salt okunur özel hesap API’si için resmî izin doğrulanamadı. Sayfa tarama, oturum kullanımı ve oyun içi işlem yoktur. İleride bağlantı için önce yayıncının izin verdiği uç noktalar, veri kapsamı, yetkilendirme, erişim sınırları ve güvenli anahtar yönetimi incelenmelidir. Ücretli hizmet gerekmez.

## Aşama 3 · Windows masaüstü paneli

**BASLAT.bat** dosyasına çift tıklayın. Alternatif olarak proje klasöründen `python -m travian.gui` çalıştırın. Python 3.15.3 ve Tk 9.0 ile sınandı. Python kurulumunda Tcl/Tk bileşeni gerekir. Ücretli servis, API anahtarı veya oyun oturumu gerekmez.

1. **Köy ve profil** sekmesinde köye bir ad verin. Köşk veya saray rotasını seçin. Yol süresini saniye olarak girin ve genişleme hakkını kontrol edin. Tek desteklenen profil standart Legends 3x, Galya, savunmadır.
2. **Hammaddeler** ekranına güncel stokları, kapasiteleri ve kahraman dahil net üretimi yazın. Kahraman hesabı ayrıca bonus öncesi katkıyı gösterir. Boş puan alanı bilinmeyen değerdir.
3. **Seviyeler** ekranında mevcut seviyeleri ve denenebilecek ek yükseltmeleri seçin. Örnekte listelenmemiş demir ve elçilik seviyeleri giriş yer tutucusu olarak 0 görünür. Kendi değerlerinizi kontrol edin.
4. **Kuyruk ve kültür** bölümünde aktif inşaatı, göçmen eğitimini, kalan saniyeleri ve puanları güncelleyin.
5. **Hesapla ve kaydet** ile girdileri kaydedip aramayı başlatın. Genel durumdaki tarih hesaplama anından itibaren bilgisayarın yerel saatine göre tahmini varıştır. Arazi yarışı veya kuruluş başarısı hesaplanmaz.

Gerekli toplam, henüz ödenmemiş işlerin maliyeti ile yerleşim yükünü içerir. Mevcut stok toplamdan düşülmez. Süreler saat, dakika ve saniye olarak gösterilir. Boşta bekleme iki kuyruğun da çalışmadığı süredir. Bütçe 0 veya 1 ise ayrıca 2 altınlık bir karşılaştırma denenir. Arama sınırı buna izin vermezse yalnız bütçe içindeki sıralar taranır.

**Kaydet** ve **Hesapla ve kaydet** aynı anahtarlı kaydı günceller. Ayrı bir köy için yeni ad verin. Son kaydedilen köy açılışta yüklenir. Girdiler proje klasöründe panel.sqlite3 dosyasının villages tablosunda düz metin tutulur. Bunlar bağımsız anlık kayıtlardır. Zaman ilerletilmez ve köyler arası etkileşim hesaplanmaz. Komut satırındaki runs geçmişi korunur. Panelde sonuçlar yeniden hesaplanır.

Panel testi için ` .\BASLAT.bat --test` komutunu kullanın. Bu deneme görünmeyen bir pencere ve geçici bellek veritabanıyla çalışır. Tüm testler için Tk destekli bir masaüstü ortamında `python -m unittest -v` çalıştırın.

## Aşama 2 · Galya 3x otomatik arama

PowerShell üzerinden örnek hesapla çalıştırma

~~~powershell
$py = "$HOME\AppData\Local\Programs\Python\Python315\python.exe"
& $py -X utf8 -m travian --auto --detail
& $py -X utf8 -m travian gaul.json --auto --budget 0 --db runs.sqlite3
& $py -X utf8 -m unittest -v
~~~

gaul.json kurgusal bir anlık durumdur. 2 altın sınırında 1.141 sıralama üretilir. En erken tahmini varış 27 saat 5 dakika 30 saniye sürer. Tuğla 7, köşk 10 ve üç göçmen sırası altın harcamadan bu süreye ulaşır. Rapor ilk beş sonucu ve en iyi ücretsiz seçeneği gösterir. SQLite aynı runs şemasında genişletilmiş planları ve raporu saklar.

Kendi dosyanız için gaul.json dosyasını local.json olarak kopyalayın. plans boş sözlük olarak kalsın. Aşağıdaki girişler eski veri sözleşmesine eklenir.

- route tek bir köşk veya saray rotasıdır. İki yönetim binasının da seviyesini girin. Olmayan için 0 kullanın. Saray için elçilik seviyesini de girin. slot_unused boş genişleme hakkının teyididir. Başka saray bulunmadığı, tek köylü standart bir dünya varsayılır.
- travel_seconds oyunda gözüken yol süresidir. net_hourly kahraman dahil mevcut net üretimdir. Bonusların yükseltmelerle değişmediği varsayılır. Görev ödülü tahsil edildiyse stoğa dahil edin.
- optional her adı bir kez alır. Merkez 5, gerekiyorsa elçilik 1 ve seçilen yönetim binası 10 için eksik adımlar otomatik oluşturulur. İsteğe bağlı her bina için bir ek seviye veya atlama denenir. Her türden tek bir alan temsil edilir. Merkez, depo, ambar ve alan yükseltmeleri en az 1. seviyeden başlar. Alan araması 10 ile sınırlıdır.
- active içinde job olarak bina adı veya göçmen, remaining olarak kalan saniyeyi girin. Maliyet önceden ödenmiş olmalıdır. Başlamış iş başına bir kuyruk kullanılır. Bekleme listesindeki işler desteklenmez.
- Arama tüm izinli başlatma sıralarını, göçmen eğitimleriyle iç içe geçişleri ve uygun yeni inşaatlarda anında bitirmeyi dener. Sıra içinde işler ilk mümkün anda başlar. 10.000 aday aşılırsa sonuç vermeden durur. Süre birinci, altın ikinci ölçüttür. Savunma tercihi profil bilgisidir. Askerî risk puanlanmaz.

[Veri kaynakları ve hesaplama sınırları](SOURCES.md) hesapların hangi koşullarda geçerli olduğunu açıklar.

## Aşama 1 · Elle tanımlı planlar

Türkçe, çevrimdışı ikinci köy planlayıcısı. Varsayılan profil Travian Legends, 3x, Galya, savunma ve sıfır ek altın. Öneriler kural tabanlıdır. Öğrenen model veya oyun bağlantısı yoktur.

**example.json tamamen sentetiktir.** Seviye, süre, fiyat, kültür eşiği ve hızlandırma dahil hiçbir sayı doğrulanmış oyun verisi değildir. Profil açıklama amaçlıdır. 3x çarpanı otomatik uygulanmaz. Sonuç yalnızca girilen senaryolar için geçerlidir.

## Çalıştırma

Proje klasöründe PowerShell ile bu bilgisayarda test edilen komutlar

~~~powershell
$py = "$HOME\AppData\Local\Programs\Python\Python315\python.exe"
& $py -X utf8 -m travian --detail
& $py -X utf8 -m travian example.json --budget 3 --db runs.sqlite3
& $py -X utf8 -m unittest -v
~~~

Python PATH üzerindeyse `python -m travian` yeterlidir. Python 3.15.3 ve SQLite 3.53.4 ile sınandı. Standart kütüphane yeterli. --db verilirse girdi ve Türkçe rapor runs tablosuna zaman damgasıyla düz metin eklenir. Özel hesap bilgileri girmeyin.

## Elle tanımlı planların veri sözleşmesi

example.json dosyasını local.json olarak kopyalayıp düzenleyin ve `python -m travian local.json --detail` çalıştırın. source alanında veri kaynağını ve varsayımları belirtin. Program kaynak doğruluğunu denetleyemez. Bilinmeyen sayıları sıfırla doldurmayın. Gerekli veri eksikse ilgili plan hesaplanamaz.

- Tüm kaynak dizileri odun, tuğla, demir, tahıl sırasındadır. Sayılar tam sayıdır. Süre birimi saniyedir.
- state içinde stock mevcut stok, capacity depo sınırları, net_hourly saatlik net üretim, levels bina seviyeleri, cp toplam kültür, cp_daily günlük kültür, settlers hazır göçmen sayısıdır. active içinde önceden ödenmiş iş kodu ve kalan süre bulunur.
- jobs her işin cost, seconds, gold ve requires değerlerini tanımlar. building kuyruğunda building adlı bina from seviyesinden bir artar. training kuyruğunda bir göçmen tamamlanır. Her iş bitişte hourly_add, capacity_add ve cp_daily_add değişimlerini uygular. Etki yoksa açıkça sıfır girin.
- plans işlerin başlatılma sırasını verir. Her kuyruk aynı anda tek iş yürütür. Ayrı kuyruklar paralel çalışabilir. Sıradaki iş bekliyorsa sonraki iş öne geçmez. Yalnızca hedef için gereken işleri listeleyin. Tüm işler başlatıldıktan sonra hedef sağlanırsa ilgisiz işlerin bitişi beklenmez.
- goal için requires seviyeleri, cp eşiği, settlers ve cargo kaynakları birlikte sağlandığında travel_seconds eklenir. Yerleşim hakkı ve boş hedef arazi varsayılır. Sunucu gecikmesi, rakipler ve kurulum başarısı modellenmez.
- budget ek altın üst sınırıdır. --budget dosyadaki sınırı geçersiz kılar. Uygun planlar arasında önce en erken varış, eşitlikte düşük altın seçilir. Uygun plan yoksa çıkış kodu 1 olur.

## Hesaplama sınırları

Üretim ve kültür puanı olaylar arasında kesintisiz doğrusal artar. Bekleme tam saniyeye yukarı yuvarlanır. Depoyu aşan üretim kaybolur. Negatif stok doğuran aralıkta hesap durur. Bunlar simülasyon varsayımlarıdır. Oyun içi yuvarlama, görev ödülleri, yağma, kutlamalar ve otomatik maliyet türetme kapsam dışıdır. Alternatif sıraları kullanıcı tanımlar. Tüm olası stratejiler taranmaz.

Örnekte Üretim ve Hızlandırma 3 saat 52 dakika 18 saniyede aynı varışa ulaşır. Kaynak beklemesi nedeniyle 3 ek altın süre kazandırmaz.

## Canlı veri değerlendirmesi

[Travian Legends resmî SSS, Browser and Addons](https://support.travian.com/en/articles/118-game-rules-faq) eklentilerin oyunu değiştirmemesini, otomatikleştirmemesini ve oyunla etkileşmemesini ister. Salt okuma tek başına izin kanıtı değildir. Oturumla HTTP sorguları hesap erişimi gerektirir ve sayfa yapısı değişince bozulabilir. Tarayıcı üzerinden otomatik okumanın kurallara uygunluğu doğrulanmadı. Hesap verisi için izinli bir API de doğrulanmadı. Yerel test tarayıcısı gerçek oyuna erişmez. Gelecekte resmî dışa aktarım veya açıkça izinli erişim yöntemi değerlendirilmeli.

Geliştirme adımları [ROADMAP.md](ROADMAP.md) dosyasındadır.
