"""API istek ve yanıt şemaları."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .models import CompartmentStatus, EventType, ParcelStatus, Size


class DropOffRequest(BaseModel):
    tracking_no: str = Field(min_length=1, max_length=64, examples=["TRK-1001"])
    size: Size
    recipient_name: str = Field(min_length=1, max_length=120, examples=["Ayşe Yılmaz"])
    recipient_phone: Optional[str] = Field(default=None, max_length=32)


class PickupRequest(BaseModel):
    code: str = Field(min_length=4, max_length=10, pattern=r"^\d+$", examples=["482913"])


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CompartmentOut(_Out):
    id: str
    size: Size
    status: CompartmentStatus


class SizeOccupancyOut(_Out):
    size: Size
    total: int
    occupied: int
    free: int
    out_of_service: int


class OccupancyOut(_Out):
    total: int
    occupied: int
    free: int
    out_of_service: int
    rate: float
    by_size: list[SizeOccupancyOut]


class AssignmentOut(BaseModel):
    compartment_id: str
    compartment_size: Size
    requested_size: Size
    fallback: bool
    reason: Optional[str] = None


class DropOffOut(BaseModel):
    parcel_id: int
    tracking_no: str
    compartment_id: str
    assignment: AssignmentOut
    hold_until: datetime
    notification_sent: bool
    demo_code: Optional[str] = Field(
        default=None, description="Yalnızca demo modunda: SMS yerine kodu doğrudan gösterir."
    )


class PickupOut(BaseModel):
    parcel_id: int
    tracking_no: str
    recipient_name: str
    compartment_id: str
    held_hours: float


class ParcelOut(_Out):
    id: int
    tracking_no: str
    recipient_name: str
    size: Size
    compartment_id: str
    status: ParcelStatus
    dropped_at: datetime
    hold_until: datetime
    picked_up_at: Optional[datetime] = None
    overdue: bool = False


class EventOut(_Out):
    id: int
    ts: datetime
    type: EventType
    detail: str
    parcel_id: Optional[int] = None
    compartment_id: Optional[str] = None


class ForecastPointOut(_Out):
    ts: datetime
    expected: float


class BacktestOut(_Out):
    holdout_hours: int
    mae_model: float
    mae_baseline: float
    improvement: float


class ForecastOut(BaseModel):
    ready: bool
    kind: str
    history_days: int
    min_days: int
    message: str
    points: list[ForecastPointOut]
    peak_hours: list[ForecastPointOut]
    backtest: Optional[BacktestOut] = None


class NotificationOut(_Out):
    ts: datetime
    to: str
    message: str
    parcel_id: Optional[int] = None


class ErrorOut(BaseModel):
    error: str
    message: str
