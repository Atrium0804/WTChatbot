"""Tests voor de performance-store (v2-7, #174): content-vrije meting per beurt
in de eigen SQLite. Volgt het feedback/conversation-store-testpatroon (opslag,
query, purge, geen content-lekkage)."""

import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from feedback import performance  # noqa: E402


def test_record_en_turns_geven_metingen_nieuwste_eerst(tmp_path):
    db = str(tmp_path / "perf.db")
    performance.init_db(db)
    performance.record_turn(
        db,
        conversation_id="c1",
        route="agent",
        precheck_ms=3.0,
        llm_ms=1200.0,
        tool_ms=45.0,
        llm_calls=2,
        first_output_ms=800.0,
        prompt_tokens=1500,
        completion_tokens=300,
        total_ms=1250.0,
    )
    performance.record_turn(
        db,
        conversation_id="c2",
        route="bypass",
        precheck_ms=1.0,
        llm_calls=0,
        total_ms=5.0,
    )
    rows = performance.turns(db)
    assert [r["route"] for r in rows] == ["bypass", "agent"]  # nieuwste eerst
    agent = rows[1]
    assert agent["conversation_id"] == "c1"
    assert agent["llm_calls"] == 2
    assert agent["llm_ms"] == 1200.0
    assert agent["tool_ms"] == 45.0
    assert agent["first_output_ms"] == 800.0
    assert agent["prompt_tokens"] == 1500
    assert agent["completion_tokens"] == 300
    assert agent["total_ms"] == 1250.0
    # bypass-beurt: 0 LLM-calls, geen token-/LLM-cijfers
    bypass = rows[0]
    assert bypass["llm_calls"] == 0
    assert bypass["llm_ms"] is None
    assert bypass["prompt_tokens"] is None


def test_mislukte_beurt_wordt_met_ok_0_vastgelegd(tmp_path):
    db = str(tmp_path / "perf.db")
    performance.init_db(db)
    performance.record_turn(
        db, conversation_id="c1", route="agent", ok=False, total_ms=900.0
    )
    row = performance.turns(db)[0]
    assert row["ok"] == 0
    assert row["total_ms"] == 900.0


def test_summary_geeft_p50_p90_over_geslaagde_beurten(tmp_path):
    db = str(tmp_path / "perf.db")
    performance.init_db(db)
    for i, total in enumerate([100.0, 200.0, 300.0, 400.0, 1000.0]):
        performance.record_turn(
            db,
            conversation_id=f"c{i}",
            route="agent",
            first_output_ms=total / 10,
            total_ms=total,
        )
    # een mislukte beurt telt niet mee in de latencies
    performance.record_turn(db, conversation_id="x", route="agent", ok=False, total_ms=9999.0)
    summary = performance.summary(db)
    assert summary["count"] == 5
    assert summary["total_ms_p50"] == 300.0
    assert summary["total_ms_p90"] == 1000.0
    assert summary["first_output_ms_p50"] == 30.0
    assert summary["first_output_ms_p90"] == 100.0


def test_summary_leeg_bij_geen_metingen(tmp_path):
    db = str(tmp_path / "perf.db")
    performance.init_db(db)
    summary = performance.summary(db)
    assert summary["count"] == 0
    assert summary["total_ms_p50"] is None
    assert summary["first_output_ms_p90"] is None


def test_summary_beperkt_tot_limit_meest_recente(tmp_path):
    db = str(tmp_path / "perf.db")
    performance.init_db(db)
    for i in range(10):
        performance.record_turn(db, conversation_id=f"c{i}", route="agent", total_ms=float(i))
    assert performance.summary(db, limit=5)["count"] == 5


def test_purge_verwijdert_metingen_ouder_dan_retentie(tmp_path):
    db = str(tmp_path / "perf.db")
    performance.init_db(db)
    old = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO turn_performance (timestamp, conversation_id, route, ok, total_ms)"
            " VALUES (?, 'c1', 'agent', 1, 100.0)",
            (old,),
        )
    performance.record_turn(db, conversation_id="c2", route="agent", total_ms=5.0)
    removed = performance.purge_old(db, retention_days=30)
    assert removed == 1
    assert [r["conversation_id"] for r in performance.turns(db)] == ["c2"]


def test_init_db_is_idempotent(tmp_path):
    db = str(tmp_path / "perf.db")
    performance.init_db(db)
    performance.record_turn(db, conversation_id="c1", route="agent", total_ms=1.0)
    performance.init_db(db)
    assert len(performance.turns(db)) == 1


def test_geen_gespreksinhoud_in_de_metingen(tmp_path):
    """De meting is content-vrij: alleen het conversation-id en cijfers."""
    db = str(tmp_path / "perf.db")
    performance.init_db(db)
    performance.record_turn(db, conversation_id="c1", route="agent", total_ms=1.0)
    with sqlite3.connect(db) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(turn_performance)")}
    assert "question" not in columns and "answer" not in columns and "text" not in columns
