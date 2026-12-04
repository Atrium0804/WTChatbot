"""Tools van de enkele v2-agent (#172, ADR-0011): corpus-tools + `bereken_verzet`.

De agent kiest via prompt steering (chat/prompts/agent-system.md) de juiste
corpus-tool volgens de bronvolgorde; deze module definieert de tool-specs en
voert de aanroepen app-zijdig uit: `zoek_knwu`/`zoek_regio`/`zoek_club`/
`zoek_archief` over de FTS5-index (`knowledge/`) en `bereken_verzet` via de
gedeelde deterministische tool (`domain/verzet_tool.py`).

Elk toolresultaat is JSON: bij treffers een lijst hits met document, versie en
snippet (zodat het model de Bron-regel kan zetten), bij geen treffers een
`note`. Fouten gaan als `{"error": ...}` terug het gesprek in.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from domain import verzet_tool
from knowledge import search
from llm.events import ToolCall, ToolSpec, parse_tool_arguments

# Maximaal aantal treffers per zoekopdracht (begrenst de prompt-lengte).
# Default 10 sinds #175: bij 5 mist de top-5 soms de chunk met het kernfeit
# (bv. de "Nihil"-tabelregel of de sectiekopjes van de gedragscode).
MAX_HITS_PER_QUERY = 10
DEFAULT_HITS_PER_QUERY = 10

# corpus-toolnaam -> (zoekfunctie, description voor de tool-spec)
ZOEK_TOOLS: dict[str, tuple[Callable[..., list[search.SearchHit]], str]] = {
    "zoek_knwu": (
        search.zoek_knwu,
        "Zoek in het KNWU-corpus (Titel 20, Nationale Besluiten, Handboek Veldrijden). "
        " ALLEEN voor nationale KNWU-vragen: licenties, verzekeringen, NK's, "
        "leeftijdscategorie, maximaal toegestaan verzet, Titel 20, Nationale Besluiten. "
        "Gebruik dit corpus nooit voor regio- of clubvragen.",
    ),
    "zoek_regio": (
        search.zoek_regio,
        "Zoek in het regio-corpus (MNC Veldrijden, MNC wegwielrennen / Hans van den Hengel "
        "Competitie, regio Midden). Voor vragen over regiowedstrijden en -reglementen: "
        "raadpleeg dit corpus EERST; is het antwoord niet sluitend, zoek dan met "
        "zoek_knwu (bv. NK-regelgeving).",
    ),
    "zoek_club": (
        search.zoek_club,
        "Zoek in het club-corpus (ZMC, clubreglementen, clubkleding, trainingen, "
        "WTC Woerden documenten en de website-teksten van de jeugdsite). ALLEEN voor "
        "clubvragen van WTC Woerden en algemene vragen die niet over KNWU-regelgeving "
        "of regiowedstrijden gaan (bv. materiaal of een fiets kopen).",
    ),
    "zoek_archief": (
        search.zoek_archief,
        "Zoek in het archief (oude versies van KNWU-documenten). ALLEEN voor "
        "wijzigingsvragen ('wat is er veranderd?', versieverschillen). Nooit gebruiken "
        "bij actuele vragen.",
    ),
}

_QUERY_PARAMETERS = {
    "type": "object",
    "properties": {
        "query": {
            "type": "string",
            "description": "De zoekvraag in vrije tekst, namens de gebruiker.",
        },
        "limit": {
            "type": "integer",
            "description": f"Aantal treffers, standaard {DEFAULT_HITS_PER_QUERY}, maximaal {MAX_HITS_PER_QUERY}.",
        },
    },
    "required": ["query"],
    "additionalProperties": False,
}

LEES_DOCUMENT = "lees_document"

_DOCUMENT_PARAMETERS = {
    "type": "object",
    "properties": {
        "document": {
            "type": "string",
            "description": "Naam (deel) van het document, bv. 'Gedragscode' — zoals in het `document`-veld van zoek-treffers.",
        },
        "corpus": {
            "type": "string",
            "enum": ["knwu", "regio", "club", "archief"],
            "description": "Optioneel: zoek alleen binnen dit corpus.",
        },
    },
    "required": ["document"],
    "additionalProperties": False,
}


def tool_names() -> list[str]:
    """Namen van alle tools van de agent, in spec-volgorde."""
    return [*ZOEK_TOOLS, LEES_DOCUMENT, verzet_tool.BEREKEN_VERZET]


def tool_specs() -> list[ToolSpec]:
    """De tool-definities van de enkele agent: vier corpus-tools + lees_document + bereken_verzet."""
    specs = [
        ToolSpec(name=name, description=description, parameters=_QUERY_PARAMETERS)
        for name, (_fn, description) in ZOEK_TOOLS.items()
    ]
    specs.append(
        ToolSpec(
            name=LEES_DOCUMENT,
            description=(
                "Lees ALLE secties/chunks van één document in één keer (#176). "
                "Gebruik dit als een zoekopdracht een document oplevert waarvan je de "
                "hele inhoud nodig hebt (bv. alle kopjes van de gedragscode), in plaats "
                "van per sectie te blijven zoeken."
            ),
            parameters=_DOCUMENT_PARAMETERS,
        )
    )
    specs.append(
        ToolSpec(
            name=verzet_tool.BEREKEN_VERZET,
            description=(
                verzet_tool.DESCRIPTION
                + " ALLEEN voor vragen over het verzet van de eigen fiets "
                "(kettingblad, cassette, bandenmaat); reken nooit zelf."
            ),
            parameters=verzet_tool.PARAMETERS,
        )
    )
    return specs


def _json(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False)


@dataclass(frozen=True)
class ToolOutcome:
    """Resultaat van een tool-aanroep; `trace_input`/`trace_outcome` zijn de
    content-vrije samenvattingen voor de trace (#149), leeg bij de zoek-tools."""

    result: str
    status: str
    trace_input: str = ""
    trace_outcome: str = ""


def _execute_zoek(
    name: str,
    fn: Callable[..., list[search.SearchHit]],
    arguments: dict,
    db_path: str | Path,
) -> ToolOutcome:
    """Voer een corpus-zoekopdracht uit op het geparseerde argument-object."""
    query = arguments.get("query")
    if not isinstance(query, str) or not query.strip():
        return ToolOutcome(_json({"error": f"Argument 'query' ontbreekt of is leeg bij tool '{name}'."}), "invalid_input")
    limit = arguments.get("limit", DEFAULT_HITS_PER_QUERY)
    if not isinstance(limit, int) or isinstance(limit, bool):
        return ToolOutcome(_json({"error": "Argument 'limit' moet een geheel getal zijn."}), "invalid_input")
    limit = max(1, min(limit, MAX_HITS_PER_QUERY))
    hits = fn(db_path, query, limit=limit)
    payload: dict = {
        "tool": name,
        "corpus": name.removeprefix("zoek_"),
        "query": query,
        "hits": [
            {
                "document": hit.document,
                "version": hit.version,
                "kopjespad": hit.kopjespad,
                "snippet": hit.snippet,
            }
            for hit in hits
        ],
    }
    if not hits:
        payload["note"] = (
            "Geen treffers in dit corpus. Zoek NIET in een ander corpus als de vraag daar "
            "niet bij past; zeg eerlijk dat het antwoord niet in je bronnen staat."
        )
    return ToolOutcome(_json(payload), "ok")


def _execute_lees_document(arguments: dict, db_path: str | Path) -> ToolOutcome:
    """Voer `lees_document` uit: alle chunks van één document (#176-E)."""
    document = arguments.get("document")
    if not isinstance(document, str) or not document.strip():
        return ToolOutcome(
            _json({"error": "Argument 'document' ontbreekt of is leeg bij tool 'lees_document'."}),
            "invalid_input",
        )
    corpus = arguments.get("corpus")
    if corpus is not None and (not isinstance(corpus, str) or corpus not in search.CORPORA):
        return ToolOutcome(
            _json({"error": f"Argument 'corpus' moet een van {list(search.CORPORA)} zijn."}), "invalid_input"
        )
    try:
        chunks = search.document_chunks(db_path, document.strip(), corpus=corpus)
    except ValueError as exc:
        return ToolOutcome(_json({"error": str(exc)}), "invalid_input")
    payload: dict = {
        "tool": LEES_DOCUMENT,
        "document": document.strip(),
        "n_chunks": len(chunks),
        "chunks": [
            {
                "corpus": c.corpus,
                "document": c.document,
                "version": c.version,
                "kopjespad": c.kopjespad,
                "content": c.snippet,
            }
            for c in chunks
        ],
    }
    if not chunks:
        payload["note"] = (
            "Geen document gevonden met die naam. Gebruik de `document`-waarde uit een "
            "zoek-treffer, of zoek eerst met een zoek_*-tool."
        )
    return ToolOutcome(_json(payload), "ok")


def execute_tool(
    call: ToolCall,
    *,
    db_path: str | Path,
    year: int,
    rules: dict,
    on_outcome: Callable[[ToolCall, ToolOutcome], None] | None = None,
) -> str:
    """Voer één tool-aanroep van de agent uit; geef het resultaat als JSON-tekst.

    Onbekende tool of ongeldige argumenten geven een `{"error": ...}`-resultaat
    terug het gesprek in (zoals in v1), in plaats van een exceptie. Bij
    `on_outcome(call, outcome)` kan de aanroeper (bv. de trace) de outcome
    meekrijgen — log `outcome.result` zelf nooit (kan persoonsgegevens bevatten, #149).
    """
    if call.name in ZOEK_TOOLS:
        fn, _description = ZOEK_TOOLS[call.name]
        try:
            arguments = parse_tool_arguments(call.arguments)
        except ValueError as exc:
            outcome = ToolOutcome(_json({"error": str(exc)}), "invalid_input")
        else:
            outcome = _execute_zoek(call.name, fn, arguments, db_path)
    elif call.name == LEES_DOCUMENT:
        try:
            arguments = parse_tool_arguments(call.arguments)
        except ValueError as exc:
            outcome = ToolOutcome(_json({"error": str(exc)}), "invalid_input")
        else:
            outcome = _execute_lees_document(arguments, db_path)
    elif call.name == verzet_tool.BEREKEN_VERZET:
        res = verzet_tool.execute(call.arguments, year=year, rules=rules)
        outcome = ToolOutcome(res.result, res.status, res.trace_input, res.trace_outcome)
    else:
        outcome = ToolOutcome(_json({"error": f"Onbekende tool '{call.name}'."}), "error")
    if on_outcome is not None:
        on_outcome(call, outcome)
    return outcome.result
