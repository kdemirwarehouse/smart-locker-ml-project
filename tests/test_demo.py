from smartlocker.config import LockerLayout
from smartlocker.demo import run_walkthrough
from smartlocker.notify import OutboxNotifier
from smartlocker.service import LockerService
from smartlocker.storage import Store


def test_walkthrough_shows_fallback_and_frees_compartment():
    lines = []
    service = LockerService(Store(), LockerLayout(), notifier=OutboxNotifier())
    summary = run_walkthrough(service, say=lines.append)
    assert summary.first_compartment == "S01"
    assert summary.fallback_compartment == "M01"
    assert summary.occupancy_after_pickup < summary.occupancy_after_fill + 1 / 24
    assert any("alternatif: True" in line for line in lines)
    assert service.store.get_compartment("S01").is_free
