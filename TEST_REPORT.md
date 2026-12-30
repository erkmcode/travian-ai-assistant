# Test raporu

## v0.9.7 • 27 Aralık 2026

14 hedefli test geçti. 7 yeni test hesap izolasyonu, kalıcı roller, eksik ve çelişkili gözlemler, ortak altın, kuyrukların eşzamanlı ilerlemesi, transfer muhasebesi, tüccar dönüşü ve arayüzü kapsar. Diğer 7 kontrol tek köy robotu, ölçeklenebilir navigasyon ve görüntü onay akışını kapsar.

## v0.9.6 • 27 Aralık 2026

47 hedefli test geçti. 17 yeni test (`test_dynamic`) hedefleri, kuyrukları, ücretleri, KP ve kahraman etkilerini, veri güncelliğini, ekranı, robot onayını ve dört süreyi kapsar. Diğer 30 kontrol ikinci köy, bina, robot, arayüz ve görüntü onayıyla ilgilidir. Sentetik veri ve geçici SQLite kullanıldı. Fiziksel F8, canlı oyun, tam regresyon ve paketleme denenmedi.

## v0.9.5 • 27 Aralık 2026

25 farklı hedefli test geçti; atlanan veya başarısız test yok. README/BASLAT içindeki Python315 yorumlayıcısı kullanıldı.

- `test_periodic`: 12 yeni test. Aynı kare, dönemsel tam OCR, ekran/çözünürlük/köy değişimi, manuel kaynağın ayrılması, iptal, kapanış, istatistik, üç hata sınırı ve onaylı verilerin korunması.
- Windows PowerShell ile sentetik piksel bölgelerinde değişiklik/yeniden kullanım ve eski hücrelerin temizlenmesi doğrulandı. Windows OCR ile yerel sentetik dosya ilk kez okundu, dört tekrar atlandı, sonraki okumada tam OCR yapıldı; gözlem zamanı değişmedi. Performans sayıları genel hızlanma ölçümü olarak sunulmaz.
- `test_ui`: 4 test; `test_vision_engine.VisionTests`: `test_schedule`, `test_never_live`, `test_real_decoder_synthetic_images`; `StorageTests`: `test_privacy`, `test_gui_flow`; `StateTests`: `test_identity`, `test_expiry`; `test_screen.ScreenTests.test_review`; `test_vision_delivery.IntegrationTests.test_ui_responsive_and_correction`.

Arayüz açılışı, %100/%125/%150 ölçek, F8 ayarı ve onay akışı geçti. Fiziksel F8 yakalaması, canlı oyun, gerçek karelerde performans kıyaslaması, tam regresyon, ZIP ve EXE işlemleri yapılmadı. Yeni testleri tekrarlamak için `python -m unittest -v test_periodic` kullanılır.

## v0.9.4 • 26 Aralık 2026

27 hedefli test geçti. test_settlement ve test_ui ile test_center, test_screen, test_panel, test_building ve test_vision_delivery içinden ilgili 11 test çalıştırıldı. Sentetik senaryolar, arayüz, veri ayrımı, süreler ve onay akışı kontrol edildi. Canlı oyun, fiziksel F8 yakalaması, tam regresyon ve EXE paketleme yapılmadı.

## v0.9.3 • 26 Aralık 2026

8 hedefli arayüz testi geçti. test_ui içindeki 3 test ile test_gui, test_manual_panel, test_review, test_ui_responsive_and_correction ve test_robot içindeki test_ui çalıştırıldı. Tk ölçeği %100, %125 ve %150 olarak ayarlandı. BASLAT.bat --test başarılı. Açık temada ana pencere, Görüntü Merkezi ve Telegram ayarları açıldı. Fiziksel F8 yakalaması ve gerçek görüntüyle plan aktarımı denenmedi. Tam regresyon ve EXE paketleme yapılmadı.

## v0.9.2 • 26 Aralık 2026

