# v3.4.1 saha uyumluluğu

Taban `5743616`. Kabul, aynı test hesabına ait tarihsel kaynak ve köy merkezi görüntülerini kullandı. Kaynak dosyalarının SHA-256 değerleri kayıtlı referanslarla eşleşti. Görüntülerde üç köy satırı yer alıyor. Bildirilen güncel beş köy için güncel görüntü kanıtı yok.

| Aşama | Sonuç |
|---|---|
| A | Kontrollü Windows penceresinde seçim ve tek kare OCR, F8 kaydı ile `WM_HOTKEY` işleme, Görüntü Merkezi önizleme ve onay koruması geçti. Fiziksel F8 ve canlı tarayıcı penceresinden yakalama doğrulanmadı. |
| B | Kaynak ekranında 61/61 referans öğesi eşleşti. Dört stok, dört üretim, iki kapasite, 18 alan, iki inşaat satırı, nüfus, görünen birlikler, oyuncu, seçili köy ve koordinat karşılaştırıldı. Merkez ekranında depo ve ambar, stoklar ve iki inşaat satırı eşleşti. Türü belirsiz bina rozetleri inceleme gerektiriyor. Sunucu ve hız bilgisi görüntüde ve verilen profilde mevcut. Halk ve hız için otomatik OCR teyidi yapılamadı. |
| C | Geçici DB’de bir onaylı köy durumuna ve çoklu köy özetine aktarım geçti. Listedeki diğer köyler için durum oluşturulmadı. Eski stok ve eksik ekonomi girdileri doğrulama kapısında durdu. Ekonomi ve robotun olumlu akışı kontrollü girdilerle sınandı. |
| D | Merkezdeki önceden ödenmiş iki yükseltmenin seviye sırası kayıtla eşleşti. Yerel hesaplama, görüntüdeki kuyruk sürelerini ek maliyet çıkarmadan kullandı. Ortak çevrimdışı Chromium senaryosunda 11/11 makbuz doğrulandı. Gerçek oyun sonucu gözlenmedi. |
| E | Çoklu köy özetinde halk eksik veya çelişkiliyse görünen asker adetleri korunuyor. Askerî güç ve buna dayalı rol önerisi için doğrulanmış halk gerekiyor. |
| F | 12 hedefli test geçti. Tarihsel gözlem zamanını, çoklu köy aktarımını ve eksik ekonomi girdisi engelini denetleyen onay testi ek beklentilerle tekrar çalıştırıldı. |
| G | `dist/Travian341/Travian341.exe` ve `_internal` oluşturuldu. 5.965.762 baytlık EXE paket denemesini, normal açılışı ve kapanışı geçti. `Travian AI Asistan v3.4.1.lnk` hedefi doğrulandı. |
| H | İki kullanıcı DB’si ve 28 eski EXE başlangıç SHA-256 özetleriyle eşleşti. İki DB’de SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0. |
