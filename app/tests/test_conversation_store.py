"""Tests voor de conversation-store (v2-6, #173): alle beurten van een gesprek
in de eigen SQLite, purge op gespreksniveau onder de retentie (default 2 dagen,
afwijkend van de 30 dagen van de feedback-retentie).
Volgt het feedback-store-testpatroon (opslag, purge, geen content-lekkage)."""

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from chat import conversation_store


def _insert_turn(conn: sqlite3.Connection, conv: str, seq: int, question: str, answer: str, timestamp: str) -> None:
    conn.execute(
        "INSERT INTO conversation_turns (conversation_id, seq, question, answer, timestamp)"
        " VALUES (?, ?, ?, ?, ?)",
        (conv, seq, question, answer, timestamp),
    )


def test_save_turn_en_turns_geeft_beurten_oudste_eerst(tmp_path):
    db = str(tmp_path / "conv.db")
    conversation_store.init_db(db)
    conversation_store.save_turn(db, "c1", question="Hoe zit het met de verzekering?", answer="Verplicht.")
    conversation_store.save_turn(db, "c1", question="En voor trainingen?", answer="Ook verplicht.")
    turns = conversation_store.turns(db, "c1")
    assert [(t["question"], t["answer"]) for t in turns] == [
        ("Hoe zit het met de verzekering?", "Verplicht."),
        ("En voor trainingen?", "Ook verplicht."),
    ]


def test_turns_leeg_bij_onbekende_conversatie(tmp_path):
    db = str(tmp_path / "conv.db")
    conversation_store.init_db(db)
    assert conversation_store.turns(db, "onbekend") == []


def test_turns_van_verschillende_conversaties_gaan_niet_door_elkaar(tmp_path):
    db = str(tmp_path / "conv.db")
    conversation_store.init_db(db)
    conversation_store.save_turn(db, "c1", question="vraag A", answer="antwoord A")
    conversation_store.save_turn(db, "c2", question="vraag B", answer="antwoord B")
    assert conversation_store.turns(db, "c1") == [{"question": "vraag A", "answer": "antwoord A"}]
    assert conversation_store.turns(db, "c2") == [{"question": "vraag B", "answer": "antwoord B"}]


def test_purge_verwijdert_gesprekken_ouder_dan_retentie(tmp_path):
    db = str(tmp_path / "conv.db")
    conversation_store.init_db(db)
    old = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
    fresh = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(db) as conn:
        _insert_turn(conn, "oud", 1, "oude vraag", "oud antwoord", old)
        # een actief gesprek met zowel oude als nieuwe beurten blijft intact
        _insert_turn(conn, "actief", 1, "eerdere vraag", "eerder antwoord", old)
        _insert_turn(conn, "actief", 2, "nieuwe vraag", "nieuw antwoord", fresh)
    removed = conversation_store.purge_old(db, retention_days=30)
    assert removed == 1
    assert conversation_store.turns(db, "oud") == []
    assert [(t["question"], t["answer"]) for t in conversation_store.turns(db, "actief")] == [
        ("eerdere vraag", "eerder antwoord"),
        ("nieuwe vraag", "nieuw antwoord"),
    ]


def test_init_db_is_idempotent(tmp_path):
    db = str(tmp_path / "conv.db")
    conversation_store.init_db(db)
    conversation_store.save_turn(db, "c1", question="vraag", answer="antwoord")
    conversation_store.init_db(db)
    assert len(conversation_store.turns(db, "c1")) == 1


def test_save_turn_herstelt_van_gelijktijdige_insert(tmp_path):
    """#173: twee gelijktijdige beurten lezen dezelfde MAX(seq); de verliezer van
    de UNIQUE-wedstrijd moet opnieuw proberen en dan de gewonnen seq pakken.
    Gesimuleerd: de concurrentie-beurt bezet de volgende seq vóór de retry."""
    db = str(tmp_path / "conv.db")
    conversation_store.init_db(db)
    conversation_store.save_turn(db, "c1", question="eerste", answer="a1")
    with sqlite3.connect(db) as conn:
        _insert_turn(conn, "c1", 2, "concurrentie", "a2", "nu")
    conversation_store.save_turn(db, "c1", question="derde", answer="a3")
    assert [t["question"] for t in conversation_store.turns(db, "c1")] == [
        "eerste", "concurrentie", "derde",
    ]
