"""Gerçekçi işlem geçmişi üreten simülatör.

Gerçek `LockerService` üzerinden çalışır; zaman, `SimClock` ile ileri sarılır.
Böylece üretilen geçmiş, canlı sistemle birebir aynı kurallara (atama, fallback,
kodlar, olaylar) tabidir ve tahmin modelini beslemek için kullanılabilir.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np

from .errors import LockerFullError
from .models import ParcelStatus, Size
from .service import LockerService

# Kurye bırakma yoğunluğu: gün içi saat ağırlıkları (öğlen ve akşamüstü tepe)
DROP_WEIGHTS = {
    8: 0.4, 9: 1.0, 10: 1.5, 11: 2.0, 12: 2.4, 13: 1.8, 14: 1.5,
    15: 1.8, 16: 2.2, 17: 1.6, 18: 0.9, 19: 0.4,
}
DAY_FACTORS = [1.0, 1.0, 1.0, 1.0, 1.0, 0.6, 0.3]  # Pzt..Paz
SIZE_MIX = {Size.S: 0.5, Size.M: 0.35, Size.L: 0.15}
FIRST_NAMES = ["Ayşe", "Mehmet", "Elif", "Can", "Zeynep", "Burak", "Deniz", "Selin", "Emre", "Merve"]
LAST_NAMES = ["Yılmaz", "Kaya", "Demir", "Çelik", "Şahin", "Aydın", "Öztürk", "Arslan", "Koç", "Polat"]


class SimClock:
    """Elle ilerletilen saat (`LockerService.clock` olarak kullanılır)."""

    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


@dataclass
class SimulationStats:
    days: int
    dropped: int = 0
    picked_up: int = 0
    removed: int = 0
    rejected_full: int = 0
    fallbacks: int = 0


def _pickup_time(dropped_at: datetime, rng: np.random.Generator) -> datetime:
    """Alıcının paketi ne zaman alacağı: çoğu kişi akşam (18-22), diğerleri gecikmeli."""
    if rng.random() < 0.55:
        candidate = dropped_at.replace(hour=18, minute=0, second=0) + timedelta(
            minutes=int(rng.integers(0, 4 * 60))
        )
        if candidate < dropped_at + timedelta(minutes=30):
            candidate += timedelta(days=1)
        return candidate
    delay_hours = float(rng.lognormal(mean=np.log(9), sigma=0.9))
    return dropped_at + timedelta(hours=delay_hours)


def _size_for(rng: np.random.Generator) -> Size:
    sizes = list(SIZE_MIX)
    return sizes[int(rng.choice(len(sizes), p=list(SIZE_MIX.values())))]
