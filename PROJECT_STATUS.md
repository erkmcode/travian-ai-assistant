# Travian AI Asistan — teknik durum raporu

## v3.4.1 • İlk saha uyumluluğu

`v3.4.1-field-fixes` dalı `5743616` tabanından açıldı. Kayıtlı kaynak ekranında 61/61 referans öğesi eşleşti. Çoklu köy özetinde doğrulanmamış halk üzerinden askerî gücün hesaplanması kaldırıldı. Yerel Travian341 paketi ve masaüstü kısayolu doğrulandı. Tarihsel karelerde üç köy var. Güncel beş köy ve canlı oyun yakalaması açık kapsamda. [A–H saha kabulü](FIELD_REPORT_v341.md)

## v3.4.0 final • Robot sürekliliği ve Windows paketi

`v3.4.0-final` dalı `4ab3723` temelinden açıldı. v3.3.0 kapsamında doğrulanan yeni köy çoklu köy sırasına alınıyor. Yeniden açılış, sentetik modeli kalıcı ve eşleşen makbuzlarla kuruyor. Belirsiz yazımlar yeni gönderimi engelliyor. İkinci köyün dinamik varışı Roma’da 92.876, Galya’da 104.357 sanal saniye ve her iki koşuda altın 0. [Final sürüm notları](RELEASE_NOTES_v340.md)

Tam regresyon 653/653, hedefli süreklilik 26/26 ve paketli Playwright düzeltmesinden sonra hedefli güvenlik kabulü 13/13 geçti. `dist/Travian340` paketi normal açılış ve kapanışı, temel robot işlevlerini ve üç köyde 10/10 Chromium makbuzunu doğruladı. İki kullanıcı DB’si ve 26 eski EXE başlangıç SHA-256 özetleriyle eşleşti. SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0.

## v3.2.0 • Yerel Chromium işlem entegrasyonu

`v3.2.0-browser-actions` dalı `920f34a` temelinden açıldı. Ortak işlem motoru ve çoklu köy zamanlayıcısı, tek kullanımlık yerel Chromium formu ve yeni tarayıcı sonuç gözlemi kullanabiliyor. Doğrulanmış sonuçlar mevcut deneyim ve öğrenme akışına sentetik kökenle giriyor. Canlı Travian erişimi ve farklı üretim DOM yapıları açık kapsamda. [v3.2.0 sürüm notları](RELEASE_NOTES_v320.md)

Robot Kontrol ekranı 11/11 işlemi tamamladı. On köylü ayrı Chromium koşusunda 32/32 makbuz doğrulandı. Tam regresyon 296,162 saniyede 649/649 geçti. İki kullanıcı DB’sinin ve 26 EXE’nin SHA-256 özetleri eşleşti. İki DB’de SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0.

## v3.1.0 • Yerel oyun verisi gözlemi

`v3.1.0-game-observation` dalı `dae63a4` tabanından açıldı. Görüntü Merkezi, etiketli yerel HTML’i önizler ve kullanıcı onayından sonra mevcut köy durumuna işler. Kaynak alanı ayrımı, etkin köy, kanıt zamanı, eşzamanlı güncelleme ve alan kapsamı denetlenir. Dosya, OCR ve çevrimdışı DOM okumalarında güvenlik ekranları işlemi durdurur.

İkinci köy, ekonomi ve askerî planlama mevcut köy durumu üzerinden veri alır. Robot yalnız sentetik kopyada çalışır. Canlı sunucu erişimi ve doğrulanmamış sunucu HTML yapılarına yönelik bağlayıcılar açık. [v3.1.0 sürüm notları](RELEASE_NOTES_v310.md)

Çevrimdışı Chromium, kayıtlı gerçek ekran OCR senaryoları ve 10 adaptör testi dâhil tam regresyon 643/643 geçti. Tam koşu 268,466 saniye sürdü. İki kullanıcı DB’sinde SQLite bütünlüğü `ok` ve yabancı anahtar ihlali 0. İki DB ve altı EXE sürüm başındaki SHA-256 kayıtlarıyla, 26 uygulama EXE’si son regresyon öncesi kayıtlarıyla eşleşti.

## v3.0.1 • Arayüz ve Windows kabulü

`v3.0.1-interface` dalı `2a3ce87` tabanından açıldı. Merkezi açık/koyu tasarım, ikonlu sol menü, ortak kontroller, altı robot sekmesi ve sabit acil durdurma uygulandı. Deneyim geçmişi öğrenme profilini ve sınama durumunu gösteriyor. Etkinleştirme ayrı kullanıcı onayı gerektiriyor.

İki temada 18 yerleşim koşulu ve 70 pencere görüntüsü denetlendi. Kaynak ve paket GUI kabulü 11/11 sentetik makbuzu, 5 köyde 17 işlemi, ayrı süreçte DB kalıcılığını ve yazım öncesi acil durdurmayı doğruladı. `dist/Travian301` paketinde iki temada 20/20’şer test tamamlandı. Yalıtılmış normal EXE açılışı ve kapanışı geçti. [v3.0.1 sürüm notları](RELEASE_NOTES_v301.md)

Çevrimdışı Chromium dâhil tam regresyon 633/633 geçti. SQLite bütünlük sonuçları `ok`, yabancı anahtar ihlali 0. Kullanıcı DB’leri ile eski EXE’lerin dosya özetleri eşleşti. Masaüstündeki `Travian AI Asistan v3.0.1.lnk` kısayolunun yeni paketi hedeflediği doğrulandı.

## v3.0.0 • Nihai entegrasyon ve Windows paketi

`v3.0.0-final-integration` dalı kabul edilen `8ae1d93` temelinden açıldı. Yerel gözlem, karar, işlem, çoklu köy, deneyim DB’si, analiz ve öğrenme senaryoları doğrulandı. Robot Kontrol Merkezi’nin %150 ölçeklemede kesilen öğrenme menüsü görünür hâle getirildi. Başlatma, duraklatma, sürdürme ve durdurma durumları yalıtılmış bir Tk oturumunda izlendi.

24, 72 ve 168 saatlik sentetik gelişim, Roma/Galya ikinci köy planı ve 10 köylü 168 saatlik hesap koşuları tamamlandı. Adaptif öğrenme adayı üç ufukta da kültür korumasını geçemedi ve etkinleştirilmedi. 100.000 deneyimlik analiz 1,361 saniye sürdü ve süreç belleği 30,21 MiB’de zirve yaptı.

625/625 tam yerel regresyon ve 12/12 ek kaynak kontrolü geçti. Tam koşuya 19 özel OCR ve 23 PR #2 testi dâhil. `dist/Travian300` paketi PyInstaller 6.22.3 ile ayrı çalışma konumunda oluşturuldu. Açık ve koyu temada 12/12’şer paket kontrolü, robot/OCR başlangıç denemeleri ve normal açılış-kapanış geçti. Kullanıcı DB’si pakete alınmadı. DB SQLite bütünlüğü, kullanıcı DB’leri ve iki Travian200.exe dosyasının SHA-256 özetleri doğrulandı.

Chromium 3/11 işlem destekliyor. Gerçek oyun adaptörü, saha doğrulaması ve uzun vadeli adaptif öğrenme avantajı açık. Chromium ve Python süreçleri arasında atomiklik, sürücü veya işletim sistemi donduğunda zaman aşımı garanti edilmiyor. Ayrıntılar ve ölçümler [v3.0.0 sürüm notlarında](RELEASE_NOTES_v300.md).

## PR #2 • Yanıtsız DOM doğrulaması

`335a87d` temelinde yerel ekran ve köy doğrulaması, bir saniye sınırı olan Playwright `wait_for_function` çağrısıyla yapılıyor. Sürücü yanıtı gecikirse yerel monoton saat de geçerli kanıtı reddediyor. Tek kullanımlık belirteçle doğrulanan sonuç aynı çağrıda dönüyor. Zaman aşımı veya protokol kesintisi eski bağlantının kanıtlarını geçersiz kılıyor. Açık kullanıcı komutuyla yeniden bağlantı, eskisini kapatıp yeni bir bağlam kuruyor.

Playwright 1.66.1, çözülmeyen Promise ve meşgul Chromium çizici denemelerinde 100 ms sürücü sınırını uyguladı. Süre aşımı Python bekleyişini sonlandırır. Çizicideki JavaScript’in o anda duracağı varsayılmaz. DOM okuması salt okunurdur, uygulama geç yanıtı işlemez ve ek iş parçacığı açmaz. Playwright sürücüsü ya da işletim sistemi donarsa tek süreçli sürücü kanalının yanıt süresi ayrıca garanti edilemez.

Yazım öncesi iptal model kilidini bırakır ve kesin yazılmamış işlem iznini kapatır. Yazım sonrası eksik kanıt kalıcı korumayı Belirsiz olarak bırakır. Hesap yeniden gönderim yapmaz. Acil durdurma ayrı kilitte hemen işlenir ve devam eden DOM okuması kendi süre sınırında kapanır.

Gerçek Chromium zaman aşımı, geç yanıt, bağlantı kesintisi, acil durdurma ve yazım sonrası belirsizlik senaryoları dâhil 125 hedefli test 81,799 saniyede geçti. Başarısız veya atlanan test yok. SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0. DB ve iki Travian200.exe kopyasının SHA-256 özetleri başlangıçla eşleşti.

## PR #2 • C03 model yazım sınırı

`18d758c` sürümünde yazım sırası için alınan ilk kilit ile modeli koruyan kilit farklıydı. Tarayıcı kanıtı bu iki kilit arasında toplanıyordu. Model kilidine girişte beliren uyarı ancak yazım sonrası görülebiliyordu.

Gözlem model kilidi altında kopyalanır. Tahmin ve kalıcı izin model yazımı başlamadan hazırlanır. Hesap zamanlayıcısı model kilidini alır, ardından seçimi kilitler ve son tarayıcı kanıtını toplar. Chromium, ekranı, güvenlik işaretini ve köy kimliğini tek DOM okumasında verir. Hesap güvenliği, model sürümü, yinelenen yazım ve gözlem yaşı aynı model kilidinde değerlendirilir.

Acil durdurma yalnız ayrı durdurma kilidini kullanır. Son kanıt alındıktan sonra yazım bu kilit için beklemez ve kilit alınamazsa reddedilir. Model kilidi alınmadan çalışan köy geçişi ve Chromium sayfa sunucusu model kilidine geri girmez. Kesin yazım öncesi ret kalıcı izni kapatır. Sonuç denetiminde güvenlik kesintisi görülürse hesap durur ve makbuzlu yazım belirsiz kalır.

Chromium ile Python ayrı süreçlerdir. Uygulamanın denetlediği köy seçimi ve model geçişi kilitlerle sıralanır. Başka bir denetleyicinin son DOM örneğinden sonra yaptığı değişiklik veya iki örnek arasında kaybolan bir uyarı bu kilitlerle eşzamanlanamaz. Bu sınır çevrimdışı, sayfa betikleri kapalı, yalnız GET yanıtı veren sentetik bağlam içindir. Yazım öncesi doğrulanamayan kanıt işlemi engeller. Yazım sonrası doğrulanamayan sonuç başarı sayılmaz ve yeniden gönderilmez.

Önceki C03 vakaları ve işlem yaşam döngüsünün beş senaryosu dâhil 123 hedefli test 67,259 saniyede geçti. Acil durdurma, çift işlem koruması, makbuz uzlaştırması ve sınırlı SQLite okuması doğrulandı. SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0. Kullanıcı DB’si ve iki Travian200.exe kopyasının SHA-256 özetleri başlangıçla eşleşti.

## PR #2 • C03 bağımsız doğrulama

`21f767b` sürümünde tarayıcı denetimi yerel yazım sınırı açılmadan yapılıyordu. Eşzamanlı güvenlik uyarısı ve sürüm değişiminde ise sürüm reddi güvenlik duruşundan önce dönüyordu.

Yerel yazım sınırı, köy seçimini ve tarayıcı denetimini seri tutuyor. Simülatörün kısa model kilidinde güvenlik, durdurma, sürüm ve yazım koşulları sırasıyla doğrulanıyor. Acil durdurma tarayıcı doğrulamasının bitmesini beklemiyor. Güvenlik uyarısı hesabı durduruyor ve kesin yazım öncesi ret kalıcı izni kapatıyor.

İki C03 yarış senaryosu ve son doğrulama sırasındaki acil durdurma dâhil 78 hedefli test 48,698 saniyede geçti. Başarısız veya atlanan test yok. D02 makbuz uzlaştırması ve disk ile paylaşımlı bellek SQLite okuma sınırları hedefli koşuda geçti. SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0. Kullanıcı DB’si ve iki EXE kopyasının SHA-256 özetleri başlangıçla eşleşti. Tam regresyon nihai sürüm kabulünde çalıştırılacak.

## PR #2 • Kalan üç P2

`0037b76` temelinde köy seçimi ve güvenlik denetimi yerel yazım sınırına bağlandı. Kesin yazım öncesi ret kalıcı izni kapatıyor, güvenlik kesintisi hesabı durduruyor ve belirsiz işlem yeniden gönderilmiyor. Deneyim arayüzü, eski Başarısız kayıtların eşleşen kalıcı makbuzla uzlaştırılmasını açıyor. Depo işlem sırasında kanıtı yeniden denetliyor.

Analiz ve öğrenme tek SQL anlık görüntüsünü geçici SQLite tablosuna alıyor ve 256 satırla sınırlı gruplar hâlinde tüketiyor. Disk ve paylaşımlı bellekte duraklatılmış okuma sırasında yazım ve önceki görünümün tutarlılığı sınandı. 2.400, 10.000 ve 100.000 deneyimde süreç zirvesi sırasıyla 29,70, 30,08 ve 30,19 MiB oldu. Süreler ve ölçüm yöntemi v2.8.0 sürüm notlarında yer alıyor.

75 hedefli test 61,193 saniyede geçti. Bunlar altı yeniden oluşturulan sınır senaryosunu, önceki inceleme düzeltmelerini ve çevrimdışı Chromium güvenlik testlerini kapsıyor. Tam yerel regresyon 312,393 saniyede 618/618 geçti. Başarısız veya atlanan test yok. SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0. Kullanıcı DB’sinin ve iki Travian200.exe kopyasının SHA-256 özetleri başlangıçla eşleşti.

## PR #2 • Bütünleşik inceleme düzeltmeleri

`3daa3e0` temelinde bilinen yazım öncesi retler kalıcı korumayı atomik olarak bırakıyor. Makbuzlu ve belirsiz yazımlar korunuyor. Kalıcı makbuza aykırı kapanış engelleniyor. Doğrulanmış yeni ağırlıklar ayrı aday olarak bekliyor ve etkin sürüm kullanıcı onayıyla değişiyor.

Gözlem girişleri ve kalıcı kayıt sınırı katalog ve bağlam kurallarını doğruluyor. Sonuç gözlemi güncel ve zamansal olarak sıralı olmalı. Güvenlik kesintisi hesap genelini durduruyor. Karar analizi yazım izni ile yürütme girişimini ayırıyor ve tutarlı SQLite anlık görüntüsünü tüketiciye vermeden önce okumayı kapatıyor.

Tam yerel 612/612 test, buna dahil 19/19 özel OCR, bağımsız 17/17 inceleme ve 12/12 ek kaynak denetimi geçti. Deneyim SQLite şeması 1 olarak korundu. Kullanıcı DB’si ve Travian200.exe SHA-256 özetleri eşleşti.

## v2.8.0 • Öğrenme ve robot entegrasyonu

Başlangıç `22fd0e1`, dal `v2.8.0-learning-integration`. Yerel robotun sonuç makbuzu deneyim ve karar analizine, yeterli yeni deneyim ise bağımsız uzun ufuk sınamasına bağlandı. Aktif sürüm ve geri dönüş aynı oturumda izlenebilir. Çoklu köyde kayıtlı makbuzla yeniden bağlanma ve kanıtsız gönderimi engelleme denetlendi.

Dengeli gelişimin v2.7.0 adayı 24, 72 ve 168 saatte kültür puanı kaybı nedeniyle reddedildi. İki köylü ekonomi, savunma, saldırı ve yerleşim adayları sabit stratejiyle aynı sonuçları verdi. Bu çalışmada etkinleştirilen profil yok. [Sürüm notları](RELEASE_NOTES_v280.md)

Yerel Chromium dâhil 601 regresyon testi ve 12 ek kaynak denetimi geçti. SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0. Kullanıcı DB’si ve Travian200.exe SHA-256 özetleri eşleşti.

## v2.7.0 • Adaptif öğrenme

Başlangıç `e3a0c75`, dal `v2.7.0-adaptive-learning`. Dinamik inşaat sıralaması, doğrulanmış deneyimler ve eğitimden ayrılmış sentetik başlangıçlarla sınanır. Etkinleştirme profil bazında ve kullanıcı denetimindedir.

Sentetik Dengeli gelişim sınamasında karar puanı %22,52 arttı. Üretim artışı karşılığında daha uzun inşaat ve daha düşük KP/gün görüldü. Gerçek kayıtlar için kontrollü karşılaştırma ve uzun vadeli gelişim kanıtı açık. [Sürüm notları](RELEASE_NOTES_v270.md)

593 benzersiz yerel regresyon testi ve 12 ek kaynak denetimi geçti. SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0. Kullanıcı DB’si ve Travian200.exe SHA-256 özetleri eşleşti.

## v2.6.0 • Karar başarı ve hata analizi

