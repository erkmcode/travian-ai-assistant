# Strateji değerlendirmeleri • v0.6.0

Sentetik Galya 3×, 24 saat, bütçe 0 altın, başlangıç net üretimi 2.093/sa. Aynı köy ve ufukla ölçüldü. Tüm satırlarda altın harcaması 0. Harcama ve taşma kaynak toplamıdır.

| Strateji | Son net/sa | Harcama | Taşma |
|---|---:|---:|---:|
| Bekle | 2093 | 0 | 48232 |
| Düşük alan | 2258 | 7000 | 45109 |
| Hızlı geri dönüş | 2258 | 7000 | 45109 |
| Merkez önce | 2085 | 3935 | 44117 |
| Bonus önce | 2206,45 | 16625 | 34052 |
| Dengeli | 2399 | 18040 | 37033 |
| Öneri | 2568 | 35035 | 20922 |

Öneri orman #1 konumunda üç seviye ve tuğla #2 konumunda bir seviye ilerler. Saatlik fark +475'tir. Her aday için her adımda yeniden seçim yapılır. Bonus önceliği ilk adımda uygun bonus konumu gerektirir. Son üretim üstünlüğü, yatırımın bu sürede geri döndüğünü göstermez.

## 15 strateji notunun ölçülebilir karşılıkları

[Önceki arşiv](STRATEGY_KNOWLEDGE.md) kaynakları ve görüşleri korur. Aşağıda yalnız Galya 3× için değerlendirme kapsamı tanımlanır. Tüm notlar UNVERIFIED durumundadır. Her satırda güncel stok ve dünya kuralları varsayılır. Savaş, ticaret ve çok köy çıktıları bu sürümde ölçülmez. Bunlar gelecek çalışmaların ölçütleridir.

| Konu | Aşama | Varsayım / amaç | Fayda | Risk | Başarı ölçütü |
|---|---|---|---|---|---|
| Başlangıç | Erken | Düşük alanları dengele | Düzenli gelir | Görev ödülü değişebilir | En düşük net/sa |
| Erken ekonomi | Erken | Geri dönüşü kısa alanları seç | Üretim artar | Depo gerekebilir | Geri dönüş saniyesi |
| İkinci köy | Erken | Kültürü ve üç göçmeni eşleştir | Bekleme azalır | Ordu gecikebilir | Varış süresi |
| Başkent | Orta | Yüksek alanlar için korunaklı yer seç | Üretim sınırı genişler | Yatırım pahalı | Başkent net tahılı |
| 9 ve 15 tarla | Erken | Vaha ve destek mesafesini karşılaştır | Tahıl kapasitesi | Diğer kaynaklar sınırlı | Vaha sonrası net tahıl |
| Destek köyü | Orta | Tüccar çevrimini kısalt | Kesintisiz ikmal | Tüccar bağlanır | Teslim süresi |
| Saldırı | Orta | Saatlik gücü kıyasla | Eğitim verimi | Tahıl yükü | Hedef stok açığı |
| Savunma | Orta | İki savunma sınıfını dengele | Karma tehditlere hazırlık | Maliyet | Tahıl açığı |
| Hibrit | Orta | Bütçeyi iki role böl | Esneklik | Uzmanlaşma azalır | Ağırlıklı açık |
| Yağma | Erken | Taşıma ve kaybı kıyasla | Ek gelir | Kayıp riski | Yağma sonrası net kazanç |
| Kültür | Erken | Günlük KP açığını izle | Yerleşim zamanı | Bina gideri | Ufuk sonu KP |
| Asker ekonomisi | Orta | Eğitim maliyetini üretimle sınırla | Süreklilik | Büyüme yavaşlar | Eğitim bütçe açığı |
| Tahıl | Tümü | Serbest tahıl payı bırak | İnşaat sürekliliği | Diğer üretim azalabilir | En düşük tahıl stoku |
| Lojistik | Orta | Teslimleri kapasiteyle eşleştir | Taşma azalır | Geri dönüş süresi | Taşma kaybı |
| Dünya Harikası desteği | Geç | İkmal saatlerini dağıt | Tahıl sürekliliği | Koordinasyon gerekir | Eksik ikmal miktarı |
