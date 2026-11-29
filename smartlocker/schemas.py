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
