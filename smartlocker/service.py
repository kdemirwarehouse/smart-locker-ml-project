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
    InvalidInputError,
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

    def drop_off(
        self,
        tracking_no: str,
        size: Size,
        recipient_name: str,
        recipient_phone: Optional[str] = None,
    ) -> DropOffResult:
        """Paketi boyutuna göre bir göze yerleştirir ve teslim kodu üretir."""
        tracking_no = (tracking_no or "").strip()
        recipient_name = (recipient_name or "").strip()
        if not tracking_no or not recipient_name:
            raise InvalidInputError("Takip numarası ve alıcı adı zorunludur.")
        now = self.clock()
        with self.store.transaction():
            if self.store.find_stored_by_tracking(tracking_no):
                raise DuplicateTrackingError(tracking_no)
            assignment = allocate(size, self.store.list_compartments())
            compartment = assignment.compartment
            code = generate_code(lambda c: self.store.find_stored_by_code(c) is not None)
            parcel = self.store.add_parcel(
                Parcel(
                    tracking_no=tracking_no,
                    recipient_name=recipient_name,
                    recipient_phone=(recipient_phone or "").strip() or None,
                    size=size,
                    compartment_id=compartment.id,
                    pickup_code=code,
                    dropped_at=now,
                    hold_until=now + timedelta(hours=self.layout.hold_hours),
                )
            )
            self.store.update_compartment(compartment.id, CompartmentStatus.OCCUPIED, parcel.id)
            compartment.status, compartment.parcel_id = CompartmentStatus.OCCUPIED, parcel.id
            self.store.add_event(
                Event(
                    now,
                    EventType.DROP_OFF,
                    f"{tracking_no} ({size.value} boy) -> {compartment.id}",
                    parcel.id,
                    compartment.id,
                )
            )
            if assignment.fallback:
                self.store.add_event(
                    Event(now, EventType.FALLBACK_ASSIGN, assignment.reason or "",
                          parcel.id, compartment.id)
                )
        self._notify(parcel)
        return DropOffResult(parcel, compartment, assignment)

    def _notify(self, parcel: Parcel) -> None:
        if self.notifier is None:
            return
        to = parcel.recipient_phone or parcel.recipient_name
        self.notifier.send(
            Notification(self.clock(), to, dropoff_message(parcel), parcel.id)
        )

    def pick_up(self, code: str) -> PickupResult:
        """Alıcı ekranında teslim kodunu doğrular; göz açılır ve boşaltılır."""
        code = (code or "").strip()
        now = self.clock()
        self._ensure_kiosk_unlocked(now)
        with self.store.transaction():
            # Arama, durum değişikliği ve olay tek transaction'da: aynı kodla gelen
            # eşzamanlı iki istekten yalnızca biri başarılı olur.
            parcel = self.store.find_stored_by_code(code) if code else None
            if parcel is not None:
                parcel.status = ParcelStatus.PICKED_UP
                parcel.picked_up_at = now
                self.store.update_parcel(parcel)
                self.store.update_compartment(
                    parcel.compartment_id, CompartmentStatus.FREE, None
                )
                self.store.add_event(
                    Event(
                        now,
                        EventType.PICKUP,
                        f"{parcel.tracking_no} teslim alındı ({parcel.compartment_id})",
                        parcel.id,
                        parcel.compartment_id,
                    )
                )
            else:
                self.store.add_event(
                    Event(now, EventType.PICKUP_FAILED, "Geçersiz teslim kodu denemesi")
                )
        if parcel is None:
            # Başarısızlık kaydı commit edildikten sonra hata fırlatılır.
            raise InvalidPickupCodeError()
        return PickupResult(parcel, parcel.compartment_id, now - parcel.dropped_at)

    def _ensure_kiosk_unlocked(self, now: datetime) -> None:
        """Son 5 dakikada 5 hatalı deneme olduysa ekran geçici olarak kilitlenir."""
        failures = self.store.list_events(
            limit=MAX_FAILED_ATTEMPTS,
            types=[EventType.PICKUP_FAILED],
            since=now - LOCK_WINDOW,
        )
        if len(failures) >= MAX_FAILED_ATTEMPTS:
            unlock_at = failures[-1].ts + LOCK_WINDOW
            retry = max(1, int((unlock_at - now).total_seconds()))
            raise KioskLockedError(retry)

    def occupancy(self) -> Occupancy:
        compartments = self.store.list_compartments()
        by_size = []
        for size in Size:
            group = [c for c in compartments if c.size is size]
            by_size.append(_size_occupancy(size, group))
        return Occupancy(
            total=len(compartments),
            occupied=sum(s.occupied for s in by_size),
            free=sum(s.free for s in by_size),
            out_of_service=sum(s.out_of_service for s in by_size),
            by_size=by_size,
        )

    def overdue_parcels(self) -> list[Parcel]:
        """Saklama süresi dolmuş, hâlâ dolapta bekleyen paketler."""
        now = self.clock()
        stored = self.store.list_parcels(ParcelStatus.STORED)
        return sorted((p for p in stored if p.hold_until < now), key=lambda p: p.hold_until)

    def operator_remove(self, parcel_id: int) -> Parcel:
        """Görevli, süresi dolan paketi gözden alır ve gözü boşaltır."""
        now = self.clock()
        with self.store.transaction():
            parcel = self.store.get_parcel(parcel_id)
            if parcel is None:
                raise NotFoundError(f"{parcel_id} numaralı paket bulunamadı.")
            if parcel.status is not ParcelStatus.STORED:
                raise InvalidStateError("Paket zaten dolaptan çıkarılmış.")
            parcel.status = ParcelStatus.REMOVED
            self.store.update_parcel(parcel)
            self.store.update_compartment(parcel.compartment_id, CompartmentStatus.FREE, None)
            self.store.add_event(
                Event(
                    now,
                    EventType.OPERATOR_REMOVE,
                    f"{parcel.tracking_no} görevli tarafından alındı ({parcel.compartment_id})",
                    parcel.id,
                    parcel.compartment_id,
                )
            )
        return parcel

    def set_compartment_enabled(self, compartment_id: str, enabled: bool) -> Compartment:
        """Arızalı gözü servis dışı bırakır (veya geri açar). Dolu göze dokunulamaz."""
        now = self.clock()
        with self.store.transaction():
            comp = self.store.get_compartment(compartment_id)
            if comp is None:
                raise NotFoundError(f"{compartment_id} numaralı göz bulunamadı.")
            if comp.status is CompartmentStatus.OCCUPIED:
                raise InvalidStateError("Dolu göz servis dışı bırakılamaz.")
            comp.status = CompartmentStatus.FREE if enabled else CompartmentStatus.OUT_OF_SERVICE
            self.store.update_compartment(comp.id, comp.status, None)
            self.store.add_event(
                Event(
                    now,
                    EventType.COMPARTMENT_ENABLED if enabled else EventType.COMPARTMENT_DISABLED,
                    f"{comp.id} {'servise alındı' if enabled else 'servis dışı bırakıldı'}",
                    None,
                    comp.id,
                )
            )
        return comp

    def history(
        self,
        limit: int = 100,
        types: Optional[list[EventType]] = None,
        parcel_id: Optional[int] = None,
    ) -> list[Event]:
        return self.store.list_events(limit=limit, types=types, parcel_id=parcel_id)

    def parcels(self, status: Optional[ParcelStatus] = None) -> list[Parcel]:
        return self.store.list_parcels(status)

    def reset(self) -> None:
        """Demo/test için tüm kayıtları sıfırlar."""
        self.store.reset(self.layout.build_compartments())
