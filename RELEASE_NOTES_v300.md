# v3.0.0 sürüm notları • 1 Ocak 2027

Yerel entegrasyon, PR #2’nin incelemede kabul edilen `8ae1d93` tabanını kullanır. Robot Kontrol Merkezi gözlem, plan, işlem makbuzu, sentetik hesap durumu, deneyim analizi ve öğrenme denetimlerini bir araya getirir. Deneyim geçmişinde analiz ile öğrenme denetimleri ikinci satıra alındı. Bu yerleşim %150 Tk ölçeklemesinde sınandı.

## Sentetik senaryolar

İkinci köy karşılaştırması iki halk için aynı Standart Legends 3× sentetik başlangıcı kullandı. Stok 6.000, kapasite 6.300 ve KP 490 idi. Köşk seviye 9, seyahat 120 sanal saniyeydi. Yerleşim planlayıcısının tahmini ile dinamik stratejinin olay zamanında vardığı an ayrı ölçümlerdir. Dinamik koşu, planlayıcının seçtiği rotayı birebir yeniden yürütmez.

| Halk | Plan tahmini, sanal sn | 24 saatte varış | 72 ve 168 saatte dinamik varış, sanal sn | Altın |
|---|---:|---|---:|---:|
| Roma | 85.792 | Tamamlanmadı | 92.876 | 0 |
| Galya | 95.850 | Tamamlanmadı | 104.357 | 0 |

Dinamik yerleşim hesaplarının duvar süresi 11–17 ms, plan tahminlerinin süresi 3–4 ms oldu. Bunlar tek makinede sentetik ölçümlerdir.

Dengeli gelişim robotu her iki halkta da 24, 72 ve 168 sanal saati tamamladı. Tamamlanan işlem sayıları sırasıyla 28, 52 ve 89 oldu. Her koşuda altın 0 kaldı. İşlemler geçici SQLite dosyasına makbuzla kaydedildi ve karar analizindeki başarılı kayıt sayısı tamamlanan işlem sayısıyla eşleşti. Gerçek veri alanı boş kaldı.

| Sanal ufuk | Roma duvar süresi | Galya duvar süresi |
|---|---:|---:|
| 24 saat | 2,726 sn | 2,558 sn |
| 72 saat | 5,011 sn | 4,755 sn |
| 168 saat | 8,618 sn | 7,050 sn |

On köylü 168 sanal saatlik hesap planı her iki halkta 1.190 işlem tamamladı. Duvar süresi Roma’da 6,215 sn, Galya’da 2,975 sn oldu. Bu ölçümler günlerce açık bırakılan bir uygulama denemesini temsil etmez.

## Deneyim analizi ve öğrenme

Sabit sentetik gruplarla süreç zirvesi 2.400, 10.000 ve 100.000 kayıtta sırasıyla 29,77, 30,01 ve 30,21 MiB oldu. Analiz süreleri 41,43, 140,73 ve 1.361,13 ms idi. Python tahsis zirvesi üç koşuda da 1,05 MiB olarak ölçüldü. 168 saatlik büyüme koşusunun makbuzlu geçici SQLite dosyası 2.842.624 bayta ulaştı.

Sabit strateji ve aday, 24, 72 ve 168 saatlik her ufukta 10 eş başlangıçta karşılaştırıldı. Aday 24 saatte net üretimi 2.090’dan 2.164’e çıkardı, fakat her ufukta kültür ölçütü 10/10 eşte geriledi. 168 saatte birikmiş KP 720,85 yerine 716,85 oldu. Altın her iki grupta 0 kaldı. Aday kabul edilmedi.

## Robot Kontrol Merkezi

Yalıtılmış Tk oturumunda başlatma, duraklatma, sürdürme ve durdurma düğmeleriyle durum geri bildirimi doğrulandı. 15 kontrol düğmesi ve yedi öğrenme menü komutu erişilebilirdi. Gözlem, sentetik işlem, çoklu köy ve makbuz uzlaştırması da ayrı UI ve entegrasyon testleriyle sınanır.

## Kaynak kabulü

Tam yerel regresyon 256,797 saniyede 625/625 geçti. Bu sayıya 19 özel OCR ve 23 PR #2 regresyon testi dâhil. 12 ek kaynak kontrolü 14,894 saniyede geçti. Başarısız veya atlanan test yok. Tk yerleşimi %100, %125 ve %150 ölçeklemede doğrulandı. Özel OCR referansları testleri geçti. Diğer ölçek örneklerinde görülen eksik okumalar, gerçek Roma ekranı ve fiziksel ekran DPI saha ölçümü açık kalır.

## Windows x64 paketi

`dist/Travian300/Travian300.exe` ve yanındaki `_internal` klasörü birlikte taşınır. EXE 5.816.449 bayt, dağıtım dizini toplam 1.221.392.276 bayttır. EXE SHA-256 özeti `7a65d6d3f2cae5abb8f9dfbeb86eaff46a23ef9ef4546a3e3af204efd218bf41` değeridir. Paket PE x64 başlığı ve gömülü Chromium bağımlılıkları doğrulandı. Pakette kullanıcı SQLite dosyası yok.

İlk paketleme denemesi yerel PyInstaller araç dizininin erişim izinlerinde durdu. Aynı 6.22.3 sürümü ayrı araç ve önbellek dizinleriyle kullanılarak paket 22,950 saniyede oluşturuldu.

| Yalıtılmış paket kontrolü | Sonuç | Duvar süresi |
|---|---|---:|
| Koyu tema | 12/12 | 17,931 sn |
| Açık tema | 12/12 | 14,762 sn |
| Robot ve Roma yerel eğitimi | Geçti | 2,107 sn |
| Windows OCR | Geçti | 3,925 sn |
| Normal pencerenin açılıp kapanması | Geçti | 1,459 sn |

Çalışma alanı ve uygulama profilindeki DB’lerde SQLite bütünlük sonucu `ok` ve yabancı anahtar ihlali 0. Korunan dosyaların SHA-256 değerleri eşleşti.

| Korunan dosya | SHA-256 |
|---|---|
| Çalışma alanı `panel.sqlite3` | `b81ae799309108679dc188acb9acdb0010bec18cac36105be0de5b8b66fc26f9` |
| Uygulama profili `TravianBeta/panel.sqlite3` | `b77dbac530eb0edf0a3ee27756af5e523d6c9242ba773717ff1bcc92ce39e2ba` |
| `Travian200.exe` (build ve dist) | `29cd849b466dbf24a0bab54cd52a56bd53b9ae715efc7a26dd6c4ba95749d42d` |

## Bilinen açık kapsam

- Chromium işlem desteği 3/11. Desteklenen işlemler alan yükseltme, bina yükseltme ve bina kurma.
- Gerçek oyun adaptörü ve saha doğrulaması açık.
- Uzun vadeli adaptif öğrenme üstünlüğü kanıtlanmadı. Bu kabulde deneysel ağırlık etkinleştirilmedi.
- Chromium ile Python arasında ortak atomik işlem garantisi yok. Yerel seçim ve yazım sınırı yalnız uygulamanın denetimindeki olayları sıralar.
- Playwright sürücüsü veya işletim sistemi tamamen donarsa zaman aşımı garanti edilemez.
