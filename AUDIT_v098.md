# Travian AI Assistant • v1.0 öncesi sistem denetimi

27 Aralık 2026 · Windows, Python 3.15.3, Tk, SQLite · İncelenen sürüm **v0.9.7**

**Karar — v1.0 geçişini bekletin.** Hesap toplamlarına sentetik veri girebiliyor. Bellek içi açılış çöküyor. Kuyruk doğrulama ve zamanlama hataları, geçersiz bir planın uygulanabilir görünmesine yol açıyor. Dosya tabanlı yerel açılış ve kapanış başarılıydı. Mevcut kayıtlarda veri kaybı saptanmadı.

| Benzersiz otomatik test | Başarılı | Başarısız | Sonuçsuz | P0 | P1 | P2 | P3 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 354 | 352 | 2 | 0 | 2 | 6 | 5 | 1 |

Denetim kodu, testleri ve sürüm numarasını değiştirmedi. Tüm hesaplama deneyleri yereldi. İnternet araştırması, canlı oyun işlemi ve EXE üretimi yapılmadı. Dosya adlarındaki v098 denetim etiketidir.

## Yedekler ve kayıtların okunabilirliği

- `backup_v097/source_v097.zip` içindeki 159 dosyanın CRC kontrolü ve çalışma diziniyle bayt karşılaştırması başarılı. SHA-256 değeri `a020c954a55a2dc9b1e90da52852b4448cf784c6ce43cba91ca307ad5598980f`.
- `backup_v097/panel_v097.sqlite3` salt okunur kaynak bağlantısından SQLite yedekleme API'siyle oluşturuldu. Kaynak ve kopyada `integrity_check` sonucu `ok`, yabancı anahtar ihlali sıfır. 14 tablonun satırları bire bir eşleşti. Denetim öncesi ve sonrasında asıl dosyanın SHA-256 değeri aynıydı.
- Geçici kopyada kayıtlı form, onaylı köy durumu, gözlem geçmişi, robot oturumları, işlemler ve JSON alanları okunabildi. `vision_profiles` boştu. Mevcut öğrenilmiş simge bulunmadığı için kişisel simge geri yüklemesi sınanamadı. Geçici veritabanındaki simge öğrenme ve yeniden okuma testleri geçti.
- Yedekler yerelde kalmalıdır. İnceleme paketinden veritabanları, özel OCR görüntüleri ve referansları, oturum kayıtları, eski arşivler ve hesap tanımlayıcısı bulunan eski test raporu çıkarıldı. Özel görüntü gerektiren testler paylaşım paketinde tek başına yeniden çalışmaz.

## Tam regresyon

Kaynak yedeğinden çıkarılan geçici dizinde yerel özel OCR örnekleri de kullanıldı. 24 test modülü keşfedildi. Ek ölçümler ve tekrar koşuları test sayısına eklenmedi.

| Koşu | Sonuç |
|---|---|
| `python -B -X utf8 -m unittest discover -v` | 95,706 sn içinde 354 test. 350 başarılı, 1 doğrulama hatası, 1 çalışma zamanı hatası, 2 isteğe bağlı Chromium testi atlandı. |
| `TRAVIAN_BROWSER_TEST=1` ile ayrı süreçler | `test_collector.LocalTests.test_chromium_panel` ve `test_robot.RobotTests.test_playwright` çevrimdışı yerel HTML üzerinde geçti. Süreler 7,673 ve 1,758 sn. |
| İki başarısız testin ayrı tekrarı | Aynı iki hata tekrarlandı. Panelin `python -m travian.gui --test` yolu da çıkış kodu 1 verdi. |

İlk Chromium etkin toplu deneme robot testleri sırasında 243 başarıdan sonra ilerlemedi ve sonlandırıldı. Kesin neden belirlenemedi. Yukarıdaki tamamlanmış koşular tüm test kimliklerini kapsıyor. Tarayıcı etkin tek süreçte kesintisiz geçiş doğrulanmadı.

