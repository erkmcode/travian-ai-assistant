# Travian AI Asistan v3.1.0

1 Ocak 2027 • Yerel gözlem kaynak sürümü

Görüntü Merkezi, seçilen ekran görüntüsünü mevcut OCR akışıyla ve kayıtlı HTML’i tek seferlik dosya okumasıyla işler. HTML önizlemesi kaynağı, çevrimdışı durumu, köyü, gözlem zamanını ve eksik alanları gösterir. Onay, seçili köy ve SQLite’daki en yeni kayıtla yeniden karşılaştırılır. Bir alan eski, çelişkili veya yanlış köye aitse HTML taslağı yayımlanmaz. Boş değer bilinmeyen olarak kalır.

## Okunabilen alanlar

| Grup | Kanıt |
|---|---|
| Kimlik | Sunucu, hesap, köy, etkin köy, hız, halk ve varsa başkent |
| Kaynak | Dört stok ve saatlik net üretim, depo ve tahıl ambarı kapasitesi |
| Yerleşim | Sıralı 18 alan, bina türü ve konumu, etkin alan sırası, inşaat hedefi ve kalan süre |
| Nüfus ve kültür | Nüfus, altın bakiyesi, biriken KP, hesap ve köy KP/gün |
| Kahraman ve görev | Durum, seviye, tecrübe, puan, görülen envanter ve görev ödülünün durumu veya miktarı |
| Birlik ve eğitim | Evdeki birlik ve göçmen adedi, göçmen eğitimi sayacı, eğitim yuvası, sıra adedi ve süreleri |

Her kaynak, ekranda veya dosyada kanıtlanan alanları taşır. Örneğin OCR’da yalnız eğitim bitişi okunmuşsa birlik, adet ve süreler ayrıca doğrulanana kadar hesap girdisi sınırlı kalır. Bina türü çıkarılamayan rozet mevcut OCR akışında inceleme bekler. Görev durumu ve ödül miktarı gözlem kanıtıdır. Oyun hesabında ödül alma veya tahminî ödülü plana ekleme işlemi yoktur.

## Kayıtlı HTML biçimi

UTF‑8 HTML’de bir `main[data-travian-observation="1"]` öğesinde şu başlık öznitelikleri bulunur.

- `data-server`, `data-player`, `data-village` ve `data-active-village` köy profilini ve ekranda etkin köyü belirtir.
- `data-speed`, `data-tribe` ve isteğe bağlı `data-capital="true|false"` profil kanıtıdır.
- `data-observed` saat dilimli ISO 8601 gözlem zamanını içerir. Dosyanın değişiklik tarihi gözlem zamanı olarak kullanılmaz.
- `data-domain="synthetic"` test verisini, `data-domain="real"` ise kullanıcının onayına sunulan gerçek kaynak iddiasını belirtir.

Satırlar `data-observation-field="stock0"` ve `data-observation-value="1250"` şeklinde yazılır. Açık etiketli görünür metin de okunur. Örneğin `<p>Odun: 1250</p>` aynı alandır. Tuğla, demir ve tahıl sırasıyla 1, 2 ve 3 indeksini kullanır. Üretim anahtarları `net_hourly0`–`net_hourly3`, kapasiteler `capacity` ve `granary` biçimindedir. Süreler saniye cinsindendir.

Yapılandırılmış gruplar değer özniteliğinde JSON kullanır. Öznitelik içindeki tırnakları HTML olarak kaçırın.

