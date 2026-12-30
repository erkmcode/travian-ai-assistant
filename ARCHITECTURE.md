# Uygulama mimarisi • v0.9.0

## v2.1.0 • Yerel tarayıcı denetimi

`browser_control.LocalBrowser`, `collector.open_local` ile açılan çevrim dışı Chromium bağlamının tek sayfasını denetler. Sayfa türü URL ve DOM işaretiyle, köy kimliği üç ayrı kimlik bileşeniyle, öğeler görünür ve tekil DOM eşleşmesiyle doğrulanır. Gerekirse öğe görüntüsü kontrollü referans PNG ile eşleştirilebilir. Sekme, diyalog, beklenmeyen yönlenme ve güvenlik doğrulaması işlem akışını durdurur.

`operations.Operation` stratejiden bağımsız bir öneri taşır. `from_action` ekonomi, bina ve hesap planı adımlarını, `from_order` askerî sıraları, `from_transfer` çoklu köy gönderimlerini, `from_steps` ikinci köy ve dinamik strateji adımlarını aktarır. Yerleşim çıktısı kuruluş koordinatı veya hedef karonun uygunluğu için kanıt taşımaz.

`Controller` onay ve mod denetimini, `Simulator` maliyet, gözlem sürümü, rezerv ve tekrar sınırlarını uygular. `LocalExecutor` bu sözleşmeyi sabit yerel HTML rotalarına bağlar. Tek kullanımlık gönderim yerel formdan döner. Başarı için DOM ve sentetik durum birlikte denetlenir. `storage.RobotJournal` önceki ve sonraki durumları mevcut kanıt alanına yazar.

RobotTab komut kuyruğuyla tek işçi çalıştırır. Tkinter yalnız metin özetlerini yeniler. Controller.tick eşzamanlı ikinci adıma izin vermez. Simulator, Economy.State ile stok, üretim ve tek inşaat kuyruğunu saklar. VillageState gözlemi doğrulanmadan planlama yapılmaz. economic_search.search aday süzme için isteğe bağlı allow işlevini destekler. Konum hedefi building_planner.plan üzerinden hesaplanır.

MockExecutor ve LocalExecutor aynı sentetik yürütme sözleşmesini kullanır. LocalExecutor collector.open_local ile çevrimdışı yönlendirmeyi paylaşır. UI ve günlük katmanı dışında bir veritabanı bağlantısı açılmaz. storage.RobotJournal her geçişte oturum, olay, varsa işlem ve gün sınırlarını tek SQLite işlemi içinde günceller. Simülatör belleği ve SQLite ayrı kaynaklar olduğundan kayıt kesintisi sonrasında işlem kendiliğinden tekrarlanmaz.

## v0.8.0

vision_providers.Providers, OCRProvider ve Interpreter sözleşmelerini birleştirir. WindowsOCR ve LocalInterpreter yereldir. İlk yorumlama panel havuzunda, önizleme ve kullanıcı onayı Tk olay döngüsünde yürür. storage.current_advice kimlik, sürüm, süre ve kaynak planın geçerliliğine göre öneri getirir. [Akış](OBSERVATION_PIPELINE.md) · [Durum](VILLAGE_STATE.md).

frames.Source → capture.recognize → data/ocr.ps1 → Frame → Preview ve spatial.match → Screen.commit → storage.screen_records. Tk zamanlayıcı yalnız sonlu yerel dizilerde tek iş gönderir. Kullanıcı onayından sonra screen_values ve vision_* tabloları tek işlemde güncellenir. Kimlik sunucu, oyuncu ve köy üçlüsüdür.

village_state.VillageState alan zamanlarını, çelişkileri ve değişimleri yönetir. Bina, ekonomi ve ordu sekmeleri uygulanabilir alanları for_engine ile seçip apply ile mevcut formlara aktarır. Veritabanı işlemleri storage.py içindedir. [Sınırlar](VISION_ENGINE.md).

## v0.7.0

## v0.7.0 • Askerî katman