| Başarısız test | Gözlem | Bulgu |
|---|---|---|
| `test_spatial.PositionTests.test_ocr_review` | Panel kurulurken `sqlite3.OperationalError: no such table: screen_values`. Önizleme kontrollerine ulaşılmadı. | P0-02 |
| `test_center.PrivateChecks.test_transfer_ui` | Süre aynı değerin saat, dakika ve saniye biçiminde gösterimi. Test ham saniye metni bekliyor. Bu satırın sonraki doğrulamaları çalışmadı. | P2-01 |

## Bulgular ve düzeltme önerileri

Önem düzeyi etkinin kapsamına göre verildi. Aşağıdaki düzeltmeler uygulanmadı. Deneyler aksi belirtilmedikçe sentetik girdilerle tekrarlandı.

### P0 · Kritik

| No ve dosya | Neden ve kanıt | Etki | Öneri |
|---|---|---|---|
| P0-01 · `travian/storage.py` — `_observe`, `account_villages` · `multi_village.py` — `overview` · `account_tab.py` — `refresh` | Kaynak sınıfı tek köyde denetleniyor. Aynı sunucu ve oyuncu altında A köyüne Pencere etiketiyle 100, B köyüne Dizi • Sentetik etiketiyle 900 odun kaydedildi. SQLite üzerinden hesap özeti 1.000 ve 2/2 kapsam döndürdü. | Örnek stok onaylı hesap toplamına katılıyor. Gerçek kaynak ihtiyacı ve transfer tarafları yanlış değerlendirilebilir. | Hesap ve köy seçiminde kaynak türünü koruyun. Farklı sınıfları toplam, öneri ve transfer öncesinde ayırın. Eski belirsiz kayıtları kullanıcıya doğrulatın. |
| P0-02 · `travian/storage.py` 101–126 · `gui.py` — `Panel.show`, `--test` · `account_tab.py` 139 | `screen_records` tabloyu kurup bağlantıyı kapatıyor. `screen_profiles` ikinci bir `:memory:` bağlantısında tabloyu sorguluyor. | Bellek içi açılış yakalanmamış hatayla sonlanıyor. Başlatıcı panel testi ve OCR önizleme testi engelleniyor. Normal dosyalı açılışta tekrarlanmadı. | Şema ve okuma için aynı bağlantı ömrünü kullanın. Bellek içi ve dosyalı iki açılışı da test edin. |

### P1 · Temel işlevler