Başlangıç `ec145b7`, dal `v2.6.0-decision-analysis`. Beklenen ve doğrulanmış değerler kaynak, süre, kültür, üretim, asker ve rezerv ölçütleriyle karşılaştırılır. Yürütme başarısı ile karar kalitesi, farklı veri alanları ve örneklem büyüklükleri ayrı raporlanır.
Robot Kontrol Merkezi filtrelenmiş istatistikleri ve sentetik inşaat tahminlerini arka planda hesaplar. Analiz sözleşmesi sürüm 1. Eski eksik ölçümlerin tamamlanması, diğer işlem türlerinin karşılaştırmalı simülasyonu, canlı bağlantı ve adaptif strateji açık. [Sürüm notları](RELEASE_NOTES_v260.md)
Son hedefli 7/7, tam yerel 585/585 ve ek kaynak denetimi 12/12. Başarısız veya atlanan test yok. 100.000 sentetik kayıtta analiz ortancası 942,89 ms. DB ve Travian200.exe özetleri eşleşti. SQLite `ok`, yabancı anahtar ihlali 0.

## v2.5.0 • Deneyim veritabanı

Başlangıç `40d7615`, dal `v2.5.0-experience-database`. Yerel robot, otomatik işlem ve çoklu köy akışları ortak deneyim şemasına bağlandı. Gözlem, karar, beklenti ve doğrulanmış makbuz ayrı alanlarda saklanıyor.
Sentetik ve onaylı gerçek kayıt alanları, arka plan sorguları ve kayıtlı makbuzla yeniden başlatma uzlaştırması hazır. Canlı bağlantı, geçmiş günlüklerin otomatik aktarımı ve adaptif strateji açık. [Sürüm notları](RELEASE_NOTES_v250.md)
Son hedefli 16/16, tam yerel 578/578 ve ek kaynak denetimi 12/12. Başarısız veya atlanan test yok. 100.000 sentetik kayıt 5,681 sn; filtreli sorgu ortancası 82,969 ms. DB ve Travian200.exe özetleri eşleşti. SQLite `ok`, yabancı anahtar ihlali 0.

## v2.4.0 • Çoklu köy otomasyonu

Başlangıç `f420538`, dal `v2.4.0-multi-village-automation`. Mevcut hesap stratejisi, yerel gözlem ve sentetik işlem adaptörü korundu.
1, 2, 5 ve 10 köy için dönüşümlü sıra, bağımsız köy saatleri, ortak KP, ortak kahraman, tüccar ve transfer kanıtı; Chromium köy kimliği ve kontrollü devam doğrulandı.
Yerel hesap tablosu köy duraklatma, köy bazlı bekleme nedeni ve genel acil durdurmayı destekler. Canlı bağlantı, saha doğrulaması ve uygulama yeniden açıldıktan sonra uzlaştırma açık. [Sürüm notları](RELEASE_NOTES_v240.md)
Son hedefli 8/8, tam yerel 570/570 ve ek kaynak denetimi 12/12. Başarısız veya atlanan test yok. Bellek içi 10 köyde 32 işlem, yedi ölçümün ortancasında 126,33 ms. DB ve Travian200.exe özetleri eşleşti. SQLite `ok`, yabancı anahtar ihlali 0.

## v2.3.0 • Yerel otomatik işlem

Başlangıç `a8ae6a2` (v2.2.0 geliştirme zinciri), dal `v2.3.0-automatic-actions`.
Öncelik ve bağımlılık kullanan 11 yerel işlem, makbuz doğrulaması, ayrı SQLite geçmişi ve Robot Kontrol Merkezi seçenekleri hazır.
İlk hedefli 28/28, son otomatik işlem 8/8, tam yerel regresyon 562/562 ve ek kaynak denetimi 12/12. Başarısız veya atlanan test yok.
Kullanıcı DB ve Travian200.exe SHA-256 özetleri eşleşti. SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0.
Mevcut Chromium yürütücüsü üç işlemi koruyor. Canlı adaptör, gerçek oyun zamanlaması ve saha doğrulaması açık. [Sürüm notları](RELEASE_NOTES_v230.md)

## v2.2.0 • Yerel veri gözlemi

Başlangıç `9c71f68` (v2.1.0 birleşmesi), geliştirme dalı `v2.2.0-data-observation`.
Bağımsız işçi, 3 yerel kaynak, ortak zaman ve güven modeli, çelişki ve tekrar denetimi, ayrı SQLite geçmişi ve Robot Kontrol Merkezi seçenekleri hazır.
İlk hedefli koşu 38/38, son gözlem koşusu 9/9, tam yerel regresyon 554/554 ve ek kaynak denetimi 12/12. Başarısız veya atlanan yok. v2.1.0'ın dört inceleme regresyonu geçti.
Kullanıcı DB ve Travian200.exe SHA-256 özetleri eşleşti. SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0.
Canlı sunucu adaptörü, saha doğrulaması ve kapsamlı birlik/kahraman/görev OCR okumaları açık. [Sürüm notları](RELEASE_NOTES_v220.md)

## v2.1.0 • PR #1 ikinci inceleme

Acil durdurma sinyali, yazım öncesi son sürüm denetimi ve simülatör yazımı aynı kilitle sıralanıyor. Katalog doğrulaması ve yeni stok hesabı kilit dışında hazırlanıyor. İşlemin son doğrulaması sırasında durdurma öne geçerse stok, kuyruk, makbuz ve günlük kullanım korunuyor. İşlem durumu `İptal edildi` olarak kaydediliyor.

Son kaynakta hedefli 111/111 ve tam yerel 545/545 test geçti. Başarısız veya atlanan test yok. İlk hedefli koşudaki erken çıkış regresyonu giderildi. Kullanıcı DB ve Travian200.exe SHA-256 özetleri eşleşti. SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0.

## v2.1.0 • PR #1 inceleme düzeltmeleri

- P1. Durdurma ve simülatör yazımı aynı kilidi kullanıyor. Son doğrulamadan sonra verilen acil durdurma kaynak, kuyruk ve makbuzu koruyor.
- P2. Sonuç ekranında köy ve işlem kimliği zorunlu. Eksik veya yanlış kanıt `Belirsiz` kaydediliyor ve oturum otomatik yeniden planlama yapmadan duruyor.
- P2. İkinci Köy ve Dinamik Strateji aynı ödül olayından bir `REWARD` adımı üretiyor. Kimlik, koşullar, kaynak ve TP korunuyor.
- P3. Aynı Chromium POST isteği yerel rota işleyicisine yeniden verildiğinde stok, kuyruk ve makbuz ikinci kez değişmiyor.

Hedefli koşu 112/112, tam yerel regresyon 544/544. İki koşuda da başarısız veya atlanan test yok. GitHub'da örneği bulunmayan 19 özel OCR testi yerel örneklerle geçti. Kullanıcı veritabanı ve Travian200.exe SHA-256 özetleri eşleşti. SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0.

## v2.1.0 • 30 Aralık 2026

Başlangıç `d84a38c` (v2.0.0). Kaynak sürümü v2.1.0, geliştirme dalı `v2.1.0-browser-control`.
Çevrim dışı Chromium denetimi, 11 türün işlem sözleşmesi, 3 yerel tarayıcı işlemi ve Robot Kontrol Merkezi durumları hazır.
Tam regresyon 541/541 geçti, 0 atlandı. Yedi yeni kabul testi dahildir. Ek 12/12 kaynak kontrolü ve son bağlantı göstergesi değişikliğinin 51/51 hedefli tekrarı geçti.
İlk ek koşuda tema ortam değişkeni eksikti. Ayarlı tekrar geçti. Kısıtlı ilk Chromium denemesi sonlandırıldı, izinli tekrar geçti.
Kullanıcı veritabanının ve Travian200.exe dosyasının başlangıç ve kapanış SHA-256 özetleri eşleşti. SQLite bütünlüğü ok, yabancı anahtar ihlali 0.
Canlı adaptör, gerçek sunucu saha doğrulaması ve diğer sekiz türün tarayıcı uygulaması açık. [Sürüm notları](RELEASE_NOTES_v210.md)

## v2.0.0-I tamamlandı • 30 Aralık 2026
Kaynak ve nihai çevrimdışı Windows dağıtımı v2.0.0. A–I tamamlandı.
534 standart ve 12 ek kaynak kontrolü. 546 başarılı, 0 başarısız, 0 atlanan. Dört yeni test.
İki temada 12/12 paket kontrolü ve iki EXE başlangıç denemesi geçti. OCR referans kabulü 61/61 × 3.
Travian200.exe 5.607.312 bayt, paket 1.221.182.929 bayt. Kullanıcı veritabanı paket dışında.
Gerçek SQLite bütünlüğü ok, yabancı anahtar ihlali 0. Gerçek DB ve Travian100.exe SHA-256 eşleşti.
10 köy, 168 saat: Roma 11,304 sn, Galya 7,768 sn. 32 sentetik örnek ölçüldü.
RELEASE_NOTES_v200.md ve REGRESSION_v200.md tamamlandı. Gözlem, M15–M17, DPI ve F8 saha maddeleri açık.
Sıradaki aşama v2.1.0 yetki ve etkileşim taslağı. Geliştirme başlatılmadı.

v2.0.0-F • 534 standart ve 12 kaynak kontrolü geçti. Toplam 546 başarılı, 0 başarısız ve 0 atlanan. G için kaynak etiketi v2.0.0 olarak güncellendi.

v2.0.0-H • Sürüm sonrası taslak v2.1.0–v3.0.0 kayıtlı. Geliştirme v2.0.0 kapsamıyla sınırlı.

v2.0.0-E-2 • Roma ve Galya için 32 sentetik koşu tamamlandı. 10 köy, 168 saat ve 954 işlem Roma 11,304 sn, Galya 7,768 sn. SQLite ok, SHA-256 2/2.

v2.0.0-F-1 • Tam unittest keşfi ve 12 ek kaynak kontrolü başlatıldı. Eski ve yeni dağıtımlar ayrı tutulacak.

v2.0.0-E • Dört yeni kahraman ve iki halk eğitimi testi dahil 82 hedefli kontrol geçti. v2.0.0 yalıtılmış regresyon kopyası hazır.

v2.0.0-D • Mevcut robot arayüzüne halk ve geniş eğitim seçimi eklendi. Pencere, tema ve OCR kontrolleri regresyona bırakıldı.

v2.0.0-C • Ekonomi, askerî ve yerleşim motorları ortak saat entegrasyonunda korundu. Dört yeni test geçti.

v2.0.0-B-2 • Roma ve Galya için katalog tabanlı geniş sentetik eğitim listesi bağlandı. Yerel yürütücü maliyet, süre, bina, halk ve yetkiyi yeniden doğruluyor.

v2.0.0-B-1 • Kahraman TP ve seviye eşikleri mevcut yerleşim doğrulamasından ortak hesap saatine bağlandı. Üretim artışı ödül anından itibaren uygulanıyor.

v2.0.0-A • Kaynak v1.5.0 ve eski paket başlangıç özetleri kaydedildi. Yerel x64 Python, PyInstaller ve Chromium bağımlılıkları mevcut.

## v1.5.0-H tamamlandı • 30 Aralık 2026
Kaynak v1.5.0. Windows paketi v1.0.0. A–H tamamlandı.
530 standart ve 12 ek kaynak kontrolü, toplam 542 başarılı, 0 başarısız, 0 atlanan. Beş yeni test.
Tam koşu 231,941 sn, ek kaynak 13,181 sn. Son gözlem, kutlama ve arayüz değişiklikleri 15/15 ilgili tekrar ile doğrulandı.
32 sentetik ölçüm. 10 köy ve 168 saat Roma 12,321 sn, Galya 7,615 sn. Önceki ayrı koşular 17,241 ve 14,043 sn. Yük eşitliği garanti edilmedi. 3.346 ve 3.406 tekrar değerlendirme önbellekten karşılandı. Günlükler build/v150 altında.
SQLite bütünlük sonucu ok ve yabancı anahtar ihlali yok. İki SHA-256 eşleşti.

v2.0.0 için açık işler
- Gerçek Roma ve çoklu eğitim kuyruğu ekran doğrulaması, M15–M17, fiziksel DPI, F8 ve önceki saha maddeleri.
- Görev TP kaydı ve kahraman dağılımı önerisini ortak çizelgede doğrulanmış seviye ilerlemesine bağlama.
- Daha kapsamlı Roma/Galya birlik seçeneklerini yerel robot izinleriyle doğrulama ve kullanıcıya gerçek veri eksiklerini tek ekranda gösterme.
v2.0.0 geliştirmesi başlatılmadı.

v1.5.0-G-2 • Son kaynakta 15 ilgili test geçti. Büyük kutlama için hesap KP/gün doğrulaması, gözlem değişince yeniden başlatma ve karar geçmişi ufuk etiketi doğrulandı. Tam koşu sürüyor.

v1.5.0-G • 17 hedefli test geçti. Beş yeni oturum, ödül, kutlama ve kahraman testi eklendi. Yalıtılmış tam regresyon başlatıldı.

v1.5.0-F • Robot kontrolü ve hesap stratejisi ortak oturum, ilerleme, karar geçmişi ve duraklatma kontrollerine bağlandı.

v1.5.0-E • Görev kimliği, kapasite, rezerv ve profil değişimi olay sınırında denetleniyor.

v1.5.0-D • Görev ödülü ve doğrulanmış kutlama ortak stok ve KP çizelgesine bağlandı. Kahraman yalnız öneri olarak sunuluyor.

v1.5.0-C • Ortak hesap oturumu yeni hedefi olay sınırında değerlendiriyor. Duraklat, devam et, durdur ve sınırlı karar geçmişi eklendi.

v1.5.0-B • Karar kayıtları, ortak olay denetleme noktası ve katalog temelli kahraman dağılımı önerisi eklendi.

v1.5.0-A • v1.4.0 ve başlangıç SHA-256 özetleri doğrulandı. Ortak hesap olay çizelgesi temel alındı.

## v1.4.0-G tamamlandı • 30 Aralık 2026
Kaynak v1.4.0. Windows paketi v1.0.0. A–G tamamlandı.
525 standart ve 12 ek kaynak kontrolü, toplam 537 başarılı, 0 başarısız ve 0 atlanan. Sekiz yeni test.
Tam koşu 211,041 sn, ek kaynak 11,915 sn. Son arayüz ve rezerv bağlantısı 9/9 hedefli tekrar ile sınandı. Chromium ve Playwright dahil.
Dört ufuk 1/2/5/10 köyde iki halkla ölçüldü. Son 10 köylü 168 saat ölçümü Roma 7,061 sn, Galya 4,623 sn.
SQLite bütünlük sonucu ok, yabancı anahtar ihlali yok. Gerçek SQLite ve EXE SHA-256 2/2 eşleşti.
Onaylı çoklu köy tahmini ortak stok anı ve eksiksiz ekonomi bileşenleri gerektirir. Ekran eğitim aktarımı tek doğrulanmış sıra ile sınırlı.
Gerçek Roma ekranı, M15–M17, fiziksel DPI, F8 ve önceki saha maddeleri açık. Sıradaki aşama v1.5.0, başlatılmadı.

v1.4.0-F-2 • Son ekran değişiklikleri için 9 ilgili kontrol geçti. Keşif 525 standart test. Ortak saat ve transfer günlükleri yalıtılmış kopyada sınanıyor.

v1.4.0-F • 67 geniş hedefli kontrol, 26 ilgili tekrar ve son 8 yeni kabul testi geçti. 1/2/5/10 köy ve dört ufuk ölçüldü. Tam regresyon başlatıldı.

v1.4.0-E • Hesap ekranına dört ufuk, hedef, kronoloji, transfer karşılaştırması ve gözlem değişiminde yeniden hesaplama eklendi. Mevcut yerel robot ekranı korundu.

v1.4.0-D • Ortak saat, ayrı köy stokları, Roma çift inşaat sırası, eğitim ve ortak altın hesabı bağlandı. Yerleşim ve transferli/transfer dışı karşılaştırma eklendi.

v1.4.0-C • Transfer optimizasyonu stok, teslimat, rezerv ve meşgul tüccar denetimlerini yeniden kullanıyor. Etkin hız ile doğrulanmış koordinattan süre hesaplandı.

v1.4.0-B • Roma birlik özeti ve başkent, hammadde, destek rolleri eklendi. Kayıtlı rol ayrı korundu.

v1.4.0-A • v1.3.0 temeli ve başlangıç SHA-256 özetleri kaydedildi. Mevcut rol, transfer ve olay motorları seçildi.

### v1.4.0 • Yerel hesap performansı

Ölçüm birimi milisaniye. Standart 3× sentetik örnek ve sıfır altın. Son koşu regresyonla aynı makinede çalıştı.

| Halk | Köy | 6 sa | 24 sa | 72 sa | 168 sa |
|---|---:|---:|---:|---:|---:|
| Roma | 1 | 58 | 201 | 388 | 659 |
| Roma | 2 | 122 | 407 | 886 | 1573 |
| Roma | 5 | 304 | 873 | 1798 | 3520 |
| Roma | 10 | 482 | 1732 | 4235 | 7061 |
| Galya | 1 | 51 | 162 | 249 | 428 |
| Galya | 2 | 82 | 299 | 615 | 1107 |
| Galya | 5 | 243 | 820 | 1613 | 2208 |
| Galya | 10 | 447 | 1225 | 2887 | 4623 |

