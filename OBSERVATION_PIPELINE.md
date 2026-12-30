# Gözlem akışı • v0.8.0

1. Sunucu, oyuncu ve köyü seçin. Tek dosyayı, elle pencere yakalamayı veya yerel test dizisini açın.
2. Tek iş parçacıklı havuzda kaynak okunur. Özet, OCR ve ilk yorumlama burada yapılır. Tkinter olay döngüsü sonuçları 100 ms aralıkla kontrol eder. Simge karşılaştırmaları küçük gruplara ayrılır.
3. Başlık ve alan denetimlerinden geçen taslağı görüntü ve metinle karşılaştırın. Başlık belirsizse taslağı silin. Sayı, konum ve saat düzeltmelerini onaydan önce yapın.
4. Onayla ve birleştir aynı SQLite işlemi içinde alanları, köy sürümünü ve değişiklikleri saklar. İsteğe bağlı OCR metni dışında ham satırlar, önizleme ve pencere başlığı kaydedilmez.
5. Eski planlar geçersizleşir. Bina, ekonomi ve ordu sekmelerinde aynı köy için yeniden hesaplayın. Köy Durumu geçerli önerilerin ilk adımını gösterir.

Zamanlayıcı bir sonraki dosyayı yalnız önceki iş ve taslak tamamlandığında alır. Kaçırılan aralıklar birikmez. Duraklat ve Durdur yeni iş gönderimini keser. Çalışan OCR kendi süresi içinde döner. Devam et bekleyen sıradan sürer. Tekrar oynat dosyaların başına döner. Test dizisi klasörü izlemez. Pencere kaynağı zamanlayıcıya verilemez.
