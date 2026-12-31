# Geliştirme yol haritası

## v2.6.0 • Karar başarı ve hata analizi

Doğrulanmış karar ölçütleri, ayrı yürütme oranı, hata nedenleri, karşılaştırmalı istatistikler ve sentetik inşaat tahmini eklendi. Analiz sözleşmesi hazır. Adaptif strateji ve canlı saha ölçümleri açık. [v2.6.0 sürüm notları](RELEASE_NOTES_v260.md)

## v2.5.0 • Deneyim veritabanı

Gözlem, karar, işlem ve sonuç kanıtı için sürümlü kalıcı kayıt, veri alanı ayrımı, filtreli sorgu ve güvenli makbuz uzlaştırması eklendi. Geçmişi analiz eden veya stratejiyi otomatik değiştiren motor açık. [v2.5.0 sürüm notları](RELEASE_NOTES_v250.md)

## v2.4.0 • Yerel çoklu köy zamanlayıcısı

Sentetik hesapta köy bazlı saat ve kaynaklar, dönüşümlü işlem dağıtımı, Chromium kimlik kapısı ve doğrulanmış makbuzla kontrollü devam eklendi. Canlı bağlantı ve saha doğrulaması açık. [v2.4.0 sürüm notları](RELEASE_NOTES_v240.md)

## v2.3.0 • Yerel otomatik işlem

11 işlem türü için sentetik durum geçişi, önkoşul ve makbuz doğrulaması eklendi. Yerel Chromium üç inşaat işlemini desteklemeye devam ediyor. Gerçek ortam bağlantısı ve saha doğrulaması açık. [v2.3.0 sürüm notları](RELEASE_NOTES_v230.md)

## v2.2.0 • Yerel veri gözlemi

Yerel simülatör, sentetik DOM ve sentetik OCR için ortak gözlem modeli, periyodik işçi ve ayrı SQLite geçmişi eklendi. Canlı adaptör, izin belgesi ve saha doğrulaması açık. [v2.2.0 sürüm notları](RELEASE_NOTES_v220.md)

## v2.1.0 • Yerel tarayıcı denetimi

Kontrollü Chromium bağlamında dört çalışma modu, ortak işlem sözleşmesi, Robot Kontrol Merkezi durumu ve işlem kanıtı eklendi. Çalıştırılabilir tarayıcı işlemleri alan, bina ve türü belirlenmiş boş bina konumuyla sınırlı. Canlı bağlantı, gerçek oturum ve otomatik veri erişimi için işletmeci izni ve ayrı teknik değerlendirme açık. [v2.1.0 sürüm notları](RELEASE_NOTES_v210.md)

## v0.9.0 sonrası

Daha fazla sentetik köy dizilimiyle aday seçim duyarlılığını incele. Başarısızlık ve belirsizlik kayıtlarının salt okunur oturumlar arası görünümünü genişlet. İzinli gerçek ekran örnekleriyle OCR değerlendirmesini ayrı tut. Canlı işlem izni belgelenmedi. [Teknik değerlendirme](LIVE_INTEGRATION_REVIEW.md).

## v0.8.0 sonrası

Önce sentetik kümedeki iki eksik alanı farklı yazı tipleriyle incele. Eğitimde birlik, kanal, adet ve süre ayrımını izinli örneklerle doğrula. Harici sağlayıcılar bağlanmadan önce veri aktarım izni, saklama süresi ve sağlayıcı sınırlarını değerlendir.

Kullanıcının ayıkladığı ve kullanımına izin verdiği örneklerde ekran türü, alan doğruluğu ve yanlış kabul oranlarını ölç. Başlık dışı sayfa kanıtlarını ve birlik sırası ayrımını test et. Canlı bağlantının durumu [ayrı belgede](LIVE_CAPTURE_REVIEW.md).

## v0.7.0 sonrası

Standart dünyada birim bazlı araştırma ve demirci verilerini doğrulayın. Efor süresini birincil kaynaktan çözün. Sıfır seviye üretim, bonus sırası, yuvarlama ve serbest tahıl istisnalarını karşılaştırın. Dönemsel aramada daha fazla bileşim oranını ve yatırım sırasını bağımsız tam taramayla sınayın. Yeni halklar için onaylı veri ve regresyon testleri gereklidir.

## Önceki sürüm kayıtları

## v0.6.0 • Ekonomik strateji

Sonraki çalışmalar serbest tahıl istisnaları, bağımsız premium süreleri, seviye 0, çok köylü transferler ve daha derin tam arama karşılaştırmalarıdır. v0.7 askerî strateji kapsamı ayrıdır.

## Önceki sürüm kayıtları

## v0.5.0 sonrası

1. Resmî standart asker araştırma ve eğitim tablolarını karşılaştır. Efor uyuşmazlığını çöz.
2. Üretim birleşimini, seviye 0 ve sunucu yuvarlamasını doğrula. Vaha girişini panele taşı.
3. Dünya bazında tüccar, özel halk, kuyruk ve yerleşim kurallarını genişlet. Stratejileri uygulamaya geçmeden önce ayrı senaryolarla denetle.


