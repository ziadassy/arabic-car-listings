"""SQLite storage with upsert keyed on the listing id."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    id TEXT PRIMARY KEY,
    source TEXT,
    url TEXT,
    title TEXT,
    year INTEGER,
    mileage_km INTEGER,
    price_egp INTEGER,
    location TEXT,
    specs_json TEXT,
    raw_text TEXT,
    first_seen TEXT,
    last_seen TEXT
);
CREATE INDEX IF NOT EXISTS listings_source_year ON listings (source, year);
"""


class ListingStore:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def upsert(self, listing: dict, now: str | None = None) -> None:
        stamp = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
        specs = listing.get("specs") or {}
        self.conn.execute(
            """
            INSERT INTO listings (id, source, url, title, year, mileage_km, price_egp,
                                  location, specs_json, raw_text, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                year = excluded.year,
                mileage_km = excluded.mileage_km,
                price_egp = excluded.price_egp,
                location = excluded.location,
                specs_json = excluded.specs_json,
                raw_text = excluded.raw_text,
                last_seen = excluded.last_seen
            """,
            (
                listing["id"],
                listing.get("source"),
                listing.get("url"),
                listing.get("title"),
                listing.get("year"),
                listing.get("mileage_km"),
                listing.get("price_egp"),
                listing.get("location"),
                json.dumps(specs, ensure_ascii=False, sort_keys=True),
                listing.get("raw_text"),
                stamp,
                stamp,
            ),
        )
        self.conn.commit()

    def get(self, listing_id: str):
        row = self.conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
        return dict(row) if row else None

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM listings").fetchone()[0]

    def close(self) -> None:
        self.conn.close()
