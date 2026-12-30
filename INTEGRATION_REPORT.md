# Entegrasyon raporu • v0.8.0

Testler geçici bir veritabanında sentetik köy kullanır. test_vision_delivery.IntegrationTests içinde aynı köy için üç gerçek planlayıcı çalıştırılır. Bina için en hızlı planın ilk yeni eylemi, ekonomi için Öneri rotasının ilk yeni eylemi, ordu için en üst sıradaki planın ilk eğitim emri alınır. Süre ve altın ayrı gösterilir. Bir emrin bulunmaması yeni eğitim önerilmediği anlamına gelir.

Geçerli öneri için köy kimliği, durum sürümü, zaman sınırı ve planın kendi geçerlilik kaydı denetlenir. vision_advice önerinin kaynağını, sürümünü ve kullanılan kare kimliklerini tutar. Görüntü girdisi yoksa liste boştur. Yeni gözlemden sonra üç motorda da önceki önerinin görünmediği test edilir.

Eski screen_values tablosu olan bir SQLite dosyasında yeni gözlem eklenerek önceki stok ve bağımsız bir tablonun korunduğu denetlenir. Kullanıcı veritabanı test girdisi olarak kullanılmaz. UI testi OCR işçisini bekleterek Tk olayının çalıştığını ve düzeltmenin onaydan sonra kaydedildiğini sınar.

Kapsam Standart Legends Galya 3× planlayıcılarını korur. Görselden tam ordu veya ekonomi formu otomatik üretilmez. Araştırma, bina haritası, destek ve doğrulanmamış bonuslar gerektiğinde kullanıcıdan alınır. Canlı bağlantı, otomatik işlem ve harici görsel analiz yoktur. MockExecutor korunur.
