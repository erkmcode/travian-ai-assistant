# İşlem yürütücüleri

executor.Executor sözleşmesinde execute, completed, verify, cancel ve stop bulunur. MockExecutor önceki sentetik ön koşul denetimlerini korur ve Simulator.start çağrısını yalnız geçerli işlem için yapar. LocalExecutor aynı çağrıyı çevrimdışı Playwright formunda gerçekleştirir.

Tarayıcı yeni, çevrimdışı, JavaScript ve servis çalışanları kapalı bir bağlamdır. collector.open_local adresleri bellekten yanıtlar. Yalnız yerel geçersiz alan adındaki koy.html, alan.html ve beklenen işlem kimliğinin POST isteği kabul edilir. Geri kalan istekler kesilir. Dış adres, profil, giriş veya oturum bilgisi parametresi yoktur.

Satırdaki konum, tür, seviye, maliyet ve süre ile köy kimliği, stok ve kuyruk karşılaştırılır. İşlem sonrasında HTML yanıtı ve simülatör makbuzu birlikte kontrol edilir. Bitişte sayfa tekrar açılır. Yanlış sayfa ve tarayıcı kapanması iş akışını durdurur.

Action eski alanlarına ek olarak plan kimliği ve sürümü, gözlem sürümü, gerekli serbest tahıl, doğrulama ve hata bilgisi taşır. İşlem kimliği benzersiz plan kimliği ile sıra, konum ve hedef seviyeyi içerir.
