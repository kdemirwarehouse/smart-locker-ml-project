"""Bilgi tabanı: SQLite (bellekte ya da dosyada) üzerinde kayıtlar ve arama indeksi."""

from __future__ import annotations

import sqlite3
import threading
from importlib import resources
from pathlib import Path
from typing import Iterable, Optional

from .chunking import chunk_text
from .config import DATA_DIR
from .ingest import Entry, iter_entries
from .textnorm import stem, tokens


def index_text(text: str) -> str:
    """İndekse yazılacak katlanmış + kökleştirilmiş sözcük dizisi."""
    return " ".join(stem(t) for t in tokens(text))


class Database:
    def __init__(self, path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._lock = threading.RLock()
        schema = resources.files("seyyah").joinpath("schema.sql").read_text(encoding="utf-8")
        with self._lock:
            self._conn.executescript(schema)
            self._conn.commit()

    @classmethod
    def build(cls, data_dir: Path = DATA_DIR, path: str = ":memory:") -> "Database":
        """Veri dosyalarını okuyup indeksi kurar. Statik veri olduğu için açılışta bellekte yapılır."""
        db = cls(path)
        db.load(iter_entries(data_dir))
        return db

    def load(self, entries: Iterable[Entry]) -> None:
        with self._lock, self._conn:
            for e in entries:
                cur = self._conn.execute(
                    "INSERT INTO entries (city, category, title, text, source_url) VALUES (?,?,?,?,?)",
                    (e.city, e.category, e.title, e.text, e.source_url),
                )
                entry_id = cur.lastrowid
                title_idx = index_text(e.title)
                for i, chunk in enumerate(chunk_text(e.text)):
                    c = self._conn.execute(
                        "INSERT INTO chunks (entry_id, idx, text) VALUES (?,?,?)", (entry_id, i, chunk)
                    )
                    self._conn.execute(
                        "INSERT INTO chunk_fts (rowid, title, body) VALUES (?,?,?)",
                        (c.lastrowid, title_idx, index_text(chunk)),
                    )

    def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    def stats(self) -> dict:
        rows = self.query("SELECT city, category, COUNT(*) n FROM entries GROUP BY city, category")
        total = self.query("SELECT COUNT(*) n FROM entries")[0]["n"]
        chunks = self.query("SELECT COUNT(*) n FROM chunks")[0]["n"]
        return {
            "entries": total,
            "chunks": chunks,
            "by_city_category": {f"{r['city']}/{r['category']}": r["n"] for r in rows},
        }

    def get_entry(self, entry_id: int) -> Optional[sqlite3.Row]:
        rows = self.query("SELECT * FROM entries WHERE id = ?", (entry_id,))
        return rows[0] if rows else None

    def entries(self, city: Optional[str] = None, category: Optional[str] = None) -> list[sqlite3.Row]:
        clauses, params = [], []
        if city:
            clauses.append("city = ?")
            params.append(city)
        if category:
            clauses.append("category = ?")
            params.append(category)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return self.query(f"SELECT * FROM entries {where} ORDER BY id", tuple(params))
