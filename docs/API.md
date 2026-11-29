# API

Çalışan sunucuda etkileşimli dokümantasyon: `http://localhost:8000/docs` (OpenAPI).

Yetki: görevli uçları `X-Operator-Key` başlığı ister. Kurye anahtarı (`LOCKER_COURIER_KEY`) tanımlıysa paket bırakma `X-Courier-Key` ister.

## Kiosk (herkese açık)

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/health` | Sürüm ve demo durumu |
| GET | `/api/config` | Dolap adı, boyutlar, saklama süresi |
| GET | `/api/compartments` | Gözler ve durumları (paket bilgisi yok) |
| GET | `/api/occupancy` | Genel ve boyut bazlı doluluk |
| GET | `/api/assignment-preview?size=S` | Hangi göz atanacak, alternatif mi? Kayıt oluşturmaz |
| POST | `/api/drop-offs` | Paketi bırak → göz + teslim kodu |
| POST | `/api/pickups` | Teslim kodu ile paketi al |

### Paket bırakma

```bash
curl -X POST localhost:8000/api/drop-offs -H 'Content-Type: application/json' \
  -d '{"tracking_no":"TRK-1001","size":"S","recipient_name":"Ayşe Yılmaz","recipient_phone":"+905551112233"}'
```

```json
{
  "parcel_id": 41,
  "tracking_no": "TRK-1001",
  "compartment_id": "M01",
  "assignment": {
    "compartment_id": "M01", "compartment_size": "M", "requested_size": "S",
    "fallback": true,
    "reason": "S boyutlu gözler dolu; paket bir üst boy M gözüne (M01) atandı."
  },
  "hold_until": "2026-12-01T12:21:00",
  "notification_sent": true,
  "demo_code": "861465"
}
```

`demo_code` yalnızca `LOCKER_DEMO=1` iken döner.

### Teslim alma

```bash
curl -X POST localhost:8000/api/pickups -H 'Content-Type: application/json' -d '{"code":"861465"}'
```

## Görevli (`X-Operator-Key`)

| Yöntem | Yol | Açıklama |
|---|---|---|
| GET | `/api/operator/parcels?status=stored` | Paket listesi (teslim kodu içermez) |
| GET | `/api/operator/overdue` | Saklama süresi dolanlar |
| POST | `/api/operator/parcels/{id}/remove` | Süresi dolan paketi gözden çıkar |
| POST | `/api/operator/compartments/{id}/disable` · `/enable` | Arızalı gözü servis dışı bırak / geri aç |
| GET | `/api/operator/history?limit=50&type=pickup&parcel_id=1` | İşlem geçmişi |
| GET | `/api/operator/forecast?kind=all&hours=24` | Yoğun saat tahmini ([yöntem](FORECAST.md)) |
| GET | `/api/operator/notifications` | Gönderilen bildirimler (demo kutusu) |

## Demo (`LOCKER_DEMO=1`)

| Yöntem | Yol | Açıklama |
|---|---|---|
| POST | `/api/demo/fill?size=S` | Seçilen boydaki tüm boş gözleri doldurur |
| POST | `/api/demo/seed?days=28` | Dolabı sıfırlar ve simüle geçmiş üretir |
| POST | `/api/demo/advance?hours=49` | Demo saatini ileri alır (geciken paket göstermek için) |
| POST | `/api/demo/reset` | Tüm kayıtları siler |

## Hatalar

Tüm alan hataları `{"error": "<kod>", "message": "<Türkçe açıklama>"}` biçimindedir.

| HTTP | `error` | Durum |
|---|---|---|
| 404 | `invalid_code` | Teslim kodu geçersiz veya paket zaten alınmış |
| 409 | `locker_full` | Uygun boş göz yok |
| 409 | `duplicate_tracking` | Aynı takip numaralı paket zaten dolapta |
| 409 | `invalid_state` | Paket zaten çıkarılmış / dolu göz servis dışı bırakılamaz |
| 422 | `invalid_input` / doğrulama | Eksik veya hatalı alan |
| 429 | `kiosk_locked` | Çok fazla hatalı deneme; `Retry-After` başlığına bakın |
| 401 | – | Görevli veya kurye anahtarı eksik/yanlış |

## Ortam değişkenleri

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `LOCKER_DB` | `smartlocker.db` | SQLite dosyası (`:memory:` geçici) |
| `LOCKER_OPERATOR_KEY` | demoda `demo`; aksi halde rastgele | Görevli anahtarı |
| `LOCKER_COURIER_KEY` | – | Verilirse paket bırakma anahtar ister |
| `LOCKER_DEMO` | `1` | Demo uçları, örnek geçmiş ve `demo_code` |
| `LOCKER_SEED_DAYS` | `21` | Demoda boş veritabanına üretilecek geçmiş günü |
