# Katkı rehberi

```bash
pip install -e ".[dev]"
python -m pytest            # tüm testler geçmeli
smartlocker serve           # arayüzü elle denemek için
```

- İş kuralları `smartlocker/service.py` içindedir; API ve CLI yalnızca ince birer katmandır. Yeni kural eklerken önce servis testi yazın (`tests/conftest.py` içindeki `FakeClock` zamanı elle ilerletir).
- Her işlem `events` tablosuna olay yazmalıdır; işlem geçmişi ve tahmin bu tabloya dayanır.
- Hata fırlatan bir işlemin kaydı transaction içinde fırlatılırsa geri alınır; kayıt gerekiyorsa hatayı transaction'dan **sonra** fırlatın (bkz. `pick_up`).
- Arayüz bağımlılıksızdır (framework/bundler yok); `smartlocker/web/` altında düz HTML/CSS/JS.
- Commit'leri küçük ve tek amaçlı tutun (`feat:`, `fix:`, `test:`, `docs:`).
- Gerçek müşteri verisi, telefon numarası veya anahtar commit etmeyin.
