import pytest

from smartlocker.errors import InvalidStateError, LockerFullError, NotFoundError
from smartlocker.models import CompartmentStatus, EventType, ParcelStatus, Size


def test_occupancy_summary(service):
    service.drop_off("A", Size.S, "x")
    service.drop_off("B", Size.S, "x")
    service.drop_off("C", Size.S, "x")  # M'ye taşar
    occ = service.occupancy()
    assert (occ.total, occ.occupied, occ.free) == (4, 3, 1)
    assert occ.rate == 0.75
    by = {s.size: s for s in occ.by_size}
    assert by[Size.S].occupied == 2 and by[Size.S].free == 0
    assert by[Size.M].occupied == 1
    assert by[Size.L].free == 1


def test_occupancy_rate_ignores_out_of_service(service):
    service.set_compartment_enabled("L01", False)
    service.drop_off("A", Size.S, "x")
    occ = service.occupancy()
    assert occ.out_of_service == 1
    assert occ.rate == round(1 / 3, 4)


def test_overdue_and_operator_remove(service, clock):
    parcel = service.drop_off("A", Size.S, "x").parcel
    assert service.overdue_parcels() == []
    clock.advance(hours=49)
    overdue = service.overdue_parcels()
    assert [p.id for p in overdue] == [parcel.id]
    service.operator_remove(parcel.id)
    assert service.overdue_parcels() == []
    assert service.store.get_compartment("S01").status is CompartmentStatus.FREE
    assert service.parcels(ParcelStatus.REMOVED)[0].id == parcel.id
    assert service.history()[0].type is EventType.OPERATOR_REMOVE


def test_removed_parcel_code_no_longer_works(service, clock):
    from smartlocker.errors import InvalidPickupCodeError

    parcel = service.drop_off("A", Size.S, "x").parcel
    clock.advance(hours=50)
    service.operator_remove(parcel.id)
    with pytest.raises(InvalidPickupCodeError):
        service.pick_up(parcel.pickup_code)


def test_operator_remove_errors(service, clock):
    with pytest.raises(NotFoundError):
        service.operator_remove(999)
    parcel = service.drop_off("A", Size.S, "x").parcel
    service.pick_up(parcel.pickup_code)
    with pytest.raises(InvalidStateError):
        service.operator_remove(parcel.id)


def test_disable_compartment_excludes_it_from_assignment(service):
    service.set_compartment_enabled("L01", False)
    with pytest.raises(LockerFullError):
        service.drop_off("A", Size.L, "x")
    service.set_compartment_enabled("L01", True)
    assert service.drop_off("A", Size.L, "x").compartment.id == "L01"


def test_cannot_disable_occupied_or_unknown_compartment(service):
    service.drop_off("A", Size.S, "x")
    with pytest.raises(InvalidStateError):
        service.set_compartment_enabled("S01", False)
    with pytest.raises(NotFoundError):
        service.set_compartment_enabled("Z99", False)


def test_history_filters(service):
    p = service.drop_off("A", Size.S, "x").parcel
    service.drop_off("B", Size.S, "x")
    service.pick_up(p.pickup_code)
    assert len(service.history(types=[EventType.DROP_OFF])) == 2
    assert len(service.history(parcel_id=p.id)) == 2
    assert len(service.history(limit=1)) == 1


def test_reset_restores_empty_locker(service):
    service.drop_off("A", Size.S, "x")
    service.reset()
    assert service.occupancy().occupied == 0
    assert service.history() == []
