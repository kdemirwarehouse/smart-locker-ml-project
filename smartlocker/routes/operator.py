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
