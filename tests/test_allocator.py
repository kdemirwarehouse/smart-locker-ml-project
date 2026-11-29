import pytest

from smartlocker.allocator import allocate
from smartlocker.config import LockerLayout
from smartlocker.errors import LockerFullError
from smartlocker.models import CompartmentStatus, Size


def make(counts=None):
    layout = LockerLayout(counts=counts or {Size.S: 2, Size.M: 2, Size.L: 1})
    return layout.build_compartments()


def occupy(compartments, *ids):
    for c in compartments:
        if c.id in ids:
            c.status = CompartmentStatus.OCCUPIED


def test_picks_matching_size_first():
    comps = make()
    result = allocate(Size.M, comps)
    assert result.compartment.id == "M01"
    assert not result.fallback
    assert result.reason is None


def test_picks_lowest_id_among_free():
    comps = make()
    occupy(comps, "S01")
    assert allocate(Size.S, comps).compartment.id == "S02"


def test_falls_back_to_next_size_when_preferred_full():
    comps = make()
    occupy(comps, "S01", "S02")
    result = allocate(Size.S, comps)
    assert result.compartment.id == "M01"
    assert result.fallback
    assert result.requested_size is Size.S
    assert "M01" in result.reason


def test_fallback_skips_to_large_when_medium_also_full():
    comps = make()
    occupy(comps, "S01", "S02", "M01", "M02")
    assert allocate(Size.S, comps).compartment.id == "L01"


def test_large_package_never_goes_to_smaller_compartment():
    comps = make()
    occupy(comps, "L01")
    with pytest.raises(LockerFullError):
        allocate(Size.L, comps)


def test_out_of_service_compartments_are_skipped():
    comps = make()
    for c in comps:
        if c.id == "S01":
            c.status = CompartmentStatus.OUT_OF_SERVICE
    assert allocate(Size.S, comps).compartment.id == "S02"


def test_full_locker_raises():
    comps = make()
    occupy(comps, *[c.id for c in comps])
    with pytest.raises(LockerFullError) as exc:
        allocate(Size.S, comps)
    assert exc.value.size is Size.S
