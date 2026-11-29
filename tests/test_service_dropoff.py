import pytest

from smartlocker.errors import DuplicateTrackingError, LockerFullError
from smartlocker.models import CompartmentStatus, EventType, ParcelStatus, Size


def test_drop_off_assigns_compartment_and_code(service, clock):
    result = service.drop_off("TRK1", Size.S, "Ayşe Yılmaz", "+905551112233")
    assert result.compartment.id == "S01"
    assert not result.assignment.fallback
    assert len(result.parcel.pickup_code) == 6
    assert result.parcel.hold_until == clock.now.replace(day=4)  # 48 saat sonra
    assert service.store.get_compartment("S01").status is CompartmentStatus.OCCUPIED


def test_drop_off_records_event_and_notifies(service, outbox):
    result = service.drop_off("TRK1", Size.S, "Ayşe", "+905551112233")
    types = [e.type for e in service.history()]
    assert types == [EventType.DROP_OFF]
    sent = outbox.recent()
    assert len(sent) == 1
    assert sent[0].to == "+905551112233"
    assert result.parcel.pickup_code in sent[0].message


def test_fallback_when_preferred_size_is_full(service):
    service.drop_off("A", Size.S, "x")
    service.drop_off("B", Size.S, "y")
    third = service.drop_off("C", Size.S, "z")
    assert third.assignment.fallback
    assert third.compartment.id == "M01"
    types = {e.type for e in service.history()}
    assert EventType.FALLBACK_ASSIGN in types


def test_preview_does_not_create_records(service):
    preview = service.preview_assignment(Size.M)
    assert preview.compartment.id == "M01"
    assert service.parcels() == []
    assert service.occupancy().occupied == 0


def test_raises_when_locker_is_full_and_leaves_no_trace(service):
    service.drop_off("L1", Size.L, "x")
    with pytest.raises(LockerFullError):
        service.drop_off("L2", Size.L, "y")
    assert len(service.parcels()) == 1


def test_duplicate_tracking_number_is_rejected(service):
    service.drop_off("TRK1", Size.S, "x")
    with pytest.raises(DuplicateTrackingError):
        service.drop_off("TRK1", Size.S, "x")
    assert len(service.parcels(ParcelStatus.STORED)) == 1


@pytest.mark.parametrize("tracking,name", [("", "x"), ("  ", "x"), ("T", ""), ("T", "   ")])
def test_required_fields(service, tracking, name):
    with pytest.raises(ValueError):
        service.drop_off(tracking, Size.S, name)


def test_pickup_codes_are_unique_across_parcels(service):
    codes = {
        service.drop_off("A", Size.S, "x").parcel.pickup_code,
        service.drop_off("B", Size.S, "x").parcel.pickup_code,
        service.drop_off("C", Size.M, "x").parcel.pickup_code,
        service.drop_off("D", Size.L, "x").parcel.pickup_code,
    }
    assert len(codes) == 4
