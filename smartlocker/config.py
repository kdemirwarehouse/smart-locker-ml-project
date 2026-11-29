"""Dolap yerleşimi ve çalışma ayarları."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from typing import Optional

from .models import Compartment, Size


@dataclass(frozen=True)
class LockerLayout:
    """Bir dolabın adı, boyuta göre göz sayıları ve paket saklama süresi."""

    name: str = "Yurt A Blok Teslimat Dolabı"
    counts: dict[Size, int] = field(
        default_factory=lambda: {Size.S: 12, Size.M: 8, Size.L: 4}
    )
    hold_hours: int = 48

    def build_compartments(self) -> list[Compartment]:
        """Yerleşimden göz listesi üretir: S01..S12, M01..M08, L01..L04."""
        result: list[Compartment] = []
        for size in Size:
            for n in range(1, self.counts.get(size, 0) + 1):
                result.append(Compartment(id=f"{size.value}{n:02d}", size=size))
        return result

    @property
    def total(self) -> int:
        return sum(self.counts.values())


@dataclass(frozen=True)
class Settings:
    """Ortam değişkenlerinden okunan çalışma ayarları.

    LOCKER_DB            SQLite dosyası (varsayılan: smartlocker.db)
    LOCKER_OPERATOR_KEY  Görevli paneli anahtarı. Demo modunda varsayılan "demo",
                         canlıda verilmezse rastgele üretilir ve açılışta yazdırılır.
    LOCKER_COURIER_KEY   Verilirse paket bırakma bu anahtarı gerektirir.
    LOCKER_DEMO          1 (varsayılan) ise demo uçları ve örnek geçmiş açıktır.
    LOCKER_SEED_DAYS     Demo modunda boş veritabanına üretilecek geçmiş gün sayısı.
    """

    db_path: str = "smartlocker.db"
    operator_key: str = "demo"
    courier_key: Optional[str] = None
    demo: bool = True
    seed_days: int = 21

    @classmethod
    def from_env(cls) -> "Settings":
        demo = os.environ.get("LOCKER_DEMO", "1").lower() not in ("0", "false", "no")
        key = os.environ.get("LOCKER_OPERATOR_KEY") or ("demo" if demo else secrets.token_urlsafe(16))
        return cls(
            db_path=os.environ.get("LOCKER_DB", "smartlocker.db"),
            operator_key=key,
            courier_key=os.environ.get("LOCKER_COURIER_KEY") or None,
            demo=demo,
            seed_days=int(os.environ.get("LOCKER_SEED_DAYS", "21")),
        )
