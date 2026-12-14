"""
core/vault.py
Stores session results (targets seen, captures, scores, report metadata)
in a local SQLite file. Works identically for live and simulated sessions
(each row is tagged with a `mode` column so simulated data never mixes
into a "real" report by accident).
"""
import json
import sqlite3
import time
from contextlib import contextmanager

from core.config import VAULT_DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at REAL,
    mode TEXT CHECK(mode IN ('live','simulation')),
    notes TEXT
);

CREATE TABLE IF NOT EXISTS targets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER,
    bssid TEXT,
    essid TEXT,
    channel INTEGER,
    encryption TEXT,
    signal INTEGER,
    wps INTEGER,
    score REAL,
    raw_json TEXT,
    FOREIGN KEY(session_id) REFERENCES sessions(id)
);

CREATE TABLE IF NOT EXISTS captures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_id INTEGER,
    capture_type TEXT,      -- 'handshake' | 'pmkid' | 'simulated'
    file_path TEXT,
    captured_at REAL,
    FOREIGN KEY(target_id) REFERENCES targets(id)
);
"""


@contextmanager
def _conn():
    conn = sqlite3.connect(VAULT_DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def start_session(mode: str, notes: str = "") -> int:
    assert mode in ("live", "simulation")
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO sessions (started_at, mode, notes) VALUES (?,?,?)",
            (time.time(), mode, notes),
        )
        return cur.lastrowid


def add_target(session_id: int, target: dict) -> int:
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO targets
               (session_id, bssid, essid, channel, encryption, signal, wps, score, raw_json)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                session_id,
                target.get("bssid"),
                target.get("essid"),
                target.get("channel"),
                target.get("encryption"),
                target.get("signal"),
                int(bool(target.get("wps"))),
                target.get("score"),
                json.dumps(target),
            ),
        )
        return cur.lastrowid


def add_capture(target_id: int, capture_type: str, file_path: str) -> int:
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO captures (target_id, capture_type, file_path, captured_at)
               VALUES (?,?,?,?)""",
            (target_id, capture_type, file_path, time.time()),
        )
        return cur.lastrowid


def list_sessions():
    with _conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM sessions ORDER BY id DESC")]


def list_targets(session_id: int):
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM targets WHERE session_id=? ORDER BY score DESC", (session_id,)
        )]


def list_captures(target_id: int):
    with _conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM captures WHERE target_id=? ORDER BY captured_at DESC", (target_id,)
        )]
