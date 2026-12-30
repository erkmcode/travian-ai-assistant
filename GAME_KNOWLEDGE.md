# Travian Bilgi Bankası • KB-0.5.0

## v0.7.0 • Asker verileri

KB-0.5.0 uyumluluğu korunur. army_revision alanı ARMY-0.7.0 değerini taşır. training_effect binanın seviye tablosundaki katsayı anahtarıdır. training_requirements binanın kurulma şartlarıdır. Birliğin akademi araştırmasına kanıt oluşturmaz. event_requirements yalnız Topluluk Haftası içindir. military_source her ek alanın kaynağını ve doğrulama durumunu gösterir. Veri yoksa null tutulur. Askeri Strateji yalnız Galya'nın ilk sekiz birliğini kullanır. Göçmen ve reis için mevcut genişleme kuralları ayrı kalır.

## Önceki sürüm kayıtları

## v0.6.0 • Ekonomik strateji

Ekonomik simülasyon KB-0.5.0 kayıtlarını kullanır. Büyük depo ve büyük tahıl ambarı ayrı kapasite etkileridir. Üretim çarpanları ortak boosted işlevinde kesir olarak korunur. dashboard.production yalnız kahramanın katkısını gösterir. Birleşik etkiler hâlâ tahmindir.

## Önceki sürüm kayıtları

25 Aralık 2026 · Travian Legends · Yerel katalog

BASLAT.bat veya dist/Travian050/Travian050.exe ile **Travian Bilgi Bankası** sekmesini açın. İlk listeden konuyu, ikinciden kaydı seçin. Asker seçildiğinde adet, eğitim binası seviyesi ve dünya hızını girip **Göster / Hesapla** seçin. Maliyet sırası odun, tuğla, demir ve tahıldır. Eğitim süresi saniye, hız saatte kare, tüketim saatlik tahıldır. Bina süreleri 1× baz değerlerdir.

## Kapsam

49 bina ve alan, 995 seviye, 70 oyuncu birliği, 7 halk, 5 hız ve 15 strateji notu bulunur. Dünya Harikası, özel halklar, kıyı ve eser koşullu binalar yalnız koşullarıyla birlikte yorumlanmalıdır. Liman, özel dünya içeriği olarak değerlendirilir. Mısır ve Hun seçenekleri dünya ayarlarına bağlıdır. Sparta ve Vikingler her standart dünyada seçilemez. Doğa, Natar ve etkinlik birimleri kapsam dışıdır.

Tam planlama Galya 3× ile sınırlıdır. Dünya hızlarına göre baz üretim, temel asker eğitimi ve hareket çarpanları ayrı tutulur. Yerleşim için mevcut 3× kuralları korunur. Tüccar hızı için halkın baz değeri gösterilir. Dünya çarpanı doğrulanmadığından birlik hareketinden türetilmez.

## Üretim

knowledge.production için her türün alan seviyeleri, nüfus ve asker tüketimi gereklidir. Net giriş modunda dört değer olduğu gibi döner. Diğer modda 1× alan toplamı üretim çarpanıyla bir kez ölçeklenir. Bina, vaha ve açıkça girilmiş halk etkileri baz üzerinden toplanır. Saatlik kahraman katkısı eklenir ve seçilen kaynakta premium yüzde uygulanır. Tahıldan nüfus ve asker tüketimi çıkarılır. Serbest tahıl hesabı kahraman, altın ve asker tüketimini dışarıda tutar.

**Birleşik bonus sırası ve yuvarlama doğrulanmadı.** Bu hesap tahmin olarak etiketlenir. Seviye 0 için doğrulanmış güncel üretim bulunmadığından hesap durur. Alan ve bonus binası yükseltmeleri planın başlangıç net değerine yalnız farkı ekler. Vaha için köy modelinde her bağlı vahanın dört yüzde değeri girilebilir. Özel halk bonusları otomatik türetilmez. Planlayıcı premium bonuslarının süre değişimini modellemez.

## Askerler

knowledge.troops temel, geliştirilmemiş birlik değerlerini kullanır. Tek sırada birim süresi baz saniye × eğitim katsayısı / eğitim hızı şeklinde yukarı yuvarlanır. Günlük adet 86.400 saniyeye sığan tam birimlerdir. Güç dizileri saldırı, piyade savunması, süvari savunması sırasındadır. Kaynak ve tahıl verimi toplam gücün toplam maliyete ve saatlik tüketime bölümüdür. Saatlik güç sürekli üretim ortalamasıdır. Teknoloji, ekipman, eser, araştırma maliyeti ve savaş sonucu hesaplanmaz. Genişleme birimleri için köşk katsayısı kullanılır. Eğitim uygunluğu ayrıca doğrulanmalıdır.
