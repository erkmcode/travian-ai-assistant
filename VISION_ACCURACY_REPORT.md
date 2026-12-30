# Sentetik görüntü ölçümü • v0.9.0

Aynı 10 dosya üzerinde python -m measure_vision tekrar çalıştırıldı. Beklenen 19 değer okundu. Eksik, yanlış ve fazladan alan sayıları sıfırdı. İki olumsuz kontrol dahil 10 ekran etiketi beklenenle eşleşti. Sonuç yalnız bu küçük sentetik veri kümesi için geçerlidir. Gerçek oyun ekranı ölçülmedi.

Üretim başlığı altında tek satırlık cıay etiketi ve geçerli tam sayı birlikte aranır. Bozuk rakamlar düzeltilmez. 3600 piksel ve üzeri genişlikteki yerel görüntüler OCR için yarıya ölçeklenir. Özgün PNG önizlemesi ve özeti korunur. Kutu koordinatları özgün boyuta geri taşınır. Bu yöntem küçük yazılı başka ekranlarda ayrıca sınanmalıdır. 02-uretim.jpg üzerinde 990 ve 04-asker.png üzerinde Kılıçlı 47 regresyonları çalıştırılır.

## Önceki v0.8.0 ölçümü

Windows Türkçe OCR ile synthetic/cases.json içindeki 10 görüntü tek tek işlendi. Sekiz başlıklı örnek ve iki olumsuz örnekte beklenen ekran etiketi elde edildi. Beklenen 19 değerin 17'si birebir eşleşti, 2'si eksik kaldı. Yanlış değer ve beklenmeyen fazladan alan sayısı bu kümede sıfırdı. Elle düzeltme kullanılmadı.

| Dosya | Tür | Doğru / beklenen | Eksik |
|---|---|---:|---|
| 01-stok.png | Stok | 4 / 4 | — |
| 02-uretim.jpg | Net üretim | 3 / 4 | Saatlik tuğla 990 |
| 03-binalar.png | İki depo yuvası | 2 / 2 | — |
| 04-asker.png | Askerler | 1 / 2 | Kılıçlı 47 |
| 05-insaat.png | İş, süre, hedef | 3 / 3 | — |
| 06-egitim.jpg | Bitiş | 1 / 1 | — |
| 07-kultur.png | Kültür | 2 / 2 | — |
| 08-bilinmeyen.png | Olumsuz kontrol | 0 / 0 | — |
| 09-celiski.png | Çelişkili başlık | 0 / 0 | — |
| 10-eksik.jpg | Eksik etikette sayı yok | 1 / 1 | — |

Clay etiketi OCR çıktısında cıay olarak görüldü. Kılıçlı satırı OCR metninde yoktu. Belirsiz Wood ??? için sayısal değer beklenmedi. Bina türü ile seviye aynı yuva için birlikte sayıldı. Bitiş karşılaştırması saat, dakika ve saniyeye göre yapıldı.

Örnekler sade metinli sentetik görüntülerdir. Gerçek oyun arayüzü, oyuncu verisi ve farklı tarayıcı temaları ölçülmedi. Bu sayılar gerçek görüntüler için başarı oranı sağlamaz. Tekrar ölçmek için proje kökünde python -m measure_vision çalıştırın. Görüntüleri yeniden üretmek için synthetic/render.ps1 kullanılabilir. OCR sürümü ve yazı tipi sonuçları etkileyebilir.
