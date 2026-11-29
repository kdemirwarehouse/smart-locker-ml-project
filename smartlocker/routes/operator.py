"""Görevli uçları (X-Operator-Key gerektirir)."""

from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query

from ..deps import get_service, require_operator
from ..forecast import backtest, forecast_busy_hours
from ..models import EventType, Parcel, ParcelStatus
from ..schemas import (
    BacktestOut,
    CompartmentOut,
    EventOut,
    ForecastOut,
    NotificationOut,
    ParcelOut,
)

router = APIRouter(prefix="/api/operator", tags=["operator"], dependencies=[Depends(require_operator)])


def _parcel_out(parcel: Parcel, now) -> ParcelOut:
    out = ParcelOut.model_validate(parcel)
    out.overdue = parcel.status is ParcelStatus.STORED and parcel.hold_until < now
    return out


@router.get("/parcels", response_model=list[ParcelOut])
def parcels(status: Optional[ParcelStatus] = None, service=Depends(get_service)):
    now = service.clock()
    return [_parcel_out(p, now) for p in service.parcels(status)]


@router.get("/overdue", response_model=list[ParcelOut])
def overdue(service=Depends(get_service)):
    now = service.clock()
    return [_parcel_out(p, now) for p in service.overdue_parcels()]


@router.post("/parcels/{parcel_id}/remove", response_model=ParcelOut)
def remove_parcel(parcel_id: int, service=Depends(get_service)):
    parcel = service.operator_remove(parcel_id)
    return _parcel_out(parcel, service.clock())


@router.post("/compartments/{compartment_id}/disable", response_model=CompartmentOut)
def disable_compartment(compartment_id: str, service=Depends(get_service)):
    return service.set_compartment_enabled(compartment_id, False)


@router.post("/compartments/{compartment_id}/enable", response_model=CompartmentOut)
def enable_compartment(compartment_id: str, service=Depends(get_service)):
    return service.set_compartment_enabled(compartment_id, True)


@router.get("/history", response_model=list[EventOut])
def history(
    limit: int = Query(50, ge=1, le=500),
    type: Optional[EventType] = None,
    parcel_id: Optional[int] = None,
    service=Depends(get_service),
):
    return service.history(limit=limit, types=[type] if type else None, parcel_id=parcel_id)


@router.get("/notifications", response_model=list[NotificationOut])
def notifications(limit: int = Query(20, ge=1, le=100), service=Depends(get_service)):
    if service.notifier is None or not hasattr(service.notifier, "recent"):
        return []
    return service.notifier.recent(limit)
