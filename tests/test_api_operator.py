import pytest
from fastapi.testclient import TestClient

from smartlocker.api import create_app
from smartlocker.config import Settings

KEY = {"X-Operator-Key": "demo"}


@pytest.fixture
def client():
    settings = Settings(db_path=":memory:", operator_key="demo", demo=True, seed_days=0)
    with TestClient(create_app(settings)) as c:
        yield c


def test_operator_endpoints_require_key(client):
    for path in ("/api/operator/parcels", "/api/operator/history", "/api/operator/forecast",
                 "/api/operator/overdue", "/api/operator/notifications"):
        assert client.get(path).status_code == 401
        assert client.get(path, headers={"X-Operator-Key": "wrong"}).status_code == 401
        assert client.get(path, headers=KEY).status_code == 200


def test_parcel_listing_never_leaks_pickup_codes(client):
    client.post("/api/drop-offs", json={"tracking_no": "T1", "size": "S", "recipient_name": "A"})
    parcels = client.get("/api/operator/parcels", headers=KEY).json()
    assert len(parcels) == 1 and "pickup_code" not in parcels[0]
    assert client.get("/api/operator/parcels?status=picked_up", headers=KEY).json() == []


def test_overdue_and_remove_flow_using_demo_clock(client):
    drop = client.post(
        "/api/drop-offs", json={"tracking_no": "T1", "size": "S", "recipient_name": "A"}
    ).json()
    assert client.get("/api/operator/overdue", headers=KEY).json() == []
    client.post("/api/demo/advance", params={"hours": 49})
    overdue = client.get("/api/operator/overdue", headers=KEY).json()
    assert [p["id"] for p in overdue] == [drop["parcel_id"]] and overdue[0]["overdue"]

    removed = client.post(f"/api/operator/parcels/{drop['parcel_id']}/remove", headers=KEY)
    assert removed.status_code == 200 and removed.json()["status"] == "removed"
    assert client.get("/api/occupancy").json()["occupied"] == 0
    again = client.post(f"/api/operator/parcels/{drop['parcel_id']}/remove", headers=KEY)
    assert again.status_code == 409
    assert client.post("/api/operator/parcels/999/remove", headers=KEY).status_code == 404


def test_disable_and_enable_compartment(client):
    res = client.post("/api/operator/compartments/L01/disable", headers=KEY)
    assert res.json()["status"] == "out_of_service"
    assert client.get("/api/occupancy").json()["out_of_service"] == 1
    assert client.post("/api/operator/compartments/L01/enable", headers=KEY).json()["status"] == "free"
    assert client.post("/api/operator/compartments/Z99/disable", headers=KEY).status_code == 404


def test_history_filter_and_notifications(client):
    client.post("/api/drop-offs", json={"tracking_no": "T1", "size": "S", "recipient_name": "Ayşe",
                                        "recipient_phone": "+905550000000"})
    only = client.get("/api/operator/history", params={"type": "drop_off", "limit": 5}, headers=KEY).json()
    assert len(only) == 1 and only[0]["type"] == "drop_off"
    notes = client.get("/api/operator/notifications", headers=KEY).json()
    assert notes[0]["to"] == "+905550000000" and "Teslim kodunuz" in notes[0]["message"]


def test_forecast_not_ready_then_ready_after_seed(client):
    fc = client.get("/api/operator/forecast", headers=KEY).json()
    assert fc["ready"] is False and fc["points"] == [] and "en az 7" in fc["message"]

    stats = client.post("/api/demo/seed", params={"days": 28}).json()
    assert stats["dropped"] > 100
    fc = client.get("/api/operator/forecast", headers=KEY).json()
    assert fc["ready"] and len(fc["points"]) == 24 and len(fc["peak_hours"]) == 3
    assert fc["backtest"]["improvement"] > 0
    drops = client.get("/api/operator/forecast", params={"kind": "drop_off", "hours": 6}, headers=KEY).json()
    assert len(drops["points"]) == 6
    assert client.get("/api/operator/forecast", params={"kind": "bogus"}, headers=KEY).status_code == 422


def test_demo_reset_clears_state(client):
    client.post("/api/demo/fill", params={"size": "L"})
    assert client.get("/api/occupancy").json()["occupied"] == 4
    client.post("/api/demo/reset")
    assert client.get("/api/occupancy").json()["occupied"] == 0
    assert client.get("/api/operator/history", headers=KEY).json() == []


def test_demo_routes_absent_when_demo_disabled():
    settings = Settings(db_path=":memory:", operator_key="s3cret", demo=False, seed_days=0)
    with TestClient(create_app(settings)) as c:
        assert c.post("/api/demo/reset").status_code in (404, 405)
        assert c.get("/api/health").json()["demo"] is False
        res = c.post("/api/drop-offs", json={"tracking_no": "T", "size": "S", "recipient_name": "A"})
        assert "demo_code" not in res.json() or res.json()["demo_code"] is None


def test_courier_key_protects_drop_off():
    settings = Settings(db_path=":memory:", courier_key="kurye", demo=True, seed_days=0)
    with TestClient(create_app(settings)) as c:
        body = {"tracking_no": "T", "size": "S", "recipient_name": "A"}
        assert c.post("/api/drop-offs", json=body).status_code == 401
        assert c.post("/api/drop-offs", json=body, headers={"X-Courier-Key": "kurye"}).status_code == 201
        assert c.get("/api/config").json()["courier_key_required"] is True
