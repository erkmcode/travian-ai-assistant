# Ekonomik Strateji • v0.7.0

## v0.7.0 • Ortak kaynak hesabı

Askerî simülasyon aynı State üzerinde eğitim, araştırma ve dönemsel inşaat ödemelerini izler. Ahır, atölye ve zırh dökümhanesi de ekonomik bina adaylarıdır. Ekonomik Strateji tek başına yeni asker başlatmaz. Askeri Strateji içindeki ayrı hazırlık önerisi eğitim yapılmayan senaryodur. Bu önerinin bedelini birleşik toplama tekrar eklemeyin.

Günlük üretim üst sınırı normal binanın kapasitesi, her kaynağın 24 saatlik net üretimi ve bir günlük yeni ordunun son bakım yüküyle sınırlandırılır. Her gün aynı miktarı süresiz üretebilme garantisi vermez. Son net tahıl negatifse mevcut ambarın bu hızdaki tükenme süresi gösterilir. Ufuk içinde rezerv ihlali yapan aday elenir.

## Önceki sürüm kayıtları

# Ekonomik Strateji • v0.6.0

## Kullanım

BASLAT.bat ile paneli açın. Örneği seçip Bina Geliştirme sekmesindeki doğrulanmış konumlara **değirmen=25:0** ekleyin. Ekonomik Strateji sekmesinde aynı köyü seçin. Net üretim, 24 saat ve 0 altın ile hesaplayın. Örnek sayılar sentetiktir. Gerçek köyde güncel bir manuel kayıt, ayrı 18 alan ve kullanıcı tarafından doğrulanmış konumlar gereklidir.

Dört sayı bekleyen kutularda odun, tuğla, demir, tahıl sırasını kullanın. Vaha yüzdeleri toplam, kahraman katkısı hız uygulanmış saatlik değerdir. Premium her kaynak için 0 veya 25, kalan süre saniye olarak tek bitiş anıdır. Eğitim ek tahılı aktif eğitim bitince saatlik tüketimdeki artıştır. Devam eden eğitim yoksa 0 girin. Bakiye harcanabilir altın, bütçe üst sınırdır. Askerî ihtiyaç kutusuna ufuk sonunda rezerv dışında istenen stokları girin. İşlem gerçekleştirilmeyecektir.

## Durum ve olaylar

Economy, Village ve Goal nesnelerine nüfus, asker tüketimi, kahraman, premium, süre, kültür puanı, günlük kültür, bakiye, ağırlık ve talebi ekler. Manuel net değer bileşenlerden hesaplanan net üretimle uyuşmazsa öneri durur. Eski net girişli yerleşim hesabı korunur. Sentetik örnek, gaul.json içindeki bağımsız örnek net yerine 18 alandan üretim hesaplar.

State.time başlangıçtan itibaren saniyedir. İki olay arasında net hız × saniye / 3.600 stoka, günlük KP × saniye / 86.400 kültüre eklenir. Kapasite fazlası kayıptır. Başlamış işler tekrar ücretlendirilmez. İnşaat maliyeti başta alınır. Etkiler yalnız bitişte değişir. Eğitim bitişi, premium sonu ve yapı bitişi aynı saniyedeyse tek durum güncellemesinde kaydedilir. Ufukta bekleyen işin maliyeti düşülür, katkısı sayılmaz. Her olayda zaman, stok, kapasite, tüketim, üretim, altın ve kültür kaydı tutulur.

Üretim farkları ortak knowledge.production ve boosted üzerinden hesaplanır. Baz değerler hızla bir kez çarpılır. Bina ve vaha yüzdeleri toplanır. Kahraman eklendikten sonra premium uygulanır. Birleşim sırası tahmindir. Brüt üretimden nüfus ve asker tüketimi çıkarılır. Serbest tahıl kahraman, premium ve askerler hariç hesaplanır. Kesirler Fraction ile tutulur. İş başlangıçları tam saniyeye yukarı alınır. Bu sunucu yuvarlaması için doğrulama değildir.

Stok rezervin altına inerse rota reddedilir. Normal iş için kalan serbest tahıl en az 1 olmalıdır. Tarla ve serbest tahılı artıran değirmen veya fırın için sınırlı istisna vardır. Tüm sunucu istisnaları modellenmez. Açlıkta birlik kaybı hesaplanmaz. Aktif eğitim tek bitiş olayını destekler.

## Geri dönüş

Ağırlıklı maliyet × 3.600 / pozitif ağırlıklı net saatlik kazanç basit geri dönüş saniyesidir. Tüm ağırlıkların 1 olması kaynakların eşit değerde kabul edildiği bir model tercihidir. İnşaat dahil ve bekleme dahil süreler ayrıca saklanır. Fark aynı anda biten dış olayları ayırmak için işsiz karşı senaryodan alınır. Kazanç yoksa geri dönüş boş bırakılır. Kapasite, kayıp ve kültür ayrı raporlanır.

Girdi değişikliği bekleyen sonucu iptal eder. Yeni gözlemden sonra Hesapla ile yeniden planlayın. economic_history önceki sonuçları silmeden geçersiz işaretler. Geçerlilik yerel gözleme dayanır. Canlı hesap denetimi yoktur.
