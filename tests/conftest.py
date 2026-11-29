from datetime import datetime, timedelta

import pytest

from smartlocker.config import LockerLayout
from smartlocker.models import Size
from smartlocker.notify import OutboxNotifier
from smartlocker.service import LockerService
from smartlocker.storage import Store

T0 = datetime(2026, 3, 2, 10, 0, 0)  # Pazartesi


class FakeClock:
    """Testlerde zamanı elle ilerletmek için."""

    def __init__(self, now: datetime = T0) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kwargs) -> None:
        self.now += timedelta(**kwargs)


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def outbox():
    return OutboxNotifier()


@pytest.fixture
def small_layout():
    return LockerLayout(counts={Size.S: 2, Size.M: 1, Size.L: 1}, hold_hours=48)


@pytest.fixture
def service(small_layout, clock, outbox):
    return LockerService(Store(), small_layout, clock=clock, notifier=outbox)
