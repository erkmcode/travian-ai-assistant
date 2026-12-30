# Travian AI Asistanı v1.0.1-D2 • 29 Aralık 2026

**D2 geçti.** 477 benzersiz test başarılı, 0 başarısız, 0 atlanan. Yeni P0, P1, P2 veya P3 yazılım hatası bulunmadı. Açık P0/P1 yazılım engeli saptanmadı.

| Koşu | Başarılı | Başarısız | Atlanan | Süre |
|---|---:|---:|---:|---:|
| İlk ve son tam standart regresyon | 465 | 0 | 0 | 144,944 sn |
| Ayrı kaynak kontrolleri (`package_checks`) | 12 | 0 | 0 | 10,367 sn |
| Sürüm sonrası koyu tema | 6 | 0 | 0 | 9,814 sn |
| Sürüm sonrası açık tema | 6 | 0 | 0 | 9,542 sn |

Standart keşif kimlikleri ile başarılı test kimlikleri birebir eşleşti. Önceki 389 testle aynı kapsamda artış **76**. Ayrı 12 kontrolle toplam fark 88. Son iki satırdaki tekrarlar benzersiz sayıya eklenmedi. D2'de yeni test eklenmedi.

Tam koşu D1 düzeltmelerini içeren kaynakta sürüm etiketi değiştirilmeden yapıldı. İşlevsel düzeltme gerekmediği için ilk tam koşu aynı zamanda son tam koşudur. Ardından kaynak sürümü ile `package_checks.py` içindeki üç kesin sürüm beklentisi 1.0.1 oldu. İki temada sürüm, tema, manuel hesap paneli, ana panel, gezinme ve ölçeklendirme, tema seçimi tekrar geçti. `version-dark.log` ve `version-light.log` yalıtılmış çalışma dizinindedir.

## Kapsam ve yöntem

Kaynak ve test referanslarının 176 dosyalık başlangıç yedeği `backup_v101_D2_20261229_023925` altında doğrulandı. Çalışma dizini `build/d2_20261229_023925` gerçek veritabanı, dağıtım ve eski yedekleri içermiyor. Testler geçici dosyalar, bellek içi SQLite, yerel görüntüler ve sentetik örnekler kullandı. Canlı hesaba erişilmedi.

Windows, Python 3.15.3, SQLite 3.53.4, Playwright 1.66.1 ve yerel Chromium kullanıldı. Kısıtlı ortamda `asyncio.new_event_loop()` ön kontrolü 4 saniyede zaman aşımına uğradı. Bu ön kontrol test keşfinin dışında. Önceki regresyondaki gibi normal Windows izinleriyle, yalıtılmış kullanıcı tercihleri ve `TRAVIAN_BROWSER_TEST=1` ile çalıştırıldı.

- `python -B -X utf8 -m unittest discover -v` ile 28 modüldeki standart testler çalıştırıldı. Kimlik listesi `discovered.txt`, koşu kaydı `regression-first.log`.
- `python -B -X utf8 -m unittest -v package_checks` ile standart keşif kalıbı dışındaki 12 kontrol kaynak üzerinden çalıştırıldı. Koyu tema seçildi. Kayıt `package-source.log`. Paket oluşturma veya EXE testi yapılmadı.
- [Önceki 389 teste](REGRESSION_v0994.md) göre standart keşif 76 arttı. B1, B2, C1, C2 ve D1 sırasıyla 15, 19, 17, 24 ve 1 test ekledi. Ek paket kontrolleri bu artışa dahil edilmedi.

## Kapsam eşleştirmesi

Her modül bir satırda sayıldı. Aynı testin denetlediği birden fazla davranış toplamı artırmıyor.

| Doğrulanan alan | Test modülleri (`test_` önekiyle) | Sayı |
|---|---|---:|
| Üretim, tüketim, kapasite, bina ve kuyruklar | travian, building, optimizer | 49 |
| Ekonomi, ordu ve dinamik kararlar | economy, army, dynamic | 89 |
| Roma ve Galya yerleşimi, KP, kahraman, görevler, altın ve bilgi bankası | settlement, standard, beta, knowledge | 72 |
| Tek ve çoklu köy simülasyonu, transfer, tüccar dönüşü, ortak altın, iptal ve kapanış | robot, multi_village, account, notifications | 66 |
| OCR, sınıflandırma, yakalama hataları, alternatif yöntem, yerel tarayıcı, kayıt ve okuma iptali | center, regional, screen, spatial, vision_engine, vision_delivery, collector, periodic | 97 |
| Panel, temalar, Tk ölçekleri ve görünürlük | panel, ui | 16 |
| A01–A08 ve D1 ek P2 | data_identity, plan_observation, snapshot_time, queue_observations | 76 |

