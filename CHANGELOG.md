# Değişiklik günlüğü

## v3.4.1 • 1 Ocak 2027

- Çoklu köy özeti, halkı doğrulanmamış gözlemde okunan asker adedini gösterir. Askerî güç ve buna bağlı rol önerisi doğrulanmış halk kanıtı ister.
- Kayıtlı gerçek kaynak ve merkez ekranları hedefli saha kabulünde kullanıldı. Windows paketi `dist/Travian341` hedefinde doğrulandı. [Saha raporu](FIELD_REPORT_v341.md)

## v3.4.0 • 1 Ocak 2027

- Tek klasörlü Windows x64 paketi `dist/Travian340` hedefinde hazırlandı. Standart 3× sentetik ikinci köy planı ve dinamik varış karşılaştırması çalıştırıldı.

## v3.3.0 • 1 Ocak 2027

- Çoklu köy zamanlayıcısı doğrulanmış yeni köyü çalışan hesaba ekliyor. Kalıcı oturum, doğrulanmış makbuzları ve duraklatılan köyleri yeniden açıyor. Yazım öncesi Chromium kopmasında sınırlı yeniden bağlantı denemesi yapılıyor.

## v3.2.0 • 1 Ocak 2027

- Ortak sentetik işlem sözleşmeleri yerel Chromium formu, tek kullanımlık onay ve yeni sonuç gözlemine bağlandı.
- Robot Kontrol Merkezi ve çoklu köy zamanlayıcısı hedef, doğrulama ve sonuç bilgilerini gösterir. Doğrulanmış sentetik makbuzlar deneyim ve öğrenme akışına girer.

## v3.1.0 • 1 Ocak 2027

- Görüntü Merkezi’ne kullanıcı onaylı yerel HTML gözlemi eklendi. Kaynak, etkin köy, gözlem zamanı ve eksik alanlar taslakta görünür.
- HTML, yerel DOM ve OCR için güvenlik duruşu ile kimlik, güncellik ve tutarlılık denetimleri güçlendirildi.
- Onaylı HTML gözlemleri mevcut planlama girdilerine bağlandı. Gerçek ve sentetik profiller ayrı kalır.

## v3.0.1 • 1 Ocak 2027

- Sekiz ana ekrana ortak açık/koyu tema, Segoe UI, ikonlu gezinme ve durumlara duyarlı kontroller uygulandı.
- Robot Kontrol Merkezi altı sekmeye ayrıldı. Özet ve acil durdurma sekmelerin üstünde sabit kaldı.
- Deneyim geçmişine seçili öğrenme profili, okunabilir durumlar, ilerleme ve aday ağırlıkları için açık etkinleştirme onayı eklendi.
- Geçici SQLite ile sekiz GUI kabul akışı ve iki temalı yerleşim denetimi eklendi. Windows x64 hedefi `dist/Travian301` oldu.

## v3.0.0 • 1 Ocak 2027

- Yerel gözlem, karar, yazım güvenliği, çoklu köy, deneyim analizi ve kontrollü öğrenme aynı sürümde birleştirildi.
- Deneyim geçmişinde analiz ve adaptif öğrenme denetimleri ikinci satıra alındı. Denetimler %150 Windows ölçekleme altında görünür kalıyor.
- Windows paketleme hedefi ayrı `dist/Travian300` dizinine alındı.

## v2.8.0 • 31 Aralık 2026

- Yerel Chromium DOM doğrulamasına bir saniyelik sınır eklendi. İptal edilmiş bağlantının geç yanıtı yeni bir işlem başlatamıyor.
- PR #2 C03 doğrulamasında Chromium kanıtı model kilidine alındı ve durdurma kararı ayrı kilitle yazıma bağlandı. Chromium ile model arasındaki garanti sınırı açıklandı.
- 1 Ocak 2027 PR #2 doğrulamasında yerel tarayıcı denetimi yazım sınırına alındı. Güvenlik uyarısı sürüm uyuşmazlığından önce hesabı durduruyor.
- Yerel robotun karar, işlem, makbuz analizi ve öğrenme durumu aynı oturum özetinde gösteriliyor.
- Öğrenilen ağırlıklar 24, 72 ve 168 saatlik hedef kabulünden geçiyor. Güven veya hedef performansı gerilerse önceki uygun sürüme dönülüyor.
- Çoklu köy oturumu yeniden bağlandığında kalıcı makbuzlar eşleştiriliyor. Belirsiz yazımlar yeniden gönderilmiyor.
- Hesap zamanlayıcısı kalıcı izin sonrasında köyü ve güvenlik durumunu yerel yazım sınırında doğruluyor.
- Deneyim geçmişi, doğrulanmış eski başarısız kayıtları makbuzla uzlaştırabiliyor. Analiz ve öğrenme tutarlı veri görünümünü sınırlı gruplarla okuyor.

