"""Tests voor de knowledge-component: FTS5-index en per-corpus zoekfunctie (#171).

Geen LLM, geen netwerk, geen echte PDFs: fixtures worden in een tmp-dir
aangemaakt. Dekt index-opbouw, per-corpus search, archief vs actueel,
herindexeren na documentwissel en foutpaden.
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from knowledge import index, search  # noqa: E402


@pytest.fixture()
def corpus_dir(tmp_path: Path) -> Path:
    """Maak een mini-corpus in tmp_path met knwu/, regio/, club/, archief/, review/."""
    root = tmp_path / "knowledge-documents"

    knwu = root / "knwu"
    knwu.mkdir(parents=True)
    (knwu / "TITEL_20-Jeugdwielrennen - ALGEMENE BEPALINGEN.md").write_text(
        "# ALGEMENE BEPALINGEN\n\n"
        "Jeugdlicenties worden verstrekt aan personen die lid zijn van een vereniging.\n"
        "KNWU Licentie U13: 5 t/m 12 jaar, deelname aan wedstrijden in Cat. 2 & 4.\n"
        "KNWU Licentie U17: 13 t/m 16 jaar, aanduiding U17 Nieuweling.\n"
        "Maximaal toegestaan verzet wegwielrennen jeugd: 5,90 meter voor U12.\n",
        encoding="utf-8",
    )
    (knwu / "Nationale_Besluiten - WEGWIELRENNEN.md").write_text(
        "# WEGWIELRENNEN\n\n"
        "Inschrijven voor een wedstrijd doe je via Mijn KNWU.\n"
        "Verzekering is verplicht bij deelname aan KNWU-wedstrijden.\n",
        encoding="utf-8",
    )

    regio = root / "regio"
    regio.mkdir(parents=True)
    (regio / "MNC Reglement Veldrijden 2025.md").write_text(
        "# MNC Veldrijden\n\n"
        "De MNC veldritcompetitie start om 10:00 uur op zaterdag.\n"
        "Puntentelling: 15 punten voor de winnaar.\n",
        encoding="utf-8",
    )

    club = root / "club"
    club.mkdir(parents=True)
    (club / "WTC Woerden - Contributietarieven 2026.md").write_text(
        "# Contributietarieven 2026\n\n"
        "Jeugdlidmaatschap kost 150 euro per jaar.\n"
        "Training op dinsdag- en donderdagavond van 18:00 tot 19:30.\n",
        encoding="utf-8",
    )
    (club / "Trainingen.md").write_text(
        "# Trainingen\n\n"
        "Jeugdtraining is op dinsdag en donderdag van 18:00 tot 19:30 uur.\n"
        "Afmelden kan via de groepsapp.\n",
        encoding="utf-8",
    )

    archief = root / "archief"
    archief.mkdir(parents=True)
    (archief / "TITEL_20-Jeugdwielrennen_20250921.md").write_text(
        "# OUDE VERSIE Titel 20 (2025)\n\n"
        "In de oude versie was het maximaal verzet 6,10 meter voor U12.\n"
        "De licentie U15 bestond toen nog als aparte categorie.\n",
        encoding="utf-8",
    )

    review = root / "review"
    review.mkdir(parents=True)
    (review / "opschoonrapport.md").write_text(
        "# Opschoonrapport\n\nDit rapport mag NOOIT in de index komen.\n",
        encoding="utf-8",
    )

    (root / "versions.json").write_text(
        json.dumps(
            {
                "knwu/TITEL_20-Jeugdwielrennen*.md": "2026-09-21",
                "knwu/Nationale_Besluiten*.md": "2026-09-18",
                "regio/MNC Reglement Veldrijden 2025.md": "2025-09-07",
                "club/WTC Woerden - Contributietarieven 2026.md": "2026-11-05",
                "club/Trainingen.md": "2026-11-05",
                "archief/TITEL_20-Jeugdwielrennen_20250921.md": "2025-09-21",
            }
        ),
        encoding="utf-8",
    )
    return root


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "knowledge.db"


# --- Index tests ---


def test_build_index_indexeert_alle_corpus_mappen(corpus_dir: Path, db_path: Path):
    count = index.build_index(db_path, corpus_dir)
    # 2 knwu + 1 regio + 2 club + 1 archief = 6; review wordt overgeslagen
    assert count == 6


def test_review_map_wordt_niet_geindexeerd(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    hits = search.search_corpus(db_path, "knwu", "opschoonrapport")
    assert hits == []


def test_kopjespad_is_indexed_in_schema(corpus_dir: Path, db_path: Path):
    """#176-E: kopjespad moet een geïndexeerde FTS5-kolom zijn (schema versie 3)."""
    index.build_index(db_path, corpus_dir)
    import sqlite3

    conn = sqlite3.connect(str(db_path))
    sql = conn.execute("SELECT sql FROM sqlite_master WHERE name='documents'").fetchone()[0]
    meta = dict(conn.execute("SELECT key, value FROM index_meta").fetchall())
    conn.close()
    assert "kopjespad UNINDEXED" not in sql, "kopjespad moet INDEXED zijn (#176)"
    assert "kopjespad" in sql
    assert meta.get("schema_version") == "3"


