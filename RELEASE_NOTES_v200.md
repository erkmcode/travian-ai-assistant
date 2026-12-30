# Travian AI Asistanı v2.0.0 • Nihai çevrimdışı sürüm

30 Aralık 2026 · Windows x64 ve kaynak

## Yenilikler

- Görev ödülü TP’si doğrulanmış eşiğe ulaşınca kahraman seviyesi ve üretimi aynı simülasyon olayında güncellenir. Ödül bir kez işlenir. Depoda yer açılmadan kaynak eklenmez.
- Sentetik Roma ve Galya köylerinde normal kışla, ahır ve atölye eğitimi genişletildi. Yerel robot seçim ve işlem anında birlik, katalog maliyeti, eğitim süresi, ön koşul ve rezervi denetler.
- Tek ve çok köylü planlar önceki ekonomi, askerî, yerleşim, transfer, görev ve dinamik strateji akışlarını kullanır. Kaynak, KP, altın ve sıra bilgileri ortak zaman çizelgesinde değerlendirilir.

## Windows x64 paketi

`dist/Travian200/Travian200.exe` dosyasını açın ve yanındaki `_internal` klasörünü birlikte taşıyın. EXE **5.607.312 bayt**, klasör **1.221.182.929 bayt**. Tk, yerel OCR betikleri, Playwright ve çevrimdışı Chromium dosyaları dahildir. Windows OCR için Türkçe dil bileşeni gerekir. Dağıtım klasöründe kullanıcı veritabanı bulunmadı.

Eski paket `dist/Travian100/Travian100.exe` konumundadır. Eski EXE ve gerçek veritabanının başlangıç ve bitiş özetleri eşleşti.

Yeni EXE SHA-256 `29CD849B466DBF24A0BAB54CD52A56BD53B9AE715EFC7A26DD6C4BA95749D42D`.

## Doğrulama ve açık maddeler

546 benzersiz kaynak kontrolü başarılı, 0 başarısız ve 0 atlanan. Dört yeni test. Paket açık ve koyu temada ayrı ayrı 12/12 geçti. Başlangıç ve OCR denemeleri başarılı. 10 köy ve 168 saat simülasyonu Roma 11,304 sn, Galya 7,768 sn. [Test ayrıntıları](REGRESSION_v200.md)

Gerçek Roma birlik ve kuyruk ekranları, M15–M17, fiziksel Windows DPI, gerçek F8 hizalaması, aralıklı üst form görüntü kaybı, farklı gerçek köy yerleşimleri ve eksik OCR ölçekleri saha doğrulamasını bekliyor. Yerel tek köy yürütücüsü işlemleri sırayla doğrular. Desteklenen paralel sıralar ortak hesap çizelgesinde çalışır.

Toplam çalışma yaklaşık 11 dakika 40 saniye sürdü.