## v2.7.0 • 31 Aralık 2026

- Doğrulanmış yerel inşaat makbuzlarından, köy ve stratejiye özel aday ağırlıklar üretiliyor.
- Robot Kontrol Merkezi kontrollü sınama, performans ve ağırlık geçmişini gösteriyor. Kanıtlanan sürümler açılabiliyor, kapatılabiliyor veya geri alınabiliyor.

## v2.1.0 • 30 Aralık 2026

- Yalıtılmış yerel Playwright oturumu için ekran, köy ve işlem sonucu denetimleri ortak tarayıcı katmanına bağlandı.
- 11 işlem türü için ortak sözleşme, beş strateji akışı için öneri aktarımı ve üç yerel tarayıcı işlemi eklendi.
- Robot Kontrol Merkezi’ne çalışma modu ve bağlantı durumu eklendi. Robot günlüğüne işlem öncesi, sonrası ve tamamlanma kayıtları bağlandı.
- Windows x64 dağıtımı v2.0.0 olarak korundu.

## v2.0.0 • 30 Aralık 2026

- Doğrulanmış görev TP’si ve kahraman seviye ilerlemesi ortak olay çizelgesine bağlandı.
- Yerel sentetik robotun Roma ve Galya eğitim kapsamı genişletildi. Katalog maliyet ve ön koşulları işlemden önce kontrol ediliyor.
- 546 benzersiz kaynak kontrolü ve iki temada 24 paket kontrolü geçti. Windows x64 paketi Travian200.exe adıyla oluşturuldu.

## v1.5.0 • 30 Aralık 2026

- Tek ve çok köy için ortak çevrimdışı robot oturumu, duraklatma, devam, durdurma, hedef değişiminde yeniden değerlendirme ve karar geçmişi.
- Doğrulanmış görev ve kutlama planları, kahraman dağılımı önerisi, kaynak faydası ve alternatif kararlar.
- Değişmeyen aday değerlendirmelerini yeniden kullanma ve gözlem değişince planı yenileme. 530 standart ve 12 ek kaynak kontrolü geçti.

## v1.4.0 • 30 Aralık 2026

- Roma ve Galya için dört hesap ufku, köy rolleri ve sekiz hesap hedefi.
- Ortak altın ve saat çizelgesi, köy bazında stok ve rezerv, Roma bina ve alan paralelliği, ödenmiş kuyruklar ve yerleşim koşulları.
- Doğrulanmış tüccar hızıyla transfer önerisi, tüccar dönüşü ve transferli veya transfersiz karşılaştırma. Yerel hesap robotu eğitim ve inşaat izinlerini uygular.
- 525 standart ve 12 ek kaynak kontrolü geçti. Sekiz yeni test eklendi.

## v1.3.0 • 30 Aralık 2026

- Roma ve Galya için dört askerî ufuk, tekli ve karma plan karşılaştırması ve sekiz ordu hedefi.
- Roma onaylı birlik ve tek eğitim sırası aktarımı. Ödenmiş maliyet, ortak stok ve tahıl rezervi korumaları.
- Dinamik strateji, sentetik hesap simülasyonu ve çevrimdışı robot için ortak hedef ağırlığı. 517 standart ve 12 ek kaynak kontrolü geçti.

## v1.2.0 • 29 Aralık 2026

- Ekonomik Strateji’ye dört plan ufku, hazırlık profilleri, altın karşılaştırması, darboğazlar ve yatırım geri dönüşü eklendi.
- Roma alan ve bina paralelliği, kahraman dağılımı karşılaştırması ve veri değişiminde arama yenileme eklendi. Yerel robot aynı ekonomik hedefi kullanabiliyor.
- Beş yeni test eklendi. Tam koşuda bir eski kaynak etiketi uyumluluk hatası görüldü. Düzeltme sonrası ilgili 118 kontrol geçti. Sonuçta 518 benzersiz kontrol başarılı.

## v1.1.0 • 29 Aralık 2026

