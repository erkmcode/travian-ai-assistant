# Bina Geliştirme • v0.6.0

## v0.6.0 • Ekonomik strateji

Bina Geliştirme konumları Ekonomik Strateji ile paylaşılır. Yeni etkileri modellenmemiş özel binalar planlama listesinden çıkarıldı. Kapsam ekonomik etkiler, maliyet, kültür ve süreyle sınırlıdır. Büyük depolar için Village.storage_artefact, hesapta saray uygunluğu için palace_available kullanılır. Bu özel onaylar yalnız Python modelindedir. Eski bina planı net girişli tahmindir. Bileşen ve serbest tahıl denetimi için Ekonomik Strateji kullanın.

## Önceki sürüm kayıtları

## v0.5.0 • Konum ekleme

Seviyeler formunda 4/4/4/6, 3/3/3/9 veya 1/1/1/15 dağılımı girilebilir. Konum satırında yeni bina için örneğin değirmen=25:0 kereste_fabrikası=26:0 yazın. Konumlar sentetiktir. Aynı türde iki depo için depo=19:7,27:3 kullanın. İlk seviye form ile eşleşmelidir. Aktif konum belirsizse hesap durur. Bina listesinden seçim yapın. Üretim hedefinde onaylı bonus binaları ayrıca taranır. Önkoşul alanı için mevcut en yüksek seviye kullanılır. Eksik konum otomatik uydurulmaz. Vaha yüzdeleri Python modelinde desteklenir. Kapsam ve tahminler GAME_KNOWLEDGE.md içindedir.


## İlk deneme

1. Kaynak sürümünü `BASLAT.bat` ile açın. Hesap Bağlantısı içinden **Örneği aç** seçeneğine, sonra **Bina Geliştirme** sekmesine geçin.
2. Köy olarak **Açık form**, hedef olarak **Bina seviyesi**, tür olarak **merkez**, konum olarak **21** seçin. Başlangıç seviyesi 5'tir. Hedefi 20, altın sınırını 2, rezervi `0 0 0 0` yapın.
3. **Hesapla** düğmesine basın. Sonuçlar otomatik olarak yerel SQLite dosyasına kaydedilir. Tablodaki bir satıra tıklayarak zaman çizelgesini değiştirin. Değişiklikler oyun hesabına gönderilmez.

Bu deneme sentetiktir. `gaul.json` örnek stoklarını ve `travian/data/building_example.json` konumlarını kullanır. Sonuçlar yerel katalogdan hesaplanır.

| Alternatif | Süre | Altın | Adım |
|---|---:|---:|---:|
| En hızlı | 46:19:22 | 2 | 16 |
| Doğrudan ve en az altın | 49:20:40 | 0 | 16 |
| Ekonomik | 50:13:24 | 0 | 17 |
| Önce ekonomi | 49:52:07 | 0 | 17 |

En hızlı ve doğrudan rotanın her biri 34.720 odun, 20.325 tuğla, 29.640 demir, 9.940 tahıl tüketir. Toplam 94.625 birimdir. Merkez 20 için 7.620 odun gerekir. Başlangıç kapasitesi 6.300 olduğundan depo 7 → 8 adımı eklenir. Kaynak bekleme süresi 96.297 saniyedir. İki altın 10.878 saniye kazandırır.

## Kendi verileriniz

- Manuel profilde oyuncu, sunucu ve köy adlarını ayırın. Stok, saatlik net üretim, kapasite, bina seviyeleri ve kuyrukları doğrulayıp kaydedin. Eski kaydı yalnızca zamanı yenilemek için kaydetmeyin. Kaydetme anı gözlem zamanı kabul edilir.
- Açık form veya kayıtlı köyü seçin. Bina konumlarını kendiniz doğrulayın. Örneğin `depo=19 ambar=20 merkez=21 elçilik=22 köşk=23 saray=24`. Bu değerler örnektir. Kendi köyünüze ait olmayan konumları kullanmayın.
- Tek seviyeli eski formda yalnız binaları planlamak için alan konumlarını boş bırakın. 18 alanla çalışmak için Seviyeler sekmesinde dört türün değerlerini girin. Ardından konum kutusuna her türün doğrulanmış konumlarını aynı eşleşmeyle ekleyin. Örneğin `orman=1,6,11,16`. OCR sırası kimlik değildir. Tür değişiminde konumu tekrar kontrol edin.
- Yerel model alanlar için 1–18, binalar için 19–40 numaralarını kabul eder. Konumların oyunda inşaata uygunluğu ayrıca kontrol edilmelidir. Panel her bina türünün tek seviye girdisini destekler. Aynı türde birden çok bina için Python modelinde ayrı Site kullanın.
- Normal köyde alan sınırı 10'dur. Başkent için Seviyeler ve Bina Geliştirme sekmelerindeki seçimi kontrol edin. Katalog 25'te biter. Seviye 0'dan üretim artışı hesaplanmaz. Depo, ambar ve merkez için de başlangıç etkisi eksikse hesaplama durur.
- Rezerv dört tam sayıdır. Sıra odun, tuğla, demir, tahıldır. Her yeni maliyete ek olarak o anda korunması istenen miktar girilir. Negatif üretim rezervi daha sonra azaltabilir.
- **Alan seviyesi** tek konumu, **Tüm alanlar** 18 alanın asgari düzeyini, **Net üretim / saat** seçilen kaynağın bonus öncesi artışlarla hesaplanan net saatlik eşiğini kullanır. Üretim hedefi için odun karşılığı orman, tahıl karşılığı tarla seçin. İkinci köy için önceki Genel durum ekranı kullanılmaya devam eder.
- Durum 15 dakika içinde veya aktif inşaatın kalan süresi dolunca yenilenmelidir. Bu aralıkta stoklar son gözlem değerleridir. Aktif eğitimin tahıl etkisi için yeni bina planında eğitim sonrası güncel veri istenir. Eski yerleşim ekranı iki kuyruğu desteklemeyi sürdürür.

## Hesapların yorumu

Süreler başlangıçtan itibaren saniye, ekranda saat:dakika:saniyedir. Süren iş tekrar ücretlendirilmez. Bir sonraki adımın başlangıcı önceki adımın bitişine ve kaynakların hazır olmasına bağlıdır. Hedef zaten sağlanıyorsa süre sıfırdır. Taşma uyarısı üretimin kapasiteyi aşacağı kaynakları, tahıl uyarısı negatif net üretimi gösterir. Kıtlık gerektiren sıra reddedilir.

Brüt artış hammadde üretimindeki artıştır. Net artış tahıl tüketimindeki değişimi de içerir. Girilen net üretime hız veya kahraman çarpanı tekrar uygulanmaz. Basit geri dönüş saniyesi, yeni maliyetlerin toplamının 3.600 ile çarpılıp yeni net saatlik kazanç toplamına bölünmesiyle yukarı yuvarlanır. Dört kaynak eşit ağırlıktadır. Süren işin getirisi dışlanır. `NO_COST` yeni maliyet olmadığını, `NO_NET_GAIN` pozitif net kazanç olmadığını belirtir. Bu ekonomik kıyas yazılım tercihidir.

Doğrudan rota gerekli önkoşulları ve kapasiteyi içerir. Önce ekonomi rotası ek bir üretim adımı dener. Ekonomik seçim en kısa basit geri dönüşü, eşitlikte net artışı, maliyeti ve altını kullanır. En hızlı ve en az altın seçenekleri taranan adaylardan seçilir. Bazı seçenekler aynı olabilir. Geniş aramalarda küresel optimum garantisi yoktur.
