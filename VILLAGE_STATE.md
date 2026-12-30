# Köy durumu • v0.8.0

Bir köyü sunucu, oyuncu ve köy adının birlikte oluşturduğu kimlik belirler. Adlar kullanıcı tarafından doğrulanır. Aynı adlı iki köy için ayırt edici ad kullanın. Yanlış kimlik seçilirse görüntüden gerçek hesap sahibi doğrulanamaz.

VillageState alanları Fact ile taşır. Her değer gözlem zamanı, kaynak, varsa kare kimliği ve doğrulama durumu içerir. Köy türü, halk, dünya hızı, stok, net üretim, kapasite, konumlar, inşaat, eğitim, askerler, araştırmalar, demirci seviyeleri, nüfus, asker tüketimi, kültür ve üretim bonusları ilgili modeldeki bilgilerden alınabilir. Brüt üretim doğrulanmış dört değer olarak ayrıca verilebilir. Eksik veri oluşturulmaz.

from_model yalnız onaylanmış Village, Economy veya Army girdileri içindir. for_engine ilgili alanları seçer. apply bu alanları seçili formun kopyasına uygular. İki aynı tür binayı site.21 ve site.22 gibi ayrı yuvalar ayırır. Yuva belirsizse öneri hesaplanmaz. Birlik özeti Galya'nın ilk sekiz türünde evdeki adetleri günceller. Dışarıdaki asker, destek, araştırma ve geliştirme formdan doğrulanır.

merge eski değeri yok sayar. Eşzamanlı farklı değerleri çelişki olarak saklar. Yeni zamanlı gözlem çelişkiyi kaldırır. Zamanı yenilenen aynı değer sürümü ilerletebilir. Önceki değer, yeni değer, zaman ve durum değişiklik kaydında kalır. Kuyruğun boşalması tamamlanma olarak etiketlenir. Bir işlemin iptal edilip edilmediği görüntülerle kesinleştirilemez.
