# Yerel köy simülatörü

BASLAT.bat → Robot Kontrol Merkezi → Otonom yerel simülasyon. Tarayıcı seçilirse yerel düğmeleri Playwright kullanır. Bir sonraki onaylanmış işlem dışındaki düğmeler kapalıdır. Kullanıcı onayı robot sekmesinden verilir.

Başlangıç verisi gaul.json, building_example.json ve economy_example.json içindeki sentetik Galya 3× örneğidir. Alanlar 1–18, depo 19, ambar 20, merkez 21, elçilik 22, köşk 23, saray 24, değirmen 25 konumundadır. Ayrı bir oyun hesabı, harici sunucu veya dosya taraması gerekmez.

Katalogdan maliyet, ana bina etkili süre, ön koşul ve nüfus değişimi alınır. Ücret başlangıçta düşer. Tek kuyruğun bitişinde economy.advance seviyeyi, kapasiteyi, üretimi ve tüketimi günceller. İç hesapta kesirli stok korunur. Gözlem ve planlama için stoklar aşağı yuvarlanır. Eylem zamanları oturum başlangıcından itibaren saniyedir. Gün 86400 simülasyon saniyesidir. Kullanıcı onayı beklenirken sanal zaman ilerlemez.

Hızlandırılmış koşuları tekrarlamak için python -m simulate_robot kullanın. Orijinal sentetik koy.html ve alan.html belgeleri mevcut testlerde korunur. Robot sayfaları aynı yerel yönlendirme üzerinden dinamik üretilir.
