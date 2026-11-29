from datetime import datetime, timedelta

import pytest

from smartlocker.config import LockerLayout
from smartlocker.models import (
    CompartmentStatus,
    Event,
    EventType,
    Parcel,
    ParcelStatus,
    Size,
)
from smartlocker.storage import Store

T0 = datetime(2026, 3, 2, 10, 0, 0)


@pytest.fixture
def store():
    s = Store()
    s.seed_compartments(LockerLayout().build_compartments())
    return s


def make_parcel(**kw):
    base = dict(
        tracking_no="TRK1",
        recipient_name="Ayşe",
        size=Size.S,
        compartment_id="S01",
        pickup_code="123456",
        dropped_at=T0,
        hold_until=T0 + timedelta(hours=48),
    )
    base.update(kw)
    return Parcel(**base)


def test_seed_is_idempotent(store):
    before = len(store.list_compartments())
    store.seed_compartments(LockerLayout().build_compartments())
    assert len(store.list_compartments()) == before == 24


def test_update_compartment(store):
    store.update_compartment("S01", CompartmentStatus.OCCUPIED, 7)
    c = store.get_compartment("S01")
    assert c.status is CompartmentStatus.OCCUPIED and c.parcel_id == 7


def test_parcel_roundtrip_and_lookup(store):
    p = store.add_parcel(make_parcel())
    assert p.id is not None
    loaded = store.get_parcel(p.id)
    assert loaded.recipient_name == "Ayşe"
    assert loaded.dropped_at == T0
    assert store.find_stored_by_code("123456").id == p.id
    assert store.find_stored_by_tracking("TRK1").id == p.id
    p.status = ParcelStatus.PICKED_UP
    p.picked_up_at = T0 + timedelta(hours=1)
    store.update_parcel(p)
    assert store.find_stored_by_code("123456") is None
    assert store.list_parcels(ParcelStatus.PICKED_UP)[0].picked_up_at is not None


def test_events_filtering_and_order(store):
    store.add_event(Event(T0, EventType.DROP_OFF, parcel_id=1))
    store.add_event(Event(T0 + timedelta(hours=1), EventType.PICKUP, parcel_id=1))
    store.add_event(Event(T0 + timedelta(hours=2), EventType.PICKUP_FAILED))
    events = store.list_events()
    assert events[0].type is EventType.PICKUP_FAILED  # en yeni önce
    assert len(store.list_events(types=[EventType.PICKUP])) == 1
    assert len(store.list_events(parcel_id=1)) == 2
    assert store.count_events(EventType.PICKUP_FAILED, T0) == 1
    assert store.count_events(EventType.PICKUP_FAILED, T0 + timedelta(hours=3)) == 0
    assert len(store.all_event_times([EventType.DROP_OFF, EventType.PICKUP])) == 2


def test_transaction_rolls_back_on_error(store):
    with pytest.raises(RuntimeError):
        with store.transaction():
            store.update_compartment("S01", CompartmentStatus.OCCUPIED, 1)
            raise RuntimeError("boom")
    assert store.get_compartment("S01").status is CompartmentStatus.FREE


def test_reset_clears_everything(store):
    store.add_parcel(make_parcel())
    store.add_event(Event(T0, EventType.DROP_OFF, parcel_id=1))
    store.update_compartment("S01", CompartmentStatus.OCCUPIED, 1)
    store.reset(LockerLayout().build_compartments())
    assert store.list_parcels() == []
    assert store.list_events() == []
    assert store.get_compartment("S01").status is CompartmentStatus.FREE
    assert store.add_parcel(make_parcel()).id == 1


def test_concurrent_reads_never_return_corrupted_rows(store):
    """Tek bağlantı thread'ler arasında paylaşılır; satırlar kilit altında okunmazsa
    iç içe geçen sorgular IndexError/TypeError üretir (CI'da Python 3.12'de görüldü)."""
    import threading

    for _ in range(20):
        store.add_event(Event(T0, EventType.PICKUP_FAILED, "x"))
    errors = []

    def work():
        for _ in range(200):
            try:
                assert len(store.list_events(limit=5, types=[EventType.PICKUP_FAILED])) == 5
                assert len(store.list_compartments()) == 24
                assert store.count_events(EventType.PICKUP_FAILED, T0) == 20
            except Exception as exc:  # noqa: BLE001
                errors.append(repr(exc))

    threads = [threading.Thread(target=work) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
