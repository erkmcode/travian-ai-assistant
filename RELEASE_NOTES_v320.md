# Travian AI Asistan v3.2.0

1 Ocak 2027 • Yerel Chromium işlem entegrasyonu

Robot Kontrol Merkezi’nde **İşlem Motoru → Yerel Chromium** seçeneği ortak sentetik işlem sözleşmelerini çevrimdışı tarayıcıda çalıştırır. **Çoklu Köy → Yerel Chromium işlemleri** seçeneği aynı adaptörü hesap zamanlayıcısına bağlar. Ekranda işlem türü, hedef köy ve işlem hedefi, doğrulama durumu ve sonuç görünür. Süre saniye, altın ayrı bir alan olarak gösterilir. Ortak Chromium adaptöründe altın harcaması kapalıdır.

## İşlem kapsamı

| Grup | Sentetik Chromium sözleşmeleri |
|---|---|
| İnşaat | Hammadde alanı geliştirme, bina geliştirme, yeni bina oluşturma |
| Askerî | Araştırma ve geliştirme, asker eğitimi, göçmen eğitimi |
| Hesap ve lojistik | Hammadde transferi, kahraman işlemi, görev ödülü |
| Kültür ve yerleşim | Kutlama, yeni köy kurma |

## Doğrulama ve makbuz

Plan, sabit sentetik işlem teklifi ve güncel köy durumuyla karşılaştırılır. Model hesap ve köy kimliğini, kaynak rezervini, kapasiteyi, ön koşulları, kuyruğu, hedefi ve gözlem sürümünü denetler. Bağlam yalnız yerel test belgelerini işler. Her form bir defalık yerel onay adresi kullanır. Onay ekranında kimlik ve işlem kanıtı doğrulandıktan sonra model, aynı yazım sınırında sürüm ve durdurma kontrollerini uygular.

Model yazımından sonra yeni köy sayfası yüklenir. Köy, kaynaklar, kuyruklar, hesap durumu ve işlem hedefi beklenen makbuzla karşılaştırılır. Bağlantı kesintisi veya eksik kanıt nedeniyle sonucu doğrulanamayan işlem **Belirsiz** kalır. Hesap zamanlayıcısının **Hesabı doğrula** komutu eşleşen model makbuzu ve yeni tarayıcı gözlemiyle incelemeyi kapatabilir. Bu komut işlemi yeniden göndermez. Deneyim ve öğrenme girdileri sentetik kökeni korur. v3.1.0’ın onaylı gerçek gözlemleri analiz ve planlama girdisi olarak kalır.

## Ortam sınırları

Chromium bağlamı çevrimdışı, sayfa betikleri kapalı ve ağ yönlendirmesi yerel test yanıtlarıyla sınırlıdır. Sentetik rota, tarayıcı formunu alır. Model yazımı ve makbuz Python tarafında yönetilir. Tarayıcı ile model arasında tek bir atomik işlem garantisi yoktur. Son DOM kontrolünden sonra dışarıdan oluşabilecek değişiklikler bu sınırın dışındadır. Playwright sürücüsü ya da işletim sistemi yanıt vermezse işlem süresinin üst sınırı garanti edilemez.

Canlı Travian erişimi için resmî izin ve üretim arayüzü değerlendirmesi sağlanmadı. Gerçek oyun hesapları, etiketsiz üretim HTML’i ve farklı sunucu arayüzleri açık kapsamdır. Yerleşim işlemi yeni köyü sentetik modelde doğrular. Hesap zamanlayıcısındaki başlangıç köy listesi oturum boyunca sabittir. Eski tek köy simülatörünün Chromium yolu üç inşaat işlemini sunmaya devam eder.

## A–J kabul kaydı

| Aşama | Sonuç |
|---|---|
| A–B | 11 ortak sözleşme ve v3.1.0 gözlem sınırları incelendi. Yerel Chromium’da 11/11 işlem doğrulandı. |
| C–D | Ön koşullar ve hedef yazımdan önce denetlenir. Yeni sonuç gözlemi eşleştiğinde makbuz başarı olarak kapanır. |
| E–F | Plan girdileri, robot, hesap zamanlayıcısı, deneyim ve öğrenme akışı sentetik kanıtı kullanır. Acil durdurma, yanlış köy, çift işlem, eşzamanlı işlem, güvenlik uyarısı, eski gözlem, kopma ve zaman aşımı sınandı. |
| G–H | Robot Kontrol ekranında 11/11 doğrulandı. On köylü ayrı Chromium koşusunda 32/32 makbuz eşleşti. |
| I | Hedefli entegrasyon koşusu 32/32 ve işlem ile arayüz kabulü 6/6 geçti. Son tam regresyon, altı yeni tarayıcı testi dâhil 649/649 geçti. Tam koşu 296,162 saniye sürdü ve atlanan test yok. |
| J | İki kullanıcı DB’sinin ve 26 uygulama EXE’sinin SHA-256 özetleri başlangıçla eşleşti. İki DB’de SQLite bütünlüğü `ok`, yabancı anahtar ihlali 0. |
