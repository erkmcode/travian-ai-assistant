# Performans • v0.7.0

## v0.7.0 • Kayan ufuk ölçümü

Windows, Python 3.15, test_army.fixture(), ECONOMY, 10 Falanks, 6 saatlik dönem. optimize için üç çalıştırmanın medyanı, arayüz ve SQLite hariç. Düğüm sayısı eğitim kararlarını ve ayrı ekonomik aramayı kapsar.

| Saat | ms | Düğüm | Seçilen yeni yatırım |
|---:|---:|---:|---:|
| 6 | 124,22 | 396 | 1 |
| 12 | 116,50 | 434 | 2 |
| 24 | 130,35 | 507 | 4 |
| 48 | 157,32 | 646 | 8 |
| 72 | 179,58 | 780 | 12 |
| 168 | 272,36 | 1288 | 28 |

Bu sentetik örnekte hedef 1.350 saniyede tamamlandı. Çok sayıda birlik ve düşük stok daha çok bekleme olayı üretir. Bellek sınırı tahmindir, süreç belleği ölçülmedi.

## Önceki sürüm kayıtları

# Performans • v0.6.0

Windows 64 bit, Python 3.15.3. test_economy.example() köyüne sentetik değirmen #25 seviye 0 eklendi. Saat dışında aynı ayarlarla üç koşunun arama süresi medyanı ölçüldü. Arayüz ve SQLite hariç. Net toplam saatlik, taşma dört kaynağın yuvarlanmış toplamıdır.

| Saat | ms | Aday | Net/sa | Taşma |
|---:|---:|---:|---:|---:|
| 1 | 120,40 | 385 | 2284 | 0 |
| 6 | 171,97 | 425 | 2505 | 0 |
| 12 | 189,50 | 425 | 2568 | 3673 |
| 24 | 189,81 | 425 | 2568 | 20922 |
| 48 | 188,78 | 425 | 2568 | 82554 |
| 72 | 194,75 | 425 | 2568 | 144186 |
| 168 | 179,86 | 425 | 2568 | 390714 |

En çok dört yeni iş arandı. Uzun ufukta arama derinliği sabit olduğu için depolar dolar. 168 saatlik plan tüm haftayı sürekli geliştirme ile doldurmaz. Bellek ve süre testleri sınır davranışını denetler. Gerçek süreç belleği ölçülmedi.
