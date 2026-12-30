# Askerî simülasyon • v0.7.0

Army, Economy üzerinden köy kimliğini ve gözlem zamanını alır. Force içindeki ev, dışarıda ve destek sayıları zorunludur. Hedef ve güç hesabı yalnız girilmiş, köydeki kendi birliklerini kapsar. Üretim ekranındaki toplam asker tahılı ev ve destek bakımından düşük olamaz. Aynı bakım tekrar düşülmez. Dışarıdaki birlikler ve listelenmemiş birlikler hedefe eklenmez.

Kışla 19, ahır 20, atölye 21, büyük kışla 29 ve büyük ahır 30 ayrı kanallardır. Kanal başına bir etkin homojen seri girilebilir. Büyük binalar başkentte kapalıdır. Hesap aynı eğitim süresini ve üç kat maliyeti kullanır. Bu ikincil katsayıyı oyun ekranıyla karşılaştırın. Eski göçmen kuyruğu ile bu simülasyon birlikte açılamaz.

Queue içinde adet n, ilk tamamlanma t ve aralık d için bitiş t+(n−1)d olur. T anına kadar tamamlanan m askerin ek tüketimi, saatlik bakım çarpı [m(T−t)−dm(m−1)/2] bölü 3600 kadardır. Olay aralığında azalan net tahıl hızı nedeniyle depolama kaybı için eğrinin tepesi ikili aramayla bulunur. İnşaat ve bonus bitişlerinde aralık ayrılır. Ufukta kalan askerler ödenmiş kuyruk olarak taşınır.

Eğitim süresi 1× taban saniyesi ile ilgili binanın seviye katsayısının çarpımının üçte biridir. Sonuç yukarı yuvarlanır. Ücret siparişte ayrılır. Kaynak sırası odun, tuğla, demir, tahıldır. Demirci seviyesi kaydedilir, güç hesabı temel değerleri kullanır. Formül ve kaynak sınırları [veri raporunda](DATA_VALIDATION_REPORT.md) açıklanır.
