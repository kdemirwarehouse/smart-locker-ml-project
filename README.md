<div align="center">

# 📦 Smart Locker

**Yurt ve ofisler için teslimat dolabı yönetimi.**
Paketi boyutuna göre otomatik göze atar, alıcıya kodla teslim ettirir, görevliye canlı doluluk, işlem geçmişi ve yoğun saat tahmini gösterir.

[![CI](https://github.com/kdemirwarehouse/smart-locker-ml-project/actions/workflows/ci.yml/badge.svg)](https://github.com/kdemirwarehouse/smart-locker-ml-project/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-Apache%202.0-green)

<img src="docs/img/operator.png" alt="Görevli paneli: dolap durumu ve yoğun saat tahmini" width="560">

</div>

*English: a delivery-locker management system for dormitories and offices — automatic compartment assignment by parcel size with fallback to a larger size, pickup-code kiosk, operator dashboard with audit trail, and busy-hour forecasting. Runs with one command; includes a full simulator.*

---

## Neden?

Yurt ve ofislerde kargo genellikle danışmada birikir: görevli elle kayıt tutar, alıcıyı arar, mesai dışında teslim yapılamaz, dolap dolunca paket geri döner ve alınmayan paketler fark edilmez.

| Kim | Ne yapar | Ne kazanır |
|---|---|---|
| **Kurye** | Boyutu seçer, sistem gözü atar | Hızlı bırakma; boy doluysa alternatif göz |
| **Alıcı** | SMS'teki 6 haneli kodu girer | 7/24 teslim alma |
| **Görevli** | Panelden izler | Canlı doluluk, geciken paketler, denetim izi, yoğun saat tahmini |

Hedef: **yurtlar**, **ofis binaları**, siteler ve kampüsler. Ayrıntı: [docs/PRODUCT.md](docs/PRODUCT.md).

## Hızlı başlangıç

```bash
git clone https://github.com/kdemirwarehouse/smart-locker-ml-project.git
cd smart-locker-ml-project
pip install -e .
smartlocker serve            # http://127.0.0.1:8000
```

Açılışta 21 günlük örnek geçmiş üretilir. Görevli anahtarı demo modunda `demo`.

Docker ile:

```bash
docker compose up --build    # http://localhost:8000
```

Sadece terminalde görmek isterseniz: `smartlocker demo`.

## Demo senaryosu (2 dakika)

Web arayüzünde (`http://127.0.0.1:8000`):

1. **Kurye** sekmesi → bir S paket bırakın. Göz atanır, alıcıya SMS gider (demo kodu ekranda).
2. **Alıcı ekranı** → "Alıcı ekranına geç" ile kodu girin → göz açılır. Doluluk ve işlem geçmişi anında güncellenir.
3. Sayfanın altındaki **"S gözleri doldur"** → tekrar S paket bırakın. Önerilen göz doludur; sistem **alternatif göz** atar ve nedenini gösterir.
4. **Görevli paneli** → ızgara, işlem geçmişi ve **yoğun saat tahmini**. "Saati 49 saat ileri al" ile süresi dolan paketleri görün ve gözden çıkarın.

| Kurye · alternatif atama | Alıcı ekranı |
|---|---|
| <img src="docs/img/courier-fallback.png" width="380" alt="S gözler dolu, M01 öneriliyor"> | <img src="docs/img/recipient.png" width="380" alt="Alıcı kod ekranı"> |

Aynı senaryo terminalde (`smartlocker demo`):

```text
== 2. S gözleri dolar; yeni S paket için önerilen göz kalmaz ==
Doluluk %50 (12/24) | S: 12/12, M: 0/8, L: 0/4
Önizleme: S yerine M01 önerilecek -> S boyutlu gözler dolu; paket bir üst boy M gözüne (M01) atandı.
Atanan göz: M01 (alternatif: True)

== 3. Alıcı ekranında teslim alma ==
Yanlış kod: Teslim kodu geçersiz veya paket zaten alınmış.
Kod doğru: S01 açıldı, paket teslim edildi.
Doluluk %50 (12/24) | S: 11/12, M: 1/8, L: 0/4
```

## Özellikler

**Atama ve teslim**
- Boyuta göre en uygun boş göz (S/M/L); doluysa bir üst boya **alternatif atama** (büyük paket asla küçük göze verilmez)
- Benzersiz 6 haneli teslim kodu, alıcıya bildirim (SMS arayüzü takılabilir)
- Atama önizlemesi: bırakmadan önce hangi göz verilecek görünür
- Aynı takip numaralı paketin ikinci kez kabulü engellenir

**Güvenlik**
- 5 dakikada 5 hatalı kod → alıcı ekranı geçici kilitlenir (HTTP 429 + `Retry-After`)
- Görevli uçları `X-Operator-Key` ile korunur; teslim kodları görevli listelerinde görünmez
- Aynı kodla eşzamanlı iki teslim denemesinden yalnızca biri başarılı olur (atomik işlem, testli)

**Görevli paneli**
- Canlı doluluk (genel ve boyut bazlı), göz ızgarası, paket ayrıntısı
- Saklama süresi (48 sa) dolan paketler ve tek tıkla gözden çıkarma
- Arızalı gözü servis dışı bırakma / geri açma
- Filtrelenebilir, zaman damgalı işlem geçmişi (denetim izi)
- **Yoğun saat tahmini**

## Makine öğrenmesi: yoğun saat tahmini

Yeterli geçmiş oluşunca (en az 7 gün) panel, önümüzdeki 24 saat için beklenen kiosk yoğunluğunu ve en yoğun 3 saati gösterir. Yetersiz geçmişte **tahmin uydurmaz**; ilerlemeyi gösterir ("3/7 gün").

- **Model:** (gün, saat) mevsimsel profil; az gözlenen dilimler saat ortalamasına doğru çekilir (shrinkage). Küçük veride kararlı ve açıklanabilir.
- **Doğrulama:** son 7 gün saklanıp MAE ölçülür ve düz ortalama baz çizgisiyle karşılaştırılır; sonuç panelde görünür.
- **Simülasyonda sonuç:** 28 günlük simüle veride yaklaşık %35-40 daha düşük hata. Bu bir simülasyondur; gerçek veriyle sonuçlar değişir ve panel aynı testi gerçek veride yapar.

```bash
smartlocker seed --days 28     # simüle geçmiş üret, tahmin ve geriye dönük test sonucunu yazdır
```

Yöntem ve sınırlar: [docs/FORECAST.md](docs/FORECAST.md).

## Mimari

İş kuralları web'den bağımsızdır; aynı çekirdek CLI, simülatör, testler ve HTTP API tarafından kullanılır.

```
Web arayüzü / CLI  →  FastAPI (routes)  →  LockerService  →  allocator · SQLite store · notifier
                                                    ↑
                                     forecast.py (olay geçmişini okur)
```

```
smartlocker/
├── models.py · errors.py · config.py     alan modeli, hatalar, ayarlar
├── allocator.py                          boyuta göre göz seçimi + alternatif atama
├── service.py                            iş kuralları (bırakma, alma, doluluk, geciken, kilit)
├── storage.py                            SQLite (thread-safe, transaction)
├── notify.py                             bildirim arayüzü (SMS/WhatsApp takılabilir)
├── forecast.py · simulate.py             yoğun saat tahmini · gerçekçi geçmiş simülatörü
├── api.py · routes/ · schemas.py         FastAPI uygulaması
├── web/                                  bağımlılıksız arayüz (HTML/CSS/JS)
└── cli.py · demo.py                      smartlocker serve | demo | seed
tests/                                    74 test (servis, API, tahmin, simülatör, eşzamanlılık)
docs/                                     mimari, API, tahmin, ürün notları
datathon/                                 ilk ML çalışması (notebook + veri)
```

Ayrıntı: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · [docs/API.md](docs/API.md)

## API örneği

```bash
curl -X POST localhost:8000/api/drop-offs -H 'Content-Type: application/json' \
  -d '{"tracking_no":"TRK-1001","size":"S","recipient_name":"Ayşe Yılmaz"}'

curl -X POST localhost:8000/api/pickups -H 'Content-Type: application/json' -d '{"code":"861465"}'

curl -H 'X-Operator-Key: demo' 'localhost:8000/api/operator/forecast?kind=all&hours=24'
```

Etkileşimli dokümantasyon: `http://localhost:8000/docs`.

## Yapılandırma

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `LOCKER_DB` | `smartlocker.db` | SQLite dosyası |
| `LOCKER_OPERATOR_KEY` | demoda `demo` | Görevli anahtarı (demo dışında verilmezse rastgele üretilip yazdırılır) |
| `LOCKER_COURIER_KEY` | – | Verilirse paket bırakma `X-Courier-Key` ister |
| `LOCKER_DEMO` | `1` | Demo uçları, örnek geçmiş. **Canlıda `0` yapın** |
| `LOCKER_SEED_DAYS` | `21` | Demoda üretilecek geçmiş günü |

## Test

```bash
pip install -e ".[dev]"
python -m pytest
```

## Durum ve yol haritası

Bu bir **çalışan MVP/pilot adayıdır**; donanım ve gerçek SMS henüz bağlı değildir.

| Alan | Durum |
|---|---|
| Çekirdek akış, alternatif atama, geciken paket, denetim izi | ✅ |
| Hatalı kod kilidi, görevli/kurye anahtarı | ✅ |
| Yoğun saat tahmini + geriye dönük test | ✅ (simülasyonda doğrulandı) |
| Gerçek SMS/WhatsApp sağlayıcı | ⏳ arayüz hazır |
| Donanım (kilit rölesi/MQTT) | ⏳ simüle |
| Kullanıcı hesapları ve roller, KVKK saklama/silme politikası | ⏳ canlı kullanımdan önce şart |
| QR ile teslim, çok lokasyon, PostgreSQL | ⏳ |

Tam liste ve pilot planı: [docs/PRODUCT.md](docs/PRODUCT.md).

## Datathon çalışması

Projenin çıkış noktası, paketin 24 saat içinde alınıp alınmayacağını tahmin eden bir datathon çalışmasıdır (RF / LR / XGBoost topluluğu, F1 ≈ 0.75). Notebook ve veri [`datathon/`](datathon/) klasöründedir. Sıradaki adım, bu "alınmama riski" modelini gerçek işlem geçmişiyle eğitip görevliye *hangi paketin gecikeceğini* önceden göstermektir.

## Lisans ve yazar

Apache-2.0 — bkz. [LICENSE](LICENSE). **Kadir** · demirabdulkadir04@gmail.com
