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
        self._slot: Optional[pd.DataFrame] = None
        self._hourly: Optional[pd.Series] = None
        self.history_days = 0

    def fit(self, series: pd.Series) -> "PeakForecaster":
        self.history_days = len(series) // 24
        if series.empty:
            self._slot = self._hourly = None
            return self
        df = series.to_frame("n")
        df["dow"] = df.index.dayofweek
        df["hour"] = df.index.hour
        self._slot = df.groupby(["dow", "hour"])["n"].agg(["mean", "count"])
        self._hourly = df.groupby("hour")["n"].mean()
        return self

    def predict_hour(self, ts: datetime) -> float:
        if self._hourly is None:
            return 0.0
        ts = pd.Timestamp(ts)
        base = float(self._hourly.get(ts.hour, 0.0))
        key = (ts.dayofweek, ts.hour)
        if self._slot is not None and key in self._slot.index:
            mean, count = self._slot.loc[key]
            w = min(1.0, float(count) / self.full_trust)
            return w * float(mean) + (1 - w) * base
        return base

    def predict(self, start: datetime, hours: int = 24) -> list["ForecastPoint"]:
        first = pd.Timestamp(start).floor("h")
        return [
            ForecastPoint(
                (first + pd.Timedelta(hours=i)).to_pydatetime(),
                round(self.predict_hour(first + pd.Timedelta(hours=i)), 3),
            )
            for i in range(hours)
        ]