| No ve dosya | Neden ve kanıt | Etki | Öneri |
|---|---|---|---|
| P1-01 · `travian/approved.py` — `active` · `settlement_tab.py` 36–40, 59–93 · `dynamic_tab.py` — `verified` | Basit kuyruk dönüşümü hedefi mevcut seviyeye bir ekleyerek türetiyor. Depo 7, bildirilen hedef 10, farklı kareden 240 sn için `active` hata verdi. `verified` depo 8 ve 240 sn üretti, `scout` öneri verdi. | İlişkisiz iki kayıt geçerli inşaata dönüşüyor. | Basit kuyrukta kare, hedef ve konum denetimini ortaklaştırın. Çelişkide öneriyi durdurun. |
| P1-02 · `travian/settlement.py` 53, 115–135 · `dynamic.py` — `check_job` | Köşk ve saray çakışması ilk seviyelerle sınanıyor. İkisi de 0, merkez 6, elçilik 1, saray izni açıkken sırayla 10'ar saniyelik köşk 1 ve saray 1 kabul edildi. Son durumda ikisi de 1 oldu. | Geçersiz köy durumundan üretim, KP ve yerleşim tahmini yapılabiliyor. | Her kuyruk adımını, başlangıcında geçerli olacak seviyeler ve karşılıklı dışlama kurallarıyla doğrulayın. |
| P1-03 · `travian/approved.py` 198–202 · `economy.py` — `initial` | Köy zamanı en eski temel alandan alınıyor. Yalnız kapasite 120 sn eski, yeni göçmen eğitimi 300 sn iken ekonomi başlangıcı 180 sn verdi. Yerleşim girdisi 300 sn kaldı. Alanların süre sınırları dolmamıştı. | Eğitim ve ek tahıl tüketimi 120 sn erken başlatılabiliyor. | Eğitim gözlem zamanını ayrı taşıyın ve geçen süreyi bir kez düşün. Premium bitiş zamanını da kendi zaman damgasıyla sınayın. |
| P1-04 · `travian/account_tab.py` — `scout`, `advise` · `dynamic.py` — `explain` | Hesap ekranı karar zamanını atıp `explain(opt,0)` çağırıyor. 600 sn etkin depo ile büyüme önerisinin gerçek plan aralığı 00:10:00–00:56:10 iken çıktı 00:00:00–00:46:10 oldu. Önbellek anahtarı kalan süreyi de izlemiyor. | Meşgul kuyruk hemen kullanılabilir görünüyor. | Karar anını seçenekle taşıyın. Süreli olaylarda önbelleği ilgili köyün bir sonraki değişiminde yenileyin. |
| P1-05 · `travian/account_tab.py` — `transfer` · `multi_village.py` — `check_transfer`, `simulate` | Liste her satırı aynı ilk stokla inceliyor. Tek tüccar, 500 kapasite, 30 sn gidiş, 45 sn dönüş ile aynı anda iki adet 500 odun sevki arayüze eklendi. Simülasyon ikinci sevki reddetti. | Olanaksız transfer önerisi listeleniyor. Onaylı hesapta sentetik robot denetimi de kullanılamıyor. | Listeyi ortak bir zaman çizelgesinde stok, rezerv, yoldaki yük, kapasite ve tüccar dönüşüyle birlikte doğrulayın. |
| P1-06 · `travian/multi_village.py` — `simulate` · `simulator.py` — `__init__`, `check` · `dynamic.py` — `robot_options` | Başlangıç inşaatı `state.pending` içinde, olay seçimi yalnız `active` alanına bakıyor. İki örnek köyden ilkinde orman 6→7 için 200 sn kalan süre verilince yürütücü yeni adımı reddetti. | Önceden ödenmiş aktif işlemi olan çoklu senaryo duruyor. Hazır örnek çiftinde kuyruk başlangıçta boş. | Mevcut işin bitişini ilk olaylara alın. Yeniden ücret almadan bitirin, ardından o köyü planlayın. |

### P2 · Entegrasyon, performans ve kullanılabilirlik

| No ve dosya | Neden ve kanıt | Etki | Öneri |
|---|---|---|---|
| P2-01 · `test_center.py` 315 · `travian/screen.py` | Test, görüntülenen süreyi sayısal saniye dizgesiyle karşılaştırıyor. Ayrı koşuda da iki biçim aynı süreyi ifade etti. | Regresyon kırmızı kalıyor ve testin son kısmı çalışmıyor. | Ham saniye değerini veri katmanında, ekrandaki saat biçimini ayrıca kesin eşitlikle sınayın. |
| P2-02 · `travian/account_tab.py` 68–75 · `ui.py` | Tablo dört satır yüksekliğinde ve dikey çubuğa bağlı değil. Altı köyde görünür aralık 0–0,667. 1366×768 açık temada stok metni %125 ve %150 Tk ölçeğinde sütunu aşıyor. | Kalan köylerin ve kesilen rakamların görülmesi zorlaşıyor. | Tabloya kaydırma çubukları bağlayın. Asgari sütun genişliğini etkin yazı tipiyle ölçün. |
| P2-03 · `travian/account_tab.py` — `simulate` · `multi_village.py` | Uzun hesap doğrudan Tk düğme çağrısında yürütülüyor. 168 saatlik örneğin yalnız motor süresi 4,997 sn. | Bu sırada Tk olayları gecikebilir. | Mevcut arka plan çalışma ve sonuç yoklama düzenini kullanın. Pencere kapatıldığında eski sonuçları uygulamayın. |
| P2-04 · `travian/account_tab.py` — `refresh`, `get_role` · `storage.py` — `account_villages`, `village_roles` | Profil listesi yeniden okunuyor. Her rol okuması bağlantı ve şema kontrolü açıyor. Altı köyün tek yenilemesinde 12 bağlantı sayıldı. | Köy sayısı arttıkça gezinme maliyeti artıyor. | Profil ve rolleri tek yenileme içinde toplu okuyun. Değişen rolü geçersiz kılın. |
| P2-05 · `travian/army.py` 97–126 · `army_planner.py` · `settlement.py` 16–27 | Ordu motoru genel kayıt durumuna bakarak teyitsiz Falanks maliyetini kullanıyor. Yerleşim aynı birim için onaylı maliyet istiyor fakat elle girilen dört sıfırı da kabul etti. Kışla 5'te 228 sn süren ücretsiz eğitim oluştu. | Aynı birim farklı bütçe sonuçları verebiliyor. Ordu ekranındaki ikincil kaynak uyarısı bu farkı açıklamıyor. | Maliyetin güven durumunu ayrı taşıyın. Eksik veya sıfır vektörü açık dayanak olmadan harcama hesabına sokmayın. |

