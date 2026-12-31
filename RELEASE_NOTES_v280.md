# v2.8.0 sürüm notları • 31 Aralık 2026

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
