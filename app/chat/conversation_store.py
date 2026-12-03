"""SQLite-opslag voor de volledige gesprekshistorie van de v2-flow (v2-6, #173;
ADR-0011). Elke beurt (vraag + antwoord) staat per conversatie in de
conversation_turns-tabel; de turn-loop krijgt eerdere beurten uit deze store
mee, zodat vervolgvragen context behouden zonder enige platformconversatie-id.

Privacy (zelfde afspraak als de feedback-store): retentie van
CONVERSATION_RETENTION_DAYS (standaard 2 dagen — korter dan de 30 dagen van de
feedback-store, want een gesprek leeft maar één browsersessie), daarna purge —
op gespreksniveau, zodat een actief gesprek zijn eerdere beurten behoudt. De
purge draait op dezelfde cadans als de feedback-retentie: bij het opstarten,
bij elke feedback-POST en periodiek via de purge-lus (PURGE_INTERVAL_SECONDS).
Content-vrije tracing (feedback/tracing.py) raakt deze
store niet: de traces van de v2-flow bevatten geen vraag- of antwoordtekst (#149).
"""

import sqlite3
from datetime import datetime, timedelta, timezone

from db import connect

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversation_turns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    UNIQUE (conversation_id, seq)
);
"""


def save_turn(db_path: str, conversation_id: str, *, question: str, answer: str) -> None:
    """Sla één beurt op; seq loopt per conversatie op en maakt de volgorde
    deterministisch, ook als twee beurten binnen dezelfde seconde vallen.
    Bij een gelijktijdige beurt op hetzelfde gesprek (beide lezen dezelfde
    MAX(seq)) verliest de eerste insert de UNIQUE-wedstrijd: dan opnieuw
    proberen — de volgende poging ziet de gewonnen seq."""
    timestamp = datetime.now(timezone.utc).isoformat()
    for attempt in range(3):
        try:
            with connect(db_path) as conn:
                conn.execute(
                    "INSERT INTO conversation_turns (conversation_id, seq, question, answer, timestamp)"
                    " SELECT ?, COALESCE(MAX(seq), 0) + 1, ?, ?, ?"
                    " FROM conversation_turns WHERE conversation_id = ?",
                    (conversation_id, question, answer, timestamp, conversation_id),
                )
            return
        except sqlite3.IntegrityError:
            if attempt == 2:
                raise


def init_db(db_path: str) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def turns(db_path: str, conversation_id: str) -> list[dict]:
    """De beurten van een conversatie, oudste eerst."""
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT question, answer FROM conversation_turns"
            " WHERE conversation_id = ? ORDER BY seq",
            (conversation_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def purge_old(db_path: str, retention_days: int) -> int:
    """Verwijder gesprekken waarvan de laatste beurt ouder is dan de retentie;
    geef het aantal verwijderde beurten terug. Zelfde patroon als de
    feedback-retentie (feedback/store.py), maar op gespreksniveau."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat()
    with connect(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM conversation_turns WHERE conversation_id IN ("
            "  SELECT conversation_id FROM conversation_turns"
            "  GROUP BY conversation_id HAVING MAX(timestamp) < ?)",
            (cutoff,),
        )
        return cur.rowcount
