# Yerel robot denetimi • v0.9.0

Robot Kontrol Merkezi sekmesi tek bir sentetik köy açar. Başlat yeni bir kimlik ve gün sayacı oluşturur. Her oturum birbirinden bağımsızdır. Daha önceki oturumdaki yarım işler yüklenmez.

| Mod | Davranış |
|---|---|
| MANUAL | Köy bilgilerini gösterip tamamlanır |
| ADVISOR | Mevcut planlayıcıdan ilk öneriyi gösterir |
| APPROVAL_REQUIRED | Hazır eylemi onaya sunar. Ret duraklatır |
| AUTONOMOUS_SIMULATION | Yalnız yerel simülatörde uygular ve yeniden planlar |

Boş hedefte economic_search.search bir adım derinliğinde 24 saatlik sonuçları karşılaştırır. Seçim mevcut net üretim ölçütünü kullanır. Beklemek üstünse arama ufku veya kalan süre kadar beklenir. Küresel optimum garantisi yoktur. Hedef 21:6 gibi verildiğinde building_planner.plan içinde en hızlı geçerli rotanın yalnız ilk adımı alınır. Güncel seviye hedefe ulaşmışsa oturum tamamlanır. İzin dışı ara adım reddedilir.

Aşağıdaki kaynak ağırlıkları sentetik politika tercihleridir. Asker üretimi, gönderimi veya saldırı başlatılmaz.

| Profil | Odun | Tuğla | Demir | Tahıl |
|---|---:|---:|---:|---:|
| ECONOMY | 1 | 1 | 1 | 1 |
| OFFENSIVE | 2 | 1 | 3 | 2 |
| DEFENSIVE | 2 | 3 | 1 | 2 |
| HYBRID | 2 | 2 | 2 | 3 |
| FAST_EXPANSION | 3 | 3 | 2 | 1 |
| CAPITAL_DEVELOPMENT | 1 | 1 | 1 | 4 |
| FARMING | 3 | 1 | 2 | 2 |
| ALLIANCE_SUPPORT | 1 | 3 | 2 | 3 |

Duraklat işlem aşamaları arasında uygulanır. Devam et güncel durumdan planı yeniler. Acil durdur yeni işlem gönderimini keser. Ödenmiş işlemler geri alınmaz. Ayar değişiklikleri yeni oturumda uygulanır.
