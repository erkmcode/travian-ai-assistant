# Ekran sınıflandırması • v0.8.0

frames.Page ve HEADERS Türkçe ve İngilizce başlıkları eşleştirir. Tek bir benzersiz başlık aranır. Puan eşleşme varsa 1, yoksa 0 olur. Bu değer görsel doğruluk ölçümü değildir. permitted sayfaya göre otomatik alan atamasını sınırlar. Köy listesi ve belirsiz sayfalar kaydedilemez. Bir menü etiketi başlıkla aynıysa yanlış eşleşme mümkündür. Kullanıcı onayı gereklidir.

| Tür | Sentetik görüntü kapsamı | Alanlar |
|---|---|---|
| RESOURCE_FIELDS | PNG ve JPEG | Stok, alan, saatlik üretim |
| RESOURCE_PRODUCTION | JPEG | Net üretim |
| VILLAGE_CENTER | PNG | Bina türü, seviye, açık yuva |
| CONSTRUCTION_QUEUE | PNG | İş, süre, hedef |
| TROOP_OVERVIEW | PNG | Etiketli birlik sayısı |
| BARRACKS | JPEG | Eğitim bitiş saati |
| CULTURE_POINTS | PNG | Kültür ve günlük artış |
| STABLE, WORKSHOP | Başlık ve metin düzeyi | Eğitim bitiş saati |
| SMITHY, ACADEMY | Başlık düzeyi | Geliştirme ve araştırma formdan |
| HERO | Başlık düzeyi | Durum ve adet için kural mevcut |
| VILLAGE_LIST | Başlık düzeyi | Köye aktarım kapalı |
| UNKNOWN | İki olumsuz PNG | Aktarım kapalı |

Gerçek oyun sayfası üzerinde ölçüm yoktur. Tek sayfada birden çok bölüm, simgeli alanlar ve farklı diller için daha fazla izinli örnek gerekir.
