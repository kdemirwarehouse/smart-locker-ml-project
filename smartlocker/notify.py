"""Alıcıya giden bildirimler (SMS / WhatsApp / e-posta için takılabilir arayüz)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Protocol

from .models import Parcel


@dataclass(frozen=True)
class Notification:
    ts: datetime
    to: str
    message: str
    parcel_id: Optional[int] = None


class Notifier(Protocol):
    """Gerçek SMS/WhatsApp sağlayıcıları bu arayüzü uygulayarak takılır."""

    def send(self, notification: Notification) -> None: ...


class OutboxNotifier:
    """Gönderilen bildirimleri bellekte tutar; demo ve test için yeterlidir."""

    def __init__(self, maxlen: int = 100) -> None:
        self._items: deque[Notification] = deque(maxlen=maxlen)

    def send(self, notification: Notification) -> None:
        self._items.appendleft(notification)

    def recent(self, limit: int = 20) -> list[Notification]:
        return list(self._items)[:limit]

    def clear(self) -> None:
        self._items.clear()


def dropoff_message(parcel: Parcel) -> str:
    deadline = parcel.hold_until.strftime("%d.%m.%Y %H:%M")
    return (
        f"Merhaba {parcel.recipient_name}, {parcel.tracking_no} numaralı paketiniz "
        f"{parcel.compartment_id} numaralı göze bırakıldı. Teslim kodunuz: "
        f"{parcel.pickup_code}. Son alım zamanı: {deadline}."
    )
