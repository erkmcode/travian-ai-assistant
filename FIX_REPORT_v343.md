# Travian AI Asistan v3.4.3 bütünleşik veri ve strateji

Uygulama tabanı f93e068, authorized-live-integration dalı. Güncel analiz ve v3.4.2 kabul raporundaki açık noktalar kullanıldı. Üretim oyununa bağlanılmadı.

## Nedenler ve değişiklikler

| Belirti | Kaynaktaki neden | v3.4.3 davranışı |
| --- | --- | --- |
| Genel Bakış gerçek, Köy Yönetimi örnek | Panel.forms yerel formu ayrı oluşturuyordu. Panel.use_live_profile bina ekranının köy kimliğini ayarlasa da kaynak seçicisini her zaman değiştirmiyordu. | Köy Yönetimi aynı güncel gözlemden salt okunur profil, hammadde, konum, kuyruk ve kültür verisi gösterir. Yerel forma dönüş mevcut girdileri korur. Bina, ekonomi, askerî yönetim ve hesap seçimi onaylı köyle eşleşir. |
| Dinamik Strateji tek adım | DynamicTab.refresh canlı show_live dalından döndüğü için dynamic.simulate çalışmıyordu. | Tek adım ve onaylı köy simülasyonu ayrı kaynaklar. Simülasyon 24, 48 ve 72 saati mevcut motorla ve 0 altın bütçesiyle çalıştırır. Sonuç ayrı bir çevrimdışı tahmindir. Alan türü tahminleri canlı konumlu işlem listesine aktarılmaz. |
| Gerçek hesap adı var, plan tablosu boş | AccountTab.plan_account tam model için ortak stok anı, altın ve ekonomi/ordu kanıtı arıyordu. Hata yolu yalnız metin yazıp tabloyu temizliyordu. | Hesap tablosu eksik gözlem gerekçesini gösterir. Ortak an ve diğer kanıtlar yoksa plan üretilmez. Tek köy seçimi model kurulmadan önce uygulanır. Bütçe, doğrulanmış hesap altınını aşamaz. Kontrollü iki köy testi ortak anı kabul etti ve farklı zamanları reddetti. |
| Robot ve canlı ekran ayrışıyor | Yerel robot ve yetkili canlı çalışan ayrı işlem yolları. Robot özeti seçili gözlem ve canlı teklif bağını göstermiyordu. | Robot Kontrol; veri kaynağını, seçili köyü, bağlantı hesabını, kipi, teklif durumunu ve kalıcı makbuz engelini gösterir. Yerel simülasyon ve ayrı onaylı canlı gönderim birbirine bağlanmadı. |

Simülasyon için taze, çelişkisiz 18 alan konumu ve seviyesi, stok, kapasite, net üretim, halk, hız, başkent, serbest tahıl, altın, kültür ve kuyruk kanıtı gerekir. Eksikler arayüzde gerekçe olarak görünür. Testlerde kanıtları tamamlanmış gözlem fixture'ı kullanıldı. Gerçek kullanıcının mevcut köyünde bütün bu kanıtların hazır olduğu doğrulanmadı.

## v3.4.2 açık bulguları

| Bulgu | Yapılan | Açık kalan |
| --- | --- | --- |
| K6 | Canlı doğrulanmış makbuzlar kaynak ve hesap bazında Robot Kontrol’de ayrı sayılır. Yerel deneyim deposuna sentetik kayıt olarak aktarılmaz. | Canlı kayıtlarla öğrenme etkinleştirilmedi. |
| K8 | Çalışma kipi ve oturum durumu gösterilir, mevcut süre sınırı korunur. | Kesilen canlı oturumun kalıcı kalan süre ile sürdürülmesi yok. Yeni başlangıç ayrı onay ister. |
| O2 | Tıklama öncesi hedef URL, bedel, süre ve teklif süresi yeniden kontrol edilir. Sonucun konuma bağlı makbuz denetimi korunur. | Başka istemcilerin oyun içi yazımları tarayıcı tıklamasıyla atomik değildir. |
| O3 | Süre dolduktan sonra ulaşan makbuz, biten oturumun sayacına işlenir ve yeni turu başlatmaz. Kontrollü test eklendi. | 10 saatlik üretim oturumu çalıştırılmadı. |
| O4 | Genel Bakış ve Köy Yönetimi canlı kararla aynı güncel gözlem alanlarını gösterir. Yeni taramada alınmayan alan, eski nesilden sessizce eklenmez. | Güvenlik duruşu veya tarama iptali sonrasında otomatik köy geri dönüşü garanti edilmez. |
| O5 | Tanınmayan sürücü hatalarında arayüze ham istisna veya URL yerine işlem aşaması ve durdurma durumu iletilir. Bilinen doğrulama gerekçeleri gösterilir. | Kalıcı, yapılandırılmış olay günlüğü ve üretim hata kabulü açık. |

## Veritabanı ve güvenlik

panel.sqlite3, salt okunur bağlantı üzerinden SQLite backup API ile Git dışında yerel bir dosyaya kopyalandı. Yedek bütünlük sonucu ok ve yabancı anahtar ihlali 0. v3.4.2 sırasında kaydedilmiş SHA-256 özetleri ile mevcut dosya hâlâ farklı. Eski karşılaştırma için doğrulanmış dosya kopyası veya yazım olayı kaydı bulunmadığından önceki değişiklik tek bir işleme atfedilemedi. Kaynak panel ve paketli panel farklı varsayılan yollar kullanabiliyor. Testler gerçek kullanıcı DB'sini açmadan bellek ya da geçici SQLite ile yürütüldü.

Yedek: Git dışındaki yerel yedek. Bu çalışma başında ve teslim kontrolünde kaynak DB'nin SHA-256 özeti eşleşti. v3.4.2 EXE özeti de eşleşti.

## Test sonuçları

- İlgili ilk Windows koşusunda 29 testten 24'ü geçti. Beş arayüz hatası, robot durumunun pencere açılmadan okunabilmesi için eksik başlangıç değerinden kaynaklandı. Etkilenen ekranlar düzeltildi. Boş hesap tablosunda ise engel satırları tabloyu temizleyen çağrıdan sonra yazılıyor.
- Son gözlem/Tk koşusu 7/7 geçti. Hesap paneli ve belirsiz/karışık kaynak kontrolleri de hedefli koşuda geçti. 24, 48 ve 72 saat simülasyonu, eşzamanlı iki köyün kabulü, farklı stok anının reddi ve geç gelen makbuzun yeni tur başlatmaması sınandı. Tam regresyon tekrarlanmadı.

## Teslim

Windows paketi dist/Travian343/Travian343.exe ve eşlik eden _internal klasörüdür. Bellek veritabanında Tk, yerel robot ve Chromium paket kabulü çıkış kodu 0 ile tamamlandı. Masaüstü kısayolunun hedefi ve çalışma klasörü doğrulandı. Yerel uygulama commit'i ve anonim inceleme kopyası ayrıdır. GitHub deposu herkese açık. Gönderim için yeni ve açık kullanıcı onayı gerekir.
