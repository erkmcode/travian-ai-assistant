# v2.3.0 sürüm notları • 30 Aralık 2026

Robot Kontrol Merkezi’ndeki **Otomatik işlem • Sentetik kabul senaryosu**, gözlemden makbuz doğrulamaya kadar çalışan ayrı bir yerel oturum açar. Yetkilendirilmiş otomatik çalışma, kullanıcı onayı ve yalnız gözlem seçilebilir. Sıradaki işlem, gerekçesi, süresi, altın tutarı ve son işlem sonuçları görünür. Durdurma ve acil durdurma bekleyen yazımı kesebilir.

| Yürütücü | Destek |
|---|---|
| Çevrim dışı Chromium | Üç mevcut işlem. Hammadde alanı geliştirme, bina geliştirme ve türü önceden tanımlanmış boş konumda ilk seviye |
| Bellek içi sentetik senaryo ve kontrollü test adaptörü | 11 türün tümü. Üç inşaat işlemi ile asker eğitimi, araştırma seviyesi, hammadde transferi, kahramanın üretim puanı, görev ödülü, kutlama, göçmen eğitimi ve belirlenmiş konumda yeni köy |

Yerel test teklifleri maliyeti, süreyi, hedefi, önkoşulları ve sonucu açıkça tanımlar. Mevcut asker sıraları, çoklu köy transfer planı, yerleşim adımları ve dinamik robot seçenekleri ortak işlem sözleşmesine bağlanabilir. Plan, erken başlama sınırını ve doğrulanmış bağımlılıkları uygular. Hazır adımlar arasında öncelik belirleyicidir.

Test adaptörü tek serili sanal saat kullanır. Sıraya giriş, bitiş, transfer varışı ve tüccar dönüşü kanıta yazılır. Canlı oyun süreleri ve paralel işlem yürütümü bu modelin kapsamı dışındadır. Altın varsayılan olarak kapalıdır. Yazımdan önce rezerv, köy, gözlem sürümü, zaman, kuyruk ve işleme özgü koşullar denetlenir. Yazım ve acil durdurma aynı kilidi kullanır. Belirsiz makbuz, eski gözlem veya güvenlik uyarısı oturumu durdurur.

Otomatik senaryo geçmişi ayrı SQLite tablosunda saklanır. Canlı sunucu adaptörü, gerçek hesap işlemleri ve saha doğrulaması açık. Yeni bir bağlantı için işletmecinin yazılı izni ve ayrı teknik değerlendirme gereklidir. [Canlı entegrasyon değerlendirmesi](LIVE_INTEGRATION_REVIEW.md)

v2.3.0, `a8ae6a2` v2.2.0 commit’ini izleyen kaynak sürümüdür. Mevcut `Travian200.exe` dağıtımı v2.0.0 olarak korunur.

İlk hedefli koşu 28/28, son işlem koşusu 8/8, tam yerel regresyon 562/562 ve ek kaynak denetimi 12/12. Başarısız veya atlanan test yok. Kullanıcı DB ve Travian200.exe SHA-256 özetleri eşleşti.