## v1.3.0-C tamamlandı • 30 Aralık 2026
Kaynak v1.3.0. Mevcut Windows paketi v1.0.0.
B2 dört ufukta sekiz hedef, tekli ve karma planlar, ortak ekonomi ve asker stoku ile yerel karar entegrasyonu tamamlandı.
C tam koşu 517/517 standart ve 12/12 ek kaynak kontrolü. 529 başarılı, 0 başarısız, 0 atlanan. B2 dört yeni test, v1.2.0 sonrası toplam 11 yeni test.
Tam koşu 214,552 sn ve 12,214 sn. Son arayüz ve zamanlayıcı düzeltmeleri 58/58 hedefli tekrar ve kapanış denemesiyle doğrulandı. Çevrimdışı Chromium ve Playwright dahil.
Yerel örnekte dört ufuk Roma 804 ms, Galya 974 ms. Ölçüm ve günlükler build/v130 altında.
Gerçek SQLite bütünlük sonucu ok ve yabancı anahtar ihlali yok. İki SHA-256 eşleşti.
Gerçek Roma ekranı, M15–M17, fiziksel DPI, F8 hizalaması ve önceki saha maddeleri açık. Onaylı ekran aktarımı tek eğitim binasını destekler.
Sıradaki aşama v1.4.0. Başlatılmadı.

v1.3.0-C-2 • İlk koşuda pencere kapanışı sonrası Tk zamanlayıcısı uyarısı görüldü. Ordu sekmesi zamanlayıcısını kapanışta temizliyor. Son kaynakta 58 ilgili test ve kapanış denemesi geçti.

v1.3.0-C-1 • Tam koşu sürüyor. Son sentetik formda eğitim önkoşulları tamamlandı. Roma arayüz denemesi ve 57 ilgili tekrar geçti. Dört ufuk 804/974 ms.

v1.3.0-B2-3 • 91 hedefli test geçti. Dört yeni test Roma ve Galya karma sıraları, ortak rezerv, ödenmiş kuyruk ve yerel robotu kapsıyor. C tam regresyonuna geçildi.

v1.3.0-B2-2 • Dört ufuk arayüzü, ortak stok, doğrulanmış ön koşullar ve dinamik, hesap, robot hedef entegrasyonu eklendi.

v1.3.0-B2-1 • Mevcut kampanya motoruna sekiz hedef, dört ufuk ve tekli/karma karşılaştırma bağlandı.

## v1.3.0-B1 tamamlandı • 30 Aralık 2026
Kaynak v1.2.0. Windows paketi v1.0.0.
Roma onaylı birlik sayısı ve tek eğitim binasının doğrulanmış kuyruğu Dört üretim ufku hesabına bağlandı. Ödenmiş maliyet tekrar düşülmüyor.
Son kaynakta 49 hedefli test geçti. 3 yeni B1 testi, 0 başarısız ve 0 atlanan. Roma aktarım kanıtı sentetik.
Gerçek panel SQLite bütünlük sonucu ok. Başlangıç ve kapanış SHA-256 değerleri iki dosyada da eşleşti.
Açık saha işi: gerçek Roma birlik ve eğitim ekranlarıyla doğrulama. Çoklu eğitim binası bu aşamada kapsam dışı.
Sıradaki aşama v1.3.0-B2. Başlatılmadı.

v1.3.0-B1-3 • Önceki oturumda 49 hedefli kontrol geçti. Kapanışta gözlem anından önceki kesirli süre ve hesap sırasında dolan sayaç koruması eklendi.

v1.3.0-B1-2 • Roma onaylı profil, birliğin mevcut adedi ve aynı eğitim binasının kuyruğu dört ufuk ekranına bağlandı. İlk 30 hedefli kontrol geçti.

v1.3.0-B1-1 • Başlangıç özetleri kaydedildi. Roma katalog adları, halk ve kuyruk doğrulaması ortak gözlem yoluna bağlandı.

## v1.3.0-A temel askerî strateji tamamlandı • 29 Aralık 2026
Kaynak v1.2.0, Windows paketi v1.0.0. 81 hedefli kontrol geçti. Dört yeni test, 0 başarısız ve 0 atlanan.
Roma ve Galya katalog maliyetleri, kapasite, tahıl, maliyet başına güç, kaynak darboğazı ve ödenmiş kuyruklu 6/24/72/168 saat planları eklendi.
Galya mevcut form ve onaylı gözlem akışı. Roma panelde sentetik model ile temel üretim. Mevcut veritabanı ve EXE SHA-256 özetleri eşleşti.
Sıradaki aşama v1.3.0-B. Roma onaylı birlik ve kuyruk aktarımı ile çok birlikli hedef optimizasyonu açık.

v1.3.0-A-2 • Stok darboğazı, kuyruk etkisi ve dört temel üretim ufku mevcut kampanya motoruna bağlandı.

v1.3.0-A-1 • Başlangıç özetleri alındı. Roma katalog maliyetleri ve saatlik kapasite mevcut askerî hesaplara bağlandı.

## v1.2.0 kapanışı • 29 Aralık 2026
Kaynak sürümü v1.2.0. Windows dağıtımı v1.0.0. Ekonomi geliştirmesi tamamlandı.
Tam koşu 505/506 standart, 12/12 ek kaynak ve 0 atlama. 172,349 ve 11,020 sn.
Kaynak etiketi uyumluluk düzeltmesinden sonra 118/118 hedefli tekrar. Son durumda 518 farklı test başarılı, 0 açık hata, 0 atlanan. Beş yeni test.
Tam keşif düzeltmeden önce bir kez yapıldı. Son kaynakta etkilenen testler tekrarlandı. Yerel Chromium ve Playwright tam koşuya dahildi.
SQLite bütünlük sonucu ok, yabancı anahtar ihlali yok. Veritabanı ve EXE SHA-256 değerleri eşleşti.
Günlükler ve performans ölçümü build/v120 altında. Saha doğrulamaları ve Roma çoklu ekran kuyruğu açık.
v1.3.0 geliştirmesine geçiş uygun. Yeni geliştirme başlatılmadı.

v1.2.0-D • İlk tam koşuda eski Test kaynak etiketi için uyumluluk hatası görüldü. Mevcut kaynak doğrulaması kullanıldı. Geri dönüş hesabı bekleme planına bağlandı. Son kodda ilgili 118 kontrol geçti.

v1.2.0-C • Hedefli 74 kontrol geçti. Sırada tam regresyon ve ölçüm.

v1.2.0-B • Dört ufuk, kaynak ve risk tabloları, değişiklikte yenileme ve yerel Action entegrasyonu eklendi. Sırada hedefli testler.

v1.2.0-A • Başlangıç özetleri, olay motoru ve ışın araması tamam. Sırada entegrasyon ve güvenlik.

### v1.2.0 ekonomi performansı

Sentetik örnek, sıfır altın, 6/24/72/168 saat. Her ufuk en fazla dört yeni yatırım içerir. Yerel tek ölçümde Galya ufukları 183/178/183/176 ms ve toplam 1.344 deneme. Roma ufukları 179/179/180/192 ms ve toplam 1.076 deneme. Ham satırlar build/v120/performance.txt dosyasında.

## v1.1.0-K tamamlandı • 29 Aralık 2026
Kaynak sürümü v1.1.0. Windows dağıtımı v1.0.0. A–K tamamlandı.
501 standart (13 yeni) ve 12 ek kontrol geçti. 0 başarısız, 0 atlanan.
Tam koşu 170,048 sn ve ek koşu 11,808 sn. Son sürüm etiketleri ve menüler 2/2.
Çevrimdışı Chromium ve Playwright dahil. Kayıtlar build/v110 altında.
Gerçek SQLite bütünlüğü temiz, yabancı anahtar ihlali yok. İki SHA-256 korundu.
En iyi bulunan geçerli planlar raporlanır. Kesin optimum ve saha süreleri doğrulanmadı.
Seviye 0 üretimi girdi gerektirir. M15–M17 ve önceki saha maddeleri açık.
Sıradaki aşama v1.2.0 için planlama. Geliştirme başlatılmadı. Yeni dağıtım yapılmadı.

v1.1.0-J • Arka plan araması, iki halk tablosu, ilerleme ve iptal entegre edildi. 3/3 ve iki halk Tk denemesi geçti. Sırada K.

v1.1.0-I • Eşdeğer girdilerle iki halkın kuruluşu, KP çizelgesi ve süre raporu sınandı. Sırada J.

v1.1.0-H • Altınsız ve bütçeli planlar, seçici bitirme, süre/altın ve baskın olmayan sonuçlar eklendi. 2/2, iptal ve bakiye kontrolü geçti. Sırada I.

v1.1.0-G • Bütçeli ışın araması, aday önbelleği, iptal ve darboğaz sıralaması çalıştı. İki yeni hesap ve eski örnek tamamlandı. Sırada H.

v1.1.0-F • KP ve üçüncü göçmen zamanı, eşik farkı, hareket ve kaynak bekleme kaydı eklendi. Kutlama ve iki halk 3/3. Sırada G.

v1.1.0-E • En erken teslim ve yeni puanları üretime ayırma seçeneği eklendi. Ödül, kahraman ve form 3/3. Sırada F.

v1.1.0-D • Sentetik yeni hesap, otomatik depo ve ambar zinciri çalıştı. Paralel sıra ve saray 2/2. Sırada E.

v1.1.0-C • Bağımsız konumlar ve ilk seviye etkileri eklendi. 3/3/3/9 denemesinde yalnız #2 yükseldi. Sırada D.

v1.1.0-B • Standart Legends 3× KB-0.5.0 kuralları korunuyor. Seviye sıfır üretimi için açık girdi gerekli. Sırada C.

v1.1.0-A • v1.0.3 temelinde tür başına tek seviye ve kısa sabit aday listesi saptandı. Özetler kaydedildi. Sırada B.

### v1.1.0 örnek performans • Yerel, sentetik

120 aday üst sınırı, boş kuyruk, yol 00:02:00, sıfır altın. Zamanlar saat:dakika:saniye biçiminde başlangıçtan varışa kadar geçen süredir. Hesaplama süreleri tek yerel ölçümdür.

| Senaryo | Halk | v1.0.3 | Gelişmiş | Kazanç | Deneme | Hesaplama |
|---|---|---|---|---|---:|---:|
| Mevcut | Roma | 155:00:15 | 134:07:02 | 20:53:13 | 116 | 146 ms |
| Mevcut | Galya | 148:43:26 | 130:54:11 | 17:49:15 | 115 | 144 ms |
| Yeni | Roma | Destek yok | 178:09:50 | — | 120 | 431 ms |
| Yeni | Galya | Destek yok | 170:46:15 | — | 120 | 2.169 ms |

Eski motor mevcut örnekte 8 geçerli adayı yaklaşık 4–5 ms içinde değerlendirdi. Sonuçlar v1.0.3 kaynak kopyasında doğrulandı. Mevcut örnek test_expansion.existing, başlangıç örneği expansion.start_example ile üretildi. Mevcut köyde 1.800’er stok, 6.300’er kapasite, net 210/170/160/180, 340 KP, günlük 95 KP, merkez ve köşk 5 kullanıldı. İki altın bütçeli ek koşuda iki halk için de zaman kazancı sıfırdı. Eşitlikte altınsız sonuç seçildi. Yeni hesap için eski motor geçerli plan üretemedi. Bu nedenle süre farkı hesaplanmadı.

## v1.0.3-K tamamlandı • 29 Aralık 2026
Kaynak sürümü v1.0.3. Windows x64 dağıtımı v1.0.0 olarak korundu.
A–K kapandı. 488 standart ve 12 ek kontrol geçti. 0 başarısız, 0 atlanan.
OCR özgün, %125 ve kontrast 61/61. SQLite bütünlüğü ve iki SHA-256 korundu.
Manuel kayıt seçimi ve önizleme yüksekliği P2 düzeltmeleri doğrulandı.
Açık P0/P1 yazılım engeli yok. Saha maddeleri ve iki saniye hedefi açık.
Sıradaki görev v1.1.0 gelişmiş ikinci köy optimizasyonu. Başlatılmadı.
RELEASE_NOTES_v103.md • UI_VALIDATION_v103.md • REGRESSION_v103.md

### Aşama kayıtları

v1.0.3-J • 2 tema × 5 boyut × 3 Tk ölçeği × 18 sayfa geçti. 12/12 yeni test geçti. Fiziksel DPI açık. Sırada K.

v1.0.3-I • Dokuz yapılandırılmış girdi için form düzenleyici eklendi. Örnek birebir aktarım ve 41/41 geçti. Sırada J.

v1.0.3-H • Sığdırma, özgün koordinat, süre ve durum etiketleri. 800×540 %150 yükseklik P2 giderildi, iki pencere testi geçti. F8 saha açık. Sırada I.

v1.0.3-G • Süre seçici, ilerleme, üretim ve son 50 işlem tablosu. Bellek oturumu ve 2/2 durdurma testi geçti. Sırada H.

v1.0.3-F • Birlikler ve yerel eğitim planları ayrı tablolar. Ordu 46/46. Gerçek eğitim kanıtı açık. Sırada G.

v1.0.3-E • Bina, ekonomi, ikinci köy, dinamik ve hesap tabloları eklendi. Örnek 8 adım, dinamik öneri ve 2 köy kontrolü geçti. Sırada F.

v1.0.3-D • Ortak seçim, ayrı form kimliği ve konum tablosu eklendi. Gezinme ve ölçek testi geçti. Farklı gerçek yerleşimler açık. Sırada E.

v1.0.3-C • Dört kaynak kartı, kapasite, süre ve uyarılar diskte. 3 sınır denetimi ve panel testi geçti. Sırada D.

v1.0.3-B • Profil, KP, stok, kuyruk ve kaynak ayrımı eklendi. Kart ve bellek 2/2. Sırada C. Eksik gözlemler gizli.

v1.0.3-A • Kaynak v1.0.2 korunuyor. Yedek ve özetler alındı. Ortak tablo, odak ve tema stilleri diskte. Tema 2/2. Sırada B, saha açık.

## v1.0.2-D2 • 29 Aralık 2026

**v1.0.2 kapandı.** 28 modülde 476 standart test keşfedildi. İlk koşuda 473 başarılı, 3 başarısız, 0 atlanan. P2 düzeltmesiyle yalnız kimlik içeren üretim ekranı ile doğrulanamayan harita ayrıldı. 18/18 hedefli test geçti. Son tam koşu 476/476, ek kaynak kontrolleri 12/12 başarılı. Toplam 488 benzersiz test, 0 başarısız, 0 atlanan. Sürüm etiketleri iki temada 12/12 tekrar geçti.

Kaynak v1.0.2, Windows dağıtımı v1.0.0. Gerçek SQLite ve EXE özetleri korundu. SQLite bütünlüğü temiz. [OCR ölçümleri](OCR_VALIDATION_v102.md) • [Tam regresyon](REGRESSION_v102.md) • [Sürüm notları](RELEASE_NOTES_v102.md). Saha kanıtları ve iki saniye hedefi açık. Sırada v1.0.3 profesyonel kullanıcı arayüzü var. Geliştirme başlatılmadı.

## v1.0.2-D1 • 29 Aralık 2026

58/58 hedefli test, ek 4/4 kimlik ve geometri kontrolü geçti. İlk önbellek ölçümünde ters renk işaretli dikdörtgenin yüksekliği diziye dönüşüyordu. P2 giderildi, ilgili 2/2 test geçti. Aynı gözlemin birebir tekrarları yerel dosya özetiyle atlanıyor. 15/15 ölçüm 61/61. Özgün, %125 ve kontrast medyanı 2505, 2942, 2534 ms. İki saniye hedefi açık. Sırada D2 tam regresyonu.

## v1.0.2-C2 • 29 Aralık 2026

%75 küçük rozetlerde ikinci okuma ile 16 → 18 doğru alan, toplam 37/61. Merkezde özel yuva ve hizalama denetimi eklendi. İlk denemede kırpma dizisi hatası düzeltildi. İlk test koşusu 17/18, haritasız simge kitaplığı engeli P2 giderildi. Son koşu 18/18. Farklı gerçek yerleşimler ve etiketsiz bina türleri açık. Sırada D1.

## v1.0.2-C1 • 29 Aralık 2026

22/22 test geçti. Kart genişliği ve konumu doğrulanıyor. Eksik yerleşim uyarısı, küçük başlıkta çoklu kırpma ve büyük dosyada küçültülmüş genel okuma uygulandı. İlk denemede %75 ve %175 yanlış kart, %150 tek ad adayı sorunları giderildi. Altı yapay ölçekte sırasıyla 35, 61, 61, 55, 60, 57 doğru ve sıfır yanlış alan. Fiziksel DPI kapsam dışı. Sırada C2.

## v1.0.2-B2 • 29 Aralık 2026

178 dosyalık kaynak yedeği backup_v102_20261229_025933 altında doğrulandı. D2 başlangıç özetleri v1.0.1 kapanışıyla aynı, SQLite temiz. Kimlikte dokuz noktadan satır denetimi, aynı satırın özgün piksellerinden ek okumalar ve gözlem zamanı koruması uygulandı. 27/27 hedefli test geçti. %125 kimlik 10/10, toplam 53 → 61/61. Özgün ve kontrast 61/61. Diğer ölçekler için C1 sırada.

## v1.0.2-B1 • 29 Aralık 2026

