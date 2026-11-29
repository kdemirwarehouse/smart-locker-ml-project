"""Demo uçları: yalnızca LOCKER_DEMO=1 iken eklenir."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, Query, Request

from ..errors import LockerFullError
from ..models import CompartmentStatus, Size
from ..service import LockerService
from ..simulate import simulate_history
from ..deps import get_service

router = APIRouter(prefix="/api/demo", tags=["demo"])


def _reset_all(request: Request, service: LockerService) -> None:
    service.reset()
    request.app.state.clock.reset()
    if service.notifier is not None and hasattr(service.notifier, "clear"):
        service.notifier.clear()


@router.post("/reset")
def reset(request: Request, service=Depends(get_service)):
    """Tüm kayıtları siler; boş bir dolapla başlar."""
    _reset_all(request, service)
    return {"ok": True}


@router.post("/fill")
def fill(size: Size, service=Depends(get_service)):
    """Seçilen boydaki tüm boş gözleri doldurur; sonraki paket alternatif göze atanır."""
    free = [c for c in service.store.list_compartments()
            if c.size is size and c.status is CompartmentStatus.FREE]
    filled = 0
    for n, _ in enumerate(free, start=1):
        try:
            service.drop_off(
                f"FILL-{secrets.token_hex(3).upper()}", size, f"Demo Alıcı {n}"
            )
            filled += 1
        except LockerFullError:
            break
    return {"filled": filled, "size": size.value}


@router.post("/seed")
def seed(request: Request, days: int = Query(21, ge=1, le=90), service=Depends(get_service)):
    """Boş dolapta `days` günlük gerçekçi geçmiş üretir (tahmin için)."""
    _reset_all(request, service)
    stats = simulate_history(service, service.clock(), days=days)
    return stats.__dict__


@router.post("/advance")
def advance(request: Request, hours: int = Query(24, ge=1, le=240)):
    """Demo saatini ileri alır; saklama süresi dolan paketler 'geciken' olur."""
    request.app.state.clock.advance(hours=hours)
    return {"offset_hours": request.app.state.clock.offset.total_seconds() / 3600}
