import pytest

from smartlocker.errors import InvalidPickupCodeError, KioskLockedError
from smartlocker.models import CompartmentStatus, EventType, ParcelStatus, Size
from smartlocker.service import MAX_FAILED_ATTEMPTS


def test_pickup_frees_compartment_and_updates_history(service, clock):
    parcel = service.drop_off("TRK1", Size.S, "Ayşe").parcel
    clock.advance(hours=5)
    result = service.pick_up(parcel.pickup_code)
    assert result.compartment_id == "S01"
    assert result.held_for.total_seconds() == 5 * 3600
    assert service.store.get_compartment("S01").status is CompartmentStatus.FREE
    assert service.parcels(ParcelStatus.PICKED_UP)[0].picked_up_at == clock.now
    assert service.occupancy().occupied == 0
    assert service.history()[0].type is EventType.PICKUP


def test_code_cannot_be_reused(service):
    code = service.drop_off("TRK1", Size.S, "x").parcel.pickup_code
    service.pick_up(code)
    with pytest.raises(InvalidPickupCodeError):
        service.pick_up(code)


def test_freed_compartment_is_reassigned(service):
    first = service.drop_off("A", Size.S, "x").parcel
    service.drop_off("B", Size.S, "x")
    service.pick_up(first.pickup_code)
    again = service.drop_off("C", Size.S, "x")
    assert again.compartment.id == "S01"
    assert not again.assignment.fallback


def test_wrong_code_is_logged(service):
    service.drop_off("A", Size.S, "x")
    with pytest.raises(InvalidPickupCodeError):
        service.pick_up("000000")
    assert service.history()[0].type is EventType.PICKUP_FAILED


@pytest.mark.parametrize("code", ["", "   "])
def test_empty_code_is_invalid(service, code):
    with pytest.raises(InvalidPickupCodeError):
        service.pick_up(code)


def test_kiosk_locks_after_repeated_failures(service, clock):
    parcel = service.drop_off("A", Size.S, "x").parcel
    for _ in range(MAX_FAILED_ATTEMPTS):
        with pytest.raises(InvalidPickupCodeError):
            service.pick_up("999999" if parcel.pickup_code != "999999" else "888888")
    with pytest.raises(KioskLockedError) as exc:
        service.pick_up(parcel.pickup_code)  # doğru kod bile reddedilir
    assert 1 <= exc.value.retry_after_seconds <= 300
    clock.advance(minutes=6)
    assert service.pick_up(parcel.pickup_code).parcel.id == parcel.id


def test_locked_attempts_do_not_extend_the_lock(service, clock):
    service.drop_off("A", Size.S, "x")
    for _ in range(MAX_FAILED_ATTEMPTS):
        with pytest.raises(InvalidPickupCodeError):
            service.pick_up("000000")
    failures_before = len(service.history(types=[EventType.PICKUP_FAILED]))
    for _ in range(3):
        with pytest.raises(KioskLockedError):
            service.pick_up("000000")
    assert len(service.history(types=[EventType.PICKUP_FAILED])) == failures_before


def test_concurrent_pickups_with_same_code_succeed_only_once(service):
    import threading

    code = service.drop_off("A", Size.S, "x").parcel.pickup_code
    outcomes = []

    def attempt():
        try:
            service.pick_up(code)
            outcomes.append("ok")
        except (InvalidPickupCodeError, KioskLockedError):
            outcomes.append("rejected")  # kilit devreye girerse de reddedilir

    threads = [threading.Thread(target=attempt) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert outcomes.count("ok") == 1
    assert outcomes.count("rejected") == 7
