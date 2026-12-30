# Travian AI Asistanı • v1.0.1-A gerçek veri akışı denetimi

29 Aralık 2026 · İncelenen sürüm **v1.0.0**. Bulgular kaynak kod incelemesine, mevcut hedefli testlere ve önceki saha kayıtlarına dayanıyor. Testler bellek içi veya geçici SQLite, sentetik görüntüler ve önceden kaydedilmiş yerel OCR referanslarıyla yürütüldü.

## Akış ve denetim noktaları

1. Kullanıcının başlattığı tek karede `Screen.grab` seçili pencereyi, `Source.read` açık köy kimliğini ve gözlem zamanını taşır. Windows OCR öncesinde siyah, boş veya belirgin eksik kareler reddedilir. Yerel PNG/JPEG ve test dizisi ayrı giriş yollarıdır. [Ekran akışı](travian/screen.py) · [Kare ve sayfa sınıflandırması](travian/frames.py)
2. Sayfa sınıflandırması alan izinlerini belirler. Bölgesel okumada metin adayları, simgeler ve konumlar karşılaştırılır. Taslak onaya kadar köy kaydı olarak işlenmez. Bilinmeyen sayfa ve köy listesi aktarımı engellenir. Bölgesel hammadde onayı seçili köy, oyuncu, dört stok, üretim, kapasite ve 18 alanı denetler. [Bölgesel doğrulama](travian/regional.py) · [Sayfa izinleri](travian/frames.py)
3. Onay, sayfa ve kare zamanını yeniden denetleyen SQLite işlemiyle alanları sunucu–oyuncu–köy anahtarında birleştirir. Alanın değeri, gözlem zamanı, kaynak ve kare kimliği saklanır. Ham görüntü saklanmaz. OCR metni isteğe bağlıdır. Aynı zamanlı farklı değer çelişki olarak işaretlenir. Okunmayan alan önceki değeri korur. Motorlar kullanmadan önce kendi alan kümesini ve tazeliğini denetler. [SQLite kayıt yolu](travian/storage.py) · [Köy durumu](travian/village_state.py)
4. Onaylı köyden bina, ekonomi, ordu, yerleşim ve dinamik planlara farklı alan kümeleri aktarılır. Tek köy robotu uygun ekonomi girdisini kimliksiz yerel kopyaya dönüştürebilir ve devam eden eğitim varsa durur. Çoklu köy robotu örnek köylerle çalışır. Onaylı hesapta köy özeti ve yerel transfer önerisi kullanılabilir. [Plan girdileri ve robot kopyası](travian/approved.py) · [Tek köy robotu](travian/robot_tab.py) · [Hesap ve çoklu köy](travian/account_tab.py)

## Veri grupları destek matrisi

**Tam** desteklenen yerleşimde onay ve motor yolu mevcut. **Kısmi** belirli sayfa, profil veya manuel ek doğrulamayla çalışıyor. **Yok** ilgili ekran akışı bulunmuyor. Eksik ve eski alan davranışındaki istisnalar A01–A08’de ayrıntılı.

