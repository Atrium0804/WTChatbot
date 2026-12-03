"""Performance-meting per beurt (v2-7, #174): content-vrije cijfers in de eigen
SQLite, in het patroon van de feedback- en conversation-store.

Per beurt: de duur van de onderdelen (pre-check/lookups, LLM-calls, tools), het
aantal LLM-calls, het tokenverbruik, de route en het moment van de eerste
zichtbare output (basis voor de acceptatiegate "eerste fase < 3 s"). Geen vraag-,
antwoord- of tool-inhoud — dezelfde privacy-regel als de routing-traces.
Mislukte beurten worden met `ok = 0` vastgelegd; de samenvatting (p50/p90) rekent
alleen over geslaagde beurten.
Retentie: FEEDBACK_RETENTION_DAYS (30), daarna automatische purge — de meting is
content-vrij, maar volgt dezelfde cadans als de andere stores.
"""

import sqlite3
from datetime import datetime, timedelta, timezone

from db import connect

SCHEMA = """
CREATE TABLE IF NOT EXISTS turn_performance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    conversation_id TEXT NOT NULL,
    route TEXT NOT NULL,
    ok INTEGER NOT NULL DEFAULT 1,
    precheck_ms REAL,
    llm_ms REAL,
    tool_ms REAL,
    llm_calls INTEGER,
    first_output_ms REAL,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    total_ms REAL
);
"""


def init_db(db_path: str) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def record_turn(
    db_path: str,
    *,
    conversation_id: str,
    route: str,
    ok: bool = True,
    precheck_ms: float | None = None,
    llm_ms: float | None = None,
    tool_ms: float | None = None,
    llm_calls: int | None = None,
    first_output_ms: float | None = None,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
    total_ms: float | None = None,
) -> None:
    """Leg de meting van één beurt vast; alleen cijfers, nooit inhoud."""
    timestamp = datetime.now(timezone.utc).isoformat()
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO turn_performance (timestamp, conversation_id, route, ok, precheck_ms,"
            " llm_ms, tool_ms, llm_calls, first_output_ms, prompt_tokens, completion_tokens, total_ms)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                timestamp,
                conversation_id,
                route,
                int(ok),
                precheck_ms,
                llm_ms,
                tool_ms,
                llm_calls,
                first_output_ms,
                prompt_tokens,
                completion_tokens,
                total_ms,
            ),
        )


def turns(db_path: str, limit: int = 200) -> list[dict]:
    """De meest recente metingen, nieuwste eerst."""
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM turn_performance ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def _percentile(sorted_values: list[float], fraction: float) -> float | None:
    """Nearest-rank percentiel over gesorteerde waarden; None bij lege invoer."""
    if not sorted_values:
        return None
    index = min(len(sorted_values) - 1, round(fraction * len(sorted_values) - 0.5))
    return sorted_values[max(0, index)]


def summary(db_path: str, limit: int = 200) -> dict:
    """Latency-samenvatting over de laatste `limit` geslaagde beurten: p50/p90
    van de totale duur en van de eerste zichtbare output (acceptatiegate
    "eerste fase < 3 s"). Zonder metingen zijn de percentielen None."""
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT total_ms, first_output_ms FROM turn_performance"
            " WHERE ok = 1 ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    totals = sorted(row["total_ms"] for row in rows if row["total_ms"] is not None)
    firsts = sorted(row["first_output_ms"] for row in rows if row["first_output_ms"] is not None)
    return {
        "count": len(rows),
        "total_ms_p50": _percentile(totals, 0.50),
        "total_ms_p90": _percentile(totals, 0.90),
        "first_output_ms_p50": _percentile(firsts, 0.50),
        "first_output_ms_p90": _percentile(firsts, 0.90),
    }


def purge_old(db_path: str, retention_days: int) -> int:
    """Verwijder metingen ouder dan de retentie; geef aantal verwijderde regels."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat()
    with connect(db_path) as conn:
        cur = conn.execute("DELETE FROM turn_performance WHERE timestamp < ?", (cutoff,))
        return cur.rowcount
