# Hızlandırılmış robot koşuları • v0.9.0

26 Aralık 2026 tarihinde python -m simulate_robot ile bağımsız sentetik koşular yapıldı. Varsayılan ECONOMY profili, sıfır rezerv, sıfır altın, 24 saatlik arama ufku ve tek adımlı karar kullanıldı. Tüm satırlarda başlangıç stoku 6000 / 5900 / 5700 / 5600. Kaynak sırası odun, tuğla, demir, tahıl.

| Süre | Plan sayısı | Tamamlanan | Son stok | Başlangıca göre fark | Altın | Hata |
|---|---:|---:|---|---|---:|---:|
| 6 saat | 3 | 2 | 6300 / 3579 / 5577 / 4944 | +300 / −2321 / −123 / −656 | 0 | 0 |
| 24 saat | 8 | 5 | 6300 / 6300 / 4983 / 6152 | +300 / +400 / −717 / +552 | 0 | 0 |
| 72 saat | 30 | 17 | 6300 / 6300 / 3004 / 6300 | +300 / +400 / −2696 / +700 | 0 | 0 |
| 7 gün | 94 | 60 | 6300 / 4762 / 3840 / 6300 | +300 / −1138 / −1860 / +700 | 0 | 0 |

Yedi günlük toplam maliyet 124955 / 143255 / 110045 / 81510 oldu. Net saatlik üretim 579 / 579 / 462 / 473 değerlerinden 2121 / 1920 / 1404 / 3382 değerlerine ulaştı. Depo sınırları nedeniyle stok farkı toplam üretim kazancını tek başına göstermez.

Uzun koşular bellek yürütücüsünü kullanır. Ayrı Chromium testi altı saatlik iki geliştirmeyi, sonuç sayfasını ve kapanan tarayıcıyı sınar. İnceleme arşivindeki results/simulation.json konum, tür, seviye, ilk ve son saniye, işlem bedeli ve günlük sayaçları içerir. Bu sonuçlar canlı sunucu performansını ölçmez.