- Standart Legends 3× için konumlu alanlar, başlangıç deposu ve ambar zinciri, görev teslim zamanı, KP ve göçmen eşikleri eklendi.
- Sınırlı ışın araması, altın başına süre, iki halkın karşılaştırması, arka plan ilerlemesi ve iptal ikinci köy ekranına bağlandı.
- 13 yeni test dahil 501 standart ve 12 ek kaynak kontrolü geçti. Yeni hesap örnekleri sentetiktir. Windows dağıtımı v1.0.0 olarak kaldı.

## v1.0.3 • 29 Aralık 2026

- Genel Bakış, kaynak kartları, köy yerleşimi, strateji ve asker tabloları ile robot ilerleme görünümü yenilendi.
- İkinci köyün dokuz yapılandırılmış girdisi satır formlarına taşındı. OCR önizlemesi özgün boyut ve sığdırma sunuyor.
- Manuel kayıt seçiminin korunması ve dar pencerede önizleme yüksekliği düzeltildi. 488 standart ve 12 ek kaynak kontrolü geçti. Windows paketi v1.0.0 olarak kaldı.

## v1.0.2 • 29 Aralık 2026

- Depo, iki inşaat süresi, köy listesi ve koordinatlar için ek bölgesel okuma geliştirildi. %125 yerel referansta doğru alan sayısı 50'den 61'e yükseldi.
- Ölçekli kart hizalama, küçük alan rozetleri, özel bina yuvaları ve eksik görüntü uyarıları güncellendi. Aynı gözlem ve içerikte yerel dizi tekrarları güvenli şekilde atlanıyor.
- 476/476 standart test, 12/12 ek kaynak kontrolü. Mevcut v1.0.0 dağıtımı korundu. [OCR ölçümleri](OCR_VALIDATION_v102.md) · [Regresyon](REGRESSION_v102.md) · [Sürüm notları](RELEASE_NOTES_v102.md)

## v1.0.1 • 29 Aralık 2026

- Gerçek ve sentetik kaynaklar ayrıldı. Profil ile görüntü kimliği taslakta ayrı gösteriliyor. Kimlik, gözlem zamanı ve kaynak onayı kontrol ediliyor.
- Yerleşim kopyasının sürümü ve alanların güncelliği hesaplama başında doğrulanıyor. Stratejiler stok anıyla uyumsuz gözlemleri reddediyor.
- Desteklenen tek Galya eğitim sırası motorlara aktarılıyor. İnşaat kuyruğunda doğrulanmış boşluk, eksik okuma ve aktif iş ayrılıyor. Yanlış hedef veya onaysız süre önceki onaylı işi değiştiremiyor.
- 465/465 standart test ve kaynakta 12/12 ek kontrol geçti. v1.0.0 EXE korundu. [Regresyon](REGRESSION_v101.md) · [Kapsam ve sınırlamalar](RELEASE_NOTES_v101.md)

## v1.0.0 • 28 Aralık 2026

İlk kararlı yerel sürüm. v0.9.9.4 temelinde 389/389 otomatik test geçti ve önceki 14 bulgu kapatıldı. Windows x64 dağıtımı uygulama, bilgi bankası, OCR betikleri ve çevrimdışı Chromium bileşenleriyle oluşturuldu. İki temada toplam 24 paket kontrolü geçti. Gerçek sunucu sayaçları, fiziksel DPI, gerçek F8 hizası ve diğer açık konular sürüm notlarında kayıtlı. [Sürüm notları](RELEASE_NOTES_v100.md)

## v0.9.9.4 • 28 Aralık 2026

24 modüldeki 389 otomatik test geçti. Önceki 14 bulgunun kontrolü, veri bütünlüğü ve bekleyen saha doğrulamaları [regresyon raporunda](REGRESSION_v0994.md) kayıtlı.

## v0.9.9.3 • 28 Aralık 2026 • Koşullu kapanış

Altın bütçesi ve bakiye sınırı, dar pencere yerleşimi ve geçersiz yakalamaların reddi güncellendi. Üç açıklamasız not kullanıcı kararıyla ertelendi. M15–M17, fiziksel Windows DPI ve gerçek F8 hizası bekliyor. Aralıklı üst form kaybının özgül nedeni belirsiz.

## v0.9.9.2 • 27 Aralık 2026

- 49 bina, 995 seviye ve Galya/Roma için 20 birim kontrol edildi. Normal eğitim maliyetleri ve kaynak durumları güncellendi. Sıfır maliyet ve çelişkili göçmen kaydı engelleri sınandı.
- Standart kutlama KP'si başlangıçta uygulanıyor. Bekleme süresi ayrı izleniyor. Roma paralelliği, saray izni, görev kimliği ve kahraman gelişimi kontrolleri güncellendi.
- Resmî bina süresi ve yerel tahmin ayrı gösteriliyor. İkinci köy planına tahmini süreler ve güncel KP için kontrol uyarısı eklendi.

