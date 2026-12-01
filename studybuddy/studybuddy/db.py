"""SQLite storage. Only scheduling state lives here; card text is a cache of
the vault and is rebuilt on every sync."""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    note_key     TEXT NOT NULL,
    card_id      TEXT NOT NULL,
    source       TEXT NOT NULL,
    title        TEXT NOT NULL,
    note_date    TEXT NOT NULL,
    domain       TEXT NOT NULL,
    lang         TEXT NOT NULL,
    context      TEXT NOT NULL,
    fact         TEXT NOT NULL,
    highlight    INTEGER NOT NULL DEFAULT 0,
    unverified   INTEGER NOT NULL DEFAULT 0,
    in_vault     INTEGER NOT NULL DEFAULT 1,
    status       TEXT NOT NULL DEFAULT 'new',
    interval     REAL NOT NULL DEFAULT 0,
    due          TEXT,
    shown_count  INTEGER NOT NULL DEFAULT 0,
    last_item_id INTEGER,
    PRIMARY KEY (note_key, card_id)
);
CREATE TABLE IF NOT EXISTS sends (
    id         INTEGER PRIMARY KEY,
    sent_on    TEXT NOT NULL UNIQUE,
    sent_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS send_items (
    id            INTEGER PRIMARY KEY,
    send_id       INTEGER NOT NULL REFERENCES sends(id),
    note_key      TEXT NOT NULL,
    card_id       TEXT NOT NULL,
    position      INTEGER NOT NULL,
    prev_status   TEXT NOT NULL,
    prev_interval REAL NOT NULL,
    action        TEXT,
    acted_at      TEXT
);
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, isolation_level=None, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    return conn


def get_meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute("INSERT INTO meta(key, value) VALUES (?, ?) "
                 "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))
