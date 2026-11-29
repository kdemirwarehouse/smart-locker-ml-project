"""Uçtan uca demo: paket bırak -> göz ata -> teslim al -> doluluk ve geçmiş güncellenir."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .errors import InvalidPickupCodeError
from .models import EventType, Size
from .service import LockerService

Say = Callable[[str], None]


@dataclass
class DemoSummary:
    first_compartment: str
    first_code: str
    fallback_compartment: Optional[str]
    fallback_reason: Optional[str]
    occupancy_after_fill: float
    occupancy_after_pickup: float


def _occupancy_line(service: LockerService) -> str:
    occ = service.occupancy()
    parts = ", ".join(f"{s.size.value}: {s.occupied}/{s.total}" for s in occ.by_size)
    return f"Doluluk %{occ.rate * 100:.0f} ({occ.occupied}/{occ.total}) | {parts}"


def run_walkthrough(service: LockerService, say: Say = print) -> DemoSummary:
    """Senaryoyu verilen servis üzerinde çalıştırır ve adımları `say` ile anlatır."""
    say("== 1. Kurye S boy paket bırakır ==")
    first = service.drop_off("DEMO-0001", Size.S, "Ayşe Yılmaz", "+90 555 000 00 01")
    say(f"Atanan göz: {first.compartment.id} | teslim kodu: {first.parcel.pickup_code}")
    say(f"SMS: {service.notifier.recent(1)[0].message}" if service.notifier else "SMS: (kapalı)")
    say(_occupancy_line(service))

    say("\n== 2. S gözleri dolar; yeni S paket için önerilen göz kalmaz ==")
    s_total = next(s.total for s in service.occupancy().by_size if s.size is Size.S)
    for n in range(2, s_total + 1):
        service.drop_off(f"DEMO-{n:04d}", Size.S, f"Alıcı {n}")
    after_fill = service.occupancy()
    say(_occupancy_line(service))
    preview = service.preview_assignment(Size.S)
    say(f"Önizleme: S yerine {preview.compartment.id} önerilecek -> {preview.reason}")
    extra = service.drop_off(f"DEMO-{s_total + 1:04d}", Size.S, "Mehmet Kaya")
    say(f"Atanan göz: {extra.compartment.id} (alternatif: {extra.assignment.fallback})")
    say(_occupancy_line(service))

    say("\n== 3. Alıcı ekranında teslim alma ==")
    try:
        service.pick_up("000000")
    except InvalidPickupCodeError as exc:
        say(f"Yanlış kod: {exc}")
    picked = service.pick_up(first.parcel.pickup_code)
    say(f"Kod doğru: {picked.compartment_id} açıldı, paket teslim edildi.")
    say(_occupancy_line(service))

    say("\n== 4. Görevli işlem geçmişini görür ==")
    for event in reversed(service.history(limit=6)):
        say(f"{event.ts:%H:%M:%S} {event.type.value:<16} {event.detail}")
    return DemoSummary(
        first_compartment=first.compartment.id,
        first_code=first.parcel.pickup_code,
        fallback_compartment=extra.compartment.id if extra.assignment.fallback else None,
        fallback_reason=extra.assignment.reason,
        occupancy_after_fill=after_fill.rate,
        occupancy_after_pickup=service.occupancy().rate,
    )
