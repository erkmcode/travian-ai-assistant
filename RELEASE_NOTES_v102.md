# Travian AI Asistanı v1.0.2 • 29 Aralık 2026

**Kaynak sürümü yayıma hazır.** Kaynak klasöründeki `BASLAT.bat` ile başlatılır. 476 standart test ve 12 ek kaynak kontrolü geçti. 0 başarısız, 0 atlanan. Mevcut Windows dağıtımı v1.0.0 olarak korundu. Yeni EXE veya ZIP oluşturulmadı.

## Yerel OCR ve görüntü tanıma

- **Stok çubuğu ve inşaat.** Ölçekli ekranda depo ve sayaçlar gerektiğinde özgün piksellerden yeniden okunuyor. İnşaat süresi aynı satırın rakamları, bina ve hedef seviyeyle doğrulanıyor.
- **Profil ve köy listesi.** Seçili satır birden çok arka plan noktasından belirleniyor. Oyuncu, köy, nüfus ve koordinatları okumak için dar bölgelerde ek geçişler kullanılıyor. Ad karşılaştırması Türkçe ve özel karakterleri koruyor. Eksik kimlik profil bilgisiyle doldurulmuyor.
- **Harita ve binalar.** Ölçülen kart konumu ve boyutuyla hizalama denetleniyor. Küçük alan rozetleri gerektiğinde yeniden okunuyor. Merkez simgeleri için yuva hizası ve özel bina konumları denetleniyor. Eski öğretilmiş simgeler ve farklı alan dağılımları korunuyor.
- **Güvenlik ve performans.** Uyuşmayan geçerli adaylar onaylanmıyor. Kaynak, gözlem zamanı veya profil değişirse eski bölge sonuçları kullanılmıyor. Aynı yerel dizi gözleminin birebir tekrarı yeni veri üretmeden atlanabiliyor. Manuel dosyalarda kaynak ve gerçek gözlem zamanı doğrulaması sürüyor.

## Sonuçlar ve kullanım sınırları

Özgün ve kontrast hammadde örnekleri 61/61 kaldı. %125 görüntüde 50 → 53 → 61 doğru alana ulaşıldı. Altı yapay ölçekte yanlış alan sayısı sıfır. %75'te 24, %150'de 6, %175'te 1 ve %200'de 4 alan eksik veya belirsiz. Eksik yerleşimde tam pencereyi yeniden alın. İçerik ve gözlem zamanını onaydan önce doğrulayın. Yerel tam okumaların medyanı 2,51–2,94 saniye. İki saniye hedefi açık.

Gerçek sunucu M15 göçmen sayacı, M16 kültür puanı geçişi ve M17 kahraman ödülü teslimi bekliyor. Gerçek eğitim ve boş inşaat sıraları, farklı köy düzenleri, henüz etiketlenmemiş bina ve asker simgeleri, fiziksel DPI, gerçek F8 hizası ve aralıklı üst form kaybının nedeni açık. Görev ve tüccar OCR desteği eksik. Üç ertelenmiş iyileştirme ve doğrulanmamış oyun kuralları açık kalıyor.

Tek Galya eğitim sırası, yeniden kodlanan dosyalarda kaynak beyanı, yerel dosyalarda kullanıcı tarafından bildirilen gözlem zamanı ve kayıt dışı hareketlere ilişkin [v1.0.1 sınırları](RELEASE_NOTES_v101.md) sürüyor. Canlı oyun bağlantısı veya otomatik toplama eklenmedi.

[OCR doğrulaması ve gereken ekranlar](OCR_VALIDATION_v102.md) · [Tam regresyon](REGRESSION_v102.md)