İlk koşuda 84 hedefli test geçti. Simge kütüphanesi ve dinamik konum algılamasından sonra ilgili 42 test geçti. Koşular örtüşür ve toplam 86 farklı test içerir. test_center, test_regional, test_screen, test_spatial, test_vision_engine, test_vision_delivery ve doğrudan ilgili 10 bina, ekonomi, ordu ve robot testi çalıştırıldı. Tam regresyon ve EXE paketleme yapılmadı.

- Gerçek hammadde karesi 2560 × 1392, 61/61. Aynı karenin %125 ölçekli türevi 50/61, kontrast türevi 61/61.
- Gerçek merkez karesi 2560 × 1440. Sınıf, 20/20 seviye, 2/2 boş alan, 4/4 stok, 2/2 kapasite ve iki inşaatın bina, hedef ve süreleri eşleşti. Turuncu rozet ve aktif işten merkez binası doğrulandı. Sur ve askerî üs yuvaları geometrik olarak ayrıldı. Bu iki yuvaya bina türü atanmadı. Öğretim öncesi diğer 19 tür belirsiz. %125 ölçekli ve düşük kontrastlı türevlerde 20 seviye eşleşti. Öğretilen merkez simgesi iki türevde de bulundu. Tek kalibrasyon karesinden genel bina doğruluğu çıkarılamaz.
- Sentetik PNG ile iki ayrı depo ve boş alan okundu. Geçici SQLite, çelişki, kimlik, profil, eksik girdi ve arayüz sınandı. Ortak kütüphanede iki örnek, yer değiştirme, düzeltme ve eşit puanda atama yapmama test edildi. İki gerçek karenin saatleri yalnız ayrı bir sentetik senaryoda eşitlendi. Merkez 18 → 19 → 20 planında 13.883 saniyelik ikinci sayaç birikimli doğrulandı. Yeni kaynak maliyeti ve altın harcaması sıfırdı.
- Yerel tekrar için `python -m unittest -v test_center test_regional` çalıştırılır. Özel PNG ve JSON dosyaları dağıtım dışıdır.

## v0.9.1 • 26 Aralık 2026

54 hedefli test geçti. Kapsam test_screen, test_spatial, test_vision_engine ve test_vision_delivery içindeki OCR, ekran, konum, onay ve veri doğrulama testleri ile 7 yeni test_regional testidir. Tam regresyon ve EXE üretimi yapılmadı.

Yerel tekrar için proje kökünde README’deki yorumlayıcıyla `python -m unittest -v test_regional` çalıştırılır. Özel PNG ve elle okunmuş JSON referansı yoksa gerçek görüntü testleri atlanır. Tek gerçek kare International 31, Galya 3×, Türkçe Edge, 2560 × 1392. Aynı kare kalibrasyonda kullanıldı.

| Kategori | Doğru | Yanlış | Eksik | Belirsiz |
|---|---:|---:|---:|---:|
| Ekran | 1 | 0 | 0 | 0 |
| Stok | 4 | 0 | 0 | 0 |
| Saatlik üretim | 4 | 0 | 0 | 0 |
| Depo ve ambar | 2 | 0 | 0 | 0 |
| Serbest tahıl | 1 | 0 | 0 | 0 |
| Alan türü, konumu ve seviyesi | 18 | 0 | 0 | 0 |
| Asker | 5 | 0 | 0 | 0 |
| Hayvan | 8 | 0 | 0 | 0 |
| İnşaat | 6 | 0 | 0 | 0 |
| Oyuncu ve köyler | 10 | 0 | 0 | 0 |
| Altın ve gümüş | 2 | 0 | 0 | 0 |
| Toplam | 61 | 0 | 0 | 0 |

Doğruluk 61/61 = %100. Alan başına tür, seviye ve konum birlikte (eksen başına 4 piksel tolerans), birlik başına tür ve adet birlikte sayıldı. Her inşaat için bina, hedef ve kalan saniye ayrı sayıldı. Kimlik grubunda oyuncu, köy, nüfus, seçili köy, üç ad ve üç koordinat çifti var. Çelişkiler belirsiz sütununa dahildir.

