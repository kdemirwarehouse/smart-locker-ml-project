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


def drop(client, tracking="TRK1", size="S", name="Ayşe Yılmaz", phone=None):
    body = {"tracking_no": tracking, "size": size, "recipient_name": name}
    if phone:
        body["recipient_phone"] = phone
    return client.post("/api/drop-offs", json=body)


def test_health_and_config(client):
    assert client.get("/api/health").json()["status"] == "ok"
    cfg = client.get("/api/config").json()
    assert cfg["sizes"] == ["S", "M", "L"] and cfg["hold_hours"] == 48


def test_initial_occupancy_and_compartments(client):
    occ = client.get("/api/occupancy").json()
    assert occ["total"] == 24 and occ["occupied"] == 0 and occ["rate"] == 0
    comps = client.get("/api/compartments").json()
    assert len(comps) == 24 and comps[0] == {"id": "L01", "size": "L", "status": "free"}


def test_drop_off_then_pickup_flow(client):
    res = drop(client, phone="+905551112233")
    assert res.status_code == 201
    body = res.json()
    assert body["compartment_id"] == "S01" and not body["assignment"]["fallback"]
    code = body["demo_code"]
    assert client.get("/api/occupancy").json()["occupied"] == 1

    pick = client.post("/api/pickups", json={"code": code})
    assert pick.status_code == 200
    assert pick.json()["compartment_id"] == "S01"
    assert client.get("/api/occupancy").json()["occupied"] == 0
    types = [e["type"] for e in client.get("/api/operator/history", headers=KEY).json()]
    assert types == ["pickup", "drop_off"]


def test_preview_and_fallback_after_fill(client):
    assert client.post("/api/demo/fill", params={"size": "S"}).json()["filled"] == 12
    preview = client.get("/api/assignment-preview", params={"size": "S"}).json()
    assert preview["fallback"] and preview["compartment_id"] == "M01"
    body = drop(client, tracking="EXTRA").json()
    assert body["assignment"]["fallback"] and body["compartment_id"] == "M01"
    assert "M01" in body["assignment"]["reason"]


def test_error_mapping(client):
    assert client.post("/api/pickups", json={"code": "123456"}).status_code == 404
    assert client.post("/api/pickups", json={"code": "abc"}).status_code == 422
    drop(client, tracking="DUP")
    dup = drop(client, tracking="DUP")
    assert dup.status_code == 409 and dup.json()["error"] == "duplicate_tracking"
    assert drop(client, tracking="X", size="XL").status_code == 422
    for i in range(4):
        assert drop(client, tracking=f"L{i}", size="L").status_code == 201
    full = drop(client, tracking="L5", size="L")
    assert full.status_code == 409 and full.json()["error"] == "locker_full"


def test_kiosk_lock_returns_429_with_retry_after(client):
    for _ in range(5):
        client.post("/api/pickups", json={"code": "000000"})
    res = client.post("/api/pickups", json={"code": "000000"})
    assert res.status_code == 429
    assert int(res.headers["retry-after"]) >= 1
    assert res.json()["error"] == "kiosk_locked"