SQLite kalıcılığı ayrıca geçici veritabanına sentetik köy kaydedilip yeniden açılarak kontrol edildi. Veri örnekle eşleşti. `integrity_check` sonucu `ok`, `foreign_key_check` ihlal sayısı 0. Bu ek kontrol benzersiz test sayısına dahil edilmedi.

## Dokuz bulgunun birlikte doğrulanması

| Bulgu | Başarılı testlerden örnek | Doğrulanan davranış |
|---|---|---|
| A01 | `test_copy`, `test_rename`, `test_sources_separate` | Bilinen sentetik kopyalar ayrı kalıyor. |
| A02 | `test_wrong_village`, `test_conflicting_player`, `test_missing_identity` | Çelişki engelleniyor, eksik kimlikte ayrıca doğrulama aranıyor. |
| A03 | `test_changed_village`, `test_version_clears_output`, `test_expired_training` | Hesap başında sürüm ve tazelik denetleniyor, eski sonuç temizleniyor. |
| A04 | `test_copy_mtime_rename`, `test_replay`, `test_timezone` | Dosya tarihi gözlem yerine geçmiyor. Özgün zaman korunuyor. |
| A05 | `test_new_rate`, `test_spending`, `test_two_villages` | Uyuşmayan veriler birleştirilmiyor, stok ileri taşınmıyor. |
| A06 | `test_unit`, `test_total`, `test_army_adapter`, `test_settlement` | Onaylı ve ödenmiş Galya sırası desteklenen motorlara aktarılıyor. |
| A07 | `test_new_regional_empty`, `test_partial_preserves`, `test_old_or_conflicting_empty` | Aktif, doğrulanmış boş ve yetersiz kanıt ayrılıyor. |
| A08 | `test_preview`, `test_correction_cannot_remove_conflict` | Profil ve okunan kimlik ayrılıyor. Düzeltme çelişkiyi gizlemiyor. |
| D1 P2 | `test_wrong_active_values_preserve_approved_queue` | Depo yerine ambar ve 600 yerine onaysız 1 saniye ayrı ayrı reddedildi. Önceki onaylı kayıt iki durumda da değişmedi. |

Birleşik akışta `test_center.PrivateChecks.test_queue_plan` yerel OCR karelerini geçici SQLite kaydı ve plan denetimine taşıdı. Uyumsuz zaman reddedildi. Eşzamanlı net üretim sentetik olarak doğrulandıktan sonra plan sınandı. Eğitim ve kaynak sınırları ayrı senaryolarla kontrol edildi. `test_chromium_panel` ve `test_playwright` çevrimdışı geçti. `test_background_cancel_and_close` ve `test_stop_and_close_cancel_running_read` iptal ve kapanışı kapsadı. %100, %125 ve %150 Tk ölçekleri yerel arayüz testlerinde kullanıldı.

## Bütünlük ve karar

Gerçek SQLite dosyası yalnız salt okunur ve değişmez bağlantıyla denetlendi. Başlangıç ve bitişte bütünlük sonucu `ok`, yabancı anahtar ihlali 0. İki ölçümde de aynı SHA-256 değerleri alındı.

| Dosya | Başlangıç SHA-256 | Bitiş SHA-256 |
|---|---|---|
| `panel.sqlite3` | `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9` | `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9` |
| `dist/Travian100/Travian100.exe` | `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1` | `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1` |

Kaynak sürümü v1.0.1 olarak kapatıldı. Mevcut dağıtım v1.0.0. [Saha doğrulamaları ve teknik sınırlar](RELEASE_NOTES_v101.md) açık. [OCR hazırlığı](OCR_PREP_v102.md) korundu. v1.0.2 geliştirmesine geçiş uygun, çalışma başlatılmadı.