Aynı karenin türevleri bağımsız örnek değildir. Yaklaşık %10 düşük kontrastta 61/61, %125 ölçekte 50/61 (%81,97) doğru. Ölçekli kopyada 0 yanlış, 2 eksik, 9 belirsiz sonuç vardı. Depo kapasitesi, iki süre ve sekiz kimlik/liste verisi doğrulanamadı. Aktarım engellendi.

## v0.9.0

Önceki 235 test ve test_robot.py içinde 44 yeni test. Ana koşu python -m unittest -v ile yürütülür. İki tarayıcı testi TRAVIAN_BROWSER_TEST=1 ile ayrıca çalıştırılır. python -m travian --detail mevcut planlayıcı örneğini denetler. Windows paketinin --test seçeneği sentetik robotu, paneli ve eski uzmanlık sekmelerini açar. --ocr-test Windows OCR denetimini yapar.

Yeni sınamalar modları, onay bağını, yanlış konum ve seviye kontrollerini, kayıp kuyruğu, yinelenen işlemleri, kesintileri, bütçeleri, SQLite ve Tk olay döngüsünü kapsar. Beklenmeyen kapanma, oturum yarıda bırakılıp aynı günlükle yeni denetleyici oluşturularak modellenir. Süre ve OCR ölçümleri ayrı belgelenmiştir. İnceleme ZIP dosyasında results dizini gerçek koşu çıktılarını içerir.

## v0.8.0

Mevcut 196 teste test_vision_engine.py içinde 26, test_vision_delivery.py içinde 13 test eklendi. Toplam 235 test bulunur. Olağan koşu için python -m unittest -v ve python -m travian --detail kullanın. EXE için --test ve --ocr-test seçenekleri vardır.

Sağlayıcı değişimi, dış aktarım engeli, zaman aşımı, Tk olay döngüsü, elle düzeltme, eski SQLite ve üç motorun gerçek plan kaydı test edilir. [Görüntü ölçümleri](VISION_ACCURACY_REPORT.md) ayrı değerlendirilir. Sentetik PNG ve JPEG, Windows OCR, tekrar kontrolü, dört çözünürlükte geometri, zamanlama, kimlik, süre, çelişki, Tkinter ve geçici SQLite kayıtları kapsanır. Chromium testi TRAVIAN_BROWSER_TEST=1 ile ayrıca çalışır. Kısıtlı ortamda başlatma zaman aşımına uğradı ve dışarıda geçti. Gerçek oyun ekranı veya hesap kullanılmadı.

## v0.7.0

## v0.7.0 • 25 Aralık 2026

Başlangıç koşusunda 151 testin 150'si geçti, isteğe bağlı Chromium testi atlandı. Kurtarılan 10.000 birliklik test yetersiz tahıl nedeniyle durdu. Yalnızca sentetik testin üretimi artırıldı. Negatif tahıl ve rezerv hataları ayrıca sınandı.

Son kodda Windows Python 3.15 ile TRAVIAN_BROWSER_TEST=1 ve python -m unittest -v çalıştırıldı. 196 test 29,673 saniyede geçti. Atlanan, başarısız veya hatalı test yok. Kısıtlı ortamda Chromium açılışı zaman aşımına uğradı, normal Windows izinleriyle çevrimdışı HTML testi geçti. python -m travian --detail çıkışı 0. Travian070.exe --test ve --ocr-test çıkışları 0. İlk deneme sentetik asker hesabını da içerir.

45 askerî testin içinde beş kuyruk, birikimli bakım, sınır anında premium bitişi, inşaat ve araştırma, hedefler, profil seçenekleri, iptal, SQLite, arayüz ve tam tarama bulunur. İki küçük tarama genel optimum kanıtı değildir. İnceleme arşivindeki results dizini gerçek koşu çıktısını içerir.

## Önceki sürüm kayıtları

# Test raporu • v0.6.0

## v0.6.0 • Ekonomik strateji

Kod sonrası python -m unittest -v koşusu 22,721 sn sürdü. 150 başarılı, 0 hata, 0 başarısız ve 1 atlanan. TRAVIAN_BROWSER_TEST=1 ile test_collector.LocalTests.test_chromium_panel ayrıca 5,227 sn içinde geçti. Toplam 151 farklı test geçti. Eski 126 test değiştirilmedi. python -m travian --detail çıkış 0 ve --auto 1.141 geçerli sıra. Travian060.exe --test ve --ocr-test çıkışları 0.

İlk koşularda ondalık katalog değerleri ile kesir hesabı ve örnek hedef türü uyuşmazlıkları bulundu. Ortak hesap kesirli hale getirildi, yeni test girdisi ekonomik hedef olarak düzeltildi. test_economy.py kapasite, alternatif önkoşul, birleşik bonus, tahıl, rezerv, kuyruk, eğitim, premium, yedi ufuk, özel süre, dokuz ölçüt, iptal, sınırlar, tek adımlık tam tarama, panel ve geçici SQLite sınamalarını içerir. Gerçek hesap kullanılmadı.

## Önceki sürüm kayıtları

## v0.5.0 • 25 Aralık 2026

Kod sonrası python -m unittest -v koşusu 19,872 saniyede 125 başarılı, 0 başarısız, 0 hata, 1 atlanan test verdi. TRAVIAN_BROWSER_TEST=1 ile test_collector.LocalTests.test_chromium_panel 5,048 saniyede geçti. Toplam 100 eski ve 26 yeni test başarılı. Ayrı koşular birlikte değerlendirildiğinde atlanan test kalmadı.

İlk denemede UniqueInAccount koşulu saray konumunu yanlış engelledi. Hesap çapındaki doğrulama yerel köy kontrolünden ayrıldı. test_knowledge.py eski 220 kaydı, toplam 995 seviyeyi, üretim ayrımını, tahılı, birlikleri, köyleri, bonus rotasını, konumları, sürümü, arayüzü ve eski SQLite sonuçlarını sınar. Bonus birleşimi örnekleri sentetik model testidir. Seviye 0 testinde beklenen davranış eksik veri hatasıdır.

python -m travian --detail çıkış 0, --auto 1.141 geçerli sıra, travian.gui --test başarılı. PyInstaller 6.22.3 paketi Travian050.exe --test ve --ocr-test için çıkış 0 verdi. Canlı hesap kullanılmadı.

## Arşiv • v0.4.0


25 Aralık 2026, Windows x64, Python 3.15.3, Tk 9.0, SQLite 3.53.4, Playwright 1.66.1. Testler proje kökünden README yorumlayıcısıyla yürütüldü. Oyun hesabı kullanılmadı, gerçek Telegram mesajı gönderilmedi. Kaynak veritabanı ile değişiklik öncesi ZIP içindeki kopya bayt bayt aynı çıktı.

## Sonuçlar

| Koşu | Geçti | Başarısız | Hata | Atlandı | Süre |
|---|---:|---:|---:|---:|---:|
| Varsayılan unittest, kod tamamlandıktan sonra | 99 | 0 | 0 | 1 | 17,068 sn |
| Ayrı etkinleştirilen Chromium panel testi | 1 | 0 | 0 | 0 | 5,860 sn |
| Farklı testlerin toplamı | 100 | 0 | 0 | 0 | İki koşu |

Mevcut 64 test dosyaları değiştirilmeden geçti. 36 yeni test `test_building.py` içindedir. İlk geliştirme koşularında konum test yardımcısındaki parametre çakışması, kapasiteyi aşmayan ambar senaryosu ve tek yükseltmede taşma bekleyen hatalı test düzeltildi. Sonuçlar düzeltmelerden sonraki ölçümlerdir.

