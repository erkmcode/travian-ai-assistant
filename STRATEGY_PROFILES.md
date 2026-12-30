# Birleşik strateji profilleri • v0.7.0

Request her köyde ayrı hedef, profil, tarz, kaynak ve bakım kısıtlarıyla Army üzerinden değerlendirilir. Sıralama önce hedefe erişimi, sonra ufuk sonundaki tahıl dengesini, adet hedefinde gerçekleşen miktarı ve profil puanını gözetir. Eşitlikte hedef ilerlemesi, düşük maliyet ve erken erişim tercih edilir.

| Profil | Öncelik |
|---|---|
| ECONOMY | Ağırlıklı net üretim |
| OFFENSIVE | [Saldırı tarzı](OFFENSIVE_STRATEGIES.md) |
| DEFENSIVE | [Savunma tarzı](DEFENSIVE_STRATEGIES.md) |
| HYBRID | Saldırı, ağırlıklı savunma ve kalan toplam stok için kullanıcı ağırlıklı toplamı |
| FAST_EXPANSION | Ufuk sonu kültür puanı |
| CAPITAL_DEVELOPMENT | Yalnız başkentte net tahıl |
| FARMING | Varsayımsal gelir ile taşımanın küçüğü / (1 + gidiş dönüş saniyesi) |
| ALLIANCE_SUPPORT | Seyahat süresine göre savunma |

Hibrit puan ham birimleri toplar. Stok etkisini azaltmak için ekonomi ağırlığını düşürün. FARMING yalnız adet veya taşıma hedefini kabul eder. Varsayımsal gelir gerçek stoğa eklenmez. Harita taraması veya saldırı yoktur. Tüm profiller kaynak rezervi, araştırma, köy ve tahıl kontrollerinden geçer.