**B1 yerel referansta tamamlandı.** 85 mevcut ve 4 yeni hedefli test geçti (89/89, 0 başarısız, 0 atlanan). Geçersiz depo ve sayaç, çelişen adaylar ve yanlış satır reddedildi. A01–A08, D1 ek P2, dönemsel okuma ve kuyruk planı testleri geçti. Ek sayaç adayının rakamları aynı satırdaki ilk okumayla da eşleşmeli. Kimlik doğrulaması korunuyor.

| Görüntü | Önce → sonra (doğru/yanlış/eksik/belirsiz) | Source.read ms | ocr_ms |
|---|---|---:|---:|
| Özgün | 61/0/0/0 → 61/0/0/0 | 2390 → 2680 | 255 → 269 |
| %125 | 50/0/2/9 → 53/0/2/6 | 2586 → 3032 | 383 → 430 |
| Kontrast | 61/0/0/0 → 61/0/0/0 | 2304 → 2568 | 259 → 262 |

Tekil ölçümler performans genellemesi sağlamaz. OCR sayacı bölgesel Read-Sheet tanıma çağrılarını da içerir. %125 oyuncu ve köy alanlarında 2 eksik, 6 belirsiz kaldı. Fiziksel DPI, gerçek F8 ve sunucu gözlemleri açık. Kaynak v1.0.1, paket v1.0.0. Gerçek panel.sqlite3 ve Travian100.exe başlangıç ve bitiş SHA-256 değerleri D2 ile aynı. OCR_PREP_v102.md korundu. B2 başlatılmadı.

Depo bölgesi (994,157,60,26) ve sayaçlar (1156,652/673,43,20) doğrulandı. Normalleştirilmiş kırpmayı yatayda 2 ve 4 piksel genişletmek yeterli olmadı. %125 kaynak piksellerinden aynı depo bölgesi 3× ve 4× okumada 66.400 verdi. Ambar 135.100 kaldı.

Sayaçlarda kaynak piksel ve bölgesel kontrastla Tahıl Deposu 19 için 00:57:09, 20 için 04:04:49 okundu. İlk sayaçta yalnız 4×, ikincide 3× ve 4× geçerli. İlk ölçüm 53/61, yanlış 0. Satır ve çelişki kontrolleri geçti.

Başlangıçta %125 depo adayları `66.4m` ve `66.4w` idi. Birinci sayaç `05709`, ikinci sayaç boşluklu veya bitişik `40449` verdi. İki satırın hedefleri 19 ve 20 olarak korundu.

## v1.0.1-D2 tam regresyon • 29 Aralık 2026

- Kaynak ve referansların 176 dosyalık yedeği `backup_v101_D2_20261229_023925` altında doğrulandı. Gerçek veritabanı ve EXE için başlangıç SHA-256 değerleri alındı. Salt okunur SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0.
- Yalıtılmış kopyada 465 benzersiz test keşfedildi. Kısıtlı ortamda yerel olay döngüsü zaman aşımına uğradığı için çevrimdışı tarayıcılar etkin tutularak normal Windows izinleriyle çalıştırma başlatıldı.
- Sentetik köy geçici SQLite dosyasına kaydedildi. Yeniden açılan kayıt örnekle eşleşti. Bütünlük sonucu `ok`, yabancı anahtar ihlali 0. D2 kapsamı [regresyon raporunda](REGRESSION_v101.md) gruplandırıldı.
- İlk tam koşuda 465/465 geçti. Çevrimdışı Chromium ve Playwright dahil tüm kimlikler keşifle eşleşti. Kaynak üzerinden 12/12 ek paket kontrolü geçti. Toplam 477 benzersiz test, 0 başarısız, 0 atlanan. A01–A08 ve D1 ek P2 yerel kapsamda doğrulandı. Yeni hata veya bilinen açık P0/P1 yazılım engeli yok. Gerçek SQLite bütünlüğü ve iki dosyanın SHA-256 değerleri korundu. Kaynak sürümünü yükseltme koşulları sağlandı.
- Kaynak sürümü v1.0.1 oldu. Sürüm kontrolündeki kesin beklentiler güncellendi. Başlık, sol menü, hesap ekranı ve panel kontrolleri açık ve koyu temada 6/6 geçti. Bu 12 tekrar toplamın dışında. Windows dağıtımı v1.0.0 olarak korundu.
- **D2 kapandı.** [Sürüm notlarında](RELEASE_NOTES_v101.md) M15–M17, DPI, F8, üst form kaybı, kuyruk kanıtları, OCR ve veri kaynağı sınırları açık tutuldu. Gerçek veritabanı ile EXE başlangıç ve bitiş özetleri [raporda](REGRESSION_v101.md). Sıradaki aşama v1.0.2 gelişmiş OCR ve görüntü tanıma. Ön hazırlık korundu, kodlama başlamadı.

## v1.0.2 OCR ön hazırlığı • 29 Aralık 2026

Yerel referans kapsamı ve eksik ekran örnekleri belgelendi. Mevcut hammadde referansında özgün ve kontrast varyantı 61/61, %125 varyantı 50/61 doğru okundu. Ölçekli örnekte 2 eksik, 9 belirsiz ve 0 yanlış sonuç vardı. 11 alanın dökümü, ölçülen gecikmeler ve iyileştirme seçenekleri [OCR ön hazırlık raporunda](OCR_PREP_v102.md).

Ön hazırlık rapor ve proje kayıtlarıyla sınırlıydı. Bu çalışma sırasında kaynak sürümü v1.0.0 idi. D2 sonucu üst bölümde kayıtlı.

## v1.0.1-D1 • 29 Aralık 2026 • Bütünleşik doğrulama

A01–A08 yerel kapsamda birlikte doğrulandı. Windows yakalama yardımcısı yerel test penceresiyle sınandı. Yerel referanslar OCR, taslak, kaynak ve kimlik onayı, geçici SQLite ve inşaat planına kadar kullanıldı. Yerel eğitim simülasyonu sentetik veriyle sınandı. Eski, kaynak veya kimliği belirsiz ve zaman uyumsuz girdilerin ilgili yazma veya hesaplama adımında durduğu doğrulandı.

P2 düzeltildi. Aktif inşaatın hedefi farklı bir bina veya onaysız süreyle birleştirilebiliyordu. Kayıt artık bina ve hedefi aynı OCR satırına bağlıyor. Açıkça elle onaylanan süre düzeltmesi korunuyor. Yeni test hem yanlış binanın hem de onaysız sürenin reddedildiğini ve önceki kaydın korunduğunu doğruluyor. İlk birleşik koşuda bitiş satırının inşaat adı sayılması nedeniyle 1 hata çıktı. Ayrıştırma düzeltildikten sonra son koşuda 90 başarılı, 0 başarısız, 0 atlanan test vardı. 89 test mevcut, 1 test yeni. C2 kaydı 147 başarılı, 0 başarısız, 0 atlanan, 24 yeni ve 123 mevcut test.

Her iki başlangıç ve bitiş SHA-256 değeri eşit. Uygulama v1.0.0.

- `panel.sqlite3` • `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9`
- `Travian100.exe` • `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1`

D2 tam regresyonuna geçiş için D1 kapsamındaki kontroller tamamlandı. M15–M17, fiziksel Windows DPI, gerçek F8 hizası, aralıklı üst form kaybı ve gerçek kuyruk ekranı kanıtları açık. Çalışma yaklaşık 2 dakika sürdü.

## v1.0.1-C2 • 29 Aralık 2026 • Kuyruk güvenliği

A06 bağlantısı uygulandı. 10 yeni ve 2 mevcut ilk hedefli test geçti. Eğitim bitişi tek başına motor girdisi değil. Kışla, ahır veya atölyede tek Galya sırası için sayaç türü, birlik, adet, sonraki birim, aralık ve toplam kullanıcı tarafından doğrulanıyor. İlk birim sonunda yeni gözlem gerekiyor. Ordu ve yerleşim ödenmiş kuyruğu kullanıyor. Desteklenmeyen aktif eğitimde ekonomi, bina ve robot kopyası duruyor. M15 açık. Kapanış birleşik koşuya bağlı.

A07 uygulandı. Bölgesel boşluk için iki açık metin okuması ve aktif satır bulunmaması aranıyor. Etiketli boş kuyruk ayrıca destekleniyor. Kısmi ve okunamayan gözlemler önceki işi silmiyor. Eski merkez görüntüsünde yalnız eski kuyruk atlanıyor. İlk sınamada başlık ayrıştırması, eksik alanın kayıt sözlüğünde aranması ve eski kareden bağımsız bina bilgilerinin reddi düzeltildi. 19 yeni test ve iki kare testi geçti. Kapanış birleşik doğrulamayı bekliyor.

A06 ve A07 mevcut yerel kapsamda kapatıldı. Son hedefli koşu 147/147 başarılı (123 mevcut, 24 yeni, 0 başarısız, 0 atlanan). 18 senaryo başlığı çevrimdışı sınandı. Geçici SQLite, sentetik kuyruklar ve yerel OCR referansları kullanıldı. Kaynak sınıfı, kimlik, sürüm, tazelik, ortak stok anı, ödenmiş işlerin maliyeti ve Roma paralel inşaat kontrolleri korundu. Önceki denemelerdeki hatalar yukarıda kayıtlı.

Köy anahtarı altında queues alanı bina, birlik, adet, ilk kalan ve aralık taşır. training_end sayaç türü, toplam ve tahmini bitişi saklar. Alanın zamanı, kare kimliği, kaynağı ve onay durumu korunur. Tek doğrulanmış Galya eğitim sırası desteklenir. Yerleşime aktarım motorun 500 adım sınırıyla sınırlı. Aynı anda farklı binalardan eğitim dizileri birleştirilmez. Göçmen durumu ayrıca doğrulanır. Gerçek birim/toplam sayaç ekranı (M15) ve açık bölgesel boş inşaat göstergesi için gerçek ekran kanıtı bekleniyor. Etiketli testler saha doğrulaması sayılmadı. M16–M17, fiziksel DPI, gerçek F8 hizası ve aralıklı üst form kaybı açık.

Süre yaklaşık 8 dakika 30 saniye. Sürüm v1.0.0. Başlangıç ve bitiş SHA-256 eşit.
- panel.sqlite3 `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9`
- Travian100.exe `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1`

D aşaması başlatılmadı.

## v1.0.1-C1 • 29 Aralık 2026 • Gözlem zamanları

A05 incelemesi tamamlandı. Gerçek stok hareketlerinin kesintisiz dökümü yok. Ortak referans stok karesi olacak. Alan süreleri hesap isteği anında denetlenecek. B1 ve B2 korumaları ile v1.0.0 dağıtımı korunuyor.

Ortak stok zamanı denetimi bina, ekonomi, ordu, yerel robot kopyası, ikinci köy, dinamik plan ve hesap özeti yollarına bağlandı. Daha önce farklı anlardan stok kullanan sayaç testi önce uyumsuzluğu reddediyor, sonra eşzamanlı stokla aynı sayaç beklentilerini sınıyor. A05 testler sonuçlanana kadar açık.

A05 hedefli sınamalarında farklı zamanlı stok, üretim ve sayaç örnekleri ayrıldı. Birden çok uyumsuzlukta stok ve net üretim önce raporlanıyor. Hesap önerisinde stok anı ve o andan hesaplanan plan korunuyor, kalan süre ayrıca gösteriliyor. 17 yeni test ve hesap geri sayımı testi geçti. Kapanış için birleşik koşu bekleniyor.

A05 hedefli kapsamda kapatıldı. Son birleşik koşuda 89 mevcut ve 17 yeni test geçti (106/106, 0 başarısız, 0 atlanan). İlk denemelerde üç farklı zamanlı sayaç/plan girdisi, çoklu hata mesajının sırası ve hesap geri sayımı beklentisi uyuşmadı. Güvenlik koşulları gevşetilmeden düzeltildi. Gerçek köyde stok ile net üretim aynı anda doğrulanmalı. Önceki statik gözlem ve sürmekte olan kuyruklar kendi zaman ve tazelik koşullarında kullanılır. Gerçek stok ileri taşınmaz. Farklı stok saatli köyler ayrı satırlarda kalır, ortak toplam ve transfer engellenir. Kayıt dışı olaylar tespit edilemez. Zaman uyumsuzluğunda yeniden gözlem gerekir.

Yaklaşık 8 dakika 15 saniye. Testler çevrimdışı ve geçici verilerle yapıldı. Uygulama v1.0.0. Başlangıç ve bitiş SHA-256 değerleri eşit.

- panel.sqlite3 `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9`
- Travian100.exe `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1`

A06, A07, M15–M17, fiziksel Windows DPI, gerçek F8 hizası ve aralıklı üst form kaybı açık. Diğer saha sınırlamaları korunuyor. C2 başlatılmadı.

## v1.0.1-B2 • 29 Aralık 2026 • Plan ve gözlem güncelliği

A03 uygulandı. Hesap başında seçili köy, sürüm, alan süreleri ve kuyruklar tekrar denetleniyor. Geçersiz kopyada eski sonuç temizleniyor ve “Onaylı köyden al” ile yenileme belirtiliyor. Manuel düzenleme ve sentetik kaynak ayrılıyor.

A04 uygulandı. Yerel dosya ve dizi seçiminde saat dilimli gözlem zamanı açıkça isteniyor. Dosya değişikliği ve içe aktarma ayrı kaydediliyor. Tekrarda doğrulanan zaman korunuyor. Bilinmeyen zaman çevrimdışı OCR incelemesiyle sınırlı. Eski kayıtlara tarih atanmadı.

B2 son hedefli koşusu 62/62 geçti (43 mevcut, 19 yeni, 0 başarısız, 0 atlanan). İstenen 14 senaryo geçici SQLite ve çevrimdışı örneklerle kontrol edildi. İlk koşuda gelecek zaman hatası kaynak çelişkisini gölgelemişti. B1 denetim önceliği korundu. Yeni inşaat testinde yapı verisi mevcut merkez okuma yolundan aktarılarak test kurulum hatası giderildi. Süre yaklaşık 5 dakika 20 saniye.

Yerel gözlem saatinin doğruluğu kullanıcının beyanına bağlı. Önceki kayıtların tarihleri geriye dönük doğrulanmadı. Sürüm v1.0.0. Başlangıç ve bitiş SHA-256 eşit.

- panel.sqlite3 `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9`
- Travian100.exe `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1`

## v1.0.1-B1 • 29 Aralık 2026 • Kaynak ve kimlik güvenliği

A01 uygulandı. Bilinen sentetik dosyaların SHA-256 özetleri konumdan bağımsız denetleniyor. Dizi ve tekrar test sınıfında. Diğer dosyalarda gerçek kaynak için ayrı onay gerekiyor. Uygulama v1.0.0.

A02 uygulandı. Bölgesel kanıt olmayan gerçek karelerde ayrıca kimlik onayı isteniyor. Etiket veya seçili köy çelişkileri onayla aşılamıyor. SQLite yazmadan önce aynı denetimi yapıyor.

A08 uygulandı. Mevcut temalı taslakta profil, OCR kimliği, seçili satır, kaynak, doğrulama durumu, eksikler ve çelişkiler ayrıldı. Elle düzeltme kaynak sınıfını koruyor ve kimlik değişikliğini reddediyor.

B1 doğrulandı. 35 mevcut ve 15 yeni hedefli test geçti. Başarısız ve atlanan 0. Geçici SQLite kullanıldı. 10 bilinen örneğin birebir kopyaları tanınıyor. Yeniden kodlanmış veya bilinmeyen dosyalarda kaynak beyanı kullanıcıya ait. Gerçek panel.sqlite3 ve dist/Travian100/Travian100.exe SHA-256 başlangıç ve bitiş değerleri aynı. Paket güncellenmedi. A03–A07 ve saha kontrolleri açık. Süre yaklaşık 5 dakika.

## v1.0.1-A • 29 Aralık 2026 • Gerçek veri akışı denetimi

Uygulama v1.0.0. 15 veri grubunun uçtan uca desteği değerlendirildi. 3 tam, 10 kısmi ve 2 desteklenmeyen ekran akışı kaydedildi. Kod incelemesinde 4 P1, 3 P2 ve 1 P3 bulgu var. P0 saptanmadı. 53 mevcut hedefli test geçti, uygulama testi başarısızlığı ve atlama 0. İlk komuttaki sınıf adı hatası düzeltilerek ilgili test grubu tamamlandı. Gerçek veritabanı ve v1.0.0 EXE özeti doğrulandı.

M15–M17, fiziksel Windows DPI ve gerçek F8 hizası beklemede. Aralıklı üst form kaybının özgül nedeni belirlenemedi. v1.0.1-B önerisi kaynak sınıfı, kimlik ve gözlem tazeliği kontrolleridir. v1.0.1-C önerisi kuyruk desteği ve gözlem zamanı uyumudur. [Denetim raporu](REAL_DATA_AUDIT_v101.md)

## v1.0.0 • İlk kararlı yerel dağıtım

Kullanıcı v0.9.9.4 raporunu ve açık saha doğrulamalarını değerlendirerek v1.0.0 geçişini onayladı. Başlangıçtaki 161 kaynak ve proje dosyası `backup_v100/source_v0994` içinde, gerçek veritabanı `backup_v100/panel_v0994.sqlite3` olarak ayrı yedeklendi. Kopyalar bayt düzeyinde, SQLite dosyaları salt okunur bütünlük kontrolüyle doğrulandı. Başlangıç SHA-256 değeri `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9`.

