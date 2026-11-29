"""İş kuralları: bırakma, teslim alma, doluluk, geciken paketler, geçmiş."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable, Optional

from .allocator import Assignment, allocate
from .codes import generate_code
from .config import LockerLayout
from .errors import (
    DuplicateTrackingError,
    InvalidPickupCodeError,
    InvalidStateError,
    KioskLockedError,
    NotFoundError,
)
from .models import (
    Compartment,
    CompartmentStatus,
    Event,
    EventType,
    Parcel,
    ParcelStatus,
    Size,
)
from .notify import Notification, Notifier, dropoff_message
from .storage import Store

MAX_FAILED_ATTEMPTS = 5
LOCK_WINDOW = timedelta(minutes=5)


@dataclass(frozen=True)
class DropOffResult:
    parcel: Parcel
    compartment: Compartment
    assignment: Assignment


@dataclass(frozen=True)
class PickupResult:
    parcel: Parcel
    compartment_id: str
    held_for: timedelta


@dataclass(frozen=True)
class SizeOccupancy:
    size: Size
    total: int
    occupied: int
    free: int
    out_of_service: int


@dataclass(frozen=True)
class Occupancy:
    total: int
    occupied: int
    free: int
    out_of_service: int
    by_size: list[SizeOccupancy]

    @property
    def rate(self) -> float:
        """Doluluk oranı: dolu / (servisteki göz sayısı)."""
        usable = self.total - self.out_of_service
        return round(self.occupied / usable, 4) if usable else 0.0


def _size_occupancy(size: Size, group: list[Compartment]) -> SizeOccupancy:
    return SizeOccupancy(
        size=size,
        total=len(group),
        occupied=sum(c.status is CompartmentStatus.OCCUPIED for c in group),
        free=sum(c.status is CompartmentStatus.FREE for c in group),
        out_of_service=sum(c.status is CompartmentStatus.OUT_OF_SERVICE for c in group),
    )


class LockerService:
    def __init__(
        self,
        store: Store,
        layout: Optional[LockerLayout] = None,
        clock: Callable[[], datetime] = datetime.now,
        notifier: Optional[Notifier] = None,
    ) -> None:
        self.store = store
        self.layout = layout or LockerLayout()
        self.clock = clock
        self.notifier = notifier
        self.store.seed_compartments(self.layout.build_compartments())

    def preview_assignment(self, size: Size) -> Assignment:
        """Paket bırakmadan önce hangi gözün atanacağını gösterir (kayıt oluşturmaz)."""
        return allocate(size, self.store.list_compartments())
