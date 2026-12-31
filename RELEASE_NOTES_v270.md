# v2.7.0 sürüm notları • 31 Aralık 2026

Robot Kontrol Merkezi’nde **Deneyim geçmişi** içinden bir satır seçin ve **Adaptif öğrenme** menüsünü açın. **Durum** seçilen köy, halk, sunucu hızı, profil ve hedef için deneyim sayısını, ağırlık sürümünü ve son sınamayı gösterir. **Kontrollü sınamayı çalıştır** yerel deneyimlerden aday üretir. **Doğrulanmış ağırlıkları aç** yalnız sınamayı geçen sentetik sürümü sonraki uygun yerel robot oturumuna alır. **Öğrenmeyi kapat**, **Varsayılanlara dön** ve **Önceki ağırlığa dön** geçmişi korur ve sonraki oturumları etkiler.

## Ölçüm ve güvenlik

Öğrenme, yerel model gözlemi ve karar analizinin doğruladığı maliyet, gerçekleşen işlem süresi, günlük KP farkı, net üretim farkı ve rezerv kanıtını kullanır. İşlem hedefi, makbuzla ölçülen değerler ve kaydedilmiş planlama bağlamı mevcut inşaat motorunda yeniden doğrulanır. Eski kayıtlar durum sayımına girer. İzin ve karar bağlamı içermeyen kayıtlar, OCR taslakları, belirsiz işlemler ve doğrulanmamış makbuzlar ağırlık güncellemesine girmez.

Köyün tam sunucu, oyuncu ve köy kimliği, halk, hız, profil, hedef ve veri alanı tek bir öğrenme profilini belirler. Kaydedilmiş sentetik başlangıçlar ve oturumlar ayrı ayrı deterministik bölümlere atanır. Yinelenen başlangıçlar elenir. Eğitimde oturum başına en çok iki, sınamada bir başlangıç kullanılır. Kullanılmış sınama başlangıçları ve oturumları sonraki adayların sınamasından çıkarılır.

En az 20 eğitim ve 10 bağımsız sınama örneği gerekir. Aday arama yalnız tek katsayılık adımlar dener. Üretim, kapasite, yerleşim ve kültür ağırlıkları varsayılanın yaklaşık dörtte biriyle sınırlıdır. Küçük pozitif ağırlıklarda bir puanlık hareket alanı bulunur. Varsayılan sıfırlar ve kapsam dışı hedefler sabittir. Merkez önceliği 0–2 puan, süre katsayısı %90–110 aralığındadır. Karşılaştırma puanı sabit strateji hedeflerinden hesaplanan üretim, kapasite, yerleşim ve kültür faydasını toplam bitiş süresine göre değerlendirir.

Bölüm başına en az 10 sonuç farkı, %50’yi aşan Wilson %95 kazanma oranı alt sınırı ve en az %2 puan artışı gerekir. Bağımsız sınamada hem mevcut hem sabit ağırlıklara karşı aynı kanıt aranır. Bir vakada daha fazla altın, kötüleşen negatif net tahıl veya yerleşim önceliği ihlali adayın kabulünü engeller. Yerel robot, çalışma sırasında da bu denetimde gerekirse sabit sıralamayı kullanır. İzinler, kuyruk, rezerv, altın bütçesi ve acil durdurma yerel yürütücünün mevcut denetimlerinden geçer.

Öğrenme Dengeli gelişim, Maksimum ekonomik büyüme, Kültür puanı odaklı gelişim ve En hızlı yeni köy kuruluşu hedeflerinin yerel inşaat kararlarını kapsar. Askerî hedefler, özel ağırlıklar, gerçek kayıtlar ve tarayıcı oturumları için etkinleştirme kapsamı yoktur. Gerçek kayıtların profilleri ve deneyim sayıları ayrı gösterilir. Sınama tek inşaat kararını ölçer. Uzun vadeli gelişim ve gerçek oyun iyileşmesi için ölçüm bulunmuyor.

## Tekrarlanabilir sentetik karşılaştırma

`test_adaptive_learning` 24 eğitim ve 16 bağımsız sınama oturumu için sabit tohumlarla üretilmiş stoklar ve yerel robot makbuzları kullanır. Aday Dengeli gelişim üretim ağırlığını 5’ten 6’ya çıkardı. Sınama penceresinde değişen 16 kararın 16’sı puanı artırdı. Wilson alt sınırı %80,64 oldu.

| Bağımsız sınama ölçütü | Sabit | Adaptif |
|---|---:|---:|
| Ortalama karar puanı | 24,569 | 30,103 |
| Net tahıl üretimi farkları toplamı, kaynak/sa | −48 | +1.136 |
| Günlük KP farkları toplamı | +80 | +16 |
| Bitiş süreleri toplamı, saniye | 9.216 | 21.808 |
| Altın toplamı | 0 | 0 |

Karar puanı artışı %22,52. Aynı aday tek izinli inşaatı olan farklı başlangıçlarda iyileşme göstermedi ve reddedildi. Yeni bağımsız oturumlarla bir sonraki eğitim turu ek bir güvenilir adım üretmedi.

## Yerel kabul

Unittest keşfi 592 test buldu. 579 test geçti, isteğe bağlı 13 yerel Chromium testi ayrıldı. Ayrılan 13 test ve son sayfalı okuma testi ilgili koşularda geçti. Son adaptif öğrenme koşusu 8/8, ek kaynak denetimi 12/12. Tema denetimi yalıtılmış koyu ve açık ayarlarda geçti. Toplam 605 benzersiz kaynak denetimi başarılı.

SQLite bütünlüğü `ok` ve yabancı anahtar ihlali 0. Başlangıç ve bitiş SHA-256 özetleri eşleşti.

| Dosya | SHA-256 |
|---|---|
| Kullanıcı panel.sqlite3 | `b77dbac530eb0edf0a3ee27756af5e523d6c9242ba773717ff1bcc92ce39e2ba` |
| Travian200.exe | `29cd849b466dbf24a0bab54cd52a56bd53b9ae715efc7a26dd6c4ba95749d42d` |
