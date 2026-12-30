# Yerel görüntü işleme • v0.8.0

[OCR sağlayıcıları](OCR_ENGINE.md) · [Sayfa kapsamı](SCREEN_CLASSIFICATION.md) · [Ölçüm](VISION_ACCURACY_REPORT.md) · [Süreler](DATA_FRESHNESS.md). Son görüntü bilgileri oturumda kalır. Taslak açıkken Simge ve alanlar sekmesi kareyi gösterir. Onay veya silme sonrasında yalnız zaman, boyut ve sonuç bilgisi gösterilir.

## Kullanım

Köy kimliğini kullanıcı seçer. OCR ile hesap doğrulanmaz. Pencerenin, etkin sekmenin ve köyün doğru olduğunu her onayda denetleyin. Görüntü Merkezi ayrıntıları, Simge ve alanlar önizlemeyi, ilk sekme düzenlenebilir değerleri gösterir. Köy Durumu son 20 değişikliği listeler.

Kaynaklar Windows Türkçe OCR motorunu paylaşır. Dosya ve dizilerde son değiştirme zamanı kullanılır. Kopyalanmış veya düzenlenmiş görüntüyü tek dosya olarak açıp doğru zamanı girin. Tekrar oynat seçili dosyaları yeniden okur. Dosyalar taşınırsa yeniden seçin. Ardışık aynı onaylı karenin PNG özeti eşleşirse OCR atlanır. Taslağı silmek tekrar denemeye izin verir.

Başlık tanıma tek bir açık Türkçe veya İngilizce başlık arar. Birden fazla aday veya başlıksız kare UNKNOWN olur. Köy listesi ve belirsiz ekranlardan veri alınmaz. Başlık puanı 0 veya 1 olan sezgisel bir eşleşmedir. OCR doğruluk olasılığı değildir. 13 sayfa başlığı sentetik metin düzeyinde temsil edilir. Yedi farklı tanımlı tür sentetik görüntüyle ölçüldü. Gerçek ekran örneği yoktur.

Sentetik satırlar için örnekler aşağıdadır.

- Resource fields / Wood 1,200
- Köy merkezi / Konum 21 Depo Seviye 5 / Konum 22 Depo Seviye 7
- İnşaat kuyruğu / Depo seviye 6 kalan 00:12:33
- Kışla / Eğitim bitişi 19:12:30

Her bölüm ayrı satırdır. Yuva adı verilmedikçe piksel konumundan bina kimliği üretilmez. Pencere başlangıcı ve boyutu mantıksal piksel, OCR kutuları fiziksel pikseldir. Saat biçimli bitiş, cihazın yerel saatinde sonraki eşleşmedir. Sunucu saati farklıysa onaylamayın. Eğitim bitişi tek başına asker türünü veya adetlerini belirlemez. Tam eğitim dizisini ve araştırmaları ordu formunda doğrulayın.

## Durum ve planlar

Onaylı alanlar birleşir. Aynı zamanlı farklı değerler yeni bir gözlem gelene kadar ilgili planı engeller. Stok, kuyruk, asker, diğer dinamik ve sabit veri süreleri sırasıyla 900, 300, 600, 900 ve 86400 saniyedir. Bunlar uygulama tercihleridir. Motorların kendi güvenlik sınırları da geçerlidir. Daha kısa kalan süre varsa o süre önceliklidir. Süre değişirse yeniden hesaplayın.

Tahmin her kaynak için doğrudan stok + onaylı saatlik net üretim × geçen saniye / 3600 kullanır. Bilinen kapasiteyle sınırlar. Transferler, harcamalar ve dönem içi üretim değişiklikleri bilinmez. Tahmin plan girdisi olarak kaydedilmez. Form ve görüntü aynı köye ait olmalı. Görüntüden gelen onaylı alanlar formdaki karşılığını değiştirir. Eksik bağımsız bileşenleri formdan doğrulayın. Birlik özeti yalnız evdeki birlikler için kullanılmalıdır. Kaynak sırası odun, tuğla, demir, tahıl. Altın ve süre ayrı kalır.

## Saklama

Ham kareler bellekte tutulur. Onayla ve birleştir seçildiğinde alanlar, görüntü özeti, zamanlar, kimlik, kaynak ve başlık puanı SQLite içine yazılır. OCR metni ve hata kaydı kutusu başlangıçta kapalıdır. Simge profili açık onayla göreli kutu ve 8×8 renk örneği saklar. Profili sil kalıcı örnekleri kaldırır. Oturumluk örnekleri temizlemek için Simge ve alanlar sekmesindeki Örnekleri sil seçilir.

v070-before-v080.zip veritabanını içerir. Yerel ve özel tutun. Geri dönüş için uygulamayı kapatıp güncel kayıtları ayrıca yedekleyin, arşivi ayrı dizine açın ve BASLAT.bat kullanın.