Ortak uygulama sürümü 1.0.0 olarak güncellendi. Başlık, sol menü ve Hesap Bağlantısı ekranı aynı sürümü gösteriyor. v0.9.9.4 temelindeki 389/389 regresyon ve önceki 14 kapalı bulgu geçerli. Değişiklikler sürüm, paket giriş noktası, paket testleri ve belgeleme kapsamındadır.

`dist\Travian100\Travian100.exe` Windows x64 olarak oluşturuldu. Dağıtım 945 dosya ve 1.221.007.626 bayt. Bilgi bankası ve OCR varlıkları kaynakla eşleşti. Yerel Python, Tcl/Tk, Chromium ve Playwright doğrulandı. Dağıtım içeriği kişisel verilerden ayrı denetlendi.

Son paket kontrollerinde açık ve koyu temada 12’şer test geçti. Toplam 24 başarılı, 0 başarısız. İlk açık tema denemesinde geçici tercih dosyasındaki BOM nedeniyle 1 test başarısız oldu. Dosya kodlaması düzeltilip aynı EXE ile açık tema koşusu tekrarlandı. Başlangıç ve son veritabanı SHA-256 değerleri aynı. Paket yerel kullanım için hazır. Saha doğrulamaları ve ertelenen üç iyileştirme açık. [Sürüm notları](RELEASE_NOTES_v100.md)

## v0.9.9.4 • 28 Aralık 2026 • Tam regresyon ve kararlılık

**Güncel sürüm v0.9.9.4.** Son koşuda 389 başarılı, 0 başarısız, 0 atlanan, 0 yeni test. Süre 128,477 saniye. Her iki tam koşu da 389 benzersiz testin tamamını kapsadı. Son SHA-256 başlangıçla aynı, SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0. Açık P0/P1 engeli yok. v1.0.0 kararı saha doğrulamalarının değerlendirilmesini bekliyor. [Tam regresyon raporu](REGRESSION_v0994.md)

v0.9.9.3 koşullu kapatıldı. Açıklaması bulunamayan üç iyileştirme notu kullanıcı kararıyla ertelendi ve açık kaldı. M15 gerçek göçmen eğitim sayacı, M16 gerçek KP geçişi, M17 gerçek kahraman ödülü teslimi, fiziksel Windows DPI ve gerçek F8 hizası doğrulanmadı. Aralıklı üst form görüntü kaybının özgül nedeni belirlenemedi.

Başlangıçta 160 kaynak ve proje dosyası ile gerçek veritabanı `backup_v0994` altında yerel olarak yedeklendi. Bayt karşılaştırması geçti. Asıl ve yedek SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0. Başlangıç SHA-256 değeri `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9`. Python 3.15.3, Tcl 9.0.5, SQLite 3.53.4, Playwright 1.66.1 ve yerel Chromium kullanıldı.

24 modülde 389 benzersiz test keşfedildi. Kısıtlı ortamda ilk deneme 259 başarılı, 1 başarısız ve 129 sonuçsuz kaldı. Chromium panelinin zaman aşımı ayrı tekrarda Python yerel soket çiftinin kurulmasına kadar izlendi. Playwright robot testi ilerlemeyince süreç durduruldu. Normal Windows izinleriyle yalıtılmış kopyada iki tarayıcı testi ve aynı modüldeki diğer üç test geçti.

Kararlılık denetiminde panelin `--test` açılış/kapanışı ile `--ocr-test` üzerinden üç sentetik çözünürlük ve konum örneği geçti. 168 saatlik çoklu köy hesabının iptal ve çalışırken kapanış testi geçti. İlk denetimdeki iki hata için `test_ocr_review` ve `test_transfer_ui` artık başarılı.

İlk tamamlanan tam koşuda 389 test geçti, 0 başarısız, 0 atlanan. Önceki 14 bulgunun ilgili testleri geçti. SQLite bütünlüğü ve başlangıç özeti doğrulandı. Sürüm v0.9.9.4 olarak güncellendi. Dört arayüz testi ayrıca geçti.

v0.9.9.4 sürüm metni pencere başlığı, sol menü ve Hesap Bağlantısı sayfasında doğrulandı. İki temada %100, %125 ve %150 Tk ölçeğinde geçici dosyayla yeniden açılış geçti. Her temada çalışan 168 saatlik hesap iptal edildi ve ardından 6 saatlik hesap tamamlandı. Geçici veritabanları bütünlük kontrolünden geçti.

## v0.9.9.3 D • 28 Aralık 2026 • Kapanış denetimi

**İyileştirme notları.** Güncel proje kayıtları, değişiklik günlüğü, denetim raporları ve erişilebilir VS Code yerel geçmişi incelendi. Çalışma alanında Git geçmişi yok. Dört nottan yalnız altın bütçesi sınırı açıklanmış ve önceki aşamada düzeltilmiş. Diğer üç notun açıklaması veya test numarası bulunamadı. Üçü de kullanıcı kararı bekliyor.

**Yakalama güvenilirliği.** Mevcut `PrintWindow` tam içerikli istemci yakalaması önce deneniyor. Başarısız veya geçersiz karede yalnız aynı pencerenin istemci alanı ikinci modla deneniyor. Pencere sahibi, görünürlük ve istemci boyutu her deneme çevresinde doğrulanıyor. Tamamen siyah ve içeriksiz kareler, boyanmamış bölgeler ve geniş siyah kenar bantları OCR öncesi reddediliyor. Boş veya okunamayan PNG/JPEG için Türkçe uyarı gösteriliyor. İki mod da başarısızsa taslak oluşmuyor. Bellek içi SQLite testinde onaylı değer, gözlem zamanı ve köy durumu sürümü korundu. Aralıklı üst form kaybının özgül nedeni açık. Alternatif modun seçimi denetimli testte, ana yakalama ve siyah kare reddi yerel Windows test penceresinde sınandı.

**Kapanış değerlendirmesi.** Önceki sonuçlar aşağıdaki kapsamları destekliyor. Bu aşamanın testleri yalnız yakalama ve OCR veri akışını kapsıyor.

| Alan | Kayıt ve durum |
|---|---|
| P0-01/02 ve P1-01–06 | [Denetim](AUDIT_v098.md) ve v0.9.9 C3 kaydında kapalı. Kaynak ayrımı ve bellek içi açılış, kuyruk doğrulaması, zamanlama, transfer ve başlangıç inşaatı hedefli testlerle doğrulanmış. |
| P2-01–05 ve P3-01 | v0.9.9.1 kayıtlarında hedefli testlerden geçmiş. İki yönlü kaydırma, süre sunumu, arka plan hesabı ve iptal, tek bağlantıyla yenileme ve maliyet güveni doğrulanmış. |
| Bilgi bankası ve ikinci köy planlayıcısı | [Veri denetimi](DATA_VALIDATION_REPORT.md) standart Galya ve Roma 3× için 1.063 eşleşme, 40 çapraz kontrol, 6 kısmi, 6 doğrulanamayan ve 1 çelişkili kural grubu kaydediyor. Galya/Roma sentetik planları geçmiş. Resmî süre gösterimi ve gerçek sunucu yuvarlaması arasındaki belirsizlik açık. |
| Gerçek ve sentetik ayrımı, altın bütçesi ve çoklu köy | Kaynaklar hesap özetinde ayrılıyor. Önceki 51 hedefli test kaydı verilen 0, 1 ve 2 altın bakiyesini ve alternatif sınırını kapsıyor. Çoklu köyde ortak saat, transfer, önceden ödenmiş başlangıç işi ve iptal daha önce doğrulanmış. |
| OCR güvenliği ve veri kalıcılığı | Başarısız yakalama onaylı köy verisini korudu. M21 kaydında iki köy, onaylı değer ve kayıtlı simge profili yeniden açılışta doğrulanmış. |
| Tema, pencere ve Türkçe sunum | C aşamasında iki tema, 800×540 ve 1240×760, yerel %100/%125/%150 Tk ölçekleri, Türkçe başlıklar ve saat:dakika:saniye sunumu doğrulanmış. Fiziksel Windows DPI ve gerçek F8 hizası beklemede. |

**Açık doğrulamalar.** M15 gerçek göçmen eğitiminde birim ve toplam sayaç, M16 gerçek KP geçiş zamanı, M17 gerçek kahraman ödülü teslim zamanı, fiziksel Windows DPI ve gerçek F8 hizası doğrulanmadı.

**Sonuç ve sürüm kararı.** Son hedefli çalıştırmada **6 başarılı, 0 başarısız**. Siyah yerel pencere, boş ve bozuk resimler, alternatif yakalama sırası, onaylı veri koruması, okunabilir JPEG ve sentetik PNG tekrar okuması sınandı. Bilinen P0/P1 bulguları kapalı. Üç not için kullanıcı kararı ve açık saha doğrulamaları beklediğinden uygulama **v0.9.9.2** olarak kaldı. v0.9.9.4 tam regresyon aşamasına geçiş beklemede.

Gerçek `panel.sqlite3` dosyasının çalışma öncesi ve sonrası SHA-256 değeri `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9`. Toplam çalışma yaklaşık 6 dakika sürdü.

## v0.9.9.3 C • 28 Aralık 2026 • Arayüz ve ölçek düzeltmeleri

Uygulama sürümü v0.9.9.2. Eski yerleşimde 800×540 ve %150 Tk ölçeğinde sekme alanı 1.067 piksel istiyordu. Profil seçicisi, açıklamanın sonu ve işlem düğmeleri görünüm dışına taşıyordu. Yeni yerleşimde altı sekme ve form kontrolleri pencereye sığıyor. %150'de dar sekme biçimi ve kısa başlıklar kullanılıyor. Normal boyutta tam başlıklar geri geliyor.

- Ekran Yakala formu pencere genişliğine uyum sağlıyor. Onay ve taslak işlemleri sabit alt sırada. Uzun plan notu kendi alanında kaydırılıyor. Ana panelde alt sayfa düğmeleri gerektiğinde yeni sıraya geçiyor.
- Görüntü Merkezi’nde profil ve dizi düğmeleri görünür kalıyor. Kaynak bilgisi ve açıklamalar dikey, veri tablosu ve önizleme iki yönde kaydırılabiliyor.
- Yerel tanılama sırasında `PrintWindow` istemci yakalamasının bir modunda siyah kare oluştu. Tam içerikli istemci yakalaması aynı pencerede üst formu çizdi. Önceki aralıklı kısmi kayıp güvenilir biçimde tekrarlanmadı. Yerel görüntüler tam içerikli yakalamayla alındı. Uygulamanın F8 yakalama kodu değiştirilmedi.

| Madde | Doğrulanan kapsam | Açık kapsam |
|---|---|---|
| M18 | Sentetik PNG ile dört stok okundu. Kaynak etiketi, işaretli önizleme, dikey açıklama kaydırması, `Profili sil` ve `Onayla ve birleştir` iki temada görüldü. | Diğer kaynak türlerinin görsel örneklemi. |
| M19 | Açık ve koyu temalarda metin, seçili sekme, düğme ve eksik veri uyarıları okundu. Tema tercihi geçici dosyada doğrulandı. | İncelenen ekranların yerel kapsamı tamamlandı. |
| M20 | %100, %125 ve %150 Tk ölçeğinde 800×540 kontrolleri ve 1240×760 boyutuna geçiş sınandı. Tablonun son satırına ve gerektiğinde son sütununa ulaşıldı. İki kritik düğme kaydırmadan görünür. | Fiziksel Windows DPI ve gerçek F8 hizası beklemede. |
| M22 | Köy verilerinde inşaat, eğitim ve yol için `00:12:33`, Genel Bakış’ta `27:05:30` ve Türkçe başlıklar doğrulandı. | Kapsam incelenen ekranlarla sınırlı. |

Son hedefli çalıştırmada **11 başarılı, 0 başarısız**. İlk 8 hedefli kontrol de geçmişti. %100, %125 ve %150 Tk ölçeğinde 800×540 için iki temada görüntüler, %150 için ayrıca 1240×760 görüntüler incelendi. [Önce](m18-m22-gorseller/once-150-merkez.png) · [Sonra](m18-m22-gorseller/koyu-150-merkez.png) · [Açık tema](m18-m22-gorseller/acik-150-merkez.png) · [Süre görünümü](m18-m22-gorseller/acik-150-sureler.png)

Testler sentetik veriyle ve geçici veya bellek içi SQLite ile çalıştı. Gerçek `panel.sqlite3` dosyasının SHA-256 değeri aynı kaldı. M15, M16 ve M17’nin gerçek sunucu gözlemleri ve açıklaması eksik üç iyileştirme notu beklemede. Çalışma yaklaşık 9 dakika sürdü.

## v0.9.9.3 B • 28 Aralık 2026 • Görsel doğrulama

Uygulama sürümü v0.9.9.2. Yerel Tkinter, bellek içi SQLite ve mevcut sentetik 01-stok.png kullanıldı. Önceki 51 hedefli test tekrar çalıştırılmadı. Gerçek panel.sqlite3 dosyasının SHA-256 değeri aynı kaldı.

| Madde | İncelenen ekran görüntüleri | Programatik doğrulama ve sınır |
|---|---|---|
| M18 | Açık ve koyu temada %100 Tk ölçeğinde OCR önizlemesi, mavi işaretler, sekmeler, veri tablosu, durum satırları ve onay/düzeltme düğmeleri görüldü. | Dört stok okundu, 53 satırlık tablonun sonuna kaydırıldı. Kaynak türlerinin tamamı görsel olarak örneklenmedi. |
| M19 | İki temada metin, zemin, seçili sekme, düğme ve eksik veri uyarıları okunabildi. | Açık/koyu renk oranları sırasıyla metin 17,85/13,98, seçili sekme 4,95/9,59, normal düğme 14,48/9,90, uyarı 7,09/6,81. Ölçülen çiftler 4,5 eşiğinin üstünde. |
| M20 | İki temada %100, %125 ve %150 Tk ölçeğinden görüntüler incelendi. 800×540 pencerede %125'te sağdaki sekme ve açıklama kesiliyor. %150'de sağdaki düğmeler de ilk görünümün dışında kalıyor. | %150'de sağa kaydırınca Profili sil, aşağı kaydırınca Onayla ve birleştir görünür oldu. Fiziksel Windows DPI ve F8 hizası doğrulanmadı. |
| M22 | Genel Bakış ve Köy verileri tablolarında Türkçe karakterler, 27:05:30 gibi süreler ve Türkçe sütun adları görüldü. İncelenen satırlarda gereksiz ham saniye veya iç alan anahtarı görülmedi. | İnşaat, eğitim ve yol sürelerinde 753 saniye 00:12:33 olarak biçimlendirildi. Tüm ekranlar kapsanmadı. |

Bazı pencere yakalamalarında üst form alanları siyah veya eksik çıktı. Bu alanlar görüntü kanıtı olarak kullanılmadı. Küçük pencerede kesilme bulguları birden fazla görüntüde görüldü ve düğme konumları Tk ölçümleriyle kontrol edildi. Bu aşamada arayüz koduna müdahale edilmedi.

M15 için gerçek eğitim sayacında birim ve toplam süre, M16 için gerçek KP geçiş saati, M17 için kahraman ve görev ödüllerinin gerçek teslim anı bekliyor. Canlı oyun işlemi yapılmadı.

## v0.9.9.3 • 28 Aralık 2026 • Manuel test takibi

Kullanıcı M01–M14 için 12 başarılı, 2 koşullu başarılı, 0 başarısız ve 0 kritik hata bildirdi. Koşullu iki testin numarası belirtilmedi. Dört iyileştirmeden altın sınırı açıklandı. Diğer üç not proje belgelerinde bulunamadı. Aşağıdaki A aşaması hazırlık kaydı tarihseldir.

Bakiye verilen klasik ve 18 alanlı planlarda alternatif araması da bütçe ve bakiye ile sınırlandı. İkinci köy planı dahil sonuçlarda sınırlandırma bildiriliyor. Bakiyesiz klasik örnekteki karşılaştırma korundu.

İlk 48 hedefli test geçti. Sentetik Galya 3×, 500 KP ve üç hazır göçmen ile yalnız yolculuk kaldı. Hak, bina seviyesi ve yük koşulları korundu. 0, 1 ve 2 altın bakiyelerinde 10 altın isteyen planlar ve alternatifler sınandı.

### Otomasyon sonuçları

51 farklı hedefli test geçti, 0 başarısız. Dördü yeni. İki arayüz testi iki temada ayrıca tekrarlandı. Toplam 55 başarılı çalıştırma. Tkinter düğmeleri, sekme geçişleri, eksik bakiye doğrulaması ve sonuç metni sınandı. Geçici SQLite ve sentetik girdiler kullanıldı. panel.sqlite3 dosyasının önceki ve sonraki SHA-256 değerleri aynı.

| Test | Otomatik kontrol | Kalan gözlem |
|---|---|---|
| M15 | Eğitim kuyruğu, seviye, hız ve ek hazır göçmen senaryosu geçti. | Sunucuda birim ve toplam süre |
| M16 | 499 ve 500 KP ile eşik beklemesi geçti. | Gerçek KP artış saati |
| M17 | TP, ödül ve tekrar saymama geçti. | Gerçek ödül teslim zamanı |
| M18 | Sentetik PNG/JPEG Windows OCR, sekmeler ve taslak onayı geçti. | Önizleme, etiketler ve kaydırmanın görsel kontrolü |
| M19 | Geçici tercih dosyasına iki tema kaydı ve yeniden yükleme geçti. | Okunabilirlik ve kontrast |
| M20 | İki temada Tk %100/125/150 ve farklı pencere boyutları geçti. | Fiziksel Windows DPI, F8 hizası ve erişilebilirlik |
| M21 | İki köy, onaylı değer, simge profili ve kaydedilmeyen taslak yeniden açılışta doğrulandı. | Otomatik kapsam tamamlandı. |
| M22 | Türkçe kuyruk ve robot metinleri ile süre biçimi geçti. | Tüm tabloların görsel ve kaydırma kontrolü |