def test_document_chunks_geeft_alle_chunks_van_document(tmp_path: Path, db_path: Path):
    """#176-E: document_chunks geeft alle chunks van één document terug."""
    root = tmp_path / "knowledge-documents"
    club = root / "club"
    club.mkdir(parents=True)
    lange_tekst = "# Gedragscode\n\n" + "\n\n".join(
        f"## Sectie {i}\n\n" + ("tekst " * 200) for i in range(1, 6)
    )
    (club / "Gedragscode.md").write_text(lange_tekst, encoding="utf-8")
    (root / "versions.json").write_text(json.dumps({}), encoding="utf-8")
    index.build_index(db_path, root)
    chunks = search.document_chunks(db_path, "Gedragscode")
    assert len(chunks) > 1, "een lang document moet in meerdere chunks gesplitst zijn"
    assert all(c.document == "Gedragscode.md" for c in chunks)
    secties = {c.kopjespad for c in chunks}
    assert any("Sectie 3" in s for s in secties)


def test_archief_corpus_uit_archive_map(tmp_path: Path, db_path: Path):
    """#177-H: in de repo heet de archief-map `archive`; corpus `archief` moet die indexeren."""
    root = tmp_path / "knowledge-documents"
    archive = root / "archive"
    archive.mkdir(parents=True)
    (archive / "TITEL_20_20250921.md").write_text(
        "# OUDE VERSIE\n\nOud maximaal verzet was 6,10 meter.\n", encoding="utf-8"
    )
    (root / "versions.json").write_text(
        json.dumps({"archive/TITEL_20_20250921.md": "2025-09-21"}), encoding="utf-8"
    )
    index.build_index(db_path, root)
    hits = search.zoek_archief(db_path, "maximaal verzet 6,10")
    assert hits, "archief-corpus (map `archive`) moet geïndexeerd zijn"
    assert hits[0].corpus == "archief"


