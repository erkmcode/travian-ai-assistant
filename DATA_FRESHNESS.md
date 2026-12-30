# Veri geçerliliği • v0.8.0

Köy Durumu → Geçerlilik süreleri ile beş pozitif tam sayı girin. Değerler köye özgüdür. Uygulama varsayımları oyun formülü değildir.

| Grup | Varsayılan saniye |
|---|---:|
| Stok | 900 |
| Etkin kuyruk ve hedef | 300 |
| Birlik sayısı | 600 |
| Diğer dinamik değerler | 900 |
| Bina ve sabit bilgiler | 86400 |

Gelecek zamanlı alanlar ve yaş sınırına ulaşan değerler geçersizdir. Kalan süre daha kısa ise önce o süre uygulanır. Kuyruk sonu yeni gözlem gerektirir. Motorların kendi 900 saniyelik kaynak ve bir günlük bina kontrolleri korunur. Kimlik köy seçim anahtarıdır ve gözlem gibi zaman aşımına uğramaz.

Köy Durumu yaşları görünümün yenilendiği an için saniye cinsinden gösterir. Durumu yenile ile güncelleyin. Tarih ve durum alan bazındadır. Eski, eksik veya çelişkili zorunlu değerler için yeniden gözlem gerekir. Seçili dosyada dosya değiştirme zamanını kontrol edin.

Şimdiki stoku tahmin et işlemi her doğrudan gözlemi kendi zamanından taşır. Saatlik net üretimin değişmediği varsayılır. Harcama ve transferler hesaba katılmaz. Sonuç stok gözlemini ve planı değiştirmez.
