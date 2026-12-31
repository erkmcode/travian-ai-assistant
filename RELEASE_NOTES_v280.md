# v2.8.0 sürüm notları • 31 Aralık 2026

## PR #2 • Yanıtsız DOM çağrısına süre sınırı

Çevrimdışı Chromium doğrulaması en fazla bir saniye yanıt bekler. Zaman aşımı ve bağlantı kesintisi eski bağlantının kanıtını geçersiz kılar. Geç yanıt yazımı başlatamaz. Kesin yazım öncesi iptalde model kilidi ve işlem izni kapanır. Yazım sonrası doğrulanamayan sonuç Belirsiz kalır ve yeniden gönderilmez.

Playwright 1.66.1 ile çözülmeyen Promise ve meşgul çizici 100 ms deneme sınırında zaman aşımına uğradı. Süre sınırı sürücü bekleyişine uygulanır. Çizicide başlamış salt okunur JavaScript sonradan tamamlanabilir ve uygulama yanıtını kullanmaz. Sürücü veya işletim sistemi donması bu garantinin dışındadır. [Playwright Page API](https://playwright.dev/python/docs/api/class-page#page-wait-for-function)

125 hedefli test geçti. SQLite bütünlük sonucu `ok` ve kullanıcı DB’si ile Travian200.exe SHA-256 özetleri eşleşti. Tam regresyon v3.0.0 kabulünde çalıştırılacak.

## PR #2 • C03 model yazım sınırı • 1 Ocak 2027

Son tarayıcı kanıtı model kilidi alındıktan sonra, güvenlik işareti, ekran ve köyü bir arada denetleyen DOM okumasıyla toplanır. Gözlem sürümü, güvenlik, durdurma ve fiilî yazım aynı model işleminin parçasıdır. Acil durdurma ayrı kilitle işlenir. Son kanıt sonrası durdurma kilidi için beklenmez.

Çevrimdışı Chromium ve Python modeli ayrı süreçlerdir. Uygulama, yönettiği köy geçişlerini ve yerel model yazımlarını sıralar. Haricî bir Chromium değişikliğiyle ortak atomik işlem garantisi verilemez. Yazım öncesinde doğrulanamayan tarayıcı kanıtı işlemi engeller. Yazım sonrası doğrulanamayan sonuç belirsiz kalır ve yeniden gönderilmez.

Model kilidine giriş dâhil beş yaşam döngüsü senaryosu ve önceki C03 vakalarıyla 123 hedefli test geçti. SQLite ve DB/EXE bütünlük kontrolleri eşleşti. Tam regresyon nihai sürüm kabulünde çalıştırılacak.

## PR #2 • C03 yazım sınırı düzeltmesi • 1 Ocak 2027

Yerel tarayıcı köyü ve güvenlik durumu, yazım sınırı açıldıktan sonra doğrulanır. Simülatör güvenlik uyarısını sürüm uyuşmazlığından ve diğer retlerden önce değerlendirir. Güvenlik uyarısı tüm hesabı durdurur. Acil durdurma tarayıcı doğrulaması sürerken işlenebilir. Kesin yazım öncesi ret kaydın yazım iznini kapatır. Belirsiz kayıt yeniden gönderilmez.

Her iki C03 yarış senaryosu ve son doğrulamadaki acil durdurma dâhil 78 hedefli test geçti. Kullanıcı DB’si ve Travian200.exe SHA-256 özetleri eşleşti. Tam yerel regresyon nihai sürüm kabulünde çalıştırılacak.

## PR #2 • Kalan üç P2

- **C03** • Köy ve tarayıcı güvenliği kalıcı izinden sonra, yerel yazım sınırında tekrar doğrulanır. Köy seçimi yazım bitene kadar kilitli kalır. Sentetik hesap güvenliği yazım kilidinde denetlenir. Güvenlik uyarısı hesabı durdurur. Kesin yazım öncesi ret kalıcı izni kapatır, belirsiz yazım koruması sürer.
- **D02** • Deneyim geçmişinde eşleşen kalıcı makbuzu bulunan eski Başarısız kayıtlar uzlaştırılabilir. Düğme uygunluğunu depo belirler ve yazma işlemi aynı kanıtı yeniden denetler. Yinelenen uzlaştırma kapanışı değiştirmez.
- **Bellek** • Analiz ve öğrenme bir SQL anlık görüntüsünü geçici SQLite tablosuna taşır ve 256 satırlık gruplarla okur. İlk satır tüketilmeden kaynak okuması sona erer. Duraklatılan okuyucu varken yazım ve anlık görüntü tutarlılığı disk ve paylaşımlı bellek SQLite’ta sınandı.

Ölçüm, geçici disk veritabanlarında 128 yürütme örneği içeren sentetik verilerle yapıldı. Her boyut ayrı bir Python sürecinde ölçüldü. Süreye anlık görüntü kurulumu ve karar özeti dâhil. Python zirvesi, ayrı izlemeli okumada ölçülen tahsisleri gösterir.

| Deneyim | Analiz (ms) | Süreç zirvesi (MiB) | Python tahsis zirvesi (MiB) |
|---:|---:|---:|---:|
| 2.400 | 41,38 | 29,70 | 1,05 |
| 10.000 | 141,73 | 30,08 | 1,05 |
| 100.000 | 1.317,91 | 30,19 | 1,05 |

Geçici disk kullanımı seçilen satırların boyutuyla artar. Karar özeti, farklı köy ve diğer rapor grupları için sayaç tutar.

Son incelemenin ayrı sınır testi dosyası bulunamadığı için altı senaryo yeniden oluşturuldu. Altı senaryo dâhil 75 hedefli test 61,193 saniyede geçti. Chromium ve Windows OCR dâhil tam yerel regresyon 312,393 saniyede 618/618 geçti. Başarısız veya atlanan test yok.

Son bütünlük kontrolünde SQLite sonucu `ok`, yabancı anahtar ihlali 0. Kullanıcı DB’si ve her iki yerel EXE kopyası başlangıçtaki SHA-256 değerleriyle eşleşti.

| Dosya | SHA-256 |
|---|---|
| Kullanıcı panel.sqlite3 | `b81ae799309108679dc188acb9acdb0010bec18cac36105be0de5b8b66fc26f9` |
| Travian200.exe (build ve dist) | `29cd849b466dbf24a0bab54cd52a56bd53b9ae715efc7a26dd6c4ba95749d42d` |

## PR #2 inceleme düzeltmeleri

| Bulgu | Davranış |
|---|---|
| C01 | Kesin yazım öncesi ret, sonucu ve yazım korumasını aynı SQLite işleminde günceller. Yinelenen izin yalnız ilgili köyü bekletir. |
| D02 | Doğrulanmış kalıcı makbuz başarısızlıkla kapatılamaz. Kesinti sonrası aynı makbuzla uzlaştırma yinelenebilir. |
| G01 | Doğrulanmış aday etkin revizyonu değiştirmez. Kullanıcı onayı ayrı kaydedilir, otomatik geri dönüş onaylı uygun sürümleri kullanır. |
| A01 | Bina verisi katalog, konum ve mevcut köy bağlamına göre doğrulanır. Kısmi okumalar eksik işaretlenir. |
| A02 | İç içe gözlem değerleri salt okunur ve kayıt sınırında yeniden doğrulanır. |
| B01 | Sonuç gözlemi işlem öncesinden sonra alınmalı ve yaş sınırını karşılamalıdır. Kanıt yetersizse belirsiz işlem yeniden gönderilmez. |
| C03 | Tipli güvenlik kesintisi bütün hesabı durdurur. Zamanlayıcı sonraki köye geçmez. |
| E01 | Yazım izni, kanıtlanmış yazım öncesi ret ve fiilî girişim ayrı değerlendirilir. Belirsiz girişimler yürütme oranına girmez. |
| H01 | Analiz tutarlı bir SQL anlık görüntüsünü okur ve ilk satır tüketilmeden bağlantıyı kapatır. Disk ve paylaşımlı bellek sınandı. |
| D01 | Tüm deneyim okuma ve yazma yolları aynı desteklenen şema kontrolünü kullanır. |

Deneyim şema sürümü 1 korundu. Girişim kanıtı mevcut sonuç JSON’unda saklanır. Eski kayıtlarda eksik girişim kanıtı bilinmiyor olarak değerlendirilir. Eski bir aday kaydı kendi sürümünü seçmiş görünüyorsa açık etkinleştirme geçmişi esas alınır.

11 yeni regresyon testi on bulguyu kapsıyor. Chromium ve 19 özel OCR vakası dâhil tam yerel regresyon 612/612, bağımsız inceleme 17/17 ve ek kaynak denetimi 12/12 geçti. v2.1.0 güvenlik regresyonları ve acil durdurma yarış koruması geçti. Kullanıcı DB’sinin ve mevcut EXE’nin SHA-256 özetleri bu inceleme sonunda da aşağıdaki değerlerle eşleşti.

Robot Kontrol Merkezi, gözlem doğrulamasını, karar gerekçesini, işlem durumunu, deneyim sonucunu, karar analizini ve ağırlık sürümünü aynı oturum özetinde gösterir. Yerel bir oturum tamamlandığında ve yeterli yeni doğrulanmış deneyim varsa kontrollü sınama başlar. **Deneyim geçmişi → Adaptif öğrenme** menüsü manuel sınama, sonuç inceleme ve sürüm denetimleri için kullanılabilir.

## Ağırlıkların kabulü

Profil tam sunucu, oyuncu ve köy kimliği, halk, sunucu hızı, strateji, hedef ve veri alanıyla eşleştirilir. Doğrulanmış yerel makbuzlardan ayrılan eğitim ve sınama başlangıçları korunur. 24, 72 ve 168 saatlik sınamalarda aynı ekonomi, izinler, rezerv ve başlangıç durumu sabit ve aday stratejiye verilir. En az 10 bağımsız çift gerekir. Her ufukta koruma ölçütleri sağlanmalı, 168 saatte en az 10 hedef kazanımı ve %50’nin üzerinde Wilson %95 güven alt sınırı görülmelidir. Mevcut doğrulanmış sürüm varsa aynı kazanç koşulu ona karşı da aranır.

| Strateji hedefi | Kabul göstergesi |
|---|---|
| Dengeli gelişim | Toplam stok, net ve toplam üretim, en düşük kaynak üretimi, günlük ve birikmiş KP korunur. Net üretim, birikmiş KP veya üretim hedefine varışta kazanç aranır. |
| Ekonomi | Net üretim veya üretim hedefine ulaşma süresi iyileşir. Stok, toplam üretim ve kültür korunur. |
| Kültür | Birikmiş KP artar. Günlük KP, stok, üretim ve üretim hedefi süresi korunur. |
| Erken ikinci köy | Mevcut hesap simülatörünün tamamlanmış yerleşim varışı öne çekilir. |
| Savunma | Tamamlanmış birliklerin piyade ve süvari savunması ayrı ölçülür. Birindeki artış diğerini düşürmemeli. |
| Saldırı | Tamamlanmış birliklerin toplam saldırı gücü artar. |

Uzun ufuk ve izin bağlamı kanıtı taşıyan sürümler, kullanıcı etkinleştirdikten sonra ilgili yerel robotta kullanılabilir. v2.7.0 kısa sınama sonuçları yeniden doğrulama ister. Yerel etkinleştirme 24, 72 veya 168 saatlik altın harcamayan, eğitim içermeyen inşaat oturumlarıyla sınırlıdır. Çoklu köy, yerleşim ve askerî adaylar hesap simülatöründe ölçülür. Bu yürütme yolları sabit stratejiyle devam eder. Gerçek kayıtlar kendi alanında incelenir.

Sürümle ilişkilendirilmiş son makbuzlar güven eşiğinin altına düşerse veya tamamlanmış bir robot koşusu aynı başlangıçtan sabit kontrole karşı hedef ölçütlerinde gerilerse önceki uygun doğrulanmış sürüm seçilir. Böyle bir sürüm yoksa varsayılan ağırlıklar yüklenir. Geri dönüş nedeni saklanır. İptal edilmiş sürüm yeniden doğrulama gerektirir. Karar sıralaması zorunlu önkoşulları, rezervi, işlem yetkisini veya acil durdurmayı değiştiremez.

## Yeniden başlatma ve makbuzlar

Aynı sentetik hesap oturumu yeniden bağlanırken yazım koruması kalıcı deneyimden okunur. Sürdürme için özgün işlem teklifi, doğrulanmış makbuz ve mevcut yerel yürütücü durumu eşleşir. Kullanıcı deneyim geçmişinden saklı doğrulanmış makbuzla belirsiz kaydı kapatabilir. Yürütücü belleği kaybolursa eski sentetik hesabı devam ettirmek için kanıt yetersiz kalır ve işlem yeniden gönderilmez. Chromium yürütme yetkileri mevcut destek sınırlarına tabidir.

## Tekrarlanabilir sentetik karşılaştırma

Dengeli gelişim için v2.7.0’daki 5 → 6 üretim ağırlığı adayı 24 eğitim örneğinden üretildi. Ayrılmış gruptan 10 bağımsız başlangıç üç ufukta eşleştirildi. Sentetik üretim hedefi 3.000 net kaynak/saat. İki strateji de bu hedefe ulaşmadı ve her koşuda altın 0 kaldı.

| Ufuk | Son stok toplamı, sabit / aday | Net üretim/sa, sabit / aday | Toplam brüt tahıl, sabit / aday | Birikmiş KP, sabit / aday |
|---:|---:|---:|---:|---:|
| 24 sa | 25.200 / 25.200 | 2.090 / 2.164 | 13.752 / 15.452,74 | 99,97 / 95,98 |
| 72 sa | 25.200 / 25.200 | 2.231 / 2.231 | 44.684,74 / 46.412,74 | 302,93 / 298,93 |
| 168 sa | 25.200 / 25.200 | 2.511 / 2.511 | 106.604,74 / 108.332,74 | 720,85 / 716,85 |

Her ufukta 10/10 çift kültür puanı bakımından geriledi. Aday reddedildi. Ayrı iki köylü sınamada ekonomi, savunma, saldırı ve yerleşim için ilgili katsayıya bir puan eklenen deneme ağırlıkları kullanıldı. Bunlar öğrenilmiş sürüm değildir. Üç ufukta da sabit ve aday çıktıları eşitti. 168 saatte ekonomi 5.143 net kaynak/saat, savunma 4.400 piyade ve 5.500 süvari gücü, saldırı 1.650 saldırı gücü verdi. Sentetik ikinci köy varışı her iki stratejide 120 saniyeydi. Bu çalışmada uzun vadeli iyileşmesi kanıtlanmış veya etkinleştirilmiş profil yok.

## Yerel kabul

Yerel Chromium dâhil tam regresyon 601/601, ek kaynak denetimi 12/12 geçti. Tam koşuda atlanan test yok. Tam regresyon 234,456 saniye, ek kaynak denetimi 12,216 saniye sürdü. Son hesap ve öğrenme değişiklikleri 15 hedefli testte geçti.

SQLite bütünlük sonucu `ok`, yabancı anahtar ihlali 0. Başlangıç ve bitiş SHA-256 özetleri eşleşti.

| Dosya | SHA-256 |
|---|---|
| Kullanıcı panel.sqlite3 | `b77dbac530eb0edf0a3ee27756af5e523d6c9242ba773717ff1bcc92ce39e2ba` |
| Travian200.exe | `29cd849b466dbf24a0bab54cd52a56bd53b9ae715efc7a26dd6c4ba95749d42d` |