### P3 · Görsel tutarlılık

| No ve dosya | Neden ve kanıt | Etki | Öneri |
|---|---|---|---|
| P3-01 · `travian/robot_tab.py` 15–46 · `account_tab.py` — `load_role` | Robot çalışma, bekleme ve bitiş alanları ham saniye kullanıyor. Köy ayrıntısı kuyruk nesnelerini ve eksik alanları doğrudan yazıyor. | Uzun süreleri karşılaştırmak güç, kullanıcıya `None` veya ham liste görünebiliyor. | Sonuçlarda ortak `clock` biçimini ve eksik alanlarda açıklayıcı Türkçe metni kullanın. Saniye ile girilen alanların birimini koruyun. |

## Hesaplama ve entegrasyon kapsamı

| İncelenen akış | Sınanan davranış ve sonuç |
|---|---|
| Hammadde → stok → bina ve ekonomi | `engine.py`, `goals.py`, `building_planner.py`, `economy.py` ve katalog akışında rezerv, negatif tahıl, taşma, depo ve ambar, etkin iş, ön koşul, süre, premium bitişi ve hızın iki kez uygulanması testleri geçti. Ödenmiş kuyrukların standart örneklerinde ikinci harcama görülmedi. Farklı zaman damgaları için P1-03 geçerli. |
| Ordu → eğitim → tüketim | `army.py` ve `army_planner.py` için beş kanal, eğitim süresi, tüketim ve araştırma sınamaları geçti. Birim maliyeti için P2-05 geçerli. |
| İkinci köy → KP, kutlama, kahraman, görev ve göçmen | `test_settlement` ve `test_dynamic` içinde hesap ve köy KP ayrımı, başlangıç ve bitiş ödülü, kapsam ve kimlik başına tek görev ödülü, kahraman üretim farkı, envanter, göçmen ve altın sınırı geçti. Bunlar senaryo içi kontrollerdir. |
| Roma ve Galya 3× | Ek deneyde 120 sn depo ve 60 sn orman işi Roma paralellik onayıyla birlikte başladı. Galya'da orman 120. saniyede başladı. Galya paralellik isteği reddedildi. Genel bina ve ekonomi planlayıcısı Galya 3× ile sınırlı. Roma kapsamı yerleşim ve dinamik senaryolarla sınırlı. |
| Dinamik karar → robot | Yedi hedef, özel ağırlık, tekrarlanabilirlik, eksik veya eski gözlem, onay ve tekrar başlatma testleri geçti. Tek köyde 6, 24, 72, 168 saat sonunda sırasıyla 2, 2, 6, 14 eğitim, KP ve stok sınırları doğrulandı. Gözlemden gelen çelişkiler ve hesap zamanlaması için P1-01–04 geçerli. |
| Çoklu köy → transfer | İki köyün eşzamanlı gelişimi, ortak altın, KP toplamı, teslim edilen yük ve kaynak korunumu geçti. 30 sn gidiş ve 45 sn dönüşte yeniden çıkış 74. saniyede reddedildi, 75. saniyede kabul edildi. Liste ve dolu başlangıç kuyruğu için P1-05–06 geçerli. |
| OCR → sınıflandırma → onay → SQLite | `frames.py`, `regional.py`, `center.py`, `symbols.py`, `screen.py`, `storage.py` ve `village_state.py` incelendi. Özel yerel kare, sentetik örnek, konum, belirsiz değer, aynı köyde kaynak ayrımı, simge öğrenme, periyodik tekrar atlama, yeniden okuma, iptal ve kapanış sınamaları yapıldı. İki başarısız test yukarıda ayrı gösterildi. |

