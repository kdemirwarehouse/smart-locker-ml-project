# Yoğun saat tahmini

Amaç: görevlinin dolabın ne zaman yoğun olacağını önceden görmesi (boşaltma, personel, bakım planı).

## Yöntem

Yeterli geçmiş oluşana kadar tahmin **üretilmez**. Sistem bunu açıkça söyler ve ilerlemeyi gösterir ("3/7 gün").

Geçmiş yeterliyse (en az 7 gün) model, **(haftanın günü, saat)** bazlı mevsimsel bir profil kurar:

```
tahmin(gün, saat) = w · slot_ortalaması(gün, saat) + (1 − w) · saat_ortalaması(saat)
w = min(1, gözlem_sayısı / 4)
```

- `slot_ortalaması`: aynı gün-saat diliminde geçmişte görülen ortalama işlem sayısı.
- `saat_ortalaması`: günden bağımsız aynı saatin ortalaması.
- `w`: bir dilim için az hafta gözlenmişse (ör. 1-2 hafta) tahmin saat ortalamasına doğru çekilir. Bu, küçük veride aşırı uyumu engeller.

Veri, ilk olayın gününden son tamamlanmış saate kadar eksiksiz saatlik seridir; işlem olmayan saatler 0 sayılır.

Tahmin üç tür için alınabilir: `all` (kiosk toplam trafiği), `drop_off`, `pickup`.

## Neden bu model?

- Küçük veri: bir yurt dolabında günde onlarca işlem vardır; derin model veya gradient boosting bu ölçekte fazla uyum yapar.
- Açıklanabilir: görevliye "Pazartesi 12:00 genelde yoğun" demek, kara kutu skorundan daha kullanışlıdır.
- Soğuk başlangıç dostu: az veride bile makul davranır ve veri yetersizse reddeder.

## Doğrulama (geriye dönük test)

Son 7 gün saklanır, model kalan geçmişle eğitilir, saatlik tahminin **MAE**'si ölçülür ve tüm geçmişin düz ortalamasını tahmin eden baz çizgiyle karşılaştırılır. Sonuç API'de (`backtest`) ve görevli panelinde gösterilir.

Simüle edilmiş 28 günlük veride tipik sonuç (tohum 42): MAE ≈ 0.8-0.9 işlem/saat, baz çizgi ≈ 1.3-1.4; yani yaklaşık %35-40 iyileşme. **Bu veri simülasyondur**; gerçek kullanımda sonuçlar yerel davranışa göre değişir ve panel, gerçek verideki başarıyı aynı yöntemle ölçer.

## Sınırlar ve sonraki adımlar

- Tatil, sınav haftası, kampanya dönemleri (ör. indirim günleri) gibi dışsal etkenler modelde yok; bu bilgiler özellik olarak eklenebilir.
- Trend yok: kullanım zamanla artıyorsa profil geriden gelir. Yakın haftalara daha çok ağırlık veren üstel ağırlıklandırma planlanıyor.
- Yeterli gerçek veri biriktiğinde `LightGBM`/Poisson regresyonu aynı geriye dönük testle karşılaştırılacak; yalnızca baz çizgiyi ve bu modeli anlamlı biçimde geçerse kullanılacak.

## Kullanım

```bash
smartlocker seed --days 28          # simüle geçmiş üret ve tahmini yazdır
curl -H "X-Operator-Key: demo" "http://localhost:8000/api/operator/forecast?kind=all&hours=24"
```
