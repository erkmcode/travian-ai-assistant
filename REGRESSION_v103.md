# v1.0.3 regresyon kaydı

## Kapsam

- Önceki keşif listesi `build/v102_d2_025933/discovered-final.txt` ile `build/v103_final/discovered.txt` karşılaştırıldı. 476 kimlik korundu, 12 eklendi, 0 çıkarıldı. Ek kaynak kontrolleri `package_checks` modülündedir.
- Testler Windows üzerinde yerel Python 3.15 ile çalıştırıldı. `build/v103_final` kopyasına gerçek panel veritabanı veya EXE alınmadı. Yerel referans görüntüleri test dizininde kaldı. SQLite senaryoları bellek içi veya geçici dosyalardadır.
- `TRAVIAN_BROWSER_TEST=1`, ayrı tema profili ve kurulu Chromium ile standart unittest keşfi ve ardından `package_checks` çalıştırıldı. Ayrıntılar `standard.log` ve `package.log` içinde. Tarayıcı senaryoları yerel test belgeleri kullandı.
- Yeni testler eksik kaynak, Türkçe sayı biçimi, doluluk, negatif tahıl, süre, asker sırası, eski ve onaysız alanlar, satır formları, sonuç tablosu, süre girişi, OCR koordinatları, konumlar ve dinamik kararları kapsıyor.

## Ara koşularda bulunan sorunlar

- P2 • Görüntü Merkezi’nde %150 ölçekte 98 piksel önizleme. Düğme satırı boşluğu küçültüldü. Pencere testi eski 100 piksel koşuluyla geçti.
- P2 • Örnek form açılınca kayıt seçiminin sıfırlanması manuel geri yükleme testinde 501 yerine 475 KP gösterdi. Seçim korundu ve yükleme alanı açıkça adlandırıldı. Hedefli test geçti.
- İlk kısıtlı ortamda manuel kayıt ve Chromium panel testi başarısız oldu. Playwright robot kontrolü ile ek tarayıcı kontrolü ilerlemediği için o iki koşu sonlandırıldı. Tamamlanmamış koşular başarı toplamına katılmadı. Normal Windows izinlerinde çevrimdışı Chromium paneli ve ek tarayıcı kontrolü 2/2 geçti. Son düzeltmelerden sonra 14/14 hedefli kontrol geçti.

## Veri bütünlüğü

Başlangıç kaydı `backup_v103/hashes.json` içindedir. Asıl SQLite dosyası yalnızca salt okunur ve değişmez bağlantıyla incelendi. `PRAGMA integrity_check` sonucu `ok`, `PRAGMA foreign_key_check` sonucu sıfır ihlal.

| Dosya | Başlangıç SHA-256 |
|---|---|
| panel.sqlite3 | `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9` |
| dist/Travian100/Travian100.exe | `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1` |

## Son koşu • 29 Aralık 2026

| Küme | Keşfedilen | Başarılı | Başarısız | Atlanan | Süre |
|---|---:|---:|---:|---:|---:|
| Standart, 29 modül | 488 | 488 | 0 | 0 | 165,910 sn |
| Ek kaynak | 12 | 12 | 0 | 0 | 10,951 sn |
| Benzersiz toplam | 500 | 500 | 0 | 0 | 176,861 sn |

Çevrimdışı Chromium paneli, Playwright robotu ve tarayıcı kaynak kontrolü geçti. A01–A08 kapsamındaki kimlik, plan gözlemi, stok zamanı ve kuyruk modülleri 76/76 geçti. Eski SQLite kayıtları, iptal, arka planda hesaplama, güvenli kapanış ve köy ayrımı da koşuya dahildir. Roma ve Galya kaynak senaryoları sırasıyla 23:49:52 ve 26:37:30, üç göçmen ve sıfır altın verdi.

Son işlevsel düzeltmeden sonra tam koşu yapıldı. Kabulün ardından sürüm sabiti ve ek kaynak kontrolündeki kesin sürüm beklentileri birlikte güncellendi. İki temada başlık ve iki sürüm etiketi, tema ve ana menüler 6/6 geçti. Tekrarlar toplama eklenmedi. SQLite ve EXE için kapanış SHA-256 değerleri başlangıç sütunuyla birebir aynı.

## Yerel OCR

Aynı özel referans üzerinde ölçüm yapıldı. Görseller rapora alınmadı. Sonuçlar diğer ekranlar için doğruluk garantisi sağlamaz.

| Görüntü | Doğru | Yanlış | Eksik | Belirsiz |
|---|---:|---:|---:|---:|
| Özgün | 61 | 0 | 0 | 0 |
| %125 | 61 | 0 | 0 | 0 |
| Kontrast | 61 | 0 | 0 | 0 |
| %75 | 37 | 0 | 6 | 18 |
| %150 | 55 | 0 | 1 | 5 |
| %175 | 60 | 0 | 0 | 1 |
| %200 | 57 | 0 | 0 | 4 |
