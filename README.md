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