### Yerel performans

Tek ölçüm, iki sentetik köy, ekonomi ve savunma rolleri, ortak 2 altın sınırı, transfersiz. Süreler motor çağrısını kapsıyor. Ölçümler diğer bilgisayarlar için hız garantisi vermez.

| Ufuk | Motor süresi | Tamamlanan işlem | Falanks | Harcanan altın |
|---:|---:|---:|---:|---:|
| 6 saat | 0,336 sn | 45 | 33 | 2 |
| 24 saat | 1,098 sn | 129 | 100 | 2 |
| 72 saat | 2,894 sn | 352 | 300 | 2 |
| 168 saat | 4,997 sn | 659 | 557 | 2 |

Motor olay geldikçe ilgili köyün adaylarını yeniliyor. Ortak altın değişiminde boş köyler yeniden değerlendiriliyor. Arayüzdeki tekrarlı depolama erişimi P2-04'te ölçüldü. Çoklu robot hazır sentetik köy çiftini, köy başına bir etkin işlemi, Falanks ve Kılıçlı eğitimini destekliyor. Onaylı hesap önerileri altınsız. Gerçek hesaba robot uygulaması yapılmadı.

## Arayüz ve manuel doğrulama

Geçici veritabanı kopyalarında açık ve koyu temada altı panel açılışı ve kapanışı, 18 sayfa × 3 pencere boyutu × 3 Tk ölçeği × 2 tema ile 324 yerleşim kontrolü yapıldı. Tk görünürlüğü ve asgari genişlik kontrolünde boş sayfa veya geri çağrı hatası saptanmadı. Ekran analizi penceresi de açıldı. Bunlar programatik geometri ölçümleridir. Fiziksel Windows DPI ve görsel okunabilirlik bekliyor.

| Pencere boyutu | %100 | %125 | %150 |
|---|---:|---:|---:|
| 800×600 | 16 | 17 | 17 |
| 1366×768 | 0 | 1 | 5 |
| 1920×1080 | 0 | 0 | 0 |

Hücreler her temada yatay kaydırma gerektiren sayfa sayısını gösterir. Ayrı açık tema ölçümünde 1366×768 stok metni ve sütun genişliği %100'de 140/166, %125'te 175/165, %150'de 210/181 piksel oldu. Genel Bakış'ta onaylı köy kartları görünürken hesap seçicisi sentetik örnekle açılabiliyor. İki kaynak başlığının birlikte anlaşılırlığı manuel incelenmeli.

### Bekleyen manuel kontroller