M15–M22 içinde bir tam otomatik, yedi kısmi doğrulama var. Manuel başarı atanmadı. Üç iyileştirme açıklaması ve kalan gözlemler bekleniyor. Sürüm v0.9.9.2, v0.9.9.4 geçişi beklemede.

## v0.9.9.3 A • Manuel test hazırlığı

Uygulama sürümü **v0.9.9.2**. Aşağıdaki testler hazırlanmıştır. Tümü **uygulanmadı**, başarı veya başarısızlık atanmamıştır. Önceki 122 ve 33 başarılı hedefli test kaydı korunur. Bu aşamada otomatik test çalıştırılmadı. Kaynak kodu ve gerçek veritabanı değiştirilmedi. Sonraki işlem kullanıcının sonuçlarını değerlendirmektir.

### Hazırlık ve sonuç kaydı

Windows'ta proje kökünde PowerShell açın. Kalıcı kayıt denemeleri için aşağıdaki komutla ayrı test veritabanını kullanın. Bu komut mevcut Panel kurucusunu kullanır. Normal başlatıcı gerçek panel.sqlite3 dosyasını açabileceğinden kayıt testlerinde bu oturumu kullanın. Test dosyası mevcutsa önceki deneme kayıtlarını içerir.

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python315\python.exe" -X utf8 -B -c "import tkinter as tk; from travian.gui import Panel; r=tk.Tk(); Panel(r, 'manuel_test_v0993.sqlite3'); r.mainloop()"
```

Komut bu hazırlık aşamasında çalıştırılmadı. Sentetik TEST-A ve TEST-B köyleri oluşturun. Gerçek ekran okumasını ayrı bir test köy kimliğine bağlayın. Tema tercihi uygulamanın mevcut tercih dosyasında değişebilir. İlk temayı not edip test sonunda geri seçin.

Her numara için durum alanını Uygulanmadı, Başarılı, Başarısız, Engelli veya Uygulanamaz olarak doldurun. Beklenenlerin tümü gerçekleşirse başarılı, herhangi biri gerçekleşmezse başarısız yazın. Veri veya ekran yoksa engelli yazın. Uygulanamaz durumunun nedenini açıklayın. Windows sürümünü, çözünürlüğü, ölçek yüzdesini, tarayıcı yakınlaştırmasını ve temayı kaydedin. Hatalarda adımları, beklenen ve görülen sonucu, saati ve kişisel bilgileri kapatılmış ekran görüntüsünü ekleyin. Aşağıdaki listedeki ekran kaydı önerileri hata kaydına ek olarak verilmiştir.

### Sıralı manuel testler

İlk beş test kritik önceliklidir ve önce uygulanır. Tablodaki her satırın başlangıç durumu uygulanmadıdır.

| No | Öncelik ve özellik | Kullanıcının işlemi | Beklenen sonuç ve geçme ölçütü | Ekran kaydı |
|---|---|---|---|---|
| M01 | Kritik • Açılış ve kapanış | Test komutuyla açın, sol menüyü dolaşın, kapatıp aynı komutla tekrar açın. | Pencere ve menüler açılır, kapanıştan sonra asılı uygulama veya hata kalmaz. | Hata varsa ileti ve pencere. |
| M02 | Kritik • Köy Yönetimi ve veri ayrımı | TEST-A ve TEST-B için farklı stok, üretim ve bina seviyeleri kaydedin. Aralarında geçiş yapın, yeniden açın. | Her köy kendi değerlerini korur, başka köyün verisiyle karışmaz. | İki köyün kimlik ve değerleri. |
| M03 | Kritik • Görüntü Merkezi ve F8 | Okuma penceresinde izinli oyun penceresini seçin. Mevcut hammadde ekranında F8'e bir kez basın. Taslağı inceleyip silin. | Seçili pencerenin tek karesi ve taslak görünür. Onaysız değerler kayda geçmez, silme önceki kaydı korur. | Önizleme ve taslak. |
| M04 | Kritik • Uzun hesap ve iptal | Strateji Merkezi hesap stratejisinde sentetik çoklu köy için uzun hesap başlatın. Pencereyi taşıyın, İptal seçin, kısa hesap başlatın. Uzun hesap sırasında kapanışı da deneyin. | İlerleme görünür, arayüz yanıt verir. İptal edilen sonuç sonradan yazılmaz, yeni hesap çalışır. Kapanış takılmaz. Hesap iptale basamadan biterse daha uzun mevcut senaryoyla tekrar deneyin. | İşlem sürerken ve iptal sonrası durum. |
| M05 | Kritik • İkinci köy planlayıcısı | Galya ve Roma standart 3× sentetik girdileriyle ayrı plan hesaplayın. Aynı girdiyi tekrar kullanın. Doğrulanmış maliyet gerektiren alanı boş bırakmayı deneyin. | Aynı girdi aynı sonucu verir. Süre tahmini ve KP uyarısı görünür, eksik maliyet sessizce doldurulmaz. Boş hak, üç göçmen ve gönderim kaynakları planda değerlendirilir. | Girdi, plan, uyarı veya engelleme. |
| M06 | Önemli • Genel Bakış | İki test köyünü sırayla seçip özetleri kayıtlarla karşılaştırın. | Seçili köy kimliği, stok ve üretim doğru, gerçek ve sentetik kaynak bilgisi ayırt edilebilir. | Özet ve kaynak etiketi. |
| M07 | Önemli • Strateji Merkezi | Aynı sentetik girdilerle mevcut stratejileri karşılaştırın. | Öneri ve gerekçe okunur, süre ve altın ayrı sunulur, eksik veriler görünürdür. | Karşılaştırma sonucu. |
| M08 | Önemli • Askeri Yönetim | Doğrulanmış birim için küçük sentetik eğitim planı hesaplayın. Doğrulanmamış katalog maliyeti olan seçilebilir birimle tekrar deneyin. | Geçerli plan maliyet ve kuyruğu gösterir. Doğrulanmamış maliyet engellenir veya açık onaylı girdi istenir. Sıfır maliyetle eğitim üretilmez. İkinci örnek yoksa o alt adımı uygulanamaz yazın. | Plan ve uyarı. |
| M09 | Önemli • Robot Kontrol Merkezi | Yerel sentetik senaryoda mevcut onay, başlatma, durdurma ve sonuç kontrollerini deneyin. | Yalnız yerel simülasyon ilerler. Onay ve sınırlar uygulanır, durdurma yeni yerel adımları keser. | Onay ve durdurma durumu. |
| M10 | Önemli • Hammadde tanıma | M03 karesinde dört stok, saatlik üretim ve alan seviyelerini görüntüyle karşılaştırın. Gerekli düzeltmeleri yapıp test kimliğine onaylayın. | Stok ile üretim karışmaz, dört kaynak doğru sıradadır. Eksik/çelişkili okuma belirtilir, yalnız doğrulanan değerler kaydedilir. | Kare, okunan değer ve düzeltme. |
| M11 | Önemli • Köy merkezi tanıma | Mevcut merkez ekranından tek kare alın. Bina türü ve seviyelerini görüntüyle karşılaştırın. | Okunan tür ve seviyeler doğrudur. Okunamayan yerler eksik kalır veya düzeltme ister. OCR yanlışını başarı saymayın. | Merkez karesi ve sonuçları. |
| M12 | Önemli • Simge öğretme ve kalıcılık | Merkezde bina simgesini öğretin, Profili kaydet onayını verin. Uygulamayı yeniden açıp aynı köy ve benzer kareyi okuyun. TEST-B'ye geçin. | Profil aynı köyde yüklenir, başka köye taşınmaz. Tür eşleştirmesi doğru kalır. Kaydetmeden kullanılan geçici örneği kalıcı profil saymayın. | Öğretim, kayıt ve yeniden açılış sonucu. |
| M13 | Önemli • Travian Bilgi Bankası | Köşk ve eğitim birimi kaydını açın, resmî süreyle yerel tahmini karşılaştırın. | Kaynak/güven bilgisi okunur. Tablo gösterimi sunucu süresi olarak sunulmaz. | Süre ve güven açıklaması. |
| M14 | Önemli • İnşaat sayaçları | DATA_VALIDATION_REPORT.md gözlem yöntemini mevcut inşaata uygulayın. | Kalan süre doğru bağlamda kaydedilir. Toplam süre kanıtı yoksa yuvarlama doğrulaması engelli kalır. | Teklif varsa teklif, mevcut sayaç ve bitiş. |
| M15 | Önemli • Eğitim sayaçları | Aynı yöntemi mevcut asker veya göçmen kuyruğuna uygulayın. | Tek birim kalan süre ile toplam kuyruk ayrılır. Seviye, hız, adet ve bonuslar belgelenir. | Kuyruk ve gözlem saatleri. |
| M16 | Önemli • KP geçişi | Mevcut KP, günlük üretim ve gözlem saatini alın. Doğal artışta ikinci gözlemle karşılaştırın. | Gerçek artış ile model varsayımı ayrı kaydedilir. Eşik gözlenmediyse ikinci köy KP zamanı doğrulanmış sayılmaz. | Yönetim ekranında zamanlı iki gözlem. |
| M17 | Önemli • Kahraman ve görev ödülleri | Mevcut kahraman TP/seviye ve alınmış/bekleyen ödülleri kaydedin. Varsa önceki ve sonraki doğal oyun kayıtlarını karşılaştırın. | Eksik tutar atanmaz. Alınmış ödül planda tekrar sayılmaz. Kanıt yoksa teslim anı engelli kalır. | Kişisel bilgiler kapalı önce/sonra kayıtları. |
| M18 | Önemli • Görüntü Merkezi yerleşimi | Yerel resim açın, önizleme ve sonuç alanlarını kaydırın. Kaynak etiketlerini inceleyin. | Kare ve sonuçlar erişilir, gerçek/sentetik/tahmini/doğrulanmamış ayrımı anlaşılır, onay düğmeleri görünür. | Önizleme ve sonuç alanı. |
| M19 | Önemli • Ayarlar ve temalar | Ayarlardan açık ve koyu görünümü sırayla seçip gerektiğinde yeniden açın. | Seçim korunur. Yazı, seçim, uyarı ve düğmeler her iki temada okunur. | Her temada aynı ekran. |
| M20 | Önemli • Boyutlandırma ve ölçek | Windows'ta %100, %125 ve %150 ölçeği sırayla uygulayın. Gerekirse yeniden oturum açın. Her ölçekte iki temayı, normal ve küçük pencereyi deneyin. Tabloları iki yönde kaydırın. | Sol menü, son sütun/satır ve temel düğmeler erişilir. Yazı kesilmesi işlem yapmayı engellemez. F8/önizleme hizasını M03 ile tekrar kontrol edin. | Her ölçekte iki tema ve küçük pencere. |
| M21 | Önemli • Kalıcı kayıt son kontrolü | Uygulamayı kapatıp test komutuyla açın. Köyler, onaylı ekran değerleri ve kaydedilmiş simge profillerini kontrol edin. | Kalıcı kayıtlar korunur, kaydedilmemiş taslak kalıcı veri sayılmaz. | Yeniden açılışta seçili köy ve kayıtları. |
| M22 | Düşük • Sunum tutarlılığı | Sonuç tablolarında süreleri, Türkçe alan adlarını ve kaydırmayı inceleyin. | Süreler saat/dakika/saniye olarak anlaşılır, teknik anahtarlar kullanıcı metnine taşmaz. | Sorunlu alan varsa. |

### Mevcut kapsamın sınırları

Canlı oyunda otomatik tıklama, yükseltme veya otonom köy yönetimi mevcut özellik değildir ve bu listede başarı testi yoktur. Gerçek sunucu toplam süresinin otomatik doğrulanması ve KP/ödül anlarının otomatik izlenmesi de mevcut değildir. M14–M17 kullanıcı gözlemidir. Ham ekran görüntülerinin kalıcı arşivlenmesi beklenmez, kanıtlar kullanıcı tarafından ayrı saklanır.

## v0.9.9.2 • 27 Aralık 2026

B aşamasında 33 hedefli test geçti, 0 başarısız. Tam regresyon çalıştırılmadı. Standart Galya ve Roma 3× planları süre tahminini ve KP kontrolünü bildiriyor. Tablo farkı açıklanıp sunucu belirsizliği sınırlandığı için sürüm güncellendi. Sıradaki aşama v0.9.9.3 için [manuel kontroller](DATA_VALIDATION_REPORT.md). Gerçek sayaçlar henüz ölçülmedi.

### A aşaması kaydı (sürüm geçişinden önce)

Uygulama **v0.9.9.1**. Standart 3× Galya ve Roma için [denetim sonuçları](DATA_VALIDATION_REPORT.md) ve [kaynaklar](SOURCES.md) güncellendi. 1.063 resmî eşleşme ve 40 çapraz kontrol var. 6 kısmi, 6 doğrulanamayan ve 1 çelişkili kural grubu kaldı. 20 birimin normal eğitim maliyetleri artık çapraz kontrollü. Araştırma verileri için onay gerekiyor. Standart kutlamada KP anı ve bekleme ayrıldı. Saray, görev, kahraman ve göçmen kontrolleri güçlendirildi.

**122 hedefli test geçti, 0 başarısız.** Tam regresyon çalıştırılmadı. Sentetik eş başlangıçta yerleşim varışı Galya 26:37:30, Roma 23:49:52 oldu. İki sonuç da 0 altın. Süreler tahminidir.

**A aşamasındaki geçiş engeli** — Merkez 5 iken köşk 9 → 10 için resmî gösterim 3.700 sn, yerel tahmin 3.703 sn. Kaynak bekleme ve olay sırası etkilenebilir. Standart 3× için oyun içi işlem yapmadan kullanıcı tarafından sağlanan süre kanıtıyla inşaat ve eğitim yuvarlamasını doğrulamak sıradaki görevdir. Sonrasında ilgili hesap testlerini yeniden çalıştır. v0.9.9.3 başlamadı.

## v0.9.9.1 • 27 Aralık 2026

P2-01 ve P3-01 için kayıtlı saniyeler ve saat:dakika:saniye sunumu ayrı sınandı. Robot, köy ve eğitim ayrıntıları Türkçe gösteriliyor. P2-02 kapsamında sütunlar etkin yazı tipine göre ölçülüyor. Hesap, gelişim ve ekran verisi tabloları iki yönde kayıyor.

P2-03 kapsamında çoklu köy hesabı mevcut iş havuzunda çalışıyor. İşçi yalnız senaryo verisi ve iptal sinyali alıyor. Tk ana iş parçacığı sonucu yokluyor. İptal ve kapanışta bekleyen sonuç kaldırılıyor. P2-04 için altı köylü hesap yenilemesinde denetimdeki 12 bağlantı yerine 1 bağlantı ölçüldü. Rol kaydı görünümü yeniliyor. Şema değişmedi.

P2-05 için birim kaydının genel durumu ile maliyet güveni ayrıldı. Gerçek ordu planında doğrulanmamış katalog maliyeti kullanılamaz. Yerleşimde kullanıcının onaylı tutarları ve mevcut Galya göçmen kuralı korunur. Eksik ve tümü sıfır maliyet reddedilir. Yerel sentetik örnek tutarları ayrı tutulur.

**Doğrulama** — 63 farklı hedefli test geçti, 0 başarısız. Önceki P0/P1 kontrolleri, 6–168 saatlik örnekler, iptal ve kapanış dahil. Gezinme, altı köy ve Görüntü Merkezi testleri iki temada ayrıca tekrarlandı. Tk ölçekleri %100, %125 ve %150 ile sınandı. Tam regresyon yapılmadı.

**Sıradaki aşama** — v0.9.9.2 bilgi bankası ve hesaplama doğrulaması. Katalogdaki doğrulanmamış maliyetler açık kalıyor.

**v0.9.9.3 manuel kontrol listesi**
- Fiziksel Windows ekranında açık ve koyu temada %100, %125 ve %150 DPI ile 1366×768 ve küçük pencereyi dene.
- Köy tablosunda son satıra ve sağdaki sütunlara erişimi, metin kontrastını, sol menüyü ve düğmeleri kontrol et.
- F8 ile izinli tek karede Görüntü Merkezi önizlemesini, kaydırmayı ve OCR sonuçlarını doğrula.
- 168 saatlik sentetik hesapta pencereyi taşı, ilerleme göstergesini, iptali ve çalışırken kapanışı dene.

## v0.9.9 • C3 tamamlandı • 27 Aralık 2026

P1-06 giderildi. Çoklu köy simülasyonu önceden ödenmiş inşaatın bitişini ortak saate ekler. Bu süre boşta sayılmaz. Mevcut ekonomi motoru seviyeyi günceller ve ilgili köy yeniden planlanır. Başlangıç işi yeni robot işlemleri arasında sayılmaz.

Sentetik Kuzey köyünde orman 6 → 7 geçişi ve yeni karar 200. saniyede gerçekleşti. Stok başlangıç ve net üretimle uyuştu. Güney 0. saniyede başladı. Altıncı saatte biten başlangıç işi ile transfer de sınandı.

P0-01–02 ve P1-01–06 kapandı. Çoklu köy, panel, OCR, yerleşim, ekonomi, dinamik strateji ve tek köy robotu için 23 hedefli test geçti, 0 başarısız. Tam regresyon çalıştırılmadı. Sıradaki görev v0.9.9.1 kapsamında P2-01. Ayrıntılar PROJE_YOL_HARITASI.txt ve AUDIT_v098.md içinde.

### v0.9.7 denetimi sonrası önceki düzeltmeler

- P1-05 tamamlandı. Transfer listesi ve simülasyon aynı olay sırasını ve stok, rezerv, kapasite, tüccar doğrulamasını kullanıyor. Tek tüccarla 500 odun için ikinci çıkış 0 ve 74. saniyede reddedildi, 75. saniyede kabul edildi. Önceki P0 ve P1 kontrolleri dahil 11 hedefli test geçti.

- P1-04 tamamlandı. Hesap önerileri karar anını koruyor. Kuyruk süreleri ve veri güncelliği öneri kullanılırken kontrol ediliyor. 600 sn depo senaryosu 00:10:00 → 00:56:10 verdi. Önceki P0 ve P1 kontrolleri dahil 9 hedefli test geçti.

- P1-03 tamamlandı. Eğitim kendi gözlem zamanından ilerliyor. Ekonomi, yerleşim ve tahıl tüketimi için 8 hedefli test geçti. P1-01 boş kuyruk uyumluluğu da doğrulandı.

- P1-02 tamamlandı. Yerleşim ve dinamik motorda kuyruk başlangıcındaki ön koşullar ve iki yönde köşk/saray çakışması doğrulandı. 7 hedefli test geçti.

- P1-01 tamamlandı. Onaylı inşaatta hedef, konum, seviye, kare ve süre denetimleri ortaklaştırıldı. 7 hedefli test geçti.

- P0-01 tamamlandı. Hesap özeti, dinamik strateji ve transferlerde kaynak ayrımı doğrulandı. Manuel düzeltmeler bağlamı koruyor, belirsiz kayıtlar silinmeden ayrılıyor. 100 gerçek ve 900 sentetik odun dahil 8 hedefli test geçti.
- P0-02 tamamlandı. Panel başına yalıtılmış bellek veritabanı kapanışta serbest bırakılıyor. Şema ve profil sorgusu aynı bağlantıda çalışıyor. OCR önizlemesi ve geçici dosya kontrolleri dahil 6 hedefli test ve panel açılış testi geçti.

## v0.9.7 • 27 Aralık 2026

v0.9.7 hesap görünümü sunucu ve oyuncu ile sınırlandırılır. Hesap toplamları gözlem kapsamını gösterir. Transferler ve ortak altın bütçesi sentetik robotta sınanabilir. Yerleşim yürütmesi plan düzeyindedir.

## v0.9.6 • 27 Aralık 2026

Standart Legends 3× Roma ve Galya için yerel dinamik planlama eklendi. Onaylı gözlem değiştiğinde veya süresi dolduğunda açık plan yeniden değerlendirilir. Yerel robotta 6, 24, 72 ve 168 saat sınandı. Eğitim simülasyonu bellekteki sentetik Galya köyünde iki birimle sınırlıdır. SQLite şeması değişmedi.

## v0.9.5 • 27 Aralık 2026

Yarım kalan yerel periyodik analiz geliştirmesi tamamlandı. Tek OCR görevi, duraklatma/devam, iptal, aynı kareyi atlama, bölgesel önbellek ve dönemsel tam okuma hedefli testlerle doğrulandı. Reddedilen OCR alanları hata sayacına bağlandı; üç ardışık hatada dizi durur. Kullanıcı onayı, köy ayrımı ve alan gözlem zamanları korunur. 25 farklı hedefli test geçti. Fiziksel F8 ve canlı ekran denenmedi. Bölgesel önbellek tanınan hammadde/merkez yerleşimleriyle sınırlı; genel ekran OCR'ı değişen karelerde çalışır. Tam regresyon, ZIP, EXE ve internet araştırması yapılmadı.

## v0.9.4 • 26 Aralık 2026

Gelişmiş ikinci köy planı kültür, kahraman, görev, eğitim ve inşaatı birlikte değerlendirir. Mevcut klasik Galya hesabı korunur. Sınırlı aday araması rota, onaylı girişler ve seçilen stratejilerle sınırlıdır. Alan başına tüm konumlar yerine kaynak türü başına etkin veya en düşük seviyeli bir alan modellenir. Ek eğitimlerin önkoşulları kullanıcı tarafından doğrulanır. Zamanlar tahminidir.

## v0.9.3 • 26 Aralık 2026

Tkinter/ttk arayüzü yenilendi. Genel Bakış, onaylı gözlemlerin kaynağını ve zamanını gösterir. Eksik, eski veya çelişkili alanlar hesapta kullanılmaz. Robot kartı yerel simülasyonu gösterir. Motorlar, OCR ve SQLite şeması değişmedi.

## v0.9.2 • 26 Aralık 2026

Ekran Yakala → Görüntü Merkezi ile aynı köyün güncel hammadde ve merkez karelerini ayrı ayrı onaylayın. Simge ve alanlar sekmesinde rozete veya bina simgesine tıklayın. Türü ve mevcut seviyeyi doğrulayın. Simge öğret sorusunu kabul edip Onayla ve birleştir ile kaydedin. Aynı türün farklı örnekleri yerel SQLite kütüphanesinde tüm köyler için saklanır. Yanlış etiketi aynı yolla düzeltin. Profili kaydet gerekmez.

Rozetler ve boş alanlar görüntüden bulunur. 19–40 yerel sıra numaralarıdır. Kütüphane türü konumdan bağımsız eşleştirir. Simge benzerliği ve OCR okumalarının uyumu ayrı gösterilir. Bunlar istatistiksel olasılık değildir. Tam halka eşleşmezse otomatik yuva kaydı yapılmaz. Tanımsız türler planlarda kullanılmaz.

Köy Durumu → Planlara aktar üzerinden Galya 3× ve başkent bilgisini doğrulayın. Bina, ekonomi ve ordu sekmelerinde Onaylı ekran kaynağı seçilir. Robot sekmesinde yerel kopya ayrıca seçilir. İkinci köy hesabı Ekran Yakala içindedir. Sunucu seçimini kullanıcı doğrular. Eksik eğitim durumunu ve üretim bileşenlerini elle doğrulayın. Bina planı doğrulanmış çoklu kuyruğu işler. Diğer hesaplar bekleyen inşaat varken durur.

## v0.9.1 • 26 Aralık 2026

Ekran Yakala → Görüntü Merkezi → PNG / JPEG veya elle seçilen pencere üzerinden Türkçe hammadde ekranı okunur. Üretim kartı ölçek ve konum referansıdır. Profildeki oyuncu ve köy, seçili satır, stoklar, kapasiteler, üretim ve alanlar onay aşamasında doğrulanır. Sunucuyu kullanıcı seçer. Çoklu inşaat gözlemleri ayrı saklanır. Planlayıcının aktif işi ve altın bütçesi otomatik doldurulmaz.

Tek gerçek örnekle kalibre edildi. Yerleşim, yakınlaştırma ve yazı tipi değişikliklerinde eksik okuma olabilir. Özel görsel ve referans dosyası yalnız yerel test_images dizinindedir. Paylaşım paketlerine bu dizini eklemeyin.

## v0.9.0 • 26 Aralık 2026

126 dosyalık v080-before-v090.zip kaynak ve veri yedeği dosya içerikleriyle doğrulandı. Yedek kullanıcı veritabanını içerebilir. İnceleme paketine eklenmez.

Robot Kontrol Merkezi, bağımsız sentetik köyde ekonomi araması veya konum hedefi ile çalışır. Yerel yürütme, işlem ve bitiş kanıtları, ayarlanabilir izinler, günlük bütçe ve SQLite geçmişi eklendi. Mevcut planlayıcılar korundu. Askerî profiller kaynak ağırlıklarını etkiler. Asker eğitimi ve saldırı yürütülmez. 10 sentetik görüntüde beklenen 19 alan okundu. Canlı uyumluluk ve gerçek ekran doğruluğu ölçülmedi.

## v0.8.0 arşivi

Görüntü Merkezi son görüntü, başarılı OCR ve onay izini oturum boyunca gösterir. Köy Durumu yaş, eksikler, çelişkiler ve geçerli önerileri listeler. 10 sentetik karede 19 beklenen alandan 17’si okundu. [Ölçüm](VISION_ACCURACY_REPORT.md) · [Entegrasyon](INTEGRATION_REPORT.md)

## v0.8.0 • 26 Aralık 2026

Geri dönüş kopyası v070-before-v080.zip içinde 99 dosya doğrulandı. Windows OCR ve Tkinter korundu. Yerel kareler, onaylı durum sürümleri ve öneri izi eklendi. Gerçek ekran doğrulaması bekliyor. [Kapsam](VISION_ENGINE.md).

## v0.7.0 • 25 Aralık 2026

Başlangıçta v060-before-v070.zip içindeki 88 girdinin tamamı çalışma kopyasıyla aynıydı. Önceki oturumdaki henüz dosyaya yazılmamış üç modül, arayüz ve depolama düzenlemeleri ile 28 test kurtarıldı. Sonrasında 17 test daha eklendi. Yedek yalnız okundu. SHA-256 değeri 8F993A4266786143A3D1E3BF8D6EFC9C236E428E1AB8DE627AC058C33BB94C2B.

| Özgün talep | Karşılık ve sınır |
|---|---|
| 1–3, 18–19 | 70 kayıt, 7 halk, kaynak denetimi ve etkinlik ayrımı. Standart araştırma ve demirci tabloları eksik. Efor kapalı. |
| 4–6 | Army, Research, Queue, Order, sekiz hedef. Araştırma ve ilk bina yatırım planı kullanıcı verisine bağlı. |
| 7–11 | Verimlilik, saldırı, savunma, hibrit ve ortak bütçe. Adaylar sezgiseldir. |
| 12–14 | Dönemsel yeniden karar, sekiz profil, puanlar ve yatırım etkisi. |
| 15–16 | İptal edilebilir Tkinter sekmesi ve köye bağlı SQLite geçmişi. |
| 17, 20 | 151 eski test korundu, 45 yeni test eklendi. Windows paketine asker hesabı denemesi eklendi. |

Örnek hesaplar gerçek oyun sunucusunda sınanmadı. Sürüm bir çevrimdışı karar destek aracıdır.

## Önceki sürüm kayıtları

## v0.6.0 • Ekonomik strateji

Ekonomik Strateji sekmesi, 9 ölçüt, 7 karşılaştırma, olay günlüğü ve yeniden planlama eklendi. 126 mevcut ve 25 yeni test geçti. Bilgi verisi KB-0.5.0 olarak kaldı. Tam profil Galya 3×. Yeni kaynaklar için [ekonomik motor](ECONOMIC_ENGINE.md), [arama](OPTIMIZATION_ENGINE.md), [karşılaştırma](ECONOMIC_STRATEGIES.md) ve [ölçüm](PERFORMANCE_REPORT.md) belgelerine bakın.

## Önceki sürüm kayıtları

## Güncel sürüm • v0.5.0 • 25 Aralık 2026

49 bina, 995 seviye, 70 asker, 7 halk, 5 hız profili ve 15 strateji kaydı. 126 farklı test geçti. 22 teyitsiz üst kayıt, bir çelişkili asker ve tek kaynaklı alt alanlar [denetim raporunda](DATA_VALIDATION_REPORT.md) açıklanır. Galya 3× planlama korunmuştur. Yeni arayüz bilgi amaçlıdır. Canlı hesap bağlantısı yoktur.

## Önceki sürümlerin arşivi


## Güncel durum • v0.4.0 • 25 Aralık 2026

**Bina Geliştirme sekmesi ve genel hedef motoru teslim edildi.** Önceki yerleşim paneli korundu. Kaynak sürümü `BASLAT.bat` ile açılır. Windows paketi `dist/Travian040.zip` içindedir. Kökteki SQLite veritabanı değişiklik öncesi yedekle aynı kaldı.

| Bileşen | Durum | Kanıt ve sınır |
|---|---|---|
| Hedefler ve simülasyon | TAMAMLANDI | Yerleşim, tek bina, tek alan, tüm alanlar ve net üretim. Depo bitişi 2.613 sn, yerleşim varışı 1.800 sn. |
| Ortak doğrulama | TAMAMLANDI | Normal köy 11. seviye tutarsızlığı giderildi. Başkent ayrı, eksik katalog ayrı değerlendirilir. |
| Alternatif arama | KISMEN TAMAMLANDI | Beş strateji, zaman, düğüm ve tahmini bellek bütçesi. Küresel optimum garantisi yok. |
| Panel ve SQLite | TAMAMLANDI | Mevcut sekmelere sekizinci sekme eklendi. İlk kayıtla sürüm 1 plan tabloları oluşur. |
| Sentetik işlem doğrulama | TAMAMLANDI | Yanlış kimlik, seviye, yetersiz stok, dolu kuyruk, tekrar, iptal ve durdurma sınandı. |
| Windows paketi | TAMAMLANDI | EXE panel ve OCR testleri geçti. |
| Gerçek ekran ve sunucu katsayıları | TEST GEREKLİ | Gerçek oyun hesabı kullanılmadı. |
| Canlı işlem, yapay zekâ API ve askerî strateji | HENÜZ GELİŞTİRİLMEDİ | Bu sürümün kapsamı dışında. |

100 farklı test geçti. Varsayılan pakette 99 başarılı ve 1 atlanan test vardı. Chromium ayrı koşuda geçti. Sentetik merkez 5 → 20 örneğinde en hızlı taranan sonuç 46:19:22 ve 2 altın, ücretsiz sonuç 49:20:40 ve 0 altındır.

[Değişiklikler](CHANGELOG.md) · [Mimari](ARCHITECTURE.md) · [Bina planlama](BUILDING_PLANNER.md) · [Testler ve ölçümler](TEST_REPORT.md) · [Sonraki adımlar](ROADMAP.md)

## Arşiv • v0.3.1 incelemesi

Aşağıdaki tespitler geliştirme öncesindeki durumu belgeler. Güncel durum yukarıdadır.

**25 Aralık 2026 · v0.3.1 · Windows x64 · Standart Legends Galya 3×**

Proje, ikinci köye ulaşma süresini hesaplayan çevrimdışı bir masaüstü planlayıcısıdır. Bina maliyetini ve süresini hesaplar, olası sıraları karşılaştırır, sıradaki işi önerir. **İstenen herhangi bir binayı hedef seviyeye taşıyan bağımsız planlayıcı eksiktir. Oyun içinde inşaat başlatan bir bileşen yoktur.**

Varsayılan çalıştırmada 64 testten 63'ü geçti, biri atlandı. Atlanan çevrimdışı Chromium testi kısıtlı ortamda zaman aşımına uğradı, normal Windows izinleriyle geçti. Böylece 64 farklı testin her biri en az bir kez geçti. Canlı hesap, gerçek oyun görüntüsü, dış mesaj gönderimi ve dağıtılmış EXE doğrulanmadı.

## 1. Klasörler, giriş noktaları ve ortam

| Konum | İçerik |
|---|---|
| Kök | `AGENTS.md`, `README.md`, `ROADMAP.md`, `SOURCES.md`, `.gitignore`, `requirements.txt` |
| Çalıştırma | `BASLAT.bat` kaynak panelini açar. `--kur` bağımlılıkları kurar. `--exe` paketleme için `PAKETLE.bat` çağırır. `windows_entry.py` paket girişidir. |
| Örnekler ve kayıt | `example.json` varsayımsal senaryolar, `gaul.json` standart tablolarla kullanılan örnek köy, `panel.sqlite3` yerel kayıtlar |
| `travian/` | 22 Python dosyası. Modül dökümü aşağıdadır. |
| `travian/data/` | `standard.json`, 10 seviye tablosu, sentetik `koy.html` ve `alan.html`, Windows için `ocr.ps1` |
| `test_*.py` | Kökte 10 unittest dosyası |
| `.build-tools/`, `build/`, `dist/` | PyInstaller araçları, spec dosyaları, günlükler, ara çıktılar ve TravianBeta, Travian03, Travian031 klasörleri ile ZIP arşivleri. Güncel dağıtım girişi `dist/Travian031/Travian031.exe` ve yanındaki `_internal` klasörüdür. |
| `__pycache__/` | Python önbellekleri |

README'deki `$HOME\AppData\Local\Programs\Python\Python315\python.exe` ile ölçülen ortam Python **3.15.3**, Tk **9.0**, SQLite **3.53.4**. Tek doğrudan pip bağımlılığı `playwright==1.66.1` kurulu. Geçişli bağımlılık greenlet 3.5.6. Yerel tarayıcı önbelleğinde Chromium ve headless shell revizyonu 1260 bulunuyor. Paketleme aracı PyInstaller 6.22.3. CLI için standart kütüphane yeterli. Ekran okuma Windows PowerShell 5.1, Win32 ve Türkçe Windows OCR bileşenine bağlı.

## 2. Modül envanteri

TAMAMLANDI mevcut yerel işlevin test edildiğini ifade eder. Oyun sunucusuyla birebir uyum anlamına gelmez. HATALI satırı yalnız belirtilen davranışı kapsar.

| Dosya veya özellik | Durum | İşlev ve sınır |
|---|---|---|
| `__init__.py`, `__main__.py` | TAMAMLANDI | Paket tanımı ve `main()`. JSON, bütçe, ayrıntı, otomatik sıra üretimi ve isteğe bağlı SQLite çıktısı. |
| `schema.py` | TAMAMLANDI | `FIELDS`, `RES`, `STATES`, `IDS` ile ortak adlar ve kimlikler. |
| `storage.py` | TAMAMLANDI | `load`, `save`, `villages`, `test_document`, `save_reading`, `screen_records`, `screen_profiles`. |
| `catalog.py` | KISMEN TAMAMLANDI | `level`, `upgrade`, `duration`, `training`, `hero`. Kapsam 10 tür ve tek sunucu profiliyle sınırlı. |
| `engine.py` | TAMAMLANDI | `wait_time`, `simulate`, `Result`. Tek sırayı inşaat ve eğitim kuyruklarıyla simüle eder. Sonuç ikinci köye varışa göre hesaplanır. |
| `advice.py` | TAMAMLANDI | `compare` geçersiz planları ayırır. `recommend` bütçe içinde önce süreyi, eşitlikte altını en aza indirir. |
| `search.py` | KISMEN TAMAMLANDI | `expand` seçilen köşk veya saray rotasını üretir. `PlanLimit` varsayılan olarak 10.000 planla sınırlar. Genel bina hedefi yok. |
| `optimizer.py` | KISMEN TAMAMLANDI | `_prepare`, `_beam`, `optimize`. 18 alanda genişlik 4, derinlik 3, en fazla 2 altın. Eşdeğer alanları gruplar. Küresel optimum garantisi yok. |
| `planning.py` | TAMAMLANDI | `calculate`, `strategy`, `describe`, `priority`, `day_rows`, `day_text`, `alternatives`. İlk iş, gerekçe, ilk 24 saatte başlayan işler ve seçenekler. |
| `dashboard.py` | TAMAMLANDI | `sample`, `snapshot`, `production`, `analyze`, `clock`. Formu senaryoya dönüştürür ve tek seviyeli planları karşılaştırır. |
| `provider.py` | TAMAMLANDI | `form`, `prepare`, `plan_values`, `record_name`. Örnek, manuel ve eski kayıt desteği. Canlı mod reddedilir. |
| `gui.py` | TAMAMLANDI | Tkinter `Panel`, kaydetme, geri yükleme, arka planda hesaplama, 700 ms gecikmeli önizleme, zaman çizelgesi. |
| `collector.py` | KISMEN TAMAMLANDI | `open_local`, `read_pages`, `decode`. İki sentetik belgeye özgü DOM okuyucu. Seviye doğrulaması aşağıda incelendi. |
| HTML ve form arasında alan seviyesi doğrulaması | HATALI | Aynı 11. seviye girdisi HTML yolunda kabul ediliyor, manuel 18 alan ve OCR yollarında reddediliyor. |
| `session.py` | TAMAMLANDI | `monitor` çevrimdışı tarayıcıyı, komut ve olay kuyruklarını, yenilemeyi ve kapanışı yönetir. |
| `capture.py`, `data/ocr.ps1` | TAMAMLANDI | `windows`, `Hotkey`, `recognize`. Seçili pencereden kullanıcı tetiklemeli tek kare ve yerel metin tanıma. |
| `vision.py` | KISMEN TAMAMLANDI | `parse`, `validate`, `status`, `inputs`. Etiketler, sayılar, süreler, veri yaşı. Kuyruk satırındaki hedef seviye ayrı saklanmıyor. |
| `spatial.py`, `symbols.py` | TEST GEREKLİ | `match`, `Symbol.learn`, `score`, `classify`. Sentetik geometri ve simge testleri geçti. Gerçek düzen ve zoom değişimleri doğrulanmadı. |
| `preview.py`, `screen.py` | TAMAMLANDI | `Preview` ile kutu seçimi ve düzeltme, `Screen.grab`, `rematch`, `commit`, `compute` ile taslak, onay ve hesaplama. |
| `notifications.py` | TEST GEREKLİ | `reminders`, `Notifications.update`, `send`. Zamanlama ve taklit HTTPS geçti. Gerçek Telegram teslimi denenmedi. |
| `windows_entry.py` ve paketleme | TEST GEREKLİ | Dağıtım dosyaları mevcut. Bu incelemede paket oluşturulmadı, EXE çalıştırılmadı. |
| Canlı oyun oturumu, otomatik ekran tarama ve oyun DOM'u | HENÜZ GELİŞTİRİLMEDİ | Giriş, oturum devralma, sürekli yakalama ve hesap senkronizasyonu yok. |
| LLM veya öğrenen strateji modeli | HENÜZ GELİŞTİRİLMEDİ | Kararlar kural, tablo ve deterministik arama ile üretiliyor. |
| Oyun içi tıklama ve işlem yürütme | HENÜZ GELİŞTİRİLMEDİ | İnşaat başlatma, işlem doğrulama ve altın harcama bağlantısı yok. |

## 3. Tarayıcı, görüntü ve veri akışı

**Yerel HTML.** Playwright yeni ve geçici bir Chromium bağlamı açar. Çevrimdışı mod etkin, sayfa JavaScript'i, servis çalışanları ve indirmeler kapalıdır. Yalnız `https://yerel.invalid/koy.html` ve `alan.html` için GET istekleri yerel dosya içeriğiyle karşılanır. Diğer istekler iptal edilir. Kullanıcının açık tarayıcısına, çerezlerine veya profiline erişim yoktur.

