# Travian AI Asistanı • v0.9.9.4 tam regresyon ve kararlılık denetimi

28 Aralık 2026 · Windows · Python 3.15.3 · Tcl 9.0.5 · SQLite 3.53.4 · Playwright 1.66.1

## Kapsam ve yöntem

v0.9.9.3 kullanıcı kararıyla koşullu kapatıldı. Kaynak ve proje dosyalarının başlangıç sürümü v0.9.9.2. Yerel yedekteki 160 dosyanın her biri kaynakla bayt düzeyinde karşılaştırıldı. Veritabanı yedeği ayrı tutuldu. Test kopyalarına gerçek SQLite dosyaları taşınmadı. Testler bellek içi veya geçici SQLite, sentetik köyler, yerel test pencereleri ve mevcut OCR testlerinin gerektirdiği çevrimdışı görüntü dosyalarını kullandı. Chromium yalnız yerel HTML yanıtlarıyla çalıştı.

Keşif ve çalıştırma komutu yalıtılmış proje kopyasında uygulandı.

```powershell
$env:TRAVIAN_BROWSER_TEST = '1'
& "$env:LOCALAPPDATA\Programs\Python\Python315\python.exe" -X utf8 -B -m unittest discover -v
```

## Denemeler

24 modülde 389 benzersiz test bulundu. Tekrarlar ve ek kararlılık kontrolleri toplam test sayısına eklenmedi.

| Aşama | Geçti | Başarısız | Atlandı | Sonuçsuz |
|---|---:|---:|---:|---:|
| Kısıtlı ortamda ilk deneme | 259 | 1 | 0 | 129 |
| Normal Windows izinleriyle hedefli tekrar | 5 | 0 | 0 | 0 |
| İlk tamamlanan tam koşu, v0.9.9.3, 128,035 sn | 389 | 0 | 0 | 0 |
| Sürümle ilgili dört arayüz testinin tekrarı, 12,215 sn | 4 | 0 | 0 | 0 |
| Son tam koşu, v0.9.9.4, 128,477 sn | 389 | 0 | 0 | 0 |

Her iki tam koşunun başarılı test kimlikleri keşif listesindeki 389 kimlikle bire bir eşleşti. Sürüm değişikliğinden sonra `test_manual_panel`, `test_gui` (test_panel), `test_navigation_and_scaling` ve `test_theme_selector` ayrıca çalıştırıldı.

İlk denemede `test_collector.LocalTests.test_chromium_panel` 25 saniyede hazır duruma gelemedi. Ayrı tekrarda iş parçacığı Playwright olay döngüsü kurulurken Python'un `_fallback_socketpair` işlevindeki `accept` çağrısında bekledi. `test_robot.RobotTests.test_playwright` sırasında ilerlemeyen ilk süreç durduruldu. Bu test ve henüz başlamayan 128 test sonuçsuz kaldı. İzinli işlem ilk geçici dizine erişemediği için çalışma alanında ayrı bir test kopyası oluşturuldu. Burada aynı kodla dört `test_collector` testi ve robotun Playwright testi geçti. Bu ortam sorunu için uygulama kodunda veya test eşiklerinde değişiklik gerekmedi.

## Kapsam eşleştirmesi

| Modüller | Sayı | Kontrol edilen davranışlar |
|---|---:|---|
| test_travian, test_standard, test_optimizer, test_beta | 34 | Kaynak üretimi ve tüketimi, kuyruklar, KP, alanlar, bütçe, aktif inşaat, süre ve maliyet |
| test_building, test_knowledge | 65 | Bina önkoşulları, kapasite, katalog ve sürüm uyumu, bonuslar, eksik veya çelişkili bilgi |
| test_economy, test_army, test_dynamic | 89 | Depo ve ambar, taşma, tahıl, ekonomi ve askerî strateji, eğitim kuyrukları, doğrulanmamış maliyetler, dinamik karar ve yeniden planlama |
| test_settlement | 22 | Roma ve Galya 3×, KP eşiği, göçmen eğitimi, boş hak ve yük koşulları, kahraman, görev ödülü ve altın sınırı |
| test_robot, test_multi_village | 61 | Tek ve çoklu köy, 6–168 saat, ortak zaman çizelgesi, kaynak ayrımı, iptal, tüccar kapasitesi ve dönüşü, transfer, ortak altın |
| test_center, test_spatial, test_regional, test_screen | 41 | OCR konumları, düzeltme, onaylı veri koruması, siyah ve boş kareler, belirgin eksik çizim, alternatif yakalama |
| test_vision_engine, test_vision_delivery, test_periodic | 52 | Sınıflandırma, yerel sağlayıcılar, eski SQLite, taslak ve simge kalıcılığı, iptal, önbellek ve tekrarlar |
| test_account, test_collector, test_notifications, test_panel, test_ui | 25 | Profil, yerel Chromium, taklit bildirimler, kayıt, Tk ölçeği, tema tercihi, Türkçe metinler ve süreler |

Oyun kurallarına ilişkin kapsam yerel modele aittir. Sunucu zamanlaması ve bilgi bankasındaki açık kurallar için [veri denetimi](DATA_VALIDATION_REPORT.md) geçerlidir.

## Önceki 14 bulgu

[v0.9.8 denetimindeki](AUDIT_v098.md) her bulgu, sonraki düzeltme kaydı ve ilgili otomatik testle eşleştirildi.

