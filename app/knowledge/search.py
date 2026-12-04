"""Zoekfunctie per corpus over de FTS5-index (#171).

Elke corpus heeft een eigen zoekfunctie (`zoek_knwu`, `zoek_regio`,
`zoek_club`, `zoek_archief`) die relevante treffers geeft op typische
vragen. De functies zijn pure functions over de SQLite-index — los van
de LLM, testbaar tegen fixtures.

Bronvolgorde (zie #167 user story 9-12): KNWU-vragen uit knwu (fallback
kenniscentrum), regio-vragen eerst regio dan knwu, club-vragen
uitsluitend club, archief-vragen uitsluitend archief.
"""

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from knowledge.index import CORPORA, connect

# Stopwoorden die in FTS5-queries tot te brede treffers leiden.
_STOPWORDS = {
    "de", "het", "een", "van", "in", "op", "aan", "bij", "met", "voor",
    "door", "tot", "uit", "over", "onder", "boven", "na", "voor",
    "wat", "welke", "hoe", "waar", "wanneer", "kan", "mag", "moet",
    "is", "zijn", "wordt", "worden", "heeft", "hebben",
}


@dataclass(frozen=True)
class SearchHit:
    """Een zoekresultaat met bronmetadata. `kopjespad` is het kopjespad van de
    chunk binnen het document (#175, leeg bij tekst zonder koppen)."""

    corpus: str
    document: str
    version: str
    snippet: str
    rank: float
    kopjespad: str = ""


def _fts_query(user_query: str) -> str:
    """Vertaal een vrije vraag naar een FTS5 MATCH-query.

    Woorden worden met OR gekoppeld (recall boven precisie; bm25 rangschikt),
    stopwoorden en leestekens worden weggefilterd. Lege query geeft lege
    string (geen matches).
    """
    words = re.findall(r"[a-zà-ÿ0-9]+", user_query.lower())
    terms = [w for w in words if w not in _STOPWORDS and len(w) > 1]
    if not terms:
        cleaned = re.sub(r"[^a-zà-ÿ0-9\s]", " ", user_query.lower()).strip()
        return f'"{cleaned}"' if cleaned else ""
    return " OR ".join(f'"{t}"' for t in terms)


def _snippet(content: str, query_terms: list[str], max_len: int = 1200) -> str:
    """Maak een leesbaar snippet rond de eerste treffer.

    #175: content is een chunk (max. `index.CHUNK_MAX_LEN`), dus bij een chunk
    binnen de max_len gaat de hele chunk terug — het model ziet het hele
    antwoord, niet alleen een venster rond de eerste match.
    """
    if len(content) <= max_len:
        return content.strip()
    lower = content.lower()
    best_pos = -1
    for term in query_terms:
        pos = lower.find(term)
        if pos != -1 and (best_pos == -1 or pos < best_pos):
            best_pos = pos
    if best_pos == -1:
        return content[:max_len].strip() + ("…" if len(content) > max_len else "")
    start = max(0, best_pos - 80)
    end = min(len(content), best_pos + max_len - 80)
    snippet = content[start:end].strip()
    if start > 0:
        snippet = "…" + snippet
    if end < len(content):
        snippet = snippet + "…"
    return snippet


def search_corpus(
    db_path: str | Path,
    corpus: str,
    query: str,
    *,
    limit: int = 10,
) -> list[SearchHit]:
    """Zoek in één corpus binnen de FTS5-index.

    `corpus` is een van knwu, regio, club, archief. Geeft treffers
    gesorteerd op FTS5-rank (relevantie).
    """
    if corpus not in CORPORA:
        raise ValueError(f"onbekend corpus: {corpus!r}; kies uit {CORPORA}")

    fts = _fts_query(query)
    if not fts:
        return []

    query_terms = [w for w in re.findall(r"[a-zà-ÿ0-9]+", query.lower()) if len(w) > 1]

    conn = connect(db_path)
    try:
        rows = conn.execute(
            """
            SELECT corpus, document, version, kopjespad, content,
                   bm25(documents) AS rank
            FROM documents
            WHERE documents MATCH ? AND corpus = ?
            ORDER BY rank
            LIMIT ?
            """,
            (fts, corpus, limit),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()

    return [
        SearchHit(
            corpus=row["corpus"],
            document=row["document"],
            version=row["version"],
            snippet=_snippet(row["content"], query_terms),
            rank=row["rank"],
            kopjespad=row["kopjespad"] or "",
        )
        for row in rows
    ]


def zoek_knwu(db_path: str | Path, query: str, *, limit: int = 10) -> list[SearchHit]:
    """Zoek in het KNWU-corpus (Titel 20, Nationale Besluiten, Handboek Veldrijden)."""
    return search_corpus(db_path, "knwu", query, limit=limit)


def zoek_regio(db_path: str | Path, query: str, *, limit: int = 10) -> list[SearchHit]:
    """Zoek in het regio-corpus (MNC reglementen)."""
    return search_corpus(db_path, "regio", query, limit=limit)


def zoek_club(db_path: str | Path, query: str, *, limit: int = 10) -> list[SearchHit]:
    """Zoek in het club-corpus (WTC Woerden documenten, ZMC)."""
    return search_corpus(db_path, "club", query, limit=limit)


def zoek_archief(db_path: str | Path, query: str, *, limit: int = 10) -> list[SearchHit]:
    """Zoek in het archief (oude versies van KNWU-documenten)."""
    return search_corpus(db_path, "archief", query, limit=limit)