- `python -m travian --detail` çıkış 0. Sentetik Üretim 03:52:18 ve 0 altın, Hızlandırma 03:52:18 ve 3 altın, Doğrudan 06:00:00 ve 0 altın.
- `python -m travian --auto` 1.141 geçerli, 0 hesaplanamayan sıra. Tuğla 7, köşk 10, üç göçmen. Varış 27:05:30, ek altın 0.
- `python -m travian.gui --test` başarılı. `--ocr-test` 1280, 1920, 2560 genişlik ve 2560×1392 sentetik yerleşimde sekizer alan döndürdü.
- `PAKETLE.bat` PyInstaller 6.22.3 ile başarılı. `dist/Travian040/Travian040.exe` için gizli pencerede `--test` ve `--ocr-test` çıkış 0. `dist/Travian040.zip` içindeki 335 dosyanın ZIP bütünlük kontrolü geçti. SQLite dosyası pakete eklenmedi.
- Yeni panel testi geçici veritabanında 8. sekmeyi açar, planı hesaplar, gösterilen sonucu ve girdi değişince temizlendiğini denetler. Eski şema testinde kayıt korunur, iki plan sürümü ve adımları yazılır. Ekran değişikliği ve yaş sınırı ayrı denetlenir.
- `test_arrival` yerleşim varışını 1.800, depo 8 bitişini 2.613 saniye doğrular. `test_exact_small` merkez 5 → 8 için sekiz hızlandırma maskesini 0, 2 ve 4 altın bütçelerinde bağımsız tarar. Büyük aramalar için tamlık iddiası yoktur.
- Diğer yeni kontroller çok seviyeli hedef, tamamlanmış hedef, kaynak kıtlığı, sıfır üretim, kapasite, depo ve ambar, aktif iş, negatif tahıl, altın, eski gözlem, kimlik, konum, aynı türden iki bina, seviye 11, başkent, eksik tablo ve stok, önkoşul, 18 alan, üretim hedefi, süre/düğüm/bellek sınırları ve sentetik işlem denetimlerini kapsar.

## Performans

`BuildingTests.setUp()` sentetik köyü kullanıldı. `plan` beş kez çağrıldı. Tablo iç arama süresinin medyanını, düğüm sayısını ve ayrı bir `tracemalloc` koşusundaki Python tahsislerinin tepe değerini gösterir. Arayüz ve SQLite gecikmesi bu ölçümün dışındadır.

| Hedef | Altın sınırı | Medyan | Düğüm | Ölçülen tepe | Bütçe tahmini |
|---|---:|---:|---:|---:|---:|
| Merkez 5 → 6 | 0 | 0,36 ms | 14 | 41.206 B | 81.920 B |
| Merkez 5 → 20 | 2 | 48,15 ms | 1.501 | 508.021 B | 704.512 B |
| Tüm alanlar en az 5 | 0 | 1,96 ms | 66 | 68.459 B | 262.144 B |

Üç koşuda da arama sınırına ulaşılmadı. Donanım, yük ve zaman bütçesi değişirse sonuçlar değişebilir. Ölçüm tüm süreç belleğini kapsamaz.

## Tekrarlama

```powershell
$py = "$HOME\AppData\Local\Programs\Python\Python315\python.exe"
& $py -m unittest -v
& $py -m travian --detail
& $py -m travian --auto
& $py -m travian.gui --test
& $py -m travian.gui --ocr-test
$env:TRAVIAN_BROWSER_TEST = "1"
& $py -m unittest -v test_collector.LocalTests.test_chromium_panel
Remove-Item Env:TRAVIAN_BROWSER_TEST
```

Chromium testi normal Windows izinlerinde yalnız yerel HTML ve geçici SQLite kullanır. Canlı sunucu süreleri, gerçek ekran düzeni ve Telegram teslimi doğrulanmadı.