## v0.9.9.1 • 27 Aralık 2026

- P2-01 ve P3-01 kapsamında süreler standartlaştırıldı, kuyruklar ve profil adları Türkçeleştirildi.
- P2-02 kapsamında iki yönlü kaydırma, yazı tipine göre sütun genişlikleri ve Görüntü Merkezi yerleşimi güncellendi.
- P2-03 ve P2-04 kapsamında çoklu köy hesabına arka planda çalışma ve iptal eklendi. Profil ve roller tek bağlantıda okunuyor.
- P2-05 kapsamında doğrulanmamış katalog maliyetleriyle ve sıfır toplamla eğitim planlama engellendi. Sentetik örnekler ayrıldı.

## v0.9.9 • 27 Aralık 2026

Hesap kaynaklarının ayrımı, bellek içi panel açılışı, kuyruk doğrulaması, eğitim ve karar zamanları, transferler ve çoklu köy başlangıç inşaatları düzeltildi. İki P0 ve altı P1 bulgusu için hedefli kontroller geçti.

## v0.9.7 • 27 Aralık 2026

Hesap özeti, köy karşılaştırması, sekiz rol, hesap önerileri, transfer önerileri ve ortak saatli yerel robot simülasyonu eklendi. Köy rolleri mevcut SQLite dosyasında köy kimliğine bağlı yeni bir tabloda saklanır.

## v0.9.6 • 27 Aralık 2026

Dinamik Strateji, yedi hedefi ve ağırlıklı aday karşılaştırmasını mevcut olay simülasyonuna bağlar. Kararlar bekleme ve fırsat maliyeti, fayda, risk ve alternatifleri gösterir. Yerel robot izinli inşaatları ve isteğe bağlı sentetik kışla eğitimini aynı puanlamayla seçebilir.

## v0.9.5 • 27 Aralık 2026

- Yerel diziler için tek OCR görevi, iptal, tekrar, duraklatma/devam ve analiz ölçümleri tamamlandı.
- Aynı kareyi atlama, hücre bazında OCR önbelleği ve en fazla dört önbellekli okumadan sonra tam OCR eklendi. Köy, ekran ve çözünürlük değişimleri önbelleği geçersiz kılar.
- OCR'da reddedilen alanlar hata sayacına dahil edildi. İptal edilen okuma yorumlanmaz. Üç ardışık hatada analiz durur.
- `capture.py`, `frames.py`, `screen.py`, `data/ocr.ps1`, `data/regions.ps1`, sürüm bilgisi ve dört sürüm belgesi güncellendi; `test_periodic.py` eklendi. Strateji motorları ve SQLite şeması korunmuştur.

## v0.9.4 • 26 Aralık 2026

Standart 3× Galya ve Roma için gelişmiş ikinci köy karşılaştırması eklendi. Genel Bakış kaynakları ayrıldı. Onaylı seviye ve kuyruk aktarımı, süre gösterimi ve kaynak değiştirirken görünürlük düzeltildi.

## v0.9.3 • 26 Aralık 2026

Sekiz bölümlü sol menü, kaydırılabilir sayfalar, onaylı köy kartları ve ayrı OCR ayrıntıları eklendi. Açık veya koyu tema tercihi kullanıcı klasöründe saklanır.

## v0.9.2 • 26 Aralık 2026

- Merkez rozetleri, boş alanlar, özel yuvalar, elle tür ve seviye düzeltmesi ile köyler arasında ortak, çok örnekli yerel simge kütüphanesi eklendi. Simge benzerliği ve seviye uyumu ayrı raporlanır.
- Falanks ve Kâşif eş adları, eski kayıtların görünümü, aktif iş ve süre aktarımı düzeltildi. Hazır saatleriyle doğrulanan bekleyen işlerin maliyetleri yeniden düşülmez.
- Kullanıcı profili, bakiye ve bütçe ayrıldı. SQLite şeması ve simülasyon motorları korundu. Gerçek ve sentetik karelerin aynı profilde birleşmesi engellendi.

## v0.9.1 • 26 Aralık 2026