- [ ] Gerçek Windows %100, %125 ve %150 ölçeklerde iki temayı, farklı çözünürlükleri ve monitörler arasında taşımayı sınayın. Sekme, odak, seçili satır, kontrast, kesilen yazı, boş alan, en küçük pencere ve açılır diyalogları gözle kontrol edin.
- [ ] Altı ve daha fazla köyle tekerlek, klavye, yatay ve dikey kaydırma, son satır erişimi, uzun Türkçe adlar, rol ve hesap geçişleri ile düğmeleri tek tek deneyin. Eski önerilerin ekranda kalmadığını doğrulayın.
- [ ] Onaylı, sentetik, manuel ve tahmini veri etiketlerini yan yana inceleyin. Tüm süre sonuçlarında saat, dakika ve saniye biçimini, 24 saati aşan süreleri ve gün devrini kontrol edin.
- [ ] İzinli yerel test penceresinde F8, odak kaybı, kısayol çakışması, OCR önizleme, ret, onay, simge öğretimi, yeniden açılış ve periyodik analiz sırasında kapanışı deneyin. Canlı oyun kullanmayın.
- [ ] Windows başlatıcısıyla normal açılış, uzun hesap sırasında tepki ve kapanış sonrasında kalan süreçleri gözleyin. Chromium açık toplu koşunun duraklamasını süreç günlüğüyle araştırın.

## Doğrulanmamış oyun ve katalog verileri

Yalnız yerel `travian/data/knowledge.json`, `buildings.json`, `standard.json` ve `DATA_VALIDATION_REPORT.md` incelendi. Katalogda 49 bina türü, 995 seviye ve 5 hız profili doğrulanmış olarak etiketli. 18 Aralık 2026 tarihli yerel standart Galya 3× profilinde üretim çarpanı 3, inşaat ve eğitim böleni 3, hareket çarpanı 2. Bu denetimde oyun sunucusuyla yeniden karşılaştırma yapılmadı.

- 70 birimde maliyet durumu `UNVERIFIED`. Diğer niteliklerde 69 kayıt `CROSS_CHECKED`. Sparta Eforu (`spartans-9`) 1× seviye 1 eğitim süresi 28.800 veya 77.550 sn olarak çelişkili. Kayıt hesap için engelli.
- Araştırma koşulları, maliyet ve süreleri, akademi ve demirci yükseltme maliyetleri ve formülleri eksik. Büyük eğitim binalarında üç kat maliyet, hareket ve bakım istisnaları ayrıca teyit bekliyor.
- Seviye 0 alan üretimi, bonus uygulama sırası, sunucu yuvarlaması, serbest tahıl istisnaları ve özel dünya kuralları açık. Roma paralellik izni ve Roma göçmen maliyeti senaryo girdisine bağlı.
- Kutlama süresi, bedeli ve KP'nin verilme anı, kahraman gelişim eşikleri, görev ödülleri ve koşulları, tüccar kapasitesi, müsait sayı ve yol süreleri girilen senaryoya bağlı. Sentetik değerler gerçek oyun kanıtı sağlamaz.
- Yedi halk özeti (Roma, Cermen, Galya, Mısır, Hun, Sparta, Viking) ve 15 strateji yorumu teyitsiz. Karar puanları ve sınırlı aramalar matematiksel optimum garantisi vermez.

## Önerilen düzeltme sırası ve geçiş koşulları

1. P0-01 kaynak ayrımını ve P0-02 açılışı düzeltin. Eski kayıtları değiştirmeden yedekten geri okuma ve iki farklı kaynak sınıfı için test ekleyin.
2. P1-01–04 kuyruk, ön koşul ve zaman hesaplarını ortak doğrulamadan geçirin. P1-05–06 için transfer listesi ve simülasyonun aynı olayları kabul ettiğini sınayın.
3. P2-01 test sözleşmesini düzeltin. P2-05 maliyet güvenini netleştirin. P2-02–04 ve P3-01 için tablo, uzun hesap, bağlantı sayısı ve süre sunumunu yeniden ölçün.
4. **Geçişi engelleyenler** iki P0, altı P1 ve başarısız regresyondur. Düzeltmelerden sonra tüm testleri, özel OCR örneklerini ve Chromium koşularını yeniden çalıştırın. Kritik manuel DPI, kaynak ayrımı ve kapanış kontrollerini tamamlamadan v1.0 onayı vermeyin.
