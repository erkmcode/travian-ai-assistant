# Travian AI Asistan v3.4.0 final

## v3.3.0 • Yerel robot sürekliliği

- Çoklu Köy ekranı doğrulanmış kuruluş makbuzundan yeni köyü ekler. Yeni köy, tanımlı planıyla adil işlem sırasına katılır. Sentetik kabul senaryosu kuruluşu ve yeni köyün ilk işlemini mevcut ekranda gösterir.
- Yeniden açılan sentetik hesap, doğrulanmış makbuzları modelde yeniden kurar ve duraklatılmış köyleri korur. Aynı DB’de ikinci bir hesap yürütücüsü engellenir. Yazıldığı kesinleşmemiş işlem yeniden gönderilmez. Eşleşen makbuz olmadan güvenli kurtarma mümkün değilse hesap incelemede kalır.
- İşlem yazılmadan önceki Chromium bağlantı kaybında bir otomatik yeniden bağlantı denenir. Kullanıcı **Hesabı doğrula** ile belirsiz sonucu makbuz üzerinden inceleyebilir. Güvenlik duruşu ve acil durdurma oturumu durdurur.

## v3.4.0 • Simülasyon ve Windows

Standart 3× sentetik senaryoda ikinci köy plan tahmini Roma için 85.792, Galya için 95.850 sanal saniyeydi. 72 sanal saatlik dinamik senaryoda varışlar sırasıyla 92.876 ve 104.357 sanal saniye oldu. Her iki halkta altın harcaması 0. Dinamik koşular bu makinede yaklaşık 10–15 ms sürdü.

Windows x64 başlangıç dosyası `dist/Travian340/Travian340.exe`. Yanındaki `_internal` klasörüyle birlikte kullanılır. Yerel Chromium sentetik belgelerle çalışır. Yetkili canlı Travian bağlantısı ve üretim DOM doğrulaması açık kapsamdır. Süreklilik sınaması sanal zaman ve otomatik yeniden başlatma senaryolarını kapsar.

EXE 5.965.642 bayt, paket 1.221.541.469 bayt. EXE SHA-256 değeri `360052124ADAA84DFD281ABDC7922AEAA834AE23D4FF145DA7CA672557E5EEFF`. Normal açılış ve kapanış geçici Windows profiliyle doğrulandı. Paket denemesi yerel robotları ve Chromium’da üç köyde 10/10 makbuzu doğruladı. Masaüstü kısayolu `Travian AI Asistan v3.4.0.lnk`.

Hedefli süreklilik koşusu 26/26 ve tek tam regresyon 653/653 geçti. Tam koşu 346,786 saniye sürdü. Dondurulmuş Playwright çağrılarındaki DOM yanıt biçimi düzeltildikten sonra 13 hedefli tarayıcı ve güvenlik testi yeniden geçti. İki kullanıcı DB’si ile 26 eski EXE’nin başlangıç SHA-256 özetleri eşleşti. Her iki DB’de SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0.
