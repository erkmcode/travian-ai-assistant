# Travian AI Asistan v3.0.1

1 Ocak 2027 • Windows x64

## Arayüz

Genel Bakış, Köy Yönetimi, Strateji Merkezi, Askeri Yönetim, Robot Kontrol Merkezi, Görüntü Merkezi, Travian Bilgi Bankası ve Ayarlar aynı Tkinter tasarımını kullanır. Koyu temada arka plan `#101010`, kartlar `#202020`, kontroller `#383838`, kenarlıklar `#333333`, metin `#F5F5F5` ve ikincil metin `#A0A0A0` rengindedir. Açık tema beyaz ve gri yüzeylerle eşleşir. Güvenlik, başarı ve uyarı renkleri bu durumlara ayrılmıştır.

Robot Kontrol Merkezi oturum ayarları, sonuç, gözlem, işlem motoru, çoklu köy ve deneyim için ayrı sekmeler içerir. Acil durdurma ve oturum kontrolleri sekmelerin üstünde kalır. Deneyim penceresi seçili köyü, halkı, stratejiyi ve öğrenme profilini gösterir. Sınama sonucunda yetersiz örneklem ve aday reddi ayrı durumlar olarak görünür. Doğrulanmış ağırlıklar ayrı onayla etkinleştirilir.

## Dağıtım ve test komutları

- Windows paketi `dist/Travian301/Travian301.exe` ile yanındaki `_internal` klasöründen oluşur.
- EXE, PE x64 başlığıyla doğrulandı. Boyutu 5.906.445 bayt, SHA-256 özeti `e51e62eb73c1e173a4e31084828fb0b91724e070a1f57ce91708020c5a73da3c`.
- Kaynak kabulü `python -m unittest -v test_acceptance301` ile çalışır. Tam yerel regresyon `python -m unittest discover -v` ile çalışır.
- EXE kabulüne örnek komut `Start-Process -FilePath .\dist\Travian301\Travian301.exe -ArgumentList '--package-test', 'kabul.log' -Wait -PassThru`. `TRAVIAN_THEME_FILE` testin yalıtılmış tema dosyasını, `TRAVIAN_PACKAGE_THEME` beklenen `Açık` veya `Koyu` değerini seçer.
- Görsel kabul `python visual_checks301.py screenshots/v301/koyu` komutuyla seçilen tema için çalışır. Görüntüler ve toplu önizlemeler `screenshots/v301/koyu` ve `screenshots/v301/acik` altındadır.

## Kabul kapsamı

Sekiz akış açılışı, Robot Kontrol Merkezi’ni, 11 işlem türü için doğrulanmış makbuzları, beş köyün duraklatılıp sürdürülmesini, yeni uygulama sürecinde deneyimlerin okunmasını, karar analizini, kontrollü öğrenme ve geri almayı, işlem yazımı öncesinde acil durdurmayı kapsar. Geri alma testi etkinleştirme için sentetik bir sürüm kanıtı kullanır. Canlı oyun otomasyonu kapalıdır.

Yerleşim denetimi 1366×768, 1920×1080 ve 2560×1440 Tk istemci boyutlarını %100, %125 ve %150 Tk ölçek ayarlarıyla birleştirir. Fiziksel görüntü alma 2560×1440 Windows oturumunda yapıldı. Fiziksel monitörler arası DPI geçişi bu denetimin dışındadır.

İki temada 18 yerleşim koşulu geçti. 70 pencere görüntüsü ve iki toplu önizleme kaydedildi. Küçük ekran araç çubukları daraltılarak görüntü önizlemesi için yer açıldı.

Tam regresyon çevrimdışı Chromium ve özel OCR denetimleri dâhil 633/633 geçti. Toplam süre 302 saniyeydi. Paket kabulü koyu temada 20/20 (64,8 saniye), açık temada 20/20 (52,7 saniye) geçti. Geçici kullanıcı profiliyle normal açılış ve kapanış doğrulandı. Masaüstü kısayolu `Travian AI Asistan v3.0.1.lnk`.

Kullanıcı ve çalışma alanı veritabanlarında SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0. Bu veritabanlarının ve eski Travian200/Travian300 EXE’lerinin SHA-256 özetleri başlangıçla eşleşti.
