# 📊 Datathon: Smart Locker Pickup Delay Prediction

> Ana projenin ([`../README.md`](../README.md)) ML araştırma bölümü. **Datathon hazırlık projesi** — Akıllı dolap sistemlerinde paket teslim gecikmesini tahmin eden binary classification çözümü.

---

## 🎯 Problem Tanımı

Bir paketin teslimattan sonraki **24 saat içinde alınıp alınmayacağını** tahmin et.

| Detay | Değer |
|-------|-------|
| Görev Türü | Binary Classification (0 / 1) |
| Metrik | **F1 Score** |
| Eğitim Seti | 900 örnek, 21 özellik |
| Test Seti | 300 örnek |

---

## 🚀 Sonuçlar

| Model | F1 Score |
|-------|----------|
| Random Forest (baseline) | 0.702 |
| Random Forest (tuned) | 0.754 |
| Logistic Regression | 0.692 |
| **Ensemble (RF + LR + XGBoost)** | **~0.754** |

---

## 🗂️ Proje Yapısı

```
datathon/
├── 📓 smart-locker-pickup-delay-prediction.ipynb   # Ana notebook
├── 📊 train.csv                                    # Eğitim verisi
├── 📊 test.csv                                     # Test verisi
└── 📤 submission.csv                               # Tahmin sonuçları
```

---

## 🔧 Kullanılan Teknikler

### 📐 Feature Engineering
- `is_weekend` — hafta sonu teslimatı mı?
- `is_night` — gece saatinde mi? (20:00–06:00)
- `rush_hour` — dolap yoğunluğu yüksek + kuyruk uzun mu?
- `risky_customer` — geçmişte kaçırma var mı veya iade oranı yüksek mi?
- `active_user` — son 7 günde uygulama açma oranı 0.5+ mi?

### 🤖 Modeller
- **Random Forest** — `n_estimators=200`, `max_depth=10`
- **Logistic Regression** — `max_iter=1000`
- **XGBoost** — `n_estimators=300`, `learning_rate=0.05`, `max_depth=5`
- **Ensemble** — ağırlıklı olasılık ortalaması + threshold optimizasyonu (0.45)

### 🧹 Preprocessing
- Sayısal sütunlar → median imputation
- Kategorik sütunlar → mode imputation
- Encoding → LabelEncoder

---

## ⚙️ Kurulum & Çalıştırma

```bash
pip install pandas numpy scikit-learn xgboost
jupyter notebook smart-locker-pickup-delay-prediction.ipynb
```

> 💡 Notebook, `train.csv` ve `test.csv` dosyalarının aynı dizinde bulunduğunu varsayar.

---

## 📊 Özellikler

| Özellik | Tür | Açıklama |
|---------|-----|----------|
| `locker_zone` | Kategorik | Dolap bölgesi (A1, B2, ...) |
| `delivery_hour` | Sayısal | Teslimat saati (0-23) |
| `day_of_week` | Kategorik | Haftanın günü |
| `weather_condition` | Kategorik | Hava durumu |
| `locker_temp_c` | Sayısal | Dolap sıcaklığı |
| `item_size` | Kategorik | Paket boyutu (S/M/L) |
| `courier_experience_months` | Sayısal | Kurye deneyimi |
| `queue_length` | Sayısal | Kuyruk uzunluğu |
| `app_open_rate_7d` | Sayısal | 7 günlük uygulama açma oranı |
| `prior_missed_pickups` | Sayısal | Geçmiş kaçırılan teslimler |
| `customer_segment` | Kategorik | Müşteri segmenti |
| `package_value_try` | Sayısal | Paket değeri (TL) |
| `pickup_delay_risk` | **Hedef** | 1 = gecikme riski var |

---

## 👤 Yazar

**Kadir** — [demirabdulkadir04@gmail.com](mailto:demirabdulkadir04@gmail.com)

---

⭐ Beğendiysen yıldız atmayı unutma!