`read_pages` köy verilerini `b[id]`, kaynak satırlarını `tr[id]`, köy adını `#name` ile okur. Beklenmeyen URL, iframe, parola alanı, doğrulama işareti veya yinelenen kimlik okumayı durdurur. `decode` Galya 3×, köy adı, genişleme hakkı ve 4/4/4/6 dağılımını kontrol eder. Yerel test köşk rotasını kullanır. `monitor` başlatıldığında 30 saniyede bir yalnız bu belgeleri okur. Veri değişirse planı, değişmezse tahmini varış saatini yeniler. Bu döngü ekran görüntüsü almaz.

**Ekran okuma.** Kullanıcı sunucu, oyuncu, köy ve pencereyi seçer. Varsayılan F8 kısayolu tek kare alır. Pencere kimliği ve işlem sahibi doğrulanır. `PrintWindow` ile alınan görüntüden Windows OCR metin, kelime kutuları ve PNG döndürür. Stok ve üretim başlıkları, yakınlık, Türkçe ve İngilizce birlik adları değerlendirilir. Kullanıcı simgeleri 8×8 renk örnekleriyle tanıtabilir. Çelişkili eşleşmeler ayrılır. Örnekler pencere kapanınca silinir. Otomatik köy tanıma, arka planda seri yakalama ve kalıcı görüntü arşivi yoktur.