## v0.4.0 • Teslim edildi

Beş hedef, doğrulanmış konum modeli, çok seviyeli bina hesabı, ekonomi alternatifleri, sürümlü plan kayıtları, yeni panel ve sentetik işlem denetimi eklendi. Sonuçlar [test raporunda](TEST_REPORT.md) yer alır.

## Sonraki doğrulamalar

1. Seviye 0, kapasite, tahıl, bonus ve sunucu yuvarlamasını izinli verilerle denetle.
2. Aynı türden birden çok binayı panelde düzenleme ve doğrulanmış konumları tekrar onaylama akışını genişlet.
3. Üretim hedeflerini küçük köylerde tam sıra taramasıyla karşılaştır. Aktif eğitimle eşzamanlı bina hedeflerini test et.
4. Ardından bağımsız kültür ve çok köylü lojistik hedeflerini değerlendir. Canlı erişim ayrı resmî izin ve teknik inceleme gerektirir.

## Önceki yol haritası

| Aşama | Kapsam | Kabul ölçütü |
|---|---|---|
| 1 · Mevcut | Yerel JSON, isteğe bağlı SQLite geçmişi, Türkçe terminal, ikinci köy | Sentetik planların süre ve altın karşılaştırması otomatik testlerden geçer |
| 2 · Uygulandı | Standart Galya 3x, 220 seviye, iki alternatif yönetim binası, sınırlı tam arama, anında bitirme | Küçük örnekte bağımsız permütasyon testi ve eski testler |
| 3 · Uygulandı | Türkçe Tkinter paneli, bağımsız köy kayıtları, altın karşılaştırması, adım ve süre tablosu, Windows başlatıcısı | Arayüz, kayıt, geri yükleme ve başlatıcı testleri |
| 3.1 · Planlandı | Görevler, sunucu yuvarlama doğrulaması, iki rotayı birlikte tarama ve bekleme nedenleri | Elle kaydedilmiş oyun örnekleriyle karşılaştırma ve daha büyük aramalarda doğruluk testleri |
| 4 · v0.1 Alfa | Manuel hesap formu, kaynak ayrımı, yerel zaman ve SQLite geçmişi | Sentetik girdiden panel, kayıt, geri yükleme ve ikinci köy hesabı |
| 4 · Yerel test | Playwright ve çevrimdışı Chromium, iki sentetik HTML belgesi, zamanlı kayıt ve yeniden hesaplama | Chromium testi değişen kültür puanını, doğrulamada durmayı ve SQLite kayıtlarını denetler |
| 4.1 · Büyüme | Hesap ve köy kimlikleri, ortak kültür havuzu, tüccar ve transfer olayları | İki köy arasında kaynak korunumu ve depo taşması test edilir |
| 5 · v0.2 Beta | 18 alan, sınırlı arama, öncelikli öneri ve 24 saatlik plan, Telegram, Windows paketi | Sentetik alan karşılaştırması, veri değişikliği, taklit Telegram bağlantısı, EXE açılış testi |
| v0.3.1 · Konum | Kelime kutuları, birlik adları, oturumluk simge örnekleri, eşleştirme nedenleri | Sentetik saha bildirimi ve farklı ölçekler. Gerçek tarayıcı doğrulaması bekliyor. |
| v0.3 · Ekran okuma | Seçili pencereden tek kare, Türkçe OCR, köy bazında zaman damgaları ve gözden geçirme | Sentetik çözünürlük testleri, yerel pencere ve veri birleştirme. Gerçek oyun ekranında doğrulama bekliyor. |
| 5.1 · Doğrulama | Seviye 0 üretimi, bonuslar, kuyruk yuvarlamaları, daha geniş arama, gerçek dünya denetimi | Yayınlanmış tablolar ve izinli örneklerle eşleşme, küçük köylerde tam aramayla kıyas |
| 5.2 · Savunma | Galya birlikleri, eğitim süreleri, tahıl dengesi ve destek varışları | Birlik bakımı üretime yalnız bir kez yansır |
| 6 · Açıklamalar | İleri öneri açıklamaları ve kullanıcı izinli bildirim doğrulaması | Açıklamalar hesap çıktısına dayanır, bildirimler kullanıcı onayıyla açılır |
| 7 · Dünya Harikası | İttifak lojistiği, ikmal ve savunma senaryoları | Çok köylü zaman çizelgesinde kritik açıklar tekrar üretilebilir |

Yeni hedefler için mevcut ikinci köy koşulunu ayrı hedef değerlendiricilerine ayır. Olayları köy kimliğiyle ilişkilendir. Hesap genelindeki değerleri köy stoklarından ayrı sakla. 3.1, 4.1 ve 5.1 sonrasındaki geliştirmeler bekliyor. Gerçek hesapla saha doğrulaması bekliyor. Canlı sağlayıcı için izinli erişim doğrulanmalı.
