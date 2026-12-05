"""FTS5-index over de opgeschoonde versies van het eigen corpus (#171).

Bouwt een SQLite FTS5-index uit de documenten-pipeline-uitvoer in
`knowledge-documents/`. Per corpus (knwu, regio, club, archief) worden
alle tekstbestanden geïndexeerd; de review-map wordt overgeslagen.
Zichtbare revisies (doorhalingen, rode tekst) zijn al uit de opgeschoonde
markdown geweerd door `scripts/clean_pdf.py` — alleen die versies worden
geïndexeerd.

Herindexeren na een documentwissel werkt automatisch: de index wordt
opnieuw opgebouwd zodra een bronbestand wijzigt (mtime) of `versions.json`
verandert.

#175: documenten worden bij het indexeren in chunks gesplitst per kopjespad
(`chunk_text`, max. `CHUNK_MAX_LEN` tekens), zodat een FTS5-treffer een hele
chunk als snippet teruggeeft in plaats van een klein venster in een heel document.
Het schema-versienummer (`SCHEMA_VERSION`) forceert een rebuild van oude indexen.
"""

import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

CORPORA = ("knwu", "regio", "club", "archief")

# Mappen binnen knowledge-documents/ die géén corpus zijn.
_SKIP_DIRS = {"review"}

# Versie van het index-schema; bij wijziging wordt de index opnieuw opgebouwd
# (een bestaande db zonder deze key of met een oude waarde forceert een rebuild).
# v3 (#176): kopjespad is een geïndexeerde FTS5-kolom (was UNINDEXED).
SCHEMA_VERSION = "3"

# Maximale chunk-lengte bij het indexeren (#175): documenten worden per
# kopjespad in stukken van rond deze lengte gesplitst, zodat een FTS5-treffer
# een hele chunk (lees: het hele antwoord) als snippet teruggeeft — in plaats
# van een 300-teken-venster in een document van 85k tekens.
CHUNK_MAX_LEN = 900

_SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS documents USING fts5(
    corpus UNINDEXED,
    document UNINDEXED,
    version UNINDEXED,
    kopjespad,
    content
);
CREATE TABLE IF NOT EXISTS index_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


@dataclass(frozen=True)
class IndexedDocument:
    """Een geïndexeerd document met zijn bronmetadata."""

    corpus: str
    document: str
    version: str
    content: str


# Mapnaam per corpus die afwijkt van de corpusnaam: in de repo heet de
# archief-map `archive` (#177-H); de corpusnaam blijft `archief`.
_CORPUS_DIR_NAMES = {"archief": "archive"}


def _corpus_dirs(corpus_root: Path) -> dict[str, Path]:
    """Map corpusnaam → pad, voor de vier corpusmappen onder `corpus_root`.

    Probeert eerst de afgebeelde mapnaam (bv. `archive`), dan de corpusnaam
    zelf (bv. `archief`), zodat beide namen werken.
    """
    result: dict[str, Path] = {}
    for corpus in CORPORA:
        for name in (_CORPUS_DIR_NAMES.get(corpus, corpus), corpus):
            candidate = corpus_root / name
            if candidate.is_dir():
                result[corpus] = candidate
                break
    return result


def _read_text(path: Path) -> str:
    """Lees een tekstbestand; bij PDF extraheert pymupdf de tekst."""
    if path.suffix.lower() == ".pdf":
        try:
            import pymupdf

            doc = pymupdf.open(path)
            pages = [str(page.get_text()) for page in doc]
            doc.close()
            return "\n".join(pages)
        except Exception:
            return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _version_for(path: Path, versions: dict[str, str]) -> str:
    """Versiedatum uit versions.json; anders 'onbekend'.

    Patronen in versions.json hebben vorm "map/bestandsnaam*.md"; we matchen
    op het begin van de bestandsnaam (na de map) met wildcard-ondersteuning.
    """
    name = path.name
    for pattern, version in versions.items():
        base = pattern.split("/", 1)[-1] if "/" in pattern else pattern
        # zet wildcard om naar regex: * -> .*
        regex = "^" + re.escape(base).replace(r"\*", ".*") + "$"
        if re.match(regex, name, re.IGNORECASE):
            return version
    return "onbekend"


def _collect_documents(corpus_root: Path, versions: dict[str, str]) -> list[IndexedDocument]:
    """Verzamel alle te indexeren documenten uit de corpusmappen."""
    docs: list[IndexedDocument] = []
    for corpus, directory in _corpus_dirs(corpus_root).items():
        for path in sorted(directory.rglob("*")):
            if not path.is_file():
                continue
            if any(part in _SKIP_DIRS for part in path.relative_to(corpus_root).parts):
                continue
            if path.suffix.lower() not in (".md", ".pdf", ".txt"):
                continue
            content = _read_text(path)
            if not content.strip():
                continue
            docs.append(
                IndexedDocument(
                    corpus=corpus,
                    document=path.name,
                    version=_version_for(path, versions),
                    content=content,
                )
            )
    return docs


def _load_versions(corpus_root: Path) -> dict[str, str]:
    versions_path = corpus_root / "versions.json"
    if versions_path.exists():
        return json.loads(versions_path.read_text(encoding="utf-8"))
    return {}


