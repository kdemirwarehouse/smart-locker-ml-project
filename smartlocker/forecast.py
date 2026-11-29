"""Yoğun saat tahmini.

Yaklaşım: (haftanın günü, saat) bazlı mevsimsel profil. Her slotun ortalaması,
gözlem sayısı az olduğunda saat-ortalamasına doğru çekilir (shrinkage). Model
açıklanabilir, hızlı ve küçük veride kararlıdır. Yeterli geçmiş yoksa tahmin
üretmeyi reddeder.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Iterable, Optional

import numpy as np
import pandas as pd

MIN_HISTORY_DAYS = 7
FULL_TRUST_OBSERVATIONS = 4  # bir slot için bu kadar hafta gözlem varsa tam güven


@dataclass(frozen=True)
class ForecastPoint:
    ts: datetime
    expected: float


def hourly_series(timestamps: Iterable[datetime], until: datetime) -> pd.Series:
    """İlk olayın gününün 00:00'ından `until` öncesindeki son tamamlanmış saate kadar,
    boş saatler 0 olacak şekilde saatlik olay sayısı."""
    idx = pd.DatetimeIndex(list(timestamps))
    if len(idx) == 0:
        return pd.Series(dtype=float)
    start = idx.min().normalize()
    end = pd.Timestamp(until).floor("h") - pd.Timedelta(hours=1)
    if end < start:
        return pd.Series(dtype=float)
    counts = idx.floor("h").value_counts()
    full = pd.date_range(start, end, freq="h")
    return counts.reindex(full, fill_value=0).astype(float).sort_index()


class PeakForecaster:
    def __init__(self, full_trust: int = FULL_TRUST_OBSERVATIONS) -> None:
        self.full_trust = full_trust
        self._slot: dict[tuple[int, int], tuple[float, int]] = {}
        self._hourly: Optional[dict[int, float]] = None
        self.history_days = 0

    def fit(self, series: pd.Series) -> "PeakForecaster":
        self.history_days = len(series) // 24
        if series.empty:
            self._slot, self._hourly = {}, None
            return self
        df = series.to_frame("n")
        df["dow"] = df.index.day_of_week
        df["hour"] = df.index.hour
        grouped = df.groupby(["dow", "hour"])["n"].agg(["mean", "count"])
        self._slot = {
            (int(d), int(h)): (float(r["mean"]), int(r["count"]))
            for (d, h), r in grouped.iterrows()
        }
        self._hourly = df.groupby("hour")["n"].mean().to_dict()
        return self

    def predict_hour(self, ts: datetime) -> float:
        if self._hourly is None:
            return 0.0
        ts = pd.Timestamp(ts)
        base = float(self._hourly.get(ts.hour, 0.0))
        slot = self._slot.get((ts.day_of_week, ts.hour))
        if slot is None:
            return base
        mean, count = slot
        w = min(1.0, count / self.full_trust)
        return w * mean + (1 - w) * base

    def predict(self, start: datetime, hours: int = 24) -> list["ForecastPoint"]:
        first = pd.Timestamp(start).floor("h")
        return [
            ForecastPoint(
                (first + pd.Timedelta(hours=i)).to_pydatetime(),
                round(self.predict_hour(first + pd.Timedelta(hours=i)), 3),
            )
            for i in range(hours)
        ]

@dataclass(frozen=True)
class Forecast:
    ready: bool
    history_days: int
    min_days: int
    message: str
    points: list[ForecastPoint] = field(default_factory=list)
    peak_hours: list[ForecastPoint] = field(default_factory=list)


def forecast_busy_hours(
    timestamps: Iterable[datetime],
    now: datetime,
    hours: int = 24,
    top_n: int = 3,
    min_days: int = MIN_HISTORY_DAYS,
) -> Forecast:
    """Önümüzdeki `hours` saat için beklenen yoğunluk ve en yoğun `top_n` saat."""
    series = hourly_series(timestamps, now)
    history_days = len(series) // 24
    if history_days < min_days:
        return Forecast(
            ready=False,
            history_days=history_days,
            min_days=min_days,
            message=(
                f"Yoğun saat tahmini için en az {min_days} günlük işlem geçmişi gerekir "
                f"(şu an {history_days} gün)."
            ),
        )
    model = PeakForecaster().fit(series)
    start = pd.Timestamp(now).ceil("h").to_pydatetime()
    points = model.predict(start, hours)
    peaks = sorted(points, key=lambda p: p.expected, reverse=True)[:top_n]
    return Forecast(
        ready=True,
        history_days=history_days,
        min_days=min_days,
        message=f"{history_days} günlük geçmişe dayalı tahmin.",
        points=points,
        peak_hours=sorted(peaks, key=lambda p: p.ts),
    )


@dataclass(frozen=True)
class BacktestResult:
    holdout_hours: int
    mae_model: float
    mae_baseline: float

    @property
    def improvement(self) -> float:
        """Modelin baz çizgiye göre MAE iyileşmesi (0.25 = %25 daha az hata)."""
        if self.mae_baseline == 0:
            return 0.0
        return round(1 - self.mae_model / self.mae_baseline, 4)


def backtest(
    timestamps: Iterable[datetime],
    until: datetime,
    holdout_days: int = 7,
    min_days: int = MIN_HISTORY_DAYS,
) -> Optional[BacktestResult]:
    """Son `holdout_days` günü saklayıp modeli kalan geçmişle eğitir ve MAE ölçer.

    Baz çizgi: tüm geçmişin saatlik ortalaması. Yeterli veri yoksa None döner.
    """
    series = hourly_series(timestamps, until)
    holdout = holdout_days * 24
    if len(series) < holdout + min_days * 24:
        return None
    train, test = series.iloc[:-holdout], series.iloc[-holdout:]
    model = PeakForecaster().fit(train)
    preds = np.array([model.predict_hour(ts) for ts in test.index])
    mae_model = float(np.abs(preds - test.to_numpy()).mean())
    mae_baseline = float(np.abs(train.mean() - test.to_numpy()).mean())
    return BacktestResult(holdout, round(mae_model, 4), round(mae_baseline, 4))
