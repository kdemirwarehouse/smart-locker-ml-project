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


class ParcelStatus(str, Enum):
    STORED = "stored"  # dolapta, alıcıyı bekliyor
    PICKED_UP = "picked_up"  # alıcı teslim aldı
    REMOVED = "removed"  # süresi dolduğu için görevli çıkardı


@dataclass
class Parcel:
    """Dolaba bırakılan paket."""

    tracking_no: str
    recipient_name: str
    size: Size
    compartment_id: str
    pickup_code: str
    dropped_at: datetime
    hold_until: datetime
    recipient_phone: Optional[str] = None
    status: ParcelStatus = ParcelStatus.STORED
    picked_up_at: Optional[datetime] = None
    id: Optional[int] = None


class EventType(str, Enum):
    DROP_OFF = "drop_off"
    FALLBACK_ASSIGN = "fallback_assign"  # önerilen göz doluydu, alternatif atandı
    PICKUP = "pickup"
    PICKUP_FAILED = "pickup_failed"
    OPERATOR_REMOVE = "operator_remove"
    COMPARTMENT_DISABLED = "compartment_disabled"
    COMPARTMENT_ENABLED = "compartment_enabled"


@dataclass
class Event:
    """İşlem geçmişindeki tek kayıt (denetim izi)."""

    ts: datetime
    type: EventType
    detail: str = ""
    parcel_id: Optional[int] = None
    compartment_id: Optional[str] = None
    id: Optional[int] = None
