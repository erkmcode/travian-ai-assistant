# Travian AI Asistanı v1.0.0

28 Aralık 2026 · İlk kararlı yerel temel sürüm · Windows x64

v0.9.9.4 temelinde 389/389 otomatik test geçti. Önceki 14 denetim bulgusu kapatıldı. Kullanıcı geçişi aşağıdaki saha sınırlamalarıyla birlikte onayladı. [Regresyon raporu](REGRESSION_v0994.md)

EXE ile yanındaki `_internal` klasörünü birlikte tutun. Uygulama `%LOCALAPPDATA%\TravianBeta\panel.sqlite3` yolunu kullanır. Windows OCR için Türkçe OCR dil bileşeni gerekir. Bilgi bankası ve çevrimdışı HTML testinde kullanılan Chromium pakete dahildir.

## Windows x64 paket doğrulaması

| Ölçüm | Sonuç |
|---|---|
| Çalıştırılabilir dosya | `dist\Travian100\Travian100.exe` |
| Dağıtım boyutu | 1.221.007.626 bayt · 1,14 GiB |
| EXE SHA-256 | `0D9A39B5552E5296A70417B87BF3B6C7A1DCCB8F95910DE0A2B05EF158943EA1` |
| Son paket kontrolleri | 24 başarılı, 0 başarısız |
| Gerçek veritabanı SHA-256, önce ve sonra | `B81AE799309108679DC188ACB9ACDB0010BEC18CAC36105BE0DE5B8B66FC26F9` |

Her temada açılış ve kapanış, sürüm gösterimi, menüler, tema, bilgi bankası, ekonomi, Roma ve Galya yerleşimi, 6 saatlik robot, çevrimdışı OCR, SQLite kaydı ve yeniden açma ile paket içi Chromium geçti. İlk açık tema denemesinde geçici tercih dosyasının BOM’u bir test hatasına yol açtı. Geçici dosya düzeltilip aynı paketle tüm açık tema kontrolleri geçirildi.

Dağıtım yerel kullanıma hazır. Kaynak kodu ve gerçek veritabanı `backup_v100` altında ayrı yedeklendi. Planlama, simülasyon ve veri saklama davranışlarında değişiklik yapılmadı. Paket giriş noktası paket içi Chromium yolunu seçiyor ve test modunu çalıştırabiliyor.

## Açık doğrulamalar

- M15 gerçek göçmen eğitiminin birim ve toplam sayacı, M16 gerçek kültür puanı geçiş zamanı ve M17 gerçek kahraman ödülü teslim zamanı beklemede.
- Fiziksel Windows DPI ve gerçek F8 yakalama hizalaması doğrulanmadı.
- Aralıklı üst form görüntü kaybının özgül nedeni belirlenemedi.
- Açıklaması bulunamayan üç iyileştirme ertelendi ve açık kaldı.
- %125 ölçekli OCR örneğinde 50/61 doğru, 2 eksik, 9 belirsiz veya çelişkili alan vardı. Yanlış değer sayısı 0. Eksik zorunlu verinin onayı engellendi.
- Bilgi bankasında bazı oyun kuralları kısmi, doğrulanmamış veya çelişkili. Süreler yerel tahmin olarak kullanılır. [Veri denetimi](DATA_VALIDATION_REPORT.md)
