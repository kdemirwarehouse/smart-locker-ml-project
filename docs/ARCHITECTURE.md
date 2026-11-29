# Mimari

Smart Locker üç katmandan oluşur. İş kuralları web'den bağımsızdır; aynı çekirdek terminal demosunda, testlerde, simülatörde ve HTTP API'de kullanılır.

```
┌────────────────────────────────────────────────────────────┐
│  Web arayüzü (smartlocker/web)  ·  CLI (smartlocker.cli)   │
└───────────────┬────────────────────────────┬───────────────┘
                │ HTTP / JSON                │ doğrudan çağrı
┌───────────────▼───────────────┐   ┌────────▼────────────────┐
│ api.py + routes/              │   │ demo.py · simulate.py   │
│ doğrulama, yetki, hata→HTTP   │   │ senaryo ve geçmiş üretimi│
└───────────────┬───────────────┘   └────────┬────────────────┘
                └─────────────┬──────────────┘
                   ┌──────────▼───────────┐
                   │ service.py           │  bırakma, teslim alma, doluluk,
                   │ LockerService        │  geciken paket, kilit, geçmiş
                   └───┬──────────┬───────┘
          ┌────────────▼──┐   ┌───▼────────┐   ┌──────────────┐
          │ allocator.py  │   │ storage.py │   │ notify.py    │
          │ göz seçimi    │   │ SQLite     │   │ SMS arayüzü  │
          └───────────────┘   └────────────┘   └──────────────┘
                   forecast.py ← olay zamanlarını okur (yalnızca okuma)
```

## Modüller

| Modül | Sorumluluk |
|---|---|
| `models.py` | `Size`, `Compartment`, `Parcel`, `Event` ve durum enum'ları |
| `allocator.py` | Boyuta göre en uygun boş gözü seçer; doluysa üst boya geçer |
| `service.py` | Tüm iş kuralları. Her değişiklik tek transaction içinde yapılır |
| `storage.py` | SQLite deposu (thread-safe, iç içe transaction) |
| `notify.py` | `Notifier` arayüzü; demo için bellek içi `OutboxNotifier` |
| `forecast.py` | Yoğun saat tahmini ve geriye dönük test |
| `simulate.py` | Gerçek servis üzerinden zaman ileri sarılarak gerçekçi geçmiş üretir |
| `api.py`, `routes/` | FastAPI uygulaması: kiosk, görevli ve demo uçları |
| `config.py` | `LockerLayout` (göz dağılımı, saklama süresi) ve `Settings` (ortam değişkenleri) |

## Tasarım kararları

**Atama.** Paket kendi boyutundaki en düşük numaralı boş göze gider. O boyut doluysa sırayla bir üst boya (S→M→L) geçilir ve `FALLBACK_ASSIGN` olayı yazılır; büyük paket asla küçük göze verilmez. Servis dışı gözler atamaya girmez.

**Teslim kodu.** 6 haneli, `secrets` ile üretilen, aktif paketler arasında benzersiz kod. Kodlar API'nin görevli listelerinde yer almaz. Demo modu dışında bırakma yanıtında da dönmez; yalnızca alıcıya bildirimle gider. (Bellek içi bildirim kutusu demoya özgüdür ve kod içeren mesajları gösterir; gerçek bir SMS sağlayıcısı takıldığında kutu kullanılmaz.)

**Kaba kuvvet koruması.** Kod, alıcıdan başka bir kimlik istemediği için ekran düzeyinde sınırlandırılır: son 5 dakikada 5 hatalı deneme olursa ekran kilitlenir (HTTP 429 + `Retry-After`). Kilit, `PICKUP_FAILED` olaylarından türetilir; ayrı bir durum tutulmaz, bu yüzden yeniden başlatmada da korunur. Kilitliyken gelen denemeler yeni hata kaydı üretmez, kilidi uzatmaz.

**Atomiklik.** Arama, durum değişikliği ve olay kaydı aynı transaction'dadır. Aynı kodla eşzamanlı iki istekten yalnızca biri başarılı olur (testle doğrulanır). Başarısız deneme kaydı, hata fırlatılmadan önce commit edilir.

**Denetim izi.** Her işlem (`drop_off`, `fallback_assign`, `pickup`, `pickup_failed`, `operator_remove`, `compartment_disabled/enabled`) `events` tablosuna yazılır. Hem işlem geçmişi ekranını hem de tahmini bu tablo besler.

**Saat.** `LockerService.clock` enjekte edilir. Testler `FakeClock`, simülatör `SimClock`, demo ise `OffsetClock` kullanır; böylece "48 saat sonra" senaryoları beklemeden gösterilebilir.

**Tarihler** yerel saatte, saat dilimsiz (naive) saklanır. Tek lokasyonlu kurulum için yeterlidir; çok lokasyonlu sürümde UTC'ye geçilmesi planlanır.

## Bilinçli sınırlar

- Tek dolap, tek SQLite dosyası. Çok lokasyon ve PostgreSQL yol haritasındadır.
- Donanım (kilit rölesi) bu sürümde yoktur; `pick_up` başarılı döndüğünde gözün açılması simüle edilir. Entegrasyon noktası `LockerService.pick_up` ve `drop_off` sonrasıdır.
- Paket bırakma, `LOCKER_COURIER_KEY` verilmezse herkese açıktır (kiosk içi kullanım varsayımı).