army_tab.py, EconomicTab.scenario ile alınan köyü değişmez Army ve Request nesnelerine çevirir. Tk yalnız ana iş parçacığında güncellenir. Girdi değişikliği nesil numarasını artırır, eski sonucu düşürür ve iptal olayı gönderir. army.py eğitim durumunu, army_planner.py alternatifleri yönetir. engine.wait_time, economy.advance, candidates, build ve economic_search.score/search yeniden kullanılır. Hesap katmanı ağ veya SQLite çağırmaz.

storage.record_army tek SQLite işlemi içinde army_history tablosunu gerekirse ekler. id artan kayıt kimliğidir. village sunucu, oyuncu ve köy üçlüsüdür. version yazılım sürümü, goal istek ve ağırlıklar, state gözlem ve doğrulamalar, profile strateji, plans simülasyonlar ve bileşimler, preparation altyapı ve metriklerdir. Kesirler JSON içinde metin olarak saklanır. Aynı köyde yeni kayıt veya gözlem eski kayıtları geçersiz kılar. Arayüz ayrıca en erken görülen kuyruk, inşaat, bonus veya 15 dakika sonunda sonucu kaldırır. Geçmiş salt rapordur. Tekrar kullanmadan güncel gözlemle hesaplayın.

Order köy, işlem kimliği, konum, seviye, maliyet ve zaman taşır. Oyun yürütücüsüne bağlanmaz. Yeni bağlantı için resmî izin ve ayrı teknik inceleme gerekir.

## Önceki sürüm kayıtları

# v0.6.0 mimarisi

## v0.6.0 • Ekonomik strateji

economy.py → economic_search.py → economy_tab.py akışı hesaplama, arama ve sunum sorumluluklarını ayırır. engine.Action ve wait_time, goals.validate, catalog.resolve, knowledge.production ve building_planner.Limits kullanılır. Sabit hedefli önceki search, optimizer ve advice yolları korunmuştur. Ekonomik puanlama aynı ufukta karşılaştırma gerektirdiği için ayrı score fonksiyonundadır. SQLite erişimi storage.record_economy ve invalidate_economy içindedir. Report.valid girdileri karşılaştırır. replan değişen durumda yeni sonuç üretir.

## Önceki sürüm kayıtları

## v0.5.0 bilgi katmanı

catalog.read yerel JSON verisini yükler. Eski TABLES ve ek seviyeler rows altında birleşir. knowledge üretim, asker ve halk uygunluğunu hesaplar. knowledge_tab sunumdan sorumludur. engine.Construction üretim farklarını uygular. building_planner mevcut optimizer.economy_seeds rotalarına gözlenen bonus konumlarını ekler. Süre, düğüm ve tahmini bellek sınırları korunur. SQLite sonuç sürümü storage üzerinden kontrol edilir. [Veri sözlüğü](DATA_DICTIONARY.md).


## Veri akışı

1. Panelde manuel ve kayıtlı değerler `provider.prepare/plan_values` ve `dashboard.snapshot` ile denetlenir. Yerel HTML `collector.decode`, OCR `vision.validate/inputs` üzerinden gelir. `validation.py` ortak seviye, alan dağılımı ve kuyruk kurallarını uygular. HTML ve OCR normal köy kabul eder. Bu kaynaklardan kalıcı konum çıkarılmaz.
2. `building_tab.village_from_form` onaylanan konumları form seviyeleriyle ilişkilendirir. `Village.key(site)` sunucu, oyuncu, köy ve konum bileşimidir. Tür veya seviye kimliğin parçası değildir. Belirsiz konum veya güven düzeyi hesaplamayı engeller.
3. `goals.Goal` hedef kimliği, köy anahtarı, tür, plan başlangıcı, bina, konum, başlangıç ve hedef düzeyi, rezerv, bütçe ve sürümü taşır. `condition` insan tarafından okunabilir koşuldur. `Site` gözlem zamanı, kaynak, güven, seviye, isteğe bağlı hedef ve devam eden iş süresini taşır. Zaman damgaları saat dilimli olmalıdır.
4. `building_planner.plan` yerleşim için ek `snapshot` bekler. `search.expand → advice.compare → engine.simulate → advice.recommend` önceki sonuç türünü korur. `Result.seconds` ve `arrival_seconds` yol dahil varış süresidir. Önceki panel `planning.calculate` ve `optimizer.optimize` yolunu korur.
5. Diğer dört hedef için `Report.plans` sözlüğünde `Plan` nesneleri vardır. `engine.Construction` her adayın stok, kapasite ve kuyruk durumunu ayrı tutar. `catalog.upgrade/duration` ve `engine.wait_time` yeniden kullanılır. Hedef sağlandığı anda simülasyon biter. `result.seconds` hedef süresi, `arrival_seconds` boş, `completion` mutlak bitiş zamanıdır.
6. `BuildingTab` panelin iş parçacığı havuzunda hesaplatır. Girdi değişince eski sonuç ekrana gelmez. SQLite yazımı ve Tk güncellemesi ana iş parçacığındadır. Planlayıcıda ağ ve SQL çağrısı yoktur.

