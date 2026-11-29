from fastapi.testclient import TestClient

from smartlocker.api import create_app
from smartlocker.config import Settings


def test_web_ui_is_served_with_assets():
    with TestClient(create_app(Settings(db_path=":memory:", seed_days=0))) as c:
        index = c.get("/")
        assert index.status_code == 200 and "Smart Locker" in index.text
        assert c.get("/app.js").status_code == 200
        assert c.get("/style.css").status_code == 200
        assert c.get("/api/health").status_code == 200  # API, statik dosyalardan önce eşleşir