def _index_fingerprint(corpus_root: Path, versions: dict[str, str]) -> str:
    """ vingerafdruk van alle bronbestanden + versions.json; bij wijziging herindexeren."""
    parts: list[str] = [json.dumps(versions, sort_keys=True)]
    for corpus, directory in sorted(_corpus_dirs(corpus_root).items()):
        for path in sorted(directory.rglob("*")):
            if path.is_file() and path.suffix.lower() in (".md", ".pdf", ".txt"):
                stat = path.stat()
                parts.append(f"{corpus}/{path.name}:{stat.st_mtime_ns}:{stat.st_size}")
    return "|".join(parts)


def _split_long(text: str, max_len: int) -> list[str]:
    """Hard-split one (very long) paragraph at spaces into pieces of max. max_len."""
    if len(text) <= max_len:
        return [text]
    pieces: list[str] = []
    rest = text
    while len(rest) > max_len:
        cut = rest.rfind(" ", 0, max_len)
        if cut <= 0:
            cut = max_len
        pieces.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    if rest:
        pieces.append(rest)
    return pieces


def chunk_text(content: str, max_len: int = CHUNK_MAX_LEN) -> list[tuple[str, str]]:
    """Split markdown into chunks: (kopjespad, chunk) per piece.

    Paragraphs are grouped under the current heading path (the markdown
    heading stack); a new chunk starts at a heading change or when the chunk
    exceeds max_len. Very long paragraphs (e.g. PDF text without blank
    lines) are hard-split at spaces (#175). Text without headings gets an
    empty kopjespad.
    """
    heading: list[str] = []
    paragraphs: list[tuple[str, str]] = []
    buf: list[str] = []

    def flush_buf() -> None:
        if buf:
            paragraphs.append(("›".join(heading), " ".join(buf)))
            buf.clear()

    for line in content.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line.strip())
        if m:
            flush_buf()
            level = len(m.group(1))
            heading = heading[: level - 1] + [m.group(2).strip()]
            continue
        stripped = line.strip()
        if stripped:
            buf.append(stripped)
        else:
            flush_buf()
    flush_buf()

    chunks: list[tuple[str, str]] = []
    current_path = ""
    text = ""

    def flush() -> None:
        nonlocal text
        for piece in _split_long(text, max_len):
            chunks.append((current_path, piece))
        text = ""

    for path, paragraph in paragraphs:
        if text and (path != current_path or len(text) > max_len):
            flush()
        current_path = path
        text = f"{text} {paragraph}".strip()
    if text:
        flush()
    return chunks


def connect(db_path: str | Path) -> sqlite3.Connection:
    """Open (en maak aan) de FTS5-index-database met het huidige schema."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    return conn


def build_index(db_path: str | Path, corpus_root: str | Path) -> int:
    """Bouw de FTS5-index opnieuw op uit `corpus_root`; geeft aantal documenten.

    Wist de bestaande index en vult opnieuw — deterministisch en
    geschikt voor herindexeren na een documentwissel.
    """
    root = Path(corpus_root)
    versions = _load_versions(root)
    docs = _collect_documents(root, versions)
    fingerprint = _index_fingerprint(root, versions)

    conn = connect(db_path)
    try:
        # schema-migratie bij een oude index: alleen op het schrijfpad (build),
        # nooit in connect() — lezen mag geen tabel droppen. Droppen als de
        # kolom ontbreekt (#175) of als de opgeslagen schema_version afwijkt
        # (#176: kopjespad UNINDEXED -> INDEXED forceert rebuild).
        cols = {row[1] for row in conn.execute("PRAGMA table_info(documents)")}
        old_schema = None
        if cols:
            row = conn.execute(
                "SELECT value FROM index_meta WHERE key = 'schema_version'"
            ).fetchone()
            old_schema = row[0] if row else None
        if cols and ("kopjespad" not in cols or old_schema != SCHEMA_VERSION):
            conn.execute("DROP TABLE documents")
            conn.executescript(_SCHEMA)
        with conn:
            conn.execute("DELETE FROM documents")
            conn.execute("DELETE FROM index_meta")
            # #175: per document chunking — één FTS5-row per chunk, met kopjespad
            for doc in docs:
                for kopjespad, chunk in chunk_text(doc.content):
                    conn.execute(
                        "INSERT INTO documents (corpus, document, version, kopjespad, content) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (doc.corpus, doc.document, doc.version, kopjespad, chunk),
                    )
            conn.execute(
                "INSERT INTO index_meta (key, value) VALUES ('fingerprint', ?)",
                (fingerprint,),
            )
            conn.execute(
                "INSERT INTO index_meta (key, value) VALUES ('schema_version', ?)",
                (SCHEMA_VERSION,),
            )
    finally:
        conn.close()
    return len(docs)


def ensure_index(db_path: str | Path, corpus_root: str | Path) -> bool:
    """Zorg dat de index actueel is; herindexeer als de vingerafdruk wijkt.

    Geeft True als er opnieuw geïndexeerd is.
    """
    root = Path(corpus_root)
    versions = _load_versions(root)
    fingerprint = _index_fingerprint(root, versions)

    db = Path(db_path)
    if db.exists():
        try:
            conn = sqlite3.connect(str(db))
            row = conn.execute(
                "SELECT value FROM index_meta WHERE key = 'fingerprint'"
            ).fetchone()
            schema = conn.execute(
                "SELECT value FROM index_meta WHERE key = 'schema_version'"
            ).fetchone()
            conn.close()
            if row and row[0] == fingerprint and schema and schema[0] == SCHEMA_VERSION:
                return False
        except sqlite3.Error:
            pass

    build_index(db_path, corpus_root)
    return True
