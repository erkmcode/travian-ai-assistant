# Durum makinesi

| Aşama | Giriş | Başarılı çıkış |
|---|---|---|
| OBSERVE | Başlat veya yeniden planla | Sürümlü sentetik gözlem |
| VALIDATE | Gözlem | Kimlik, alan tamlığı, zaman ve çelişki kontrolü |
| ANALYZE | Geçerli veri | Süre, kuyruk ve günlük sınır kararı |
| PLAN | Kuyruk boş ve süre var | Sürümlü hedef ve mevcut motorun sonucu |
| SELECT_ACTION | Geçerli plan | İlk aday veya bekleme |
| CHECK_PRECONDITIONS | Aday | Yetki, tutar, konum ve sürüm uygunluğu |
| WAIT_FOR_RESOURCES | Başlama zamanı ileride veya günlük sınır dolu | Sanal saat ilerler, yeniden planlanır |
| WAIT_FOR_QUEUE | Etkin inşaat | Tamamlanma anında yeni durum |
| EXECUTE | Yetkili ve gerekiyorsa onaylı işlem | Yerel işlem yanıtı |
| VERIFY | Yanıt alındı | Beklenen ödeme ve kuyruk doğrulanır |
| UPDATE_STATE | Bitiş zamanı | Konum, seviye ve boş kuyruk doğrulaması |
| REPLAN | Değişen durum | Eski onay temizlenir, gözleme dönülür |
| STOP | Kullanıcı, hedef, süre veya hata | Yeni işlem yok |

STOPPED ilk durumdur. STARTING oturum açar, RUNNING geçerli aşamaları yürütür. WAITING_FOR_DATA eksik veya çelişkili veride ilerlemeyi keser. WAITING_FOR_APPROVAL kullanıcı kararı bekler. WAITING_FOR_RESOURCES ve WAITING_FOR_CONSTRUCTION sanal zamanı ilerletir. EXECUTING ve VERIFYING sırasında ikinci komut çalıştırılmaz.

PAUSED devam komutuyla yeniden planlar. COMPLETED oturumun doğal sonudur. ERROR veya EMERGENCY_STOP sonrasında otomatik devam yoktur. Her olay için UTC zamanı, sanal saniye, aşama, durum, neden ve varsa işlem kimliği kaydedilir.