## Arama ve sınırlar

Önce doğrudan sıra oluşturulur. Gerekirse önkoşullar ve kapasite yükseltmeleri özyinelemeli eklenir. Aynı bağımlılığa geri dönülürse aday reddedilir. Alan ve üretim hedefleri için düşük seviyeden başlayan ikinci bir sıra denenir. `optimizer.economy_seeds` seçili konum dışındaki düşük seviyeli üretim adaylarını sıralar. Geçerli temel sıralarda uygun işlerin bütçeye sığan hızlandırma kombinasyonları denenir.

`Limits(seconds=4, nodes=20000, memory_bytes=16777216, width=4)` yeni aramanın varsayılanlarıdır. Düğüm sayısı rota, aktif iş ve yükseltme denemelerini sayar. Bellek sınırı saklanan aday ve adım başına 8 KiB bütçe tahminidir. İşletim sistemi bellek sınırı değildir. Süre ve bellek düğüm geçişlerinde denetlenir. En az bir tam aday varsa kısmi tarama `limited=True` döndürür. Aday yoksa hata verir. Eski yerleşim aramasının kendi 10.000 sıra koruması devam eder.

## Kayıtlar ve geçerlilik

`storage.save_plans` tek işlemde `planner_schema` sürüm 1, `goals`, `building_plans` ve `plan_actions` tablolarını gerektiğinde oluşturur. Eski tablolar korunur. Tanım, köy anlık görüntüsü, gözlem ve plan zamanı, sürüm, alternatif, sonuç ve sıralı adımlar saklanır. Aynı hedef kimliğiyle yeni sürüm eski sürümü geçersiz kılar. Panel her hesaplamada yeni hedef kimliği üretir. Aynı kimlik farklı tanım için kullanılamaz.

Köy kaydı ve onaylı ekran değişiklikleri ilgili planları geçersiz kılar. `valid_plans` okuma sırasında yaş ve aktif iş süresi kontrolü yapar. Panel değişiklikleri bekleyen hatırlatmaları temizler. Bina önerileri kendiliğinden Telegram hatırlatması başlatmaz. SQLite kayıtları ve yedek düz metin veri içerebilir. Yedek yerelde tutulmalıdır.

## İşlem sınırı ve genişletme

`Action` kimlik, konum, tür, beklenen seviye, hedef, maliyet, rezerv, altın, önkoşullar, hazır olma, başlangıç, bitiş, beklenen sonuç ve doğrulama durumu taşır. Sonraki başlangıç bir sonraki adımın `start` değeridir. Zamanlar plan başlangıcından itibaren saniyedir. `executor.Executor` doğrulama, iptal ve durdurma protokolüdür. `MockExecutor` yalnızca bellekte sentetik doğrulama yapar. Oyun, oturum, ağ, tıklama veya ödeme bağlantısı yoktur.

Yeni hedefler için önce `Kind`, koşul ve doğrulama, ardından planlama dalı ve deterministik sınır testleri eklenmelidir. Asker, saldırı, savunma, bağımsız kültür, başkent geliştirme ve çok köy genişlemesi henüz çalıştırılabilir hedefler değildir. Canlı entegrasyon için AGENTS.md uyarınca resmî izin ve ayrı teknik değerlendirme gerekir.
