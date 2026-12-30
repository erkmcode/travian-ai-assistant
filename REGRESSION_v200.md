# v2.0.0 regresyon kaydı • 30 Aralık 2026

| Koşu | Keşfedilen | Başarılı | Başarısız | Atlanan | Süre |
|---|---:|---:|---:|---:|---:|
| Standart unittest | 534 | 534 | 0 | 0 | 200,214 sn |
| Ek kaynak kontrolleri | 12 | 12 | 0 | 0 | 10,771 sn |
| Benzersiz toplam | 546 | 546 | 0 | 0 | 210,985 sn |

Önceki 530 standart ve 12 ek test korundu. Dört yeni test, kahraman TP eşiğinin üretime yansımasını, geçersiz ilerleme verisinin reddini, iki halkın geniş yerel eğitimini ve doğrulanmamış maliyetin elenmesini kapsar. 82 hedefli test ve sürüm etiketi güncellendikten sonra iki ek tekrar geçti. Paket başlangıç denemeleri ayrı kaydedilir. Tam koşu `build/v200` kopyasında bellek içi veya geçici veritabanlarıyla yapıldı. Çevrimdışı Chromium ve Playwright testleri koşuya dahildi.

Özgün, %125 ve kontrast referanslarında 61/61 doğru, 0 yanlış. Diğer ölçeklerdeki eksikler ve gerçek Roma ekranı, M15–M17, fiziksel DPI ve F8 saha doğrulamaları açık.

32 sentetik performans örneği 1, 2, 5 ve 10 köy ile iki halkın 6, 24, 72 ve 168 saat ufuklarını kapsadı. On köy, 168 saatte Roma 11,304 sn ve Galya 7,768 sn sürdü. Her iki senaryoda 954 işlem tamamlandı. Ayrıntılar `build/v200/performance.json` içinde.

Salt okunur SQLite kontrolü `ok`, yabancı anahtar ihlali 0. Başlangıç ve kapanış SHA-256 özetleri eşleşti.

| Dosya | SHA-256 |
|---|---|
| panel.sqlite3 | `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9` |
| dist/Travian100/Travian100.exe | `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1` |

## Windows x64 paket kontrolleri

| Koşu | Sonuç | Süre |
|---|---:|---:|
| Koyu tema paket kontrolleri | 12/12 | 13,660 sn |
| Açık tema paket kontrolleri | 12/12 | 13,849 sn |
| Yerel başlatma ve geniş Roma eğitimi | Geçti | — |
| Sentetik OCR başlangıcı | Geçti | — |

Paket tekrarları 546 benzersiz kaynak kontrolüne eklenmedi. Yalıtılmış profiller kullanıldı. Çevrimdışı Chromium, beraberindeki paket dosyalarından açıldı. PE makine kodu 0x8664. Paket klasöründe kullanıcı veritabanı yok.
