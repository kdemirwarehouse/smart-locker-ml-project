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


class _Result:
    """Kilit altında okunmuş sorgu sonucu (imleç gibi fetchone/fetchall sunar)."""

    def __init__(self, rows: list, lastrowid: Optional[int]) -> None:
        self._rows = rows
        self.lastrowid = lastrowid

    def fetchall(self) -> list:
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None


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

    def _execute(self, sql: str, params: tuple = ()) -> "_Result":
        """Sorguyu çalıştırır ve satırları **kilit altında** okur.

        Tek bir bağlantı thread'ler arasında paylaşıldığı için imleç, kilit bırakıldıktan sonra
        okunursa başka bir thread'in sorgusuyla iç içe geçip bozuk satır döndürebilir.
        """
        with self._lock:
            cur = self._conn.execute(sql, params)
            rows = cur.fetchall() if cur.description is not None else []
            result = _Result(rows, cur.lastrowid)
            if self._depth == 0:
                self._conn.commit()
            return result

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

    # --- paketler ---------------------------------------------------------------

    @staticmethod
    def _parcel(row: sqlite3.Row) -> Parcel:
        return Parcel(
            id=row["id"],
            tracking_no=row["tracking_no"],
            recipient_name=row["recipient_name"],
            recipient_phone=row["recipient_phone"],
            size=Size(row["size"]),
            compartment_id=row["compartment_id"],
            pickup_code=row["pickup_code"],
            status=ParcelStatus(row["status"]),
            dropped_at=_dt(row["dropped_at"]),
            hold_until=_dt(row["hold_until"]),
            picked_up_at=_dt(row["picked_up_at"]),
        )

    def add_parcel(self, parcel: Parcel) -> Parcel:
        cur = self._execute(
            "INSERT INTO parcels (tracking_no, recipient_name, recipient_phone, size,"
            " compartment_id, pickup_code, status, dropped_at, hold_until, picked_up_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                parcel.tracking_no,
                parcel.recipient_name,
                parcel.recipient_phone,
                parcel.size.value,
                parcel.compartment_id,
                parcel.pickup_code,
                parcel.status.value,
                _iso(parcel.dropped_at),
                _iso(parcel.hold_until),
                _iso(parcel.picked_up_at),
            ),
        )
        parcel.id = cur.lastrowid
        return parcel

    def get_parcel(self, parcel_id: int) -> Optional[Parcel]:
        row = self._execute("SELECT * FROM parcels WHERE id = ?", (parcel_id,)).fetchone()
        return self._parcel(row) if row else None

    def update_parcel(self, parcel: Parcel) -> None:
        self._execute(
            "UPDATE parcels SET status = ?, picked_up_at = ? WHERE id = ?",
            (parcel.status.value, _iso(parcel.picked_up_at), parcel.id),
        )

    def find_stored_by_code(self, code: str) -> Optional[Parcel]:
        row = self._execute(
            "SELECT * FROM parcels WHERE pickup_code = ? AND status = ?",
            (code, ParcelStatus.STORED.value),
        ).fetchone()
        return self._parcel(row) if row else None

    def find_stored_by_tracking(self, tracking_no: str) -> Optional[Parcel]:
        row = self._execute(
            "SELECT * FROM parcels WHERE tracking_no = ? AND status = ?",
            (tracking_no, ParcelStatus.STORED.value),
        ).fetchone()
        return self._parcel(row) if row else None

    def list_parcels(self, status: Optional[ParcelStatus] = None) -> list[Parcel]:
        if status is None:
            rows = self._execute("SELECT * FROM parcels ORDER BY id DESC").fetchall()
        else:
            rows = self._execute(
                "SELECT * FROM parcels WHERE status = ? ORDER BY id DESC", (status.value,)
            ).fetchall()
        return [self._parcel(r) for r in rows]

    # --- olaylar ----------------------------------------------------------------

    @staticmethod
    def _event(row: sqlite3.Row) -> Event:
        return Event(
            id=row["id"],
            ts=_dt(row["ts"]),
            type=EventType(row["type"]),
            parcel_id=row["parcel_id"],
            compartment_id=row["compartment_id"],
            detail=row["detail"],
        )

    def add_event(self, event: Event) -> Event:
        cur = self._execute(
            "INSERT INTO events (ts, type, parcel_id, compartment_id, detail)"
            " VALUES (?, ?, ?, ?, ?)",
            (_iso(event.ts), event.type.value, event.parcel_id, event.compartment_id, event.detail),
        )
        event.id = cur.lastrowid
        return event

    def list_events(
        self,
        limit: int = 100,
        types: Optional[list[EventType]] = None,
        since: Optional[datetime] = None,
        parcel_id: Optional[int] = None,
    ) -> list[Event]:
        """En yeni olaylar önce gelecek şekilde döner."""
        clauses, params = [], []
        if types:
            clauses.append(f"type IN ({','.join('?' * len(types))})")
            params += [t.value for t in types]
        if since:
            clauses.append("ts >= ?")
            params.append(_iso(since))
        if parcel_id is not None:
            clauses.append("parcel_id = ?")
            params.append(parcel_id)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self._execute(
            f"SELECT * FROM events {where} ORDER BY ts DESC, id DESC LIMIT ?",
            (*params, limit),
        ).fetchall()
        return [self._event(r) for r in rows]

    def count_events(self, type_: EventType, since: datetime) -> int:
        return self._execute(
            "SELECT COUNT(*) FROM events WHERE type = ? AND ts >= ?",
            (type_.value, _iso(since)),
        ).fetchone()[0]

    def all_event_times(self, types: list[EventType]) -> list[datetime]:
        """Tahmin için: verilen tipteki tüm olay zamanları (artan sırada)."""
        rows = self._execute(
            f"SELECT ts FROM events WHERE type IN ({','.join('?' * len(types))}) ORDER BY ts",
            tuple(t.value for t in types),
        ).fetchall()
        return [datetime.fromisoformat(r["ts"]) for r in rows]

    def reset(self, compartments: list[Compartment]) -> None:
        """Tüm paket ve olay kayıtlarını siler, gözleri sıfırlar (demo/test için)."""
        with self.transaction():
            self._execute("DELETE FROM events")
            self._execute("DELETE FROM parcels")
            self._execute("DELETE FROM compartments")
            self._execute("DELETE FROM sqlite_sequence")
            self.seed_compartments(compartments)
