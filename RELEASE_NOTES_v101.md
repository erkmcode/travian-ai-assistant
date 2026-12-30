# Travian AI Asistanı v1.0.1 • 29 Aralık 2026

**Yerel kaynak sürümü.** Kaynak klasöründeki `BASLAT.bat` ile açılır. Mevcut Windows x64 dağıtımı v1.0.0 olarak kaldı. v1.0.1 için EXE veya ZIP oluşturulmadı.

## Tamamlanan değişiklikler

- **Kaynak ve kimlik (A01, A02, A08).** Bilinen sentetik görüntülerin birebir kopyaları klasör ve addan bağımsız tanınır. Dizi ve tekrar oynatma test kapsamında kalır. Taslakta seçili profil ve görüntüden okunan kimlik ayrı gösterilir. Kaynak ve eksik kimlik için ayrı onay gerekir. Kimlik çelişkisi kaydı engeller.
- **Gözlem zamanı ve plan (A03–A05).** Dosya değişikliği, içe aktarma ve gözlem zamanı ayrılır. Hesaplama başında köy sürümü, alanların güncelliği ve sayaçlar tekrar kontrol edilir. Kopya eskidiyse “Onaylı köyden al” ile yenileyin. Manuel ve sentetik girdiler ayrı kalır. Stok ve net üretim aynı ana dayanır. Farklı stok zamanlı köyler için ortak toplam ve transfer engellenir.
- **Kuyruklar (A06, A07 ve D1 P2).** Desteklenen ve onaylanan eğitim sırası ordu ve yerleşim hesabına önceden ödenmiş iş olarak aktarılır. Okunamayan kuyruk boş sayılmaz. İnşaat hedefi okunan satırla eşleşmelidir. Hatalı hedef veya onaylanmamış süre değişikliği önceki onaylı kuyruğu korur.

[Tam regresyon](REGRESSION_v101.md) kapsamında 465 standart test ve kaynak üzerinden 12 ayrı kontrol geçti. Sürüm güncellemesi sonrasında altı kontrol iki temada tekrar geçti.

## Açık saha doğrulamaları ve teknik sınırlar

- M15 gerçek göçmen eğitim sayacı, M16 gerçek kültür puanı geçiş zamanı ve M17 gerçek kahraman ödülü teslim zamanı bekliyor. Yerel senaryolar gerçek sunucu zamanlarını doğrulamaz.
- Gerçek birim ve toplam eğitim sayaçlarının ve açıkça boş inşaat kuyruğunun ekran kanıtları bekleniyor. Aktarım tek Galya eğitim sırasıyla sınırlı. İlk birim süresi dolduğunda yeniden gözlem gerekir. Yerleşim motorunda 500 adım sınırı sürüyor.
- Fiziksel Windows DPI ve gerçek F8 hizalaması doğrulanmadı. Aralıklı üst form görüntü kaybının özgül nedeni bilinmiyor.
- Yeniden kodlanmış veya bilinmeyen dosyaların kaynağı ve yerel görüntülerin özgün gözlem zamanı kullanıcı beyanına bağlı. Kayda yansımayan oyun içi hareketler saptanamaz. Harcama veya üretim değişikliği sonrasında ilgili ekranları yenileyin.
- Görev ödülleri ve tüccar bilgilerinin OCR desteği eksik. %125 büyütülmüş referansta 61 alandan 50 doğru, 2 eksik, 9 belirsiz ve 0 yanlış. [OCR ön hazırlığı](OCR_PREP_v102.md) bu tek örneğin sınırlarını açıklar.
- Açıklaması bulunamayan üç iyileştirme ertelenmiş durumda. Bilgi bankasındaki doğrulanmamış oyun kuralları açık kalıyor.

Sıradaki aşama v1.0.2 gelişmiş OCR ve görüntü tanıma. Kod geliştirmesi başlatılmadı.
