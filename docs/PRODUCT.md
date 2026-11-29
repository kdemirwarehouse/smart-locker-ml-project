# Ürün notları

Bu belge projenin hangi problemi çözdüğünü, kime hitap ettiğini ve "pazara hazır" olmak için nelerin eksik olduğunu dürüstçe anlatır. Rakamlar iddia değil, **pilotta ölçülecek hipotezlerdir**.

## Problem

Yurt, ofis, site ve kampüslerde kargo genellikle danışmada ya da kapıda birikir.

- Görevli her paket için elle kayıt tutar, alıcıyı arar, teslim eder; mesai dışında teslim yoktur.
- Kimin neyi ne zaman aldığı kâğıt/Excel'de kalır; kayıp ve itiraz durumunda iz yoktur.
- Doluluk görünmez: dolap dolduğunda kurye paketi geri götürür veya kapıya bırakır.
- Alınmayan paketler sessizce birikir.

## Çözüm

Kuryenin bıraktığı paketi boyutuna göre otomatik göze atayan, alıcıya kodla teslim ettiren ve görevliye canlı durum veren bir yönetim katmanı.

| Rol | Ne yapar | Ne kazanır |
|---|---|---|
| Kurye | Boyutu seçer, sistem gözü atar | Saniyeler süren bırakma, dolu boyda alternatif göz |
| Alıcı | SMS'teki kodu girer | 7/24 teslim, görevli beklemez |
| Görevli | Panelden doluluğu ve geçmişi izler | Canlı doluluk, geciken paket listesi, denetim izi, yoğun saat tahmini |

## Hedef kitle (öncelik sırasıyla)

1. **Yurtlar** — yüksek paket hacmi, öğrenci başına çok sayıda küçük paket, görevli mesaisi sınırlı.
2. **Ofis binaları / ortak çalışma alanları** — kurumsal siparişler, kat görevlisi yok.
3. **Siteler ve kampüsler** — mevcut danışma masası yükünü azaltmak.

## Farklılaşma

- **Donanımdan bağımsız yönetim katmanı.** Kilit rölesi/IoT arayüzü soyutlanabilir; aynı yazılım farklı dolap donanımlarıyla çalışabilir. (Bu sürümde donanım simüle edilir.)
- **Alternatif atama.** Önerilen boy dolduğunda paket reddedilmez, uygun bir üst boy göze yönlendirilir ve nedeni kaydedilir.
- **Denetlenebilirlik.** Her bırakma, alma, hatalı deneme ve görevli müdahalesi zaman damgalı olay olarak saklanır.
- **Veriden planlama.** Yeterli geçmiş oluşunca yoğun saat tahmini; yetersizse tahmin üretmeyi reddeder.
- **Kolay kurulum.** Tek komut (`docker compose up`), SQLite, bağımlılıklar hafif.

## Pazara hazırlık: dürüst durum

| Alan | Durum |
|---|---|
| Çekirdek akış (bırak → ata → teslim al → geçmiş) | ✅ Var, testli |
| Alternatif atama, servis dışı göz, geciken paket | ✅ Var |
| Hatalı kod kilidi, görevli/kurye anahtarı | ✅ Var (anahtar tabanlı; kullanıcı hesabı yok) |
| Yoğun saat tahmini + geriye dönük test | ✅ Var (gerçek veriyle doğrulanmadı) |
| Gerçek SMS/WhatsApp | ❌ Arayüz hazır (`Notifier`), sağlayıcı yok |
| Donanım (kilit rölesi) | ❌ Simüle |
| Kullanıcı hesapları, roller, oturum | ❌ |
| Çok lokasyon / çok kiracı, PostgreSQL | ❌ |
| KVKK: aydınlatma, saklama/silme politikası | ❌ Kişisel veri (ad, telefon) tutuluyor; canlı kullanımdan önce şart |
| QR ile teslim, kurye entegrasyonu | ❌ |

## Yol haritası

**Yakın (v0.2)** — gerçek SMS sağlayıcı adaptörü, kişisel veri saklama/silme süresi, kullanıcı hesapları ve roller, yedekleme.

**Orta (v0.3)** — donanım adaptörü (MQTT/röle), QR ile teslim, hatırlatma bildirimi (süre dolmadan), çok lokasyon, PostgreSQL.

**Uzun (v1.0)** — kurye/kargo firması entegrasyonu (takip no ile ön kayıt), SaaS çok kiracılı yapı, tahminin gerçek veriyle yeniden değerlendirilmesi.

## Pilot planı

Tek bir yurt bloğu veya ofis katında 4-6 hafta. Başarı ölçütleri baştan yazılır, sonunda ölçülür:

| Ölçüt | Nasıl ölçülür |
|---|---|
| Görevlinin paket başına harcadığı süre | Önce/sonra zaman ölçümü |
| Dolu olduğu için reddedilen paket sayısı | `locker_full` hataları |
| Alternatif atama oranı | `fallback_assign` olayları / bırakmalar |
| Ortalama alma süresi ve geciken paket oranı | `dropped_at` → `picked_up_at`, `overdue` |
| Hatalı kod denemesi | `pickup_failed` olayları |
| Tahmin kalitesi | Panelin geriye dönük test MAE'si, baz çizgiye göre |

## Fiyatlandırma varsayımları (doğrulanacak)

Bunlar pilot öncesi hipotezdir: (a) dolap başına aylık abonelik, (b) kurulum/entegrasyon ücreti, (c) çok lokasyonlu kurumlar için paket başına veya lokasyon başına planlar. Pilot verisi, hangi birimin değer ürettiğini gösterecektir.
