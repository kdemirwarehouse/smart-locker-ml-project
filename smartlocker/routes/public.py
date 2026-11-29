"""Kiosk (herkese açık) uçlar: durum, önizleme, paket bırakma, teslim alma."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from .. import __version__
from ..allocator import Assignment
from ..deps import get_service, get_settings, require_courier
from ..models import Size
from ..schemas import (
    AssignmentOut,
    CompartmentOut,
    DropOffOut,
    DropOffRequest,
    OccupancyOut,
    PickupOut,
    PickupRequest,
)

router = APIRouter(prefix="/api", tags=["kiosk"])


@router.get("/health")
def health(settings=Depends(get_settings)):
    return {"status": "ok", "version": __version__, "demo": settings.demo}


@router.get("/config")
def config(service=Depends(get_service), settings=Depends(get_settings)):
    return {
        "name": service.layout.name,
        "hold_hours": service.layout.hold_hours,
        "sizes": [s.value for s in Size],
        "demo": settings.demo,
        "courier_key_required": settings.courier_key is not None,
    }


@router.get("/compartments", response_model=list[CompartmentOut])
def compartments(service=Depends(get_service)):
    return service.store.list_compartments()


@router.get("/occupancy", response_model=OccupancyOut)
def occupancy(service=Depends(get_service)):
    return service.occupancy()


def _assignment_out(a: Assignment) -> AssignmentOut:
    return AssignmentOut(
        compartment_id=a.compartment.id,
        compartment_size=a.compartment.size,
        requested_size=a.requested_size,
        fallback=a.fallback,
        reason=a.reason,
    )


@router.get("/assignment-preview", response_model=AssignmentOut)
def assignment_preview(size: Size, service=Depends(get_service)):
    """Paket bırakmadan önce hangi gözün atanacağını (ve alternatif olup olmadığını) gösterir."""
    return _assignment_out(service.preview_assignment(size))