| Anahtar | Veri |
|---|---|
| `plots` | `[[konum, tür, seviye], ...]` dizisi. Konumlar 1–18 sırasıdır. |
| `sites` | `[{position, kind, level}, ...]` dizisi. Boş konumda tür `boş` ve seviye `null`. |
| `construction_rows` | `[{kind, target, seconds}, ...]` dizisi. Görülerek doğrulanan boş kuyruk `[]`. Çoklu sırada `queue_timing` için `Birikimli` veya `Bağımsız` kanıtı gerekir. |
| `troops` | `{"gauls-1": 14, "gauls-10": 2}` gibi evdeki birlik adetleri. Atlanan birlikler bilinmez. |
| `queues` | `[{lane, unit, count, next_time, interval, total}, ...]` tam kuyruk görünümü. Görülerek doğrulanan boş kuyruk `[]`. |
| `tasks` | `[{scope, id, status, resources?, xp?}, ...]` dizisi. Kapsam `hesap` veya `köy`. |

Kayıtlı HTML dosyasındaki bağlantılar ve betikler çalıştırılmaz. Yerel Chromium kabulü çevrimdışı, betikleri kapalı ve ağ isteklerini karşılamayan bir bağlamda tek bir test belgesi okur. Doğrulama, kullanıcı hesabına giriş izni veya Travian’dan alınmış bir otomasyon yetkisi anlamına gelmez. Canlı oyun bağlantısı için resmî izin belgesi ve saha değerlendirmesi sağlanmadı.

## Plan kullanımı ve kapsam

HTML ve OCR mevcut köy durumu üzerinden ikinci köy, ekonomi ve askerî planlamayı besler. Robot, uygun onaylı gözlemin yerel sentetik kopyasını kullanır. Planlar mevcut destek sınırlarını uygular. Tanınan bir halk veya hız, her planlayıcının o profili hesaplayabildiğini göstermez. Oyuncu hedefi, dışarıdaki birlik, araştırma veya doğrulanmamış üretim bileşeni gibi girdiler ayrıca gerekir.

Yerel kanıtta CAPTCHA, giriş ekranı, güvenlik uyarısı, farklı köy veya kopmuş Chromium oturumu güvenli duruşa yol açar. Ham HTML dosyası, oturum bilgisi ve sayfa içeriğinin tamamı SQLite’a alınmaz. Dosya özeti, zaman bilgisi ve onaylı alanlar saklanır. Gerçek ve sentetik gözlemler farklı profillerde tutulur.

Yerel kabul, kayıtlı gerçek OCR örnekleri ve etiketli sentetik HTML ile çalışır. Etiketsiz yerel Travian sayfası ve farklı sunucu arayüzleri için üretim DOM eşlemesi doğrulanmadı. v3.1.0 kaynak sürümüdür.

## A–J kabul kaydı

| Aşama | Doğrulanan kapsam |
|---|---|
| A–B | Mevcut OCR, Chromium ve gözlem altyapısı incelendi. Kullanıcının seçtiği görüntü ve etiketli HTML için yerel okuma, sentetik Chromium belgesi için tek seferlik DOM okuması kullanıldı. |
| C–E | Kimlik, köy profili, ekonomi, yerleşim, kültür, kahraman, görev ve askerî kanıt yukarıdaki kaynak sınırlarıyla işlendi. |
| F | Eksik değer, yanlış veya etkin olmayan köy, eski ya da çelişkili gözlem, eşzamanlı kayıt değişikliği ve güvenlik duruşu sınandı. |
| G–H | İkinci köy, ekonomi ve askerî planlama girdileri, robotun sentetik kopyası ve Görüntü Merkezi’nin önizleme ve açık onay akışı sınandı. |
| I | 10/10 adaptör testi ve çevrimdışı Chromium ile kayıtlı gerçek ekran OCR senaryolarını içeren 643/643 tam regresyon geçti. Tam koşu 268,466 saniye sürdü. Başarısız veya atlanan test yok. |
| J | İki kullanıcı DB’sinde SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0. İki DB ve altı EXE’nin sürüm başlangıcı SHA-256 kayıtlarıyla eşleştiği doğrulandı. Ayrıca `build` ve `dist` altındaki 26 uygulama EXE’sinin özetleri son koşu öncesi ve sonrasında eşleşti. |