def test_versie_uit_versions_json_wordt_opgeslagen(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    hits = search.zoek_knwu(db_path, "licentie U13")
    assert hits
    assert all(h.version == "2026-09-21" for h in hits if "TITEL_20" in h.document)


def test_archief_bevat_oude_versie(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    hits = search.zoek_archief(db_path, "maximaal verzet 6,10")
    assert hits
    assert "OUDE VERSIE" in hits[0].snippet or "6,10" in hits[0].snippet


def test_actuele_corpus_bevat_alleen_actuele_versie(corpus_dir: Path, db_path: Path):
    """De oude versie (U15 als aparte categorie) mag NIET in het knwu-corpus voorkomen."""
    index.build_index(db_path, corpus_dir)
    hits = search.zoek_knwu(db_path, "U15 aparte categorie oude")
    assert hits == []
    # maar de actuele U13/U17 wel
    hits = search.zoek_knwu(db_path, "U13 U17 licentie jeugd")
    assert hits


# --- Search tests ---


def test_zoek_knwu_vindt_relevante_treffer(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    hits = search.zoek_knwu(db_path, "welke licentie voor 12 jaar jeugd")
    assert hits
    assert "Licentie U13" in hits[0].snippet or "U13" in hits[0].snippet


def test_zoek_regio_vindt_mnc_reglement(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    hits = search.zoek_regio(db_path, "veldritcompetitie start Zaterdag")
    assert hits
    assert "10:00" in hits[0].snippet


def test_zoek_club_vindt_contributie(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    hits = search.zoek_club(db_path, "contributietarieven 150 euro")
    assert hits
    assert "150" in hits[0].snippet


def test_zoek_archief_vindt_oude_regel(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    hits = search.zoek_archief(db_path, "welke licentie bestond in 2025 U15")
    assert hits
    assert "U15" in hits[0].snippet


def test_zoek_in_verkeerd_corpus_geeft_geen_archief_hits(corpus_dir: Path, db_path: Path):
    """Archief-content is alleen in archief te vinden, niet in knwu."""
    index.build_index(db_path, corpus_dir)
    assert search.zoek_knwu(db_path, "U15 oude categorie 2025") == []
    assert search.zoek_regio(db_path, "U15 oude categorie 2025") == []


def test_onbekend_corpus_gooit_fout(db_path: Path):
    with pytest.raises(ValueError, match="onbekend corpus"):
        search.search_corpus(db_path, "bogus", "test")


def test_lege_query_geeft_geen_hits(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    assert search.zoek_knwu(db_path, "") == []
    assert search.zoek_knwu(db_path, "de het een") == []  # alleen stopwoorden


def test_limit_beperkt_aantal_hits(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    hits = search.zoek_knwu(db_path, "licentie", limit=1)
    assert len(hits) <= 1


def test_exacte_waarde_met_leestekens_krijgt_voorrang(tmp_path: Path, db_path: Path):
    """#177-D: een query-term met cijfers/leestekens (bv. `11:30`) moet via een
    LIKE-substring-fallback de chunk met de letterlijke waarde bovenaan zetten,
    ook als FTS5 de losse tokens (`11`, `30`) in andere chunks hoger rankt."""
    root = tmp_path / "knowledge-documents"
    regio = root / "regio"
    regio.mkdir(parents=True)
    (regio / "ruis.md").write_text(
        "# Ruis\n\nEr zijn 11 renners en 30 minuten pauze. 30 minuten 11 renners 30 minuten.\n",
        encoding="utf-8",
    )
    (regio / "starttijden.md").write_text(
        "# Starttijden\n\nDe jeugd start om 11:30 uur.\n", encoding="utf-8"
    )
    (root / "versions.json").write_text(json.dumps({}), encoding="utf-8")
    index.build_index(db_path, root)
    hits = search.zoek_regio(db_path, "11:30", limit=1)
    assert hits, "er moet een treffer zijn"
    assert "11:30" in hits[0].snippet, f"exacte waarde moet bovenaan: {hits[0].snippet[:60]!r}"


def test_like_fallback_blijft_binnen_limit(tmp_path: Path, db_path: Path):
    """#177-D/Q16: merge van LIKE- en FTS5-hits dedupliceert per chunk en wordt
    afgetopt op `limit`."""
    root = tmp_path / "knowledge-documents"
    regio = root / "regio"
    regio.mkdir(parents=True)
    for i in range(8):
        (regio / f"doc{i}.md").write_text(
            f"# Doc {i}\n\nWaarde 11:30 in document {i}, plus 30 minuten en 11 renners.\n",
            encoding="utf-8",
        )
    (root / "versions.json").write_text(json.dumps({}), encoding="utf-8")
    index.build_index(db_path, root)
    hits = search.zoek_regio(db_path, "11:30", limit=3)
    assert len(hits) <= 3
    assert all("11:30" in h.snippet for h in hits)


def test_snippet_bevat_query_term(corpus_dir: Path, db_path: Path):
    index.build_index(db_path, corpus_dir)
    hits = search.zoek_club(db_path, "training dinsdag")
    assert hits
    assert "training" in hits[0].snippet.lower() or "dinsdag" in hits[0].snippet.lower()


# --- Chunking (#175) ---


def test_chunk_text_splitst_op_koppen_en_harde_lengte():
    content = "# A\n\n" + "woord " * 300 + "\n\n# B\n\nklein stukje"
    chunks = index.chunk_text(content, max_len=900)
    assert [k for k, _ in chunks] == ["A"] * (len(chunks) - 1) + ["B"]
    assert all(len(tekst) <= 900 for _, tekst in chunks)
    # de lange alinea is hard gesplitst, maar de tekst is niet verloren
    assert "woord" in chunks[0][1]
    assert chunks[-1] == ("B", "klein stukje")


def test_lang_document_wordt_gechunkt_en_diep_tekst_is_zichtbaar(tmp_path: Path, db_path: Path):
    """#175: een 85k-document als één row gaf alleen een 300-teken-snippet; na
    chunking is de hele chunk (incl. het antwoord diep in het doc) de snippet."""
    root = tmp_path / "knowledge-documents"
    knwu = root / "knwu"
    knwu.mkdir(parents=True)
    doc = (
        "# TITEL 20\n\n" + ("inleiding. " * 200)
        + "\n\n## Hoofdstuk 1\n\n" + ("inschrijfgelden nihil 3,50 euro bijschrijven 120 uur. " * 40)
    )
    (knwu / "Groot - doc.md").write_text(doc, encoding="utf-8")
    assert len(doc) > 3 * index.CHUNK_MAX_LEN  # ruim groter dan één chunk

    index.build_index(db_path, root)
    conn = index.connect(db_path)
    rows = conn.execute(
        "SELECT kopjespad, content FROM documents WHERE document = 'Groot - doc.md'"
    ).fetchall()
    conn.close()
    assert len(rows) > 1  # gechunkt, niet één row
    assert any(r["kopjespad"] == "TITEL 20›Hoofdstuk 1" for r in rows)

    hits = search.zoek_knwu(db_path, "inschrijfgelden nihil 3,50 bijschrijven")
    assert hits
    # het antwoord diep in het document zit nu in de snippet (was: buiten venster)
    assert "3,50" in hits[0].snippet
    assert "120 uur" in hits[0].snippet


def test_ensure_index_herbouwt_bij_oude_schema(corpus_dir: Path, db_path: Path):
    """Een index zonder schema_version (v1, zonder kopjespad) wordt bij
    ensure_index opnieuw opgebouwd — ook als de vingerafdruk gelijk is."""
    import sqlite3

    conn = sqlite3.connect(str(db_path))
    conn.executescript(
        "CREATE VIRTUAL TABLE documents USING fts5("
        "corpus UNINDEXED, document UNINDEXED, version UNINDEXED, content);"
        "CREATE TABLE index_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);"
    )
    fingerprint = index._index_fingerprint(corpus_dir, index._load_versions(corpus_dir))
    conn.execute("INSERT INTO index_meta VALUES ('fingerprint', ?)", (fingerprint,))
    conn.commit()
    conn.close()

    assert index.ensure_index(db_path, corpus_dir) is True  # schema_version ontbreekt -> rebuild
    hits = search.zoek_knwu(db_path, "licentie U13")
    assert hits
    assert hits[0].kopjespad == "ALGEMENE BEPALINGEN"  # uit de kop van het fixture-doc


# --- Herindexeren ---


def test_ensure_index_bouwt_initieel(corpus_dir: Path, db_path: Path):
    reindexed = index.ensure_index(db_path, corpus_dir)
    assert reindexed is True
    assert db_path.exists()


def test_ensure_index_slaat_over_bij_gelijke_fingerprint(corpus_dir: Path, db_path: Path):
    index.ensure_index(db_path, corpus_dir)
    reindexed = index.ensure_index(db_path, corpus_dir)
    assert reindexed is False


def test_herindexeren_na_documentwissel(corpus_dir: Path, db_path: Path):
    """Na een documentwissel (nieuw bestand + aangepaste versions.json) wordt automatisch herindexeerd."""
    index.build_index(db_path, corpus_dir)
    assert search.zoek_knwu(db_path, "nieuw reglement 2027") == []

    # documentwissel: voeg nieuw KNWU-document toe en update versions.json
    new_doc = corpus_dir / "knwu" / "Nationale_Besluiten_20270101 - NIEUW.md"
    new_doc.write_text(
        "# NIEUW REGLEMENT 2027\n\nDit reglement geldt vanaf 1 januari 2027.\n",
        encoding="utf-8",
    )
    versions = json.loads((corpus_dir / "versions.json").read_text(encoding="utf-8"))
    versions["knwu/Nationale_Besluiten_20270101 - *.md"] = "2027-01-01"
    (corpus_dir / "versions.json").write_text(json.dumps(versions), encoding="utf-8")

    # ensure_index detecteert de wijziging en herindexeert
    reindexed = index.ensure_index(db_path, corpus_dir)
    assert reindexed is True

    hits = search.zoek_knwu(db_path, "nieuw reglement 2027")
    assert hits
    assert "2027" in hits[0].snippet


def test_herindexeren_na_verwijdering(corpus_dir: Path, db_path: Path):
    """Na verwijdering van een document uit het corpus wordt de index bijgewerkt."""
    index.build_index(db_path, corpus_dir)
    assert search.zoek_regio(db_path, "puntentelling 15 punten") != []

    (corpus_dir / "regio" / "MNC Reglement Veldrijden 2025.md").unlink()

    reindexed = index.ensure_index(db_path, corpus_dir)
    assert reindexed is True
    assert search.zoek_regio(db_path, "puntentelling 15 punten") == []


# --- FTS query tests ---


def test_fts_query_filtert_stopwoorden():
    q = search._fts_query("Hoe laat start de training op dinsdag?")
    assert "hoe" not in q.lower()
    assert "training" in q.lower()
    assert "dinsdag" in q.lower()


def test_fts_query_lege_input():
    assert search._fts_query("") == ""
    assert search._fts_query("   ") == ""
