# İşlem kanıtı ve hata yönetimi

1. Onay işlem içeriğine bağlıdır. Değişen plan veya gözlem sürümü eski onayı geçersiz kılar. Doğru köy, konum, tür, seviye, kaynaklar, rezerv, kapasite, serbest tahıl, kuyruk, ön koşullar, altın, süre ve yetkiler kontrol edilir.
2. Başlangıçtan önce beklenen stok, kuyruk, kimlik, durum, bitiş ve toplam altın hesaplanır. Gerçekleşen yanıt ile simülatörün yeniden okunan durumu bunlarla karşılaştırılır.
3. Tamamlanmadan önce makbuz ve kuyruk tekrar denetlenir. Bitişte hedef seviye ve konum, sanal saat ve kuyruğun boşalması doğrulanır. Playwright modunda son sayfa da okunur.
4. Kesin ret Başarısız, olası uygulama sonrasında eksik kanıt Belirsiz durumudur. İkisinde de yeni işlem durur. Otomatik tekrar yapılmaz. Aynı kimliğin ikinci kez uygulanması yürütücü ve simülatör tarafından engellenir.

SQLite robot_sessions, robot_events, robot_actions ve robot_days tablolarını ekler. Yürütme kaydı işlemden önce yazılır. Kayıt kesilirse robot durur. Ani kapanma sonrasında son kalıcı durum yürütülüyor olarak kalabilir. Eski oturumlar yeniden yürütülmez. Bellekteki köy yeniden başlatıldığında başlangıç örneğine döner.
