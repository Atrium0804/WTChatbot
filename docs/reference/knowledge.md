# Knowledge reference

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gereviewd.

Exacte details van het `app/knowledge/`-package: de app-zijdse FTS5-retrieval over het eigen corpus (v2-4, #171). Zie ook de [componentkaart](../explanation/componentkaart.md), [ADR-0011](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md) en [GLOSSARY.md](../../GLOSSARY.md).

## Doel

Het `knowledge`-package is het v2-kenniscomponent uit de componentkaart. Het bouwt een SQLite FTS5-index over de **opgeschoonde versies** en overige tekstbestanden uit `knowledge-documents/` en biedt per corpus een zoekfunctie. De documenten-pipeline (`scripts/clean_pdf.py`) blijft ongewijzigd; dit package leest alleen de uitvoer daarvan. **Zichtbare revisies** worden nooit geïndexeerd — alleen de opgeschoonde markdown uit de pipeline.

## Publieke interface

### `knowledge.index`

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `build_index` | `(db_path, corpus_root) -> int` | Wist en bouwt de FTS5-index opnieuw op uit `corpus_root`; geeft het aantal geïndexeerde documenten (elke chunk is één row) |
| `ensure_index` | `(db_path, corpus_root) -> bool` | Herindexeert alleen als de vingerafdruk (bestands-mtime + `versions.json`) of het `schema_version` is gewijzigd; geeft `True` als opnieuw geïndexeerd |
| `connect` | `(db_path) -> sqlite3.Connection` | Opent (en maakt aan) de FTS5-database met schema; herbouwt een tabel uit een ouder schema (zonder `kopjespad`) |
| `chunk_text` | `(content, max_len=CHUNK_MAX_LEN) -> list[(kopjespad, chunk)]` | Splitst markdown in chunks per kopjespad; lange alinea's worden hard op spaties gesplitst (#175) |
| `CORPORA` | `tuple[str, ...]` | De vier corpusnamen: `("knwu", "regio", "club", "archief")` |
| `SCHEMA_VERSION` / `CHUNK_MAX_LEN` | constanten | `"2"` resp. `900` — schema-bump forceert rebuild van oude indexen |
| `IndexedDocument` | dataclass | Geïndexeerd bron-document: `corpus`, `document`, `version`, `content` |

### `knowledge.search`

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `zoek_knwu` | `(db_path, query, *, limit=10) -> list[SearchHit]` | Zoek in het KNWU-corpus (Titel 20, Nationale Besluiten, Handboek Veldrijden) |
| `zoek_regio` | `(db_path, query, *, limit=10) -> list[SearchHit]` | Zoek in het regio-corpus (MNC-reglementen) |
| `zoek_club` | `(db_path, query, *, limit=10) -> list[SearchHit]` | Zoek in het club-corpus (WTC Woerden documenten, ZMC) |
| `zoek_archief` | `(db_path, query, *, limit=10) -> list[SearchHit]` | Zoek in het archief (oude versies) |
| `search_corpus` | `(db_path, corpus, query, *, limit=10, use_like=True) -> list[SearchHit]` | Generieke zoekfunctie voor één corpus; gooit `ValueError` bij onbekend corpus. `use_like=False` schakelt de LIKE-boost uit (baseline voor `eval/retrieval_check.py`) |
| `document_chunks` | `(db_path, document, *, corpus=None, limit=100) -> list[SearchHit]` | Alle chunks van één document (op documentnaam-substring), voor de tool `lees_document` (#176) |
| `SearchHit` | dataclass | Zoekresultaat: `corpus`, `document`, `version`, `snippet`, `rank`, `kopjespad` (leeg bij tekst zonder koppen) |

## Hoe het werkt

```mermaid
flowchart LR
    KD[knowledge-documents/] --> COLLECT[_collect_documents]
    COLLECT --> V[versions.json → versie per document]
    COLLECT --> BUILD[build_index → FTS5-table]
    BUILD --> DB[(SQLite FTS5<br/>documents + index_meta)]
    DB --> SEARCH[search_corpus / zoek_*]
    SEARCH --> HITS[list SearchHit<br/>bm25-rank + snippet]
    FP[_index_fingerprint<br/>mtime + versions] --> ENSURE[ensure_index]
    ENSURE -->|vingerafdruk gelijk| SKIP[overslaan]
    ENSURE -->|vingerafdruk wijkt| BUILD
```

1. **Indexeren** — `build_index` leegt de FTS5-tabel `documents` en vult haar met alle `.md`-, `.txt`- en `.pdf`-bestanden uit de vier corpusmappen (`knwu/`, `regio/`, `club/`, archief-map `archive/` — corpusnaam `archief` wordt in code naar de map `archive` gemapt, #177). De map `review/` wordt overgeslagen. PDF's worden met pymupdf geëxtraheerd. De versie per document komt uit `versions.json` (wildcard-patronen); bij missende versie is de waarde `"onbekend"`. **Chunking (#175)**: elk document wordt via `chunk_text` in stukken van max. `CHUNK_MAX_LEN` (900) tekens gesplitst per kopjespad; elke chunk is één FTS5-row met kolommen `corpus`/`document`/`version`/`kopjespad`/`content`. **Schema v3 (#176)**: `kopjespad` is een geïndexeerde FTS5-kolom (was `UNINDEXED`), dus sectie-queries zoals `kopjespad:Gedragscode` werken; `SCHEMA_VERSION = "3"` forceert een automatische rebuild van oudere indexen.
2. **Herindexeren** — `ensure_index` berekent een vingerafdruk over alle bronbestanden (mtime + grootte) en `versions.json`, plus `schema_version` in `index_meta`. Bij een **documentwissel** of een schema-wijziging wijkt die, en wordt de index automatisch opnieuw opgebouwd. Geen handmatige stap.
3. **Zoeken** — `_fts_query` vertaalt een vrije vraag naar een FTS5 MATCH-query: stopwoorden en leestekens worden weggefilterd, de overige woorden worden met OR gekoppeld (recall boven precisie; bm25 rangschikt de treffers). `search_corpus` filtert op corpus en geeft `SearchHit`-resultaten; de `snippet` is de hele chunk (chunks zijn ≤ ~900 tekens), zodat het antwoord van een treffer altijd in de snippet zit — vóór #175 was het een 300-teken-venster in een document van soms 85k tekens. **Exacte waarden (#177-D)**: query-termen met een cijfer én leesteken (bv. `11:30`, `6,10`, `070-1900`) krijgen via een LIKE-substring-check een rank-boost binnen de FTS5-candidates (de tokenizer splitst ze op het leesteken, waardoor losse tokens in ruis-chunks hoger kunnen ranken); pure LIKE-treffers worden alleen toegevoegd als FTS5 te weinig hits geeft, en het totaal blijft afgetopt op `limit`. `document_chunks` (#176) geeft los van zoeken alle chunks van één document terug.

De **bronvolgorde** (KNWU-vragen uit `knwu`, regio-vragen uit `regio`, clubvragen uit `club`, wijzigingsvragen uit `archief`) wordt afgedwongen doordat de aanroeper de juiste `zoek_*`-functie kiest; het package zelf scopeert elke zoekopdracht strikt op één corpus.

## Tests

| Bestand | Dekt |
| --- | --- |
| `app/tests/test_knowledge.py` | 20 tests: index-opbouw, per-corpus search, archief vs actueel, herindexeren na documentwissel/verwijdering, foutpaden, FTS-query-constructie |

Tests draaien zonder LLM en zonder echte PDF's: fixtures worden in een tmp-dir aangemaakt.

```bash
.venv\Scripts\python -m pytest app/tests/test_knowledge.py -v
```

## Zie ook

- [Componentkaart — `app/knowledge/`](../explanation/componentkaart.md)
- [ADR-0011 — v2, app-zijdse orkestratie](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md)
- [ADR-0003 — RAG over eigen documenten](../adr/0003-rag-over-eigen-documenten-kenniscentrum-autoriteit.md)
- [ADR-0005 — library bevat alleen actuele versies](../adr/0005-library-bevat-alleen-actuele-versies.md)
- [GLOSSARY.md](../../GLOSSARY.md) — termen als *opgeschoonde versie*, *zichtbare revisies*, *bronvolgorde*, *knowledge-documents*
