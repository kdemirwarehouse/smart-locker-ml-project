from datetime import datetime

from smartlocker.config import LockerLayout
from smartlocker.forecast import backtest, forecast_busy_hours
from smartlocker.models import EventType, ParcelStatus
from smartlocker.notify import OutboxNotifier
from smartlocker.service import LockerService
from smartlocker.simulate import simulate_history
from smartlocker.storage import Store

END = datetime(2026, 3, 2, 12, 0)  # Pazartesi öğle


def fresh():
    return LockerService(Store(), LockerLayout(), notifier=OutboxNotifier())


def test_simulation_is_deterministic_for_a_seed():
    a, b = fresh(), fresh()
    sa = simulate_history(a, END, days=10, seed=7)
    sb = simulate_history(b, END, days=10, seed=7)
    assert sa == sb
    assert [e.detail for e in a.history(limit=50)] == [e.detail for e in b.history(limit=50)]


def test_simulation_produces_consistent_state():
    svc = fresh()
    stats = simulate_history(svc, END, days=14)
    assert stats.dropped > 100
    stored = svc.parcels(ParcelStatus.STORED)
    assert svc.occupancy().occupied == len(stored)
    assert stats.dropped == len(svc.parcels())
    assert stats.picked_up == len(svc.parcels(ParcelStatus.PICKED_UP))
    assert stats.removed == len(svc.parcels(ParcelStatus.REMOVED))
    assert svc.history(types=[EventType.PICKUP_FAILED]) == []


def test_simulation_restores_clock_and_silences_notifications():
    svc = fresh()
    clock, notifier = svc.clock, svc.notifier
    simulate_history(svc, END, days=3)
    assert svc.clock is clock and svc.notifier is notifier
    assert notifier.recent() == []


def test_simulated_history_feeds_the_forecaster():
    svc = fresh()
    simulate_history(svc, END, days=35)
    times = svc.store.all_event_times([EventType.DROP_OFF, EventType.PICKUP])
    fc = forecast_busy_hours(times, now=END)
    assert fc.ready and fc.history_days >= 34
    result = backtest(times, until=END)
    assert result is not None and result.mae_model < result.mae_baseline
