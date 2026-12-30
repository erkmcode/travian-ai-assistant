# v1.0.2 tam regresyon • 29 Aralık 2026

**Sonuç • 488 benzersiz test başarılı, 0 başarısız, 0 atlanan.** İlk ve son keşif kimlikleri aynı. Kaynak v1.0.2 olarak kapatıldı. Windows x64 dağıtımı v1.0.0 olarak korundu.

| Koşu | Başarılı | Başarısız | Atlanan | Saniye |
|---|---:|---:|---:|---:|
| İlk standart | 473 | 3 (1 doğrulama, 2 hata) | 0 | 157,840 |
| İlk ek kaynak kontrolleri | 12 | 0 | 0 | 10,186 |
| Son standart | 476 | 0 | 0 | 164,351 |
| Son ek kaynak kontrolleri | 12 | 0 | 0 | 9,991 |
| Sürüm değişikliği sonrası koyu tema | 6 | 0 | 0 | 8,832 |
| Sürüm değişikliği sonrası açık tema | 6 | 0 | 0 | 8,824 |

İlk toplam 485/488. İşlevsel düzeltme sonrası tüm testler tekrar çalıştı. Sürüm değişikliği sonrasında başlık, sol menü, hesap etiketi, tema, panel ve gezinme kontrolleri iki temada geçti. 12 tekrar benzersiz sayıya dahil edilmedi. Yalıtılmış dizindeki `regression-first.log`, `regression-final.log`, `package-source.log`, `package-final.log`, `version-dark.log` ve `version-light.log` koşuları ayrı kaydeder.

## Birleşik doğrulama

- A01, A02 ve A08 için `test_data_identity` 15/15. A03 ve A04 için `test_plan_observation` 19/19. A05 için `test_snapshot_time` 17/17. A06, A07 ve önceki D1 P2 için `test_queue_observations` 25/25. Hatalı aktif hedef ve onaysız süre önceki kaydı değiştirmedi.
- Bölgesel okuma 15/15, merkez 17/17, dönemsel okuma 14/14, yakalama 10/10. İki yerel kareyle geçici SQLite ve plan denetimi, eksik/siyah görüntüler, kırpma, kaynak, farklı gözlem anları ve iptal sınandı.
- Bina 36/36, ekonomi 26/26, ordu 46/46, dinamik strateji 17/17, yerleşim 22/22, robot 44/44 ve çoklu köy 17/17. Arka plan iptali ve güvenli kapanış dahil. Panel 9/9 ve arayüz 7/7. Çevrimdışı Chromium ve Playwright etkin çalıştı.
- Geçici SQLite dosyasına eklenen sentetik köy yeniden açıldığında örnekle eşleşti. Gerçek dosya salt okunur ve değişmez bağlantıyla kontrol edildi. Her iki veritabanında `integrity_check` sonucu `ok`, `foreign_key_check` ihlali 0.

| Dosya | Başlangıç ve bitişte aynı SHA-256 |
|---|---|
| panel.sqlite3 | `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9` |
| dist/Travian100/Travian100.exe | `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1` |

Bilinen açık P0/P1 yazılım engeli yok. [Sürüm notlarındaki](RELEASE_NOTES_v102.md) saha sınırları korunuyor. İki saniye bir iyileştirme hedefi olarak değerlendirildi. Doğruluk ve güvenlik koşulları korunarak v1.0.3 hazırlığına geçiş uygun bulundu.

## Test ortamı ve kapsam

178 dosya içeren kaynak yedeği `backup_v102_20261229_025933` altında doğrulandı. Windows üzerinde Python 3.15.3, SQLite 3.53.4, yerel Chromium, Playwright 1.66.1 ve Türkçe Windows OCR kullanıldı. Gerçek veritabanı ve dağıtım dosyaları test kopyasına alınmadı. Uygulama verileri bellek içi veya geçici SQLite dosyalarında tutuldu. Yerel görüntüler ve sentetik senaryolar kullanıldı.

Tam koşular `build/v102_d2_025933` içinde ayrı kullanıcı tercihleri ve `TRAVIAN_BROWSER_TEST=1` ile normal Windows izinlerinde yapıldı. Standart komut `python -X utf8 -B -m unittest discover -v`. Standart keşif dışında kalan `package_checks` modülü de kaynak üzerinden çalıştırıldı. Mevcut EXE sınanmadı veya paketlenmedi.

Önceki [v1.0.1 regresyonunun](REGRESSION_v101.md) 465 standart test kimliği korundu. Yeni kimlikler B1'de 4, B2'de 1, C1'de 2, C2'de 1 ve D1'de 3. B1 sonrası bu görevde 7, sürüm genelinde **11 yeni test** var. Toplam 28 standart modül ve 476 standart test. Ayrıca 12 bağımsız kaynak kontrolü ile 488 benzersiz test. Hedefli tekrarlar toplamı artırmıyor.

## Aşama kontrolleri

| Aşama | Hedefli sonuç ve kapsam |
|---|---|
| B1 | Proje kaydında 89/89. Depo ve iki sayaç, geçersiz ve çelişkili adaylar, satır ayrımı. |
| B2 | 27/27. Bölgesel kimlik, koordinat, benzer isimler, kaynak ayrımı. |
| C1 | 22/22. Geometri, altı ölçek, eksik kare, simge ve metin konumu. |
| C2 | İlk 17/18, son 18/18. Hammadde alanları, bina konumları, simge öğretimi, aynı türdeki iki bina ve merkez varyantları. |
| D1 | 58/58, ardından 4/4 ve 2/2. Önbellek, kaynak ve zaman sınırları, ekran güvenliği, geçerli ve eksik zamanla onay. |
| D2 | Kimlik ve geometri düzeltmesi sonrası 18/18 hedefli test. |

## Bulgu ve düzeltmeler

- **P1, geliştirme ölçümü.** %150 varyantında tek bir yanlış köy adı adayı kabul edildi. Ölçekli, köşeli ayraç taşımayan adlarda iki doğrulayan okuma gerekiyor. Farklı geçerli adaylar reddediliyor. Gerçek kayıt yapılmadı.
- **P2, geometri.** %75 ve %175 örneklerinde ilk tarama yanlış kartı seçti. Kart genişliği, merkez ve kenar doğrulaması eklendi. %75'te küçük başlık ve rozetler ayrıca okunuyor. Ek rozet denemesinde yanlış dizi açılımı giderildi.
- **P2, simge öğretimi.** Haritasız iki simge örneği için hizalama zorunlu tutulunca `test_persistent_examples` başarısız oldu. Haritalı merkezde hizalama zorunluluğu korunarak bağımsız örnek desteği geri getirildi.
- **P2, önbellek.** İlk soğuk dizi denemesinde altıncı öğe olan renk tersleme işareti yükseklikle birlikte diziye dönüştü. Dikdörtgen boyutları ve işaret ayrı ayrıştırılıp özete eklendi. Tam referansla önbellek kontrolü eklendi.
- **P2, D2.** Geometri kontrolü, harita alanı taşımayan kimlik satırlarının geçerli üretim başlığını engelledi. `test_regional_match` ve `test_rejection_preserves_previous` hata verdi. `test_selected_conflict` beklenen seçili köy hatasına ulaşamadı. Kimlik satırları ile harita ayrıldı. Doğrulanmamış harita genel başlıkla kabul edilmiyor.

[OCR ölçümleri, sınırlar ve gereken ekran kanıtları](OCR_VALIDATION_v102.md) ayrı kaydedildi.
