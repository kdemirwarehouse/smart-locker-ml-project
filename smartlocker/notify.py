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
