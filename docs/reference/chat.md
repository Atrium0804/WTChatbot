# Chat reference

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gereviewd.

Exacte details van het `app/chat/`-package: de v2-gespreksloop — turn-loop, fasen, de sturende systeemprompt van de enkele agent en zijn tools (v2-2 #169, v2-5 #172). Zie ook de [componentkaart](../explanation/componentkaart.md), [ADR-0011](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md) en [GLOSSARY.md](../../GLOSSARY.md).

## Doel

Het `chat`-package is het v2-gesprekcomponent uit de componentkaart: de app-zijdse turn-loop die de provider-neutrale `chat(system, turns, tools)` aanroept, de eigen events consumeert, tool-aanroepen zelf uitvoert en de resultaten terug het gesprek in stuurt — begrensd door het iteratieplafond. Sinds v2-5 (#172) hoort daar ook de **sturende systeemprompt** van de enkele agent bij, plus de **tools** die de agent aanroept (corpus-tools over de FTS5-index + `bereken_verzet`). Per-expert-prompts zijn in v2 geen platform-agents meer; de router-/expert-sturing is gedestilleerd in één promptbestand.

## Publieke interface

### `chat.turn_loop`

| Functie / type | Signatuur | Betekenis |
| --- | --- | --- |
| `run_turn` | `(chat_fn, *, system, turns, tools, execute_tool, max_iterations, on_event=None) -> TurnResult` | Draait één gebruikersbeurt door de turn-loop; `execute_tool(call)` geeft het toolresultaat als tekst |
| `TurnResult` | dataclass | `answer`, `tool_calls` (tuple `ExecutedTool`), `iterations` |
| `TurnError` / `IterationLimitExceeded` | excepties | Gefaalde beurt (Error-event, gestrande stream, leeg antwoord) / iteratieplafond bereikt |

### `chat.agent`

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `system_prompt()` | `() -> str` | Lees de sturende systeemprompt uit `chat/prompts/agent-system.md` (eenmalig, `lru_cache`) |

### `chat.tools` (#172)

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `tool_specs()` | `() -> list[ToolSpec]` | De vijf tools van de agent: `zoek_knwu`, `zoek_regio`, `zoek_club`, `zoek_archief`, `bereken_verzet` |
| `execute_tool` | `(call, *, db_path, year, rules, on_outcome=None) -> str` | Voert één tool-aanroep uit; resultaat is JSON (hits met `document`/`version`/`snippet`, of `{"error": ...}`); `on_outcome(call, ToolOutcome)` voor tracing (status + content-vrije trace-velden, #149) |
| `ToolOutcome` | dataclass | `result`, `status`, `trace_input`, `trace_outcome` |
| `tool_names()` | `() -> list[str]` | Toolnamen in spec-volgorde |

### `chat.phases`

| Constante | Waarde |
| --- | --- |
| `PHASE_LEES` / `PHASE_ZOEK` / `PHASE_TOOL` / `PHASE_VERZET` / `PHASE_OPSTELLEN` / `PHASE_KLAAR` / `PHASE_FOUT` | fase-teksten voor de GUI |
| `phase_for_event(event)` | `Event -> str` | Map één turn-loop-event naar de fase; corpus-tools → `PHASE_ZOEK`, `bereken_verzet` → `PHASE_VERZET` |

## Hoe het werkt

```mermaid
flowchart LR
    WEB[web/main.py<br/>FLOW=v2] --> PROMPT[chat/agent.py<br/>sturende systeemprompt]
    WEB --> LOOP[chat/turn_loop.py<br/>run_turn]
    LOOP -->|events| LLM[llm/ adapters]
    LOOP -->|ToolCall| TOOLS[chat/tools.py<br/>execute_tool]
    TOOLS -->|zoek_*| FTS[(knowledge/ FTS5-index)]
    TOOLS -->|bereken_verzet| DOMAIN[domain/verzet_tool.py<br/>deterministische kern]
    LOOP -->|events| PHASES[chat/phases.py<br/>fase per event]
```

1. **Systeemprompt** — `chat/prompts/agent-system.md` is de ene sturende prompt (gedestilleerd uit `scripts/prompts/` v1: `_shared.md` + router + experts). Prompt steering wijst per vraagtype de juiste corpus-tool aan volgens de bronvolgorde: KNWU-vragen alleen `zoek_knwu`, regio-vragen eerst `zoek_regio` met fallback `zoek_knwu`, clubvragen alleen `zoek_club`, wijzigingsvragen alleen `zoek_archief` (nooit bij actuele vragen). Websearch-vragen krijgen in fase 1 een uitleg in plaats van een zoekresultaat.
2. **Tools** — `chat/tools.py` definieert de specs en voert ze uit: de `zoek_*`-tools halen treffers op via `knowledge/search.py` over de FTS5-index (`KNOWLEDGE_DB_PATH`, opgebouwd uit `KNOWLEDGE_CORPUS_ROOT`); `bereken_verzet` delegateert naar `domain/verzet_tool.py` (gedeeld met de v1-flow, hergebruik van de deterministische kern `domain/verzet_advies.py`). Toolresultaten zijn JSON; fouten gaan als `{"error": ...}` terug het gesprek in.
3. **Turn-loop** — `run_turn` stuurt system-prompt + turns + tool-specs naar de adapter, voert `ToolCall`s zelf uit via `execute_tool` en herhaalt tot `Done`/`Error`, maximaal `TURN_MAX_ITERATIONS` chat-calls.
4. **Fasen** — elke event wordt gemapt naar een fase-tekst; `web/main.py` zet die in `job["phase"]` en de GUI pollt `/chat/status` zoals in v1.

## Configuratie

| Env-var | Default | Betekenis |
| --- | --- | --- |
| `FLOW` | `v1` | `v2` schakelt de turn-loop in (zie componentkaart) |
| `TURN_MAX_ITERATIONS` | `5` | Iteratieplafond per beurt (aantal chat()-calls incl. tool-rondes) |
| `KNOWLEDGE_DB_PATH` | `app/data/knowledge-fts.db` | Pad van de FTS5-index-database |
| `KNOWLEDGE_CORPUS_ROOT` | `knowledge-documents/` naast `app/` | Corpus-root; in docker `/srv/knowledge-documents` (read-only mount) |

Bij `FLOW=v2` bouwt `create_app` bij het opstarten de FTS5-index op via `knowledge.index.ensure_index` (herindexeert alleen als de vingerafdruk wijkt).

## Tests

| Bestand | Dekt |
| --- | --- |
| `app/tests/test_turn_loop.py` | tool-loop, iteratieplafond, fasen uit eigen events, foutpaden — via de fake adapter, geen netwerk |
| `app/tests/test_phases.py` | fase-mapping per event-type |
| `app/tests/test_agent_tools.py` | #172: tool-specs, corpus-scoping per `zoek_*`, `bereken_verzet` rekenkundig correct via de tool, bronvolgorde via gescripte tool-calls (regio→knwu-fallback, archief alleen bij wijzigingsvragen, websearch-uitleg), sturende-prompt-inhoud, smoke-test tegen het echte model (`SMOKE=1 pytest -m smoke`) |
| `app/tests/test_flow_v2.py` | HTTP-seam: v2-flow met corpus-tool en verzet-tool via de fake adapter, fasen in `/chat/status`, v1 ongestoord |

```bash
.venv\Scripts\python -m pytest app/tests/test_agent_tools.py app/tests/test_flow_v2.py app/tests/test_turn_loop.py -q
```

## Zie ook

- [Componentkaart — `app/chat/`](../explanation/componentkaart.md)
- [Knowledge reference — FTS5-index en `knowledge/search.py`](knowledge.md)
- [Verzetadvies reference — `domain/verzet_tool.py` en `bereken_verzet`](verzetadvies.md)
- [ADR-0011 — v2, app-zijdse orkestratie](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md)
- [GLOSSARY.md](../../GLOSSARY.md) — termen als *turn-loop*, *sturende systeemprompt*, *corpus-tool*, *bronvolgorde*, *fase*