| Veri grubu | Ekrandan okuma | Doğrulama | SQLite | Strateji ve yerel robot | Eksik veya eski veri | Akış |
|---|---|---|---|---|---|---|
| Köy adı, koordinat ve kimlik | Bölgesel oyuncu, köy, seçili satır ve koordinat. Sunucu profil girdisi veya açık etiket | Seçili ad ve oyuncu eşleşmesi, önceki koordinat karşılaştırması. Genel OCR’da etiket yoksa bağ zayıf | Bileşik kimlik, seçili köy ve okunmuş liste | Hesap özeti ve köy seçimi. Koordinat kendiliğinden yol süresi üretmez | Birden çok eşleşme veya eski liste özette koordinatı gizler. Kimlik boşluğu A02 | Kısmi |
| Halk ve sunucu hızı | Hız metin ayrıştırıcısında tanımlı. Sayfa izinleri doğrudan onaylamaz, halk OCR’dan gelmez | Kullanıcı Galya 3× ve başkent profilini onaylar. Gelişmiş yerleşim formunda Roma/Galya 3× seçilir | Profil onayı halk, hız ve başkent alanlarını saklar. Yerleşim formu düzenlenebilir kopyadır | Onaylı bina, ekonomi ve ordu yolu Galya 3×. Roma gelişmiş yerleşimde | Zorunlu profil eksik, eski veya uygunsuzsa ilgili motor durur | Kısmi |
| Hammadde stokları | Dört üst çubuk stoku | Sayı ve simge kontrolü, tam bölgesel sette kapasite sınırı | Değer ve alan zamanı | Bina, ekonomi, ordu, yerleşim, dinamik, hesap ve robot kopyası | 900 sn ve çelişki kontrolü. Başarısız okuma eski kaydı korur. A03–A05 istisnaları | Tam |
| Saatlik net üretim | Üretim kartı veya açık etiket | Kaynak adı ve değer eşleştirmesi, negatif net tahıl desteği | Dört değer ve zaman | Tüm kaynak temelli motorlar. Brüt üretim bileşenleri gerektiğinde manuel doğrulanır | 900 sn. Eksik veya çelişkili zorunlu alan hesabı durdurur. A03–A05 | Tam |
| Depo ve ambar kapasitesi | Bölgesel simge veya açık etiket | İki kapasite ayrı, stok üst sınırı denetlenir | `capacity`, `granary` | İlk üç kaynağa depo, tahıla ambar. Motorlar ve transfer denetimi kullanır | Varsayılan 24 saat, yoksa zorunlu hesap durur. A03 | Tam |
| Hammadde alanlarının türü, konumu ve seviyesi | Renk, rozet ve koordinatlarla 18 alan | Tür dağılımı ve seviyeler. Elle seviye düzeltmesi konum listesini o karede yeniden üretmez | Tür dizileri ve doğrulanabilen `plots` | Bina, ekonomi ve ordu konumu ister. Yerleşim alan gruplarını ve etkin sıra bilgisini kullanır | Konum isteyen motor liste eksik, eski veya seviyelerle uyumsuzsa durur | Kısmi |
| Köy merkezi binaları ve seviyeleri | Rozet, simge eşleştirmesi ve açık konum satırı | Tür ve seviye, konum onayı ve gerektiğinde simge öğretimi | `site.N`, tür düzeyi ve tanınmayan konum bilgisi | Bina/ekonomi/ordu ve robot kopyası konumu, yerleşim desteklenen bina seviyelerini kullanır | Eski, çelişkili veya değişmiş belirsiz konum gerekli hesapta engel olabilir | Kısmi |
| Aktif inşaat kuyruğu | Bölgesel satırlar veya başlıklı kuyruk | Hedef, konum, süre ve kare uyumu. Çoklu kuyrukta sayaç biçimi | Satırlar, iş/konum/hedef ve bitiş bilgisi | Bina ve gelişmiş yerleşimde uygun çoklu kuyruk. Diğer akışlarda tek iş sınırı | 300 sn ve sayaç bitişi sınırı. Boş kuyruğun olumlu kanıtına ilişkin A07 | Kısmi |
| Asker sayıları ve eğitim kuyruğu | Seçili Galya birlikleri ve göçmen adedi. Bazı sayfalarda etiketli bitiş saati | Sayı ve sayfa kontrolü. Ev/dış/destek, araştırma, tür, adet ve aralık için ek girdi | Sayılar ve `training_end` kaydedilir. Yapılandırılmış kuyruk motor modelinde mevcut | Ordu sayıları teyitli formu tamamlar. Ordu kuyruğu manuel. Yerleşim `train` ister. Robot kopyası etkin eğitimde durur | Birlik 600 sn, kuyruk 300 sn ve sayaç sınırı. Uçtan uca eğitim boşluğu A06 | Kısmi |
| Kültür puanı | Kültür sayfasında toplam, günlük ve etiketli köy katkısı | Başlık ve sayısal değer. Gerçek gün içi işleme zamanı ayrı doğrulama | `cp`, `cp_daily`, `local_cp` | Yerleşim, dinamik ve kültür odaklı ekonomi. Hesap toplamı ile köy katkısı ayrı | 900 sn. Zorunlu eksik veri hesabı durdurur. M16 açık | Kısmi |
| Kahraman verileri ve envanteri | Etiketli durum, seviye, TP, puan, dağılım ve dört envanter değeri | Alan biçimi. Gelişim eşiği, envanter kapsamı ve üretimin nete dahil oluşu ek doğrulama ister | Okunan ayrı kahraman alanları | Gelişmiş yerleşim bunları kahraman girdisine dönüştürebilir. Ekonomide bonus bileşenleri manuel | Eski alan çıkarılır. Kısmi kahraman girdisi ek doğrulama ister. Ödül teslimi M17 açık | Kısmi |
| Görev ödülleri | Görev sayfası ve alan eşlemesi yok | Manuel senaryoda kimlik, koşul, tutar ve alınmış durumu denetlenir | Kareyle yapılandırılmış görev gözlemi yok | Yerleşim ve dinamik stratejide açıkça girilen senaryo. Alınmış ödül tekrar sayılmaz | Bilinmeyen görev verisi otomatik eklenmez. Manuel liste kendi başına gözlem zamanı taşımaz | Yok |
| Altın bakiyesi | Tanınan bölgesel üst çubukta gerçek bakiye `gold`. Plan bütçesi ayrı alan | Simge ve sayı adayları. Harcama sınırı bakiyeyle kıyaslanır | `gold` gözlemi ve zamanı | Ekonomi/ordu, gelişmiş yerleşim ve hesap özeti. Çoklu sentetik robot ayrı bütçe kullanır | Bakiye 900 sn. Bütçe pozitifse gelişmiş yerleşim bakiye ister. Klasik ve gelişmiş plan yolları ayrı | Kısmi |
| Tüccar bilgileri | Pazar sayfasından sayı, etkin kapasite ve gidiş/dönüş okuması yok | Formda pozitif değer, kullanılabilir tüccar, stok, rezerv ve kapasite kontrolü | Kareye bağlı tüccar gözlemi yok. Öneri oturum listesinde | Manuel akışta transfer hesabı ve sentetik çoklu köy zaman çizelgesi | Eksik zorunlu form girdisi reddedilir. Girilmiş tüccar verisinin yaşı izlenmez | Yok |
| Birden fazla köyün veri ayrımı | Listeden ad ve koordinat tanınabilir. Okunan değerler seçili köye aittir | Bileşik kimlik ve kaynak sınıfı. Liste tek başına aktarılmaz | Ayrı gözlem, sürüm, rol ve alan kayıtları | Hesap özeti, ayrı kararlar ve transfer önerisi. Çoklu robot örnek senaryo | Eksik alanlar kapsama dahil edilmez, sıfıra çevrilmez. A01–A02 kaynak ve kimlik sınırları | Kısmi |

