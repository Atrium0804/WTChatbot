"""Gedeelde SQLite-hulp voor de stores (feedback-store, conversation-store):
connectie met parent-mappen en rij-dict-access, zelfde gedrag voor allebei."""

import sqlite3
from pathlib import Path


def connect(db_path: str) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn
