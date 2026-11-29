# Changelog

## 0.1.0

İlk ürünleşmiş sürüm: datathon çalışması `datathon/` altına taşındı, üzerine çalışan bir teslimat dolabı yönetim sistemi inşa edildi.

### Eklenenler
- Boyuta göre (S/M/L) otomatik göz ataması ve dolu boyda bir üst boya **alternatif atama**
- Bırakma, teslim alma, doluluk özeti, geciken paketler, servis dışı göz, işlem geçmişi (denetim izi)
- 6 haneli teslim kodu; hatalı denemelerde ekran kilidi (429 + `Retry-After`)
- Takılabilir bildirim arayüzü ve demo bildirim kutusu
- SQLite depo, transaction ve eşzamanlı teslim koruması
- Yoğun saat tahmini (gün-saat profili, shrinkage) ve geriye dönük test
- Gerçekçi geçmiş simülatörü
- FastAPI uygulaması, görevli/kurye anahtarı, demo uçları
- Bağımlılıksız web arayüzü (kurye, alıcı, görevli)
- CLI: `smartlocker serve | demo | seed`
- Dockerfile, docker-compose, GitHub Actions CI (Python 3.10-3.12)
- 74 test; mimari, API, tahmin ve ürün dokümanları
