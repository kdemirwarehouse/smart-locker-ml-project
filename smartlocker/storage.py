"""SQLite tabanlı kalıcı depo."""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Iterator, Optional

from .models import (
    Compartment,
    CompartmentStatus,
    Event,
    EventType,
    Parcel,
    ParcelStatus,
    Size,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS compartments (
    id TEXT PRIMARY KEY,
    size TEXT NOT NULL,
    status TEXT NOT NULL,
    parcel_id INTEGER
);
CREATE TABLE IF NOT EXISTS parcels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tracking_no TEXT NOT NULL,
    recipient_name TEXT NOT NULL,
    recipient_phone TEXT,
    size TEXT NOT NULL,
    compartment_id TEXT NOT NULL,
    pickup_code TEXT NOT NULL,
    status TEXT NOT NULL,
    dropped_at TEXT NOT NULL,
    hold_until TEXT NOT NULL,
    picked_up_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_parcels_status ON parcels(status);
CREATE INDEX IF NOT EXISTS idx_parcels_code ON parcels(pickup_code);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    type TEXT NOT NULL,
    parcel_id INTEGER,
    compartment_id TEXT,
    detail TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
CREATE INDEX IF NOT EXISTS idx_events_type ON events(type);
"""


def _dt(value: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(value) if value else None


def _iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat(timespec="seconds") if value else None


class Store:
    """Gözleri, paketleri ve olayları saklar. Thread-safe (tek bağlantı + RLock)."""

    def __init__(self, path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self._depth = 0
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Birden fazla yazmayı atomik yapar. İç içe kullanılabilir."""
        with self._lock:
            self._depth += 1
            try:
                yield
            except BaseException:
                if self._depth == 1:
                    self._conn.rollback()
                raise
            else:
                if self._depth == 1:
                    self._conn.commit()
            finally:
                self._depth -= 1

    def _execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        with self._lock:
            cur = self._conn.execute(sql, params)
            if self._depth == 0:
                self._conn.commit()
            return cur

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # --- gözler -----------------------------------------------------------------

    @staticmethod
    def _compartment(row: sqlite3.Row) -> Compartment:
        return Compartment(
            id=row["id"],
            size=Size(row["size"]),
            status=CompartmentStatus(row["status"]),
            parcel_id=row["parcel_id"],
        )

    def seed_compartments(self, compartments: list[Compartment]) -> None:
        """Tablo boşsa gözleri ekler; doluysa dokunmaz."""
        with self.transaction():
            count = self._execute("SELECT COUNT(*) FROM compartments").fetchone()[0]
            if count:
                return
            for c in compartments:
                self._execute(
                    "INSERT INTO compartments (id, size, status, parcel_id) VALUES (?, ?, ?, ?)",
                    (c.id, c.size.value, c.status.value, c.parcel_id),
                )

    def list_compartments(self) -> list[Compartment]:
        rows = self._execute("SELECT * FROM compartments ORDER BY id").fetchall()
        return [self._compartment(r) for r in rows]

    def get_compartment(self, compartment_id: str) -> Optional[Compartment]:
        row = self._execute(
            "SELECT * FROM compartments WHERE id = ?", (compartment_id,)
        ).fetchone()
        return self._compartment(row) if row else None

    def update_compartment(
        self, compartment_id: str, status: CompartmentStatus, parcel_id: Optional[int]
    ) -> None:
        self._execute(
            "UPDATE compartments SET status = ?, parcel_id = ? WHERE id = ?",
            (status.value, parcel_id, compartment_id),
        )
