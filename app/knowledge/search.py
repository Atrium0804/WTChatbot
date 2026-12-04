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


# Woorden in een query met een cijfer én een leesteken (bv. `11:30`, `6,10`,
# `070-1900`) zijn exacte waarden: de FTS5-tokenizer splitst ze op het
# leesteken, waardoor de losse tokens in ruis-chunks hoger kunnen ranken.
# Zulke termen krijgen een LIKE-substring-boost (#177-D). Zuiver alfanumerieke
# termen (bv. `U12`) niet: daarvoor werkt de FTS5-tokenizer wél.
_EXACT_TERM_RE = re.compile(r"[0-9]")
_EXACT_TERM_PUNCT_RE = re.compile(r"[:.,\-/€%]")


def _exact_terms(query: str) -> list[str]:
    """Woorden uit de query met een cijfer én leesteken (exacte waarden)."""
    return [
        w
        for w in query.split()
        if _EXACT_TERM_RE.search(w) and _EXACT_TERM_PUNCT_RE.search(w)
    ]


def _like_escape(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_corpus(
    db_path: str | Path,
    corpus: str,
    query: str,
    *,
    limit: int = 10,
    use_like: bool = True,
) -> list[SearchHit]:
    """Zoek in één corpus binnen de FTS5-index.

    `corpus` is een van knwu, regio, club, archief. Geeft treffers
    gesorteerd op relevantie: eerst exacte-woocommerce (LIKE-substring) hits
    voor termen met cijfers/leestekens, dan FTS5-bm25 hits; gededupliceerd
    per chunk en afgetopt op `limit` (#177-D/Q16). Met `use_like=False` geen
    LIKE-fallback (baseline voor eval/retrieval_check.py).
    """
    if corpus not in CORPORA:
        raise ValueError(f"onbekend corpus: {corpus!r}; kies uit {CORPORA}")

    fts = _fts_query(query)
    exact = _exact_terms(query) if use_like else []
    if not fts and not exact:
        return []

    query_terms = [w for w in re.findall(r"[a-zà-ÿ0-9]+", query.lower()) if len(w) > 1]

    conn = connect(db_path)
    try:
        # 1. FTS5-bm25 candidates (ruimer dan limit, zodat een boost kan promote).
        fts_rows: list = []
        if fts:
            try:
                fts_rows = conn.execute(
                    """
                    SELECT rowid, corpus, document, version, kopjespad, content,
                           bm25(documents) AS rank
                    FROM documents
                    WHERE documents MATCH ? AND corpus = ?
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (fts, corpus, limit * 3),
                ).fetchall()
            except sqlite3.OperationalError:
                fts_rows = []

        # 2. Chunks met een letterlijke exacte waarde (LIKE-substring) boosten
        #    binnen de FTS5-candidates (#177-D); pas als FTS5 te weinig hits
        #    geeft, worden pure LIKE-treffers appended (nooit ten koste van
        #    FTS5-hits binnen de limit).
        like_ids: set[int] = set()
        for term in exact:
            rows = conn.execute(
                """
                SELECT rowid FROM documents
                WHERE corpus = ? AND content LIKE ? ESCAPE '\\'
                """,
                (corpus, f"%{_like_escape(term)}%"),
            ).fetchall()
            like_ids.update(r["rowid"] for r in rows)

        merged: dict[int, SearchHit] = {}
        for row in fts_rows:
            rank = row["rank"]
            if row["rowid"] in like_ids:
                rank = rank * 2  # bm25-rank is negatief: lager = beter
            merged[row["rowid"]] = SearchHit(
                corpus=row["corpus"],
                document=row["document"],
                version=row["version"],
                snippet=_snippet(row["content"], query_terms),
                rank=rank,
                kopjespad=row["kopjespad"] or "",
            )

        if exact and len(merged) < limit:
            for term in exact:
                rows = conn.execute(
                    """
                    SELECT rowid, corpus, document, version, kopjespad, content
                    FROM documents
                    WHERE corpus = ? AND content LIKE ? ESCAPE '\\'
                    """,
                    (corpus, f"%{_like_escape(term)}%"),
                ).fetchall()
                for row in rows:
                    if row["rowid"] not in merged:
                        merged[row["rowid"]] = SearchHit(
                            corpus=row["corpus"],
                            document=row["document"],
                            version=row["version"],
                            snippet=_snippet(row["content"], [term.lower()]),
                            # pure-LIKE-treffers sorteren achter alle FTS5-hits
                            rank=float("inf"),
                            kopjespad=row["kopjespad"] or "",
                        )
                    if len(merged) >= limit:
                        break
                if len(merged) >= limit:
                    break
    finally:
        conn.close()

    hits = sorted(merged.values(), key=lambda h: h.rank)
    return hits[:limit]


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


def document_chunks(
    db_path: str | Path,
    document: str,
    *,
    corpus: str | None = None,
    limit: int = 100,
) -> list[SearchHit]:
    """Geef alle chunks van één document terug (#176-E, tool `lees_document`).

    `document` matcht als substring van de documentnaam (bv. "Gedragscode"),
    optioneel binnen één `corpus`. Geeft de chunks in documentvolgorde.
    """
    conn = connect(db_path)
    try:
        if corpus is not None:
            if corpus not in CORPORA:
                raise ValueError(f"onbekend corpus: {corpus!r}; kies uit {CORPORA}")
            rows = conn.execute(
                """
                SELECT corpus, document, version, kopjespad, content, 0.0 AS rank
                FROM documents
                WHERE document LIKE ? ESCAPE '\\' AND corpus = ?
                ORDER BY rowid
                LIMIT ?
                """,
                (f"%{_like_escape(document)}%", corpus, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT corpus, document, version, kopjespad, content, 0.0 AS rank
                FROM documents
                WHERE document LIKE ? ESCAPE '\\'
                ORDER BY rowid
                LIMIT ?
                """,
                (f"%{_like_escape(document)}%", limit),
            ).fetchall()
    finally:
        conn.close()

    return [
        SearchHit(
            corpus=row["corpus"],
            document=row["document"],
            version=row["version"],
            snippet=row["content"].strip(),
            rank=row["rank"],
            kopjespad=row["kopjespad"] or "",
        )
        for row in rows
    ]
