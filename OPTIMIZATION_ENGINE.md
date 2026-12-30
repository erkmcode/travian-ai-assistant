# Optimizasyon • v0.6.0

Her aday aynı başlangıçtan ve aynı ufka taşınarak puanlanır. Anlık stok yerine son durumu değerlendirmek, tamamlanmamış işlerin erken gelir yazmasını önler. Eşdeğer tür ve düzeylerde ilk doğrulanmış konum korunur. Başlama anı ilk kaynak yeterlilik anıdır. Aktif inşaat beklenir. İsteğe bağlı geciktirme tüm olası saniyelerde taranmaz.

Varsayılan Budget derinlik 4, genişlik 4, 20.000 düğüm, 4 saniye ve 64 MiB tahmini bellek kullanır. Aday başına (derinlik + 1) × 8192 bayt bir koruma tahminidir. İşletim sistemi sınırı değildir. Ortak ön ekler konum ve altın dizisiyle önbelleğe alınır. Beam search sonraki derinliğe en iyi birkaç durumu taşır. Greedy karşılaştırmalarda altın kullanılmaz. exhaustive=True küçük örneklerde genişlik budamasını kaldırır. Derinlik, geçerlilik, eşdeğer alanlar ve diğer sınırlar korunur. İptal ve limitlerde bulunan en iyi geçerli sonuç döner. Hiç geçerli sonuç yoksa uyarı verilir. Zaman sınırına ulaşan tarama makine yükünden etkilenir. Hiçbir yöntem küresel optimum garantisi vermez.

| Ölçüt | Büyük değer tercih edilir |
|---|---|
| MAX_RESOURCE_PRODUCTION | Ağırlıklı brüt saatlik üretim, sonra net |
| MAX_NET_RESOURCE_PRODUCTION | Ağırlıklı net üretim, sonra rezerv üstü stok |
| MAX_AVAILABLE_RESOURCES | Ağırlıklı rezerv üstü stok, sonra net |
| MIN_TARGET_COMPLETION_TIME | Dört kaynağın toplam net hedefine ilk erişimin negatif saniyesi. Ulaşılamazsa ufuk + 1 cezası |
| MIN_GOLD_USAGE | Harcanan altının negatifi, sonra net |
| BALANCED_ECONOMY | Pozitif ağırlıklı kaynaklar içinde en düşük ağırlıklı net hız, sonra net toplam |
| CAPITAL_ECONOMY | Başkentte saatlik net tahıl, sonra net toplam |
| CULTURE_OPTIMIZATION | Son kültür puanı, sonra günlük artış |
| MILITARY_ECONOMY | Rezerv üzerindeki hedef stoklara göre ağırlıklı açığın negatifi, sonra stok |

Eşitlikte düşük altın ve az adım tercih edilir. Uygun önkoşullar ayrı aday olarak gelişebilir. Birden çok hazırlık gerektiren yollar budanabilir. Kaynakların ufukta yetmesi, oyunda işlemin uygulanacağı anlamına gelmez. Askerî hedef yalnız ekonomi talebidir.
