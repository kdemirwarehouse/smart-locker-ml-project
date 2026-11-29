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