- Windows OCR ile bölgesel okuma, simge kontrolü, 18 alanın renk ve seviye analizi, asker ve hayvan ayrımı, sıralı inşaatlar, köy listesi ve para göstergeleri eklendi.
- Kimlik ve kritik veri kontrolleri kayıt aşamasına bağlandı. Onay akışı ve SQLite şeması korundu.
- Özel test dosyaları Git ve paket dışında tutuldu. Hedefli test politikası güncellendi.

## v0.9.0 • 26 Aralık 2026

- Robot sekmesi, dört mod, sekiz profil, onay ve acil durdurma.
- Yerel ekonomi simülasyonu, izole Chromium formu, kuyruk ve bitiş kanıtı.
- Sürümlü Action, günlük işlem ve altın sınırları, oturum ve sonuç kayıtları.
- Üretim etiketi toleransı, büyük dosyalarda OCR ölçekleme, yeni regresyonlar.

## v0.8.0 • 26 Aralık 2026

OCR ve yorumlama sağlayıcıları ayrıldı. Arka planda ilk eşleştirme, satır düzeltme, güncel öneri özeti ve yeniden kullanılabilir sentetik kıyas kümesi eklendi.

Görüntü Merkezi, Köy Durumu, yerel test dizisi, kalıcı simge tercihi, alan bazlı sürüm ve öneri geçmişi eklendi. Örnek görüntüler sentetiktir.

## v0.7.0 • 25 Aralık 2026

Askeri Strateji sekmesi, beş eğitim kuyruğu, araştırma girdisi, toplu tahıl hesabı, sekiz hedef ve profil, kayan ufuk ve army_history eklendi. Ödenmiş süreler korundu. Taşıma ve mobil savunma hedeflerinin form sırası düzeltildi. Paket adı Travian070 oldu. 45 yeni test var.

## Önceki sürüm kayıtları

## v0.6.0 • Ekonomik strateji

travian/economy.py, economic_search.py, economy_tab.py, data/economy_example.json ve test_economy.py eklendi. Katalog kapasitesi ve alternatif koşullar düzeltildi. Mevcut panel, ekran geçerliliği, planlama, üretim ve kayıt katmanı genişletildi. Paket adı Travian060 oldu. Yerel geri dönüş noktası v050-before-v060.zip kişisel kayıt içerdiğinden paylaşılmamalıdır.

## Önceki sürüm kayıtları

## v0.5.0 • 25 Aralık 2026

knowledge.py, knowledge_tab.py, data/buildings.json, data/knowledge.json ve test_knowledge.py eklendi. catalog, standard.json, validation, provider, collector, goals, engine, building_planner, building_tab, gui, storage, paket sürümü ve PAKETLE.bat güncellendi. 10 eski tablo değiştirilmedi. Geri dönüş arşivi v040-before-v050.zip yerelde tutulur. Yeni bağımlılık yok.


## v0.4.0 • 25 Aralık 2026

- `travian/goals.py`, `validation.py`, `building_planner.py`, `building_tab.py`, `executor.py`, `travian/data/building_example.json` ve `test_building.py` eklendi.
- `travian/__init__.py`, `gui.py` ve `PAKETLE.bat` yeni sürüme geçirildi. İkinci köy sekmeleri ve eski `dist` sürümleri korundu.
- `engine.py` hedef ve varış zamanlarını ayırıyor. `optimizer.py` ekonomi adaylarını seçiyor. `provider.py`, `collector.py` ve `vision.py` ortak doğrulamayı çağırıyor. Eksik kayıt alanlarına örnek stok aktarılması ve HTML'deki 11. seviye tutarsızlığı giderildi.
- `storage.py` sürümlü plan ve adım kayıtlarını ekliyor. `screen.py` onay sonrasında eski sonuç ve hatırlatmaları temizliyor.
- `catalog.py`, `schema.py`, `dashboard.py`, `search.py`, `advice.py`, `planning.py` ve mevcut bildirim sistemi korunarak kullanıldı. Yeni pip bağımlılığı yok.
- `PROJECT_STATUS.md`, `README.md`, `ROADMAP.md`, `SOURCES.md` ve `.gitignore` güncellendi. `ARCHITECTURE.md`, `BUILDING_PLANNER.md`, `TEST_REPORT.md` ve bu günlük eklendi.
- Git deposu bulunmadığından kaynaklar, testler, belgeler ve veritabanının yerel geri dönüş noktası `v031-before-v040.zip` dosyasıdır. Arşiv 59 dosya içerir. Geri dönüş için ayrı bir klasöre açıp karşılaştırın. Güncel kişisel kayıtları eski yedekle ezmeyin.