**3 tam, 10 kısmi, 2 desteklenmeyen ekran akışı.** Tam akışlar dört stok, saatlik net üretim ve kapasiteyi kapsar. Bölgesel kare bunları oyuncu ve seçili köyle birlikte onaylayabilir. Bir motorun kuyruk, yer, halk veya diğer ek girdileri istemesi devam eder. Görev ödülleri ve tüccar bilgileri için mevcut manuel yollar yukarıdaki matriste belirtilmiştir.

## Yeni bulgular ve öncelik

Kod yollarından çıkarılan bulgular aşağıda. Mevcut geçen testler bu özel boşlukların giderildiğine kanıt oluşturmaz.

| No | Öncelik | Bulgu ve etkisi |
|---|---|---|
| A01 | P1 | **Dosya kaynağı konuma bağlı.** Dosya ve yerel dizi yalnız proje içindeki `synthetic` dizinine göre sentetik etiketleniyor. Aynı sentetik görüntünün başka klasördeki kopyası `Dosya/Dizi` olarak gerçek sınıfa girer. Böylece mevcut sınıf korumaları bu durumda gerçek ve test verisini ayıramaz. [Kaynak seçimi](travian/frames.py#L186) · [Kaynak sınıfları](travian/village_state.py) |
| A02 | P1 | **Bazı karelerde köy kimliği kanıtsız kalabiliyor.** Bölgesel bağ yoksa `check_identity` yalnız gördüğü açık kimlik etiketini karşılaştırıyor. Örneğin oyuncu/köy etiketi olmayan, tanınmış üretim kareleri açık profil kimliğiyle ilerleyebilir. Merkez ekranına özgü onay sorusu bu sayfaları kapsamıyor. [Kimlik denetimi](travian/center.py#L117) · [Onay](travian/screen.py#L884) |
| A03 | P1 | **Yerleşim kopyası çalıştırma anında yeniden doğrulanmıyor.** `observed` yükleme anındaki yaşı ve köy sürümünü değerlendiriyor. `run` kopyayı doğrudan hesaplıyor. Yüklemeden sonra yeni onay gelmesi veya stok ve kuyruk sürelerinin dolması, açık kopyayı kendiliğinden durdurmuyor. [Yerleşim kopyası](travian/settlement_tab.py#L61) · [Hesap düğmesi](travian/settlement_tab.py#L266) |
| A04 | P1 | **Yerel dizinin gözlem saati dosya değiştirme tarihine dayanıyor.** Tek dosya açarken saat dilimli zaman kullanıcıya gösteriliyor. Test dizisi ve tekrar yolunda dosya değiştirme saati doğrudan kareye geçiyor. Kopyalama veya yeniden kaydetme eski bir gözlemi güncel gösterebilir. [Dosya seçimi](travian/screen.py#L417) · [Kare zamanı](travian/frames.py#L186) |
| A05 | P2 | **Farklı taze gözlemler ortak bir ana bağlanmıyor.** Köy modeli stok ve üretim değerlerini ayrı alanlardan alıp en erken kaynak gözlemini model başlangıcı olarak taşıyor. Aynı yaş sınırına sığan ancak arada harcama veya üretim değişimi olan kareler plan girdisinde birlikte kullanılabiliyor. [Köy modeli](travian/approved.py#L188) |
| A06 | P2 | **Eğitim bitişi ile motor kuyruğu arasında bağlantı eksik.** `training_end` kaydedilebiliyor. Sayfa izinlerinde `train` kabul eden bir sayfa yok. Gözlenen bitiş, göçmen/asker türü, adet ve birim/toplam sayaç bilgisiyle motor kuyruğuna bağlanmıyor. [Sayfa izinleri ve sayaç](travian/frames.py#L62) · [Ordu girdileri](travian/army_tab.py#L181) |
| A07 | P2 | **Bölgesel boş kuyruk açık durum olarak taşınmıyor.** Okunan tam satır varsa yapılandırılmış kuyruk yazılıyor. Boş ve okunamayan bölgesel kuyruk aynı belirsiz dala giriyor. Önceki satırlar silinmiyor ve yeni görüntü tek başına önceki işi kapatmıyor. Etiketli ayrı kuyruk yolu ve tazelik denetimi mevcut. [Kuyruk okuyucu](travian/regional.py#L209) · [Plan doğrulaması](travian/approved.py#L146) |
| A08 | P3 | **Taslakta profil kimliği ile OCR kimliği ayrımı zayıf.** Ayrıntı başlığındaki birleşik kimlik `f.identity` üzerinden açık profili gösteriyor. Genel OCR’da hangi ad parçalarının gerçekten okunduğu aynı başlıkta görünmüyor. [Taslak ayrıntısı](travian/screen.py#L765) |

Dağılım **P0 0, P1 4, P2 3, P3 1**. İncelenen onay akışlarında okunamayan alanın onaylı değeri sıfırladığı veya sildiği bir yol görülmedi. Kaynak ve kimlik kontrolleri mevcut. A01 ve A02 bu kontrollerin hangi koşullarda yetersiz kaldığını gösteriyor.

## Sonraki aşamalar için önerilen kapsam

- **v1.0.1-B** · Önce A01–A04. Yerel dosya ve dizide kaynak sınıfını açıkça doğrula, test dizisini gerçek profil onayından ayır ve dosya değiştirme tarihini tek başına gözlem kanıtı olarak kullanma. Kimliği bölgesel kanıtla veya ayrı açık onayla bağla. Yerleşim kopyasını çalıştırırken kayıt sürümünü ve süreleri denetle. A08 başlık düzenlemesini kimlik kontrolüyle birlikte ele al.
- **v1.0.1-C** · A05–A07. Kaynak gözlemlerinin zaman uyumunu görünür kıl ve arada değişiklik varsa yenileme iste. Boş, dolu ve okunamayan kuyrukları ayrı tut. Eğitim için tür, adet, birim/toplam sayaç, gözlem zamanı ve bitişi açıkça doğrula. Görev ve tüccar OCR’ı için önce kullanıcı girdisi ve ekran örneği kapsamını netleştir.

## Gerekli yeni ekran kanıtları

Mevcut yerel referanslar hammadde, köy merkezi, stok, üretim, kapasite, seçili köy ve alan düzeni için yeterli. A01–A05 ve A08 için yeni ekran talebi yok. Kullanıcı zaten karşılaşırsa aşağıdaki görüntüler yeterli. Hesap ve oturum bilgileri örtülebilir. Kimlik testi gerekiyorsa seçili satır, köy adı ve koordinat aynı takma değerlerle tutarlı kalmalı. Gözlem saati ve saat dilimi not edilmeli.

- **M15 ve A06** · Devam eden gerçek göçmen eğitimi. Birim adı, adet, eğitim binası ve varsa ayrı birim/toplam sayaç aynı karede görünsün. Gerçek bitişi denetlemek için doğal ilerlemeden sonra ikinci zamanlı kare.
- **M16** · Köşk veya saray yönetiminde mevcut ve günlük KP, beklenen doğal eşikten önce ve sonra iki zamanlı kare.
- **M17** · Gerçek kahraman ödülünde miktar ve teslim durumunu gösteren önce/sonra kanıtı. Teslimin gözlem zamanı ayrıca gerekli.
- **A07** · Normal kullanımda boş kalmış inşaat kuyruğu. Sayfa başlığı, kuyruğun açık boş göstergesi ve seçili köy aynı karede görünmeli.

Görev ve tüccar OCR’ı kapsam kararı verilene kadar ek ekran gerekmiyor. Fiziksel Windows DPI ve gerçek F8 hizalaması bekliyor. Aralıklı üst form görüntü kaybının özgül nedeni belirlenemedi. M15, M16 ve M17 gerçek sunucu gözlemleri açık.

## Hedefli testler ve dosya bütünlüğü

| Koşu | Geçti | Uygulama testi başarısız | Süre |
|---|---:|---:|---:|
| Bölgesel OCR, merkez, SQLite, sağlayıcı entegrasyonu, tekrar ve hesap sınırları | 36 | 0 | 16,501 sn |
| Köy durumu, hatalı kare koruması ve yerleşim girdileri | 12 | 0 | 4,247 sn |
| Önceki iki kareli akış, merkez aktarımı, transfer, harici OCR ve canlı kaynak engeli | 5 | 0 | 6,368 sn |
| **Toplam** | **53** | **0** | **27,116 sn** |

Atlanan test 0. İlk komutta var olmayan `InputTests` sınıfı adı bir yükleyici hatasına yol açtı. İlgili `StateTests` ayrı koşuda geçti. Bölgesel referansın %125 görüntüsünde önceki ölçüm tekrarlandı. 50 doğru, 2 eksik, 9 belirsiz veya çelişkili alan ve 0 yanlış değer. Eksik zorunlu veri onaylanmadı.

Gerçek `panel.sqlite3` dosyasının başlangıç ve son SHA-256 değeri `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9`. v1.0.0 paketindeki EXE SHA-256 değeri sürüm kaydıyla eşleşti. Bu aşamanın değişiklikleri üç proje belgesiyle sınırlı. Toplam çalışma yaklaşık 3,5 dakika.
