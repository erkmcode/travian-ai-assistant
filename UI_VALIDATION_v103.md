# v1.0.3 kullanıcı arayüzü doğrulaması

29 Aralık 2026 • Windows, Tkinter, bellek içi örnek köy ve geçici SQLite

## Aşamalar ve gözlenen sonuçlar

| Aşama | Kullanıcıya yansıyan değişiklik | Kontrol |
|---|---|---|
| A | Ortak düğme odağı, seçili sekme, çizgili tablolar, iki eksende kaydırma ve doluluk çubuğu | Tema seçimi ve tercih okuma geçti. |
| B | Genel Bakış’ta yerel form ve onaylı profil ayrıldı. Hesap tablosu köy kartlarının altına alındı. Kimlik, kaynak, gözlem, KP, altın ve kuyruklar görünür. | Kart ve bellek testleri geçti. Kayıt sayısı yalnız aynı sunucu ve oyuncunun yerel profillerini sayar. |
| C | Odun, tuğla, demir ve tahıl için stok, kapasite, net hız, doluluk, süre ve uyarı | Eksik kapasite, sıfır üretim, farklı gözlem zamanı, dolu depo ve negatif tahıl sınandı. Sabit giriş hızıyla dolum, gözlem anından başlar. |
| D | Köy ve profil, Hammaddeler, Seviyeler, Kuyruk ve kültür ile Bina Geliştirme ekranlarında form kimliği görünür. Hesap satırı onaylı köy seçimine bağlandı. | 18 aynı tür alan ile iki ayrı depo konumu ve seçimin temizlenmesi sınandı. Eski kayıt tekrar yüklenebiliyor. |
| E | Bina, ekonomik strateji, ikinci köy, dinamik strateji ve hesap önerilerine kaydırılabilir tablolar eklendi. | Yerel örnekte bina için 1, ekonomi için 20, ikinci köy için 8 adım ve hesap için 2 öneri görüldü. İkinci köy örneğinin süresi 27:03:35. |
| F | Mevcut birlikler, temel istatistikler ve eğitim planı ayrı tablolar halinde gösteriliyor. | Örnekte dört birlik satırı görüldü. Mevcut kuyruk ve bedel doğrulamaları korundu. |
| G | Robot Kontrol Merkezi’nde 6, 24, 72, 168 saat seçimi, geçen simülasyon süresi, üretim, KP ve son 50 tamamlanmış işlem | Bellek içi otonom oturumda ilk tamamlanan işlem görüldü ve oturum durduruldu. İlerleme çubuğu oyun içi simülasyon süresini gösterir. |
| H | Görüntü Merkezi’nde OCR süresi, kimlik çelişkisi, onay durumu, Enter ile düzeltme ve Sığdır | 800×540 ve %150 koşulunda 98 piksele düşen önizleme için satır boşluğu azaltıldı. 100 piksel alt sınırı korundu. 800×480 örneğinde dört kat küçültme ve özgün boyuta dönüş sınandı. |
| I | İkinci köyde dokuz yapılandırılmış alan için satır düzenleme | Dokuz düzenleyici açılıp uygulandı. Örnek veri modeli birebir korundu. Asker sırası ve yinelenen yapı anahtarları kontrol edildi. |
| J | Klavye odağını görünür alana taşıma, süre dönüşümü ve iki tema | 540 sayfa açılışı ve boyut denetimi geçti. |
| K | Kabul ve tam regresyon | [Koşu kaydı](REGRESSION_v103.md) |

## Formların kullanımı

İkinci köyde **Düzenle** ile seviyeler, yatırımlar, inşaat, eğitim, yeni askerler, birim maliyeti, kahraman, görevler ve kutlama açılır. Kahraman envanteri, gelişim eşikleri, görev koşulları ve dört kaynaklı ödüller iç formlardadır. **Ekle**, **Sil**, **Uygula** ve **Vazgeç** yerel kopyayla çalışır. Boş kuyruk uygulamak için önce boş olduğunu doğrulayın. Bilinmeyen kuyruklar uygulamadan önce belirtilmemiş kalır.

Köy formunda yol, inşaat ve göçmen eğitim süresi ile ikinci köyde yol ve kuyruklar saat:dakika:saniye kabul eder. İç değerler saniyedir. Bazı gelişmiş ordu, ekonomi ve transfer girişleri kısa metin ve saniye biçimini korur. Yerleşim planında her tür için tek etkin seviye kullanılır. 18 konumun ayrı görünümü Seviyeler sayfasındadır. İkinci köyde iki halkı karşılaştırmak için aynı kopyada halkı ve paralel inşaat seçimini doğrulayıp ayrı ayrı hesaplayın. Son hesapların girdileri farklı olabilir. Motorun açıklama olarak döndürdüğü adım maliyetleri ve KP bilgisi gerekçe sütununda kalır.

## Pencere matrisi

Her satır iki temayı ve 18 sayfayı içerir. Ölçek Tk üzerinden ayarlandı. Kontrol sayfa eşlemesini, istenen içerik boyutunun korunmasını ve Tk geri çağırma hatalarını kapsadı. Ekran görüntüleri yalnız test penceresinin istemci alanından alındı. Örnekler gözle incelendi. Her hücre için piksel düzeyinde bir karşılaştırma yapılmadı.

| Pencere | %100 | %125 | %150 |
|---|---:|---:|---:|
| 800×540 | 36 | 36 | 36 |
| 1024×768 | 36 | 36 | 36 |
| 1280×720 | 36 | 36 | 36 |
| 1366×768 | 36 | 36 | 36 |
| 1920×1080 | 36 | 36 | 36 |

Küçük boyutta geniş kart dizileri ve tablolar yatay kaydırılır. Sol menü ve sayfa ayrı kaydırılabilir. Sığdır, özgün pikselleri tamsayı adımıyla örnekler. Hassas işaretleme için özgün boyutu kullanın. Fiziksel DPI ve gerçek F8 hizalaması sahada doğrulanmayı bekliyor.

## Önce ve sonra

[Önceki Genel Bakış](ui_v103/once.png) · [Yeni koyu tema](ui_v103/koyu.png) · [Yeni açık tema](ui_v103/acik.png) · [Gelişim planı](ui_v103/plan.png)

![Önceki Genel Bakış](ui_v103/once.png)

![Yeni Genel Bakış](ui_v103/koyu.png)