| Bulgu | Denetlenen davranış | Örnek doğrulama |
|---|---|---|
| P0-01 | Gerçek ve sentetik kaynakların hesap ve transfer sınırları | `test_source_boundaries`, `test_no_mixed_sources` |
| P0-02 | Bellek içi panelin açılması, verinin korunması ve bağlantının kapanması | `test_memory_panel_lifetime`, `test_ocr_review` |
| P1-01 | Etkin inşaatın hedef, konum ve gözlem tutarlılığı | `test_observed_queue_consistency` |
| P1-02 | Kuyruk adımı başlarken önkoşullar ve köşk/saray çakışması | `test_queue_prerequisites_at_start` |
| P1-03 | Eğitimin kendi gözlem saatinden ilerlemesi | `test_training_observation_clock` |
| P1-04 | Karar anı ve hesap önerisi zamanları | `test_account_decision_time` |
| P1-05 | Transfer listesinde stok, gelen yük, tüccar dönüşü | `test_transfer_list_stock_and_incoming`, `test_transfer_list_merchant_return` |
| P1-06 | Önceden ödenen işin bitişi, diğer köy ve eşzamanlı transfer | `test_prepaid_forest_and_independent_village`, `test_prepaid_at_horizon_with_transfer` |
| P2-01 | Saklanan saniye ve kullanıcıya gösterilen süre | `test_transfer_ui` |
| P2-02 | Altı köyde sütun genişliği ve iki yönde kaydırma | `test_refresh_six_villages`, `test_capture_controls_fit_and_tables_scroll` |
| P2-03 | Arka planda 168 saatlik hesap, iptal ve kapanış | `test_background_cancel_and_close` |
| P2-04 | Altı köyün tek bağlantıyla yenilenmesi ve rol kaydı | `test_refresh_six_villages` |
| P2-05 | Doğrulanmamış veya sıfır maliyetlerin engellenmesi | `test_training_cost_trust`, `test_real_input_guards` |
| P3-01 | Türkçe kuyruk ve robot metinleri, 24 saati aşan süre | `test_queue_display` |

14 bulgunun tamamı kapalı. İki P0, altı P1, beş P2 ve bir P3 için testler geçti. Önceki denetimde başarısız olan `test_ocr_review` ve `test_transfer_ui` de bu kümede. Yeni uygulama hatası tespit edilmedi. Eklenen otomatik test sayısı 0.

## Kararlılık ve veri güvenliği

- Panelin `--test` açılış ve kapanışı geçti. `--ocr-test` ile 1280, 1920 ve 2560 piksel genişliklerde sekizer değer ve 2560×1392 konum testi doğrulandı.
- v0.9.9.4 sürüm bilgisi başlıkta, sol menüde ve Hesap Bağlantısı sayfasında kontrol edildi. Açık ve koyu temada %100, %125 ve %150 Tk ölçekleriyle 800×540 ve 1240×760 boyutlarında açılış ve kapanış denendi. Geçici veritabanı yeniden açıldığında sentetik stok ve gözlem saati korundu. Her iki temada çalışan 168 saatlik simülasyon iptal edilip 6 saatlik hesap tamamlandı. Tk geri çağrı hatası görülmedi.
- Bölgesel OCR testinde özgün ve kontrastı değiştirilmiş örnekte 61/61 doğru sonuç alındı. %125 büyütülmüş görüntüde 50 doğru, 0 yanlış, 2 eksik ve 9 belirsiz veya çelişkili alan vardı. Eksik zorunlu verinin onayı engellendi. Bu sonuç `test_variants` kabul koşulunu karşıladı.
- `test_old_sqlite` eski şemayı, `test_panel_reopen_with_draft` köylerin, onaylı verinin ve simge profilinin geri yüklenmesini ve taslağın kalıcı kayda geçmemesini sınadı.
- Yerel yedekler `backup_v0994/source_v0992` ve `backup_v0994/panel_v0992.sqlite3` içinde. Gerçek dosya salt okunur denetlendi. Kaynak ve yedekte 14 tablo, `PRAGMA integrity_check` sonucu `ok` ve `PRAGMA foreign_key_check` sonucu 0 ihlal.
- Çalışma öncesi ve sonrası `panel.sqlite3` SHA-256 değeri `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9`. Son dosya başlangıç yedeğiyle bayt düzeyinde eşleşti. Geçici test kopyaları kaldırıldı.

## Açık doğrulamalar

M15 gerçek göçmen eğitiminin birim ve toplam sayacı, M16 gerçek KP geçiş zamanı, M17 gerçek kahraman ödülü teslim zamanı, fiziksel Windows DPI ve gerçek F8 hizası beklemede. Önceki aralıklı üst form görüntü kaybının özgül nedeni belirlenemedi. Açıklaması bulunamayan üç iyileştirme notu kullanıcı kararıyla ertelendi ve açık kaldı.

## Sürüm kararı

Otomatik testlerin tamamı geçti, bilinen açık P0 veya P1 engeli yok ve veri bütünlüğü korundu. Uygulama **v0.9.9.4** sürümüne yükseltildi. v1.0.0 kararı açık saha doğrulamalarının değerlendirilmesini bekliyor. Toplam çalışma süresi izin beklemeleri dahil yaklaşık 25 dakika.

Değişen dosyalar `travian/__init__.py`, `README.md`, `CHANGELOG.md`, `PROJECT_STATUS.md` ve `PROJE_YOL_HARITASI.txt`. Yeni rapor `REGRESSION_v0994.md`. Kaynak ve veri yedeği ayrı yerel klasörde tutuluyor.
