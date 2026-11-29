"""Alan modelleri: boyutlar, gözler (compartment), paketler ve olaylar."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class Size(str, Enum):
    """Paket ve göz boyutu. Sıralama küçükten büyüğe: S < M < L."""

    S = "S"
    M = "M"
    L = "L"

    @property
    def rank(self) -> int:
        return ("S", "M", "L").index(self.value)

    def fitting_sizes(self) -> list["Size"]:
        """Bu boyuttaki bir paketin sığabileceği göz boyutları (küçükten büyüğe)."""
        return [s for s in Size if s.rank >= self.rank]


class CompartmentStatus(str, Enum):
    FREE = "free"
    OCCUPIED = "occupied"
    OUT_OF_SERVICE = "out_of_service"


@dataclass
class Compartment:
    """Dolaptaki tek bir göz. `id` boyut öneki + sıra numarasıdır (ör. M03)."""

    id: str
    size: Size
    status: CompartmentStatus = CompartmentStatus.FREE
    parcel_id: Optional[int] = None

    @property
    def is_free(self) -> bool:
        return self.status is CompartmentStatus.FREE