**Onay ve hesap.** Taslak düzeltilip onaylandığında kapasite kontrolü yapılır. Dinamik değerler 900 saniye, diğerleri 86.400 saniye sonunda eskir. Çalışan işin kalan süresi daha kısaysa o süre geçerlidir. Eksik veya eski zorunlu alanlar hesaplamayı durdurur. Ayrı karelere ait değerler farklı anları temsil edebilir. Stoklar otomatik olarak ortak bir ana taşınmaz.

**Arayüz.** Genel durum, Köy ve profil, Hammaddeler, Seviyeler, Kuyruk ve kültür, Hesap Bağlantısı ve Yerel test sekmeleri bulunur. Hesap Bağlantısı manuel profil içindir. Ekran Yakala, Telegram ve 24 saatlik plan ayrı pencerelerdir. Telegram varsayılan olarak kapalıdır. Yalnız kaydedilerek hesaplanan manuel planlara ait tahmini olayları uygulama açıkken iletir. Anahtar ve sohbet kimliği bellekte tutulur.

## 4. Simülasyon ve veri kapsamı

Kaynak sırası **odun, tuğla, demir, tahıl**. Net üretim saatlik, kültür üretimi günlük, iş ve yol süreleri saniyedir. Stok ve kültür kesirli hesaplanır. Devam eden işin maliyeti ikinci kez düşülmez. İnşaat ve eğitim paralel ilerleyebilir. İş bitince seviye, kapasite, üretim ve kültür katkısı değişir. Kıtlığa düşen plan reddedilir.

Yerel `SOURCES.md` ve `data/standard.json` 18 Aralık 2026 tarihli, Beta kontrolü 19 Aralık tarihlidir. Bu incelemede dış kaynaklar yeniden doğrulanmadı. 1–4 numaralı tablolar orman, tuğla, demir ve tarla için 25'er seviye içerir. 10, 11, 15, 18, 25 ve 26 numaralı tablolar depo, ambar, merkez, elçilik, köşk ve saray için 20'şer seviye içerir. Tablo kapsamı ve planlama sınırları farklıdır.

Standart profil ikinci köy için 500 kültür puanı, 3 göçmen, her kaynaktan 750 yük ve seçili yönetim binasını hedefler. Süre, başlangıçtaki bina katsayısı ve hız böleniyle hesaplanıp yukarı yuvarlanır. Sunucunun kesin yuvarlaması, kültür işleme anı, seviye 0 üretimi, bonuslar ve ücretsiz tahıl kısıtı doğrulama gerektirir. 18 alan araması seviye 0 ve 10 üzeri geçişleri eler. İsteğe bağlı depo ve ambar eklemez. Standart hızlandırma 2 altınla modellenir. Köşk, saray ve eğitim hariçtir. `example.json` içindeki 3 altınlık iş sentetiktir.

## 5. SQLite

Kökteki 24.576 baytlık `panel.sqlite3` salt okunur açıldı. `PRAGMA quick_check` sonucu **ok**. Yalnız şema ve sayılar incelendi. Dağıtılmış EXE'nin kullandığı `%LOCALAPPDATA%\TravianBeta\panel.sqlite3` incelenmedi.

| Tablo | Sütunlar ve anahtar | Kökteki durum |
|---|---|---|
| `villages` | `name` birincil anahtar, `data` JSON metni | 1 satır |
| `local_readings` | `id` birincil anahtar, `created_utc, data` | 3 satır |
| `screen_values` | Birleşik anahtar `server, player, village, field` ve `value, stamp` | 0 satır |
| `village_history` | `id` birincil anahtar, `created_utc, name, mode, data` | Henüz oluşmamış. Mod içeren köy kaydıyla oluşturulur. |
| `runs` | `id` birincil anahtar, `created_utc, snapshot, report` | Henüz oluşmamış. CLI `--db` ile seçilen dosyada oluşturulur. |

Kayıtlar düz metindir. Ekran kaydında eski zaman damgası yeni değeri ezmez. Ham OCR ve görüntü saklanmaz. Bina konumu, hedef, plan sürümü ve adım geçmişi için bağımsız tablolar bulunmuyor.

## 6. Yerel test sonuçları

Proje kökünde README yorumlayıcısı kullanıldı. Bayt kodu yazımı kapatıldı. Testler geçici dosya veya bellek veritabanları, sentetik HTML, üretilen OCR görüntüleri ve kendi Tk test penceresini kullandı. Telegram çağrıları taklit edildi.

| Dosya | Geçen / toplam, varsayılan | Denetlenen başlıklar |
|---|---:|---|
| `test_account.py` | 2/2 | Profil modları ve manuel kayıt |
| `test_beta.py` | 4/4 | Aktif alan, 24 saat sınırı, kahraman, yeniden hesaplama |
| `test_collector.py` | 3/4 | Eksik veri, kuyruk ve bütçe, strateji. Chromium ayrıca geçti. |
| `test_notifications.py` | 3/3 | Hatırlatma, taklit API, devre dışı bırakma ve iptal |
| `test_optimizer.py` | 3/3 | 18 alan, aktif iş, altın, belirsiz veri |
| `test_panel.py` | 9/9 | Form, Tk, SQLite, süre, maliyet karşılaştırması |
| `test_screen.py` | 6/6 | Sayı, süre, birleştirme, pencere, çözünürlük ve onay |
| `test_spatial.py` | 8/8 | Konum, ölçek, simge, birlik ve belirsizlik |
| `test_standard.py` | 15/15 | Katalog, rotalar, önkoşullar, maliyet, altın ve arama sınırı |
| `test_travian.py` | 10/10 | Simülasyon, kuyruk, bütçe, kayıt ve hata durumları |

- `python -m unittest -v` ilk koşuda 18,653 saniye sürdü. Çıkış 0, 63 başarılı, 1 atlanan, 0 başarısız.
- `TRAVIAN_BROWSER_TEST=1` ile `python -m unittest -v test_collector.LocalTests.test_chromium_panel` ilk denemede 27,169 saniyede başarısız oldu. Satır 73'te 25 saniyelik hazır olma süresi doldu. Panel “Chromium açılıyor…” durumunda kaldı. Normal Windows izinleriyle aynı test 6,286 saniyede geçti. Değişen kültür puanı, iki SQLite kaydı, doğrulama işaretinde durma ve yeniden açma sınandı. İlk gecikmenin kesin nedeni belirlenmedi.
- `python -m travian.gui --test` geçti. `python -m travian.gui --ocr-test` 1280, 1920 ve 2560 genişlikte sekizer alan, 2560×1392 konum testinde sekiz değer döndürdü.
- `python -m travian --auto` 1.141 geçerli sıra üretti, hesaplanamayan sıra yok. Öneri tuğla 7 → köşk 10 → üç göçmen.

| Sentetik veya örnek senaryo | Tahmini varış süresi | Ek altın |
|---|---:|---:|
| `--detail` Üretim, önerilen | 03:52:18 | 0 |
| `--detail` Hızlandırma | 03:52:18 | 3 |
| `--detail` Doğrudan | 06:00:00 | 0 |
| `--auto` önerilen | 27:05:30 | 0 |
| `test_optimizer.py` 18 alan, en hızlı | 25:55:23 | 2 |
| Aynı 18 alan, ücretsiz | 25:58:07 | 0 |

## 7. Bina geliştirme için teknik kararlar

**En önemli ayrım hedefin bitiş anıdır.** Bellekteki `gaul.json` örneğinde köşk 10, kültür 500, göçmen 3 ve isteğe bağlı depo seçildi. `simulate` depo 8 için 0–2.613 saniye aralığı verdi. Gönderime hazır olma anı 0, varış 1.800 saniyeydi. Bu, mevcut yerleşim hedefiyle tutarlıdır. Bina bitişini ölçmek için `Result.seconds` doğrudan kullanılırsa bu örnekte 813 saniye erken sonuç alınır.

**Doğrulama farkı.** Bellekteki sentetik HTML satırına `6 11 4 5` verildiğinde `decode` ve `calculate` başarılı oldu. İkinci alan yalnızca arama dışında bırakıldı. `provider.plan_values` ve `vision.validate` aynı listeyi reddeder. Desteklenen seviye ve köy dağılımı kuralları giriş yolları arasında açıkça tanımlanmalıdır.

| Öncelik | Önerilen geliştirme | Kullanılacak mevcut işlevler ve kabul ölçütü |
|---|---|---|
| 1 | Bina hedefini yerleşimden ayır | `search.expand` ve `engine.simulate` içindeki hedef koşulunu ayrıştır. Köy, bina türü, konum, mevcut ve hedef seviye tanımlansın. Hedef bina tamamlanınca süre dursun. Mevcut yerleşim sonuçları korunsun. |
| 2 | Ortak doğrulama ve konum kimliği kur | `provider.prepare`, `dashboard.snapshot`, `vision.inputs`, `collector.decode`. Aynı türde iki alan, aktif sıra, yanlış köy, eski stok, çelişen kuyruk ve bilinmeyen seviye ayrı sınansın. Ekran sırası kalıcı bina kimliği sayılmasın. |
| 3 | Çok seviyeli sıralar üret | `catalog.level/upgrade/duration`, `engine.wait_time`, `optimizer.optimize`. Aynı binada ardışık yükseltmeleri, zorunlu önkoşulları ve kapasite artışlarını değerlendir. Eksik tabloyu tahminle doldurma. Küçük örnekleri tam aramayla karşılaştır. |
| 4 | Sonucu ve gerekçeyi göster | `advice.compare/recommend`, `planning.priority/day_rows`, `Panel.render`. Bekleme sebebi, başlangıç, bitiş, kaynak açığı ve altın ayrı gösterilsin. Kayıt değişince eski öneri ve hatırlatmalar geçersiz olsun. |
| 5 | Plan geçmişi ve sınır testleri ekle | `storage.py` içinde hedef, girdi zamanı, plan sürümü ve adım kaydı tasarla. Eski SQLite dosyalarıyla uyumluluğu, sıfır üretimi, dolu kuyruğu, eşzamanlı bitişi ve bütçe sınırını sentetik verilerle sına. |

**Kapsam sınırı.** `AGENTS.md` oyun içi işlemi, oturum bilgisi eklemeyi ve otomatik veri toplamayı kapsam dışında tutuyor. `SOURCES.md` özel hesaplar için izinli bir API doğrulamadığını belirtiyor. Gelecekte canlı bağlantı düşünülürse önce resmî izin, teknik erişim kapsamı ve proje talimatları değerlendirilmelidir. Bu aşamada önerilen çıktı kullanıcının uygulayacağı çevrimdışı bina planıdır. Çok köylü ortak kültür, kaynak transferi, gelişmiş savunma ve ittifak lojistiği de yol haritasında bekliyor.

İncelemede kaynak kodu, örnekler ve mevcut veritabanı değiştirilmedi. Yeni modül eklenmedi.
