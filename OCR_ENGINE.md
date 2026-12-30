# OCR sağlayıcıları • v0.8.0

WindowsOCR mevcut capture.recognize ve data/ocr.ps1 yolunu kullanır. Türkçe Windows OCR dil paketi gerekir. Seçili dosya veya tek pencere bellekte PNG biçimine çevrilir. SHA-256 özeti öncekiyle eşleşirse tanıma çağrısı atlanır. İşlem 25 saniye içinde tamamlanmazsa kullanıcıya yeniden deneme bilgisi verilir. Başarısız okumada veri birleştirilmez.

vision_providers.OCRProvider sözcük kutularını, OCR satırlarını, boyutları, özeti ve varsa önizlemeyi içeren bir sözlük döndürür. Interpreter.classify bir Page önerir. Interpreter.interpret alan değerleri, belirsiz anahtarlar ve açıklamalar döndürür. LocalInterpreter mevcut spatial.match işlevini kullanır. Screen.providers değiştirilebilir. Sahte sağlayıcıların kullanımı test_vision_delivery.py içindedir.

Gelecekte yerel görsel model, OpenAI API veya başka bir servis bu arayüzleri uygulayabilir. Harici sağlayıcılar external=True bildirir. Bu sürüm harici veya niteliği eksik sağlayıcıyı çağırmadan reddeder. Anahtar, istemci ve yükleme yolu bulunmaz. Arayüz güvenilir yerel kod içindir. Python eklentilerini işletim sistemi düzeyinde yalıtmaz.

Önerilen başlık yerel başlık denetimiyle uyuşmalı. Sayı, seviye ve süre kuralları tekrar uygulanır. Bilinmeyen sayı sıfıra çevrilmez. Türkçe 1.250 ve İngilizce etiketli Wood 1,250 örnekleri desteklenir. Negatif değer yalnız net üretime uygundur. Saat biçimli bitişlerde cihazın yerel saati kullanılır. Hesap saati farklıysa doğrulayın.

Değerleri çift tıklayarak düzeltin. Konum veya bitiş için sağdaki OCR satırına tıklayıp OCR satırını düzelt seçin. Bu işlem satır tabanlı eşleştirmeye geçer ve eski sözcük kutularını kullanmaz. Onaydan önce tüm alanları tekrar kontrol edin. İsteğe bağlı metin saklama açıksa düzeltilmiş satırlar kaydedilir.
