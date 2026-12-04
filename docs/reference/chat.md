# Chat reference

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gereviewd.

Exacte details van het `app/chat/`-package: de v2-gespreksloop — turn-loop, fasen, de sturende systeemprompt van de enkele agent, zijn tools en de conversation-store (v2-2 #169, v2-5 #172, v2-6 #173). Zie ook de [componentkaart](../explanation/componentkaart.md), [ADR-0011](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md) en [GLOSSARY.md](../../GLOSSARY.md).

## Doel

Het `chat`-package is het v2-gesprekcomponent uit de componentkaart: de app-zijdse turn-loop die de provider-neutrale `chat(system, turns, tools)` aanroept, de eigen events consumeert, tool-aanroepen zelf uitvoert en de resultaten terug het gesprek in stuurt — begrensd door het iteratieplafond. Sinds v2-5 (#172) hoort daar ook de **sturende systeemprompt** van de enkele agent bij, plus de **tools** die de agent aanroept (corpus-tools over de FTS5-index + `bereken_verzet`). Per-expert-prompts zijn in v2 geen platform-agents meer; de router-/expert-sturing is gedestilleerd in één promptbestand. Sinds v2-6 (#173) bewaart de **conversation-store** alle beurten van een gesprek in de eigen SQLite, zodat vervolgvragen context behouden zonder enige platformconversatie-id.

## Publieke interface

### `chat.turn_loop`

| Functie / type | Signatuur | Betekenis |
| --- | --- | --- |
| `run_turn` | `(chat_fn, *, system, turns, tools, execute_tool, max_iterations, on_event=None) -> TurnResult` | Draait één gebruikersbeurt door de turn-loop; `execute_tool(call)` geeft het toolresultaat als tekst. Vanaf iteratie `max_iterations` geforceerd zonder tools (met `FORCE_ANSWER_MESSAGE`); tool-calls in die ronde leiden tot één extra geforceerde ronde vóór `IterationLimitExceeded` |
| `FORCE_ANSWER_MESSAGE` | constante | De instructie die in de geforceerde ronde als laatste user-bericht mee gaat (#175) |
| `TurnResult` | dataclass | `answer`, `tool_calls` (tuple `ExecutedTool`), `iterations`, en sinds v2-7 (#174) de performance-meting: `llm_ms`, `tool_ms`, `first_output_ms` (tijd tot eerste zichtbaar event; `None` als er geen was) en `usage` (som van de `Usage`-events) |
| `TurnError` / `IterationLimitExceeded` | excepties | Gefaalde beurt (Error-event, gestrande stream, leeg antwoord) / iteratieplafond bereikt |

### `chat.agent`

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `system_prompt()` | `() -> str` | Lees de sturende systeemprompt uit `chat/prompts/agent-system.md` (eenmalig, `lru_cache`) |

### `chat.tools` (#172)

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `tool_specs()` | `() -> list[ToolSpec]` | De vijf tools van de agent: `zoek_knwu`, `zoek_regio`, `zoek_club`, `zoek_archief`, `bereken_verzet` |
| `execute_tool` | `(call, *, db_path, year, rules, on_outcome=None) -> str` | Voert één tool-aanroep uit; resultaat is JSON (hits met `document`/`version`/`kopjespad`/`snippet` — de snippet is de hele gechunkte passage, #175 — of `{"error": ...}`); `on_outcome(call, ToolOutcome)` voor tracing (status + content-vrije trace-velden, #149) |
| `ToolOutcome` | dataclass | `result`, `status`, `trace_input`, `trace_outcome` |
| `tool_names()` | `() -> list[str]` | Toolnamen in spec-volgorde |

### `chat.phases`

| Constante | Waarde |
| --- | --- |
| `PHASE_LEES` / `PHASE_ZOEK` / `PHASE_TOOL` / `PHASE_VERZET` / `PHASE_OPSTELLEN` / `PHASE_KLAAR` / `PHASE_FOUT` | fase-teksten voor de GUI |
| `phase_for_event(event)` | `Event -> str \| None` | Map één turn-loop-event naar de fase; corpus-tools → `PHASE_ZOEK`, `bereken_verzet` → `PHASE_VERZET`, `Usage` → `None` (geen fase-wissel, v2-7) |

### `chat.conversation_store` (#173)

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `init_db` | `(db_path) -> None` | Maak de `conversation_turns`-tabel (idempotent, `CREATE TABLE IF NOT EXISTS`) |
| `save_turn` | `(db_path, conversation_id, *, question, answer) -> None` | Sla één beurt op; `seq` loopt per conversatie op en maakt de volgorde deterministisch |
| `turns` | `(db_path, conversation_id) -> list[dict]` | De beurten van een conversatie als `{question, answer}`, oudste eerst |
| `purge_old` | `(db_path, retention_days) -> int` | Verwijder gesprekken waarvan de laatste beurt ouder is dan de retentie; geef het aantal verwijderde beurten terug |

De store deelt de SQLite-database van de feedback-store (`DATABASE_PATH`) en volgt hetzelfde patroon (opslag, purge, geen content in traces): antwoorden worden bij opslag gekapt op `FEEDBACK_MAX_TEXT_LENGTH` (2000 tekens), de purge is op **gespreksniveau** en draait op dezelfde cadans — bij het opstarten, bij elke feedback-POST én periodiek via de purge-lus (`PURGE_INTERVAL_SECONDS`, default 1 uur) — zodat een langlopend proces de retentie blijft afdwingen. Een actief gesprek behoudt zijn eerdere beurten; een gesprek met geen enkele beurt binnen de retentie verdwijnt geheel. `save_turn` herstelt zichzelf van een gelijktijdige insert op hetzelfde gesprek (retry op de UNIQUE-wedstrijd om `seq`).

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
    WEB -->|eerdere beurten| STORE[(chat/conversation_store.py<br/>SQLite, #173)]
```

1. **Systeemprompt** — `chat/prompts/agent-system.md` is de ene sturende prompt (gedestilleerd uit `scripts/prompts/` v1: `_shared.md` + router + experts). Prompt steering wijst per vraagtype de juiste corpus-tool aan volgens de bronvolgorde: KNWU-vragen alleen `zoek_knwu`, regio-vragen eerst `zoek_regio` met fallback `zoek_knwu`, clubvragen alleen `zoek_club`, wijzigingsvragen alleen `zoek_archief` (nooit bij actuele vragen). Websearch-vragen krijgen in fase 1 een uitleg in plaats van een zoekresultaat.
2. **Tools** — `chat/tools.py` definieert de specs en voert ze uit: de `zoek_*`-tools halen treffers op via `knowledge/search.py` over de FTS5-index (`KNOWLEDGE_DB_PATH`, opgebouwd uit `KNOWLEDGE_CORPUS_ROOT`); standaard 10 treffers per query (`DEFAULT_HITS_PER_QUERY`, max `MAX_HITS_PER_QUERY` — sinds #175 was dit 5, waardoor de top-5 soms de chunk met het kernfeit miste); `lees_document` (#176) geeft alle chunks van één document in één keer terug voor multi-sectie-vragen (bv. de gedrahagscode); `bereken_verzet` delegateert naar `domain/verzet_tool.py` (gedeeld met de v1-flow, hergebruik van de deterministische kern `domain/verzet_advies.py`). Toolresultaten zijn JSON; fouten gaan als `{"error": ...}` terug het gesprek in. De prompt stuurt het model aan om 2-3 verschillende queries per retrieval-batch te formuleren en per kopje/onderdeel te varyeren in plaats van dezelfde query te herhalen (#175/#177).
3. **Turn-loop** — `run_turn` stuurt system-prompt + turns + tool-specs naar de adapter, voert `ToolCall`s zelf uit via `execute_tool` en herhaalt tot `Done`/`Error`, maximaal `TURN_MAX_ITERATIONS` chat-calls. Vanaf de **laatste** iteratie draait de call geforceerd zonder tool-definities, met `FORCE_ANSWER_MESSAGE` als laatste user-bericht, zodat het model moet antwoorden in plaats van opnieuw tool-aanroepen te doen (#175). Blijft het model tóch tool-aanroepen doen in die geforceerde ronde, dan worden die uitgevoerd en volgt nog één extra geforceerde ronde (totaal maximaal `TURN_MAX_ITERATIONS + 1` chat-calls); pas als ook die ronde tool-aanroepen oplevert, raise `IterationLimitExceeded`. De v2-system-prompt is `system_prompt()` + taalniveauregel + datumregel (`web/context.py`); de bericht-gebonden contextregels (categorie bij geboortejaar, geslacht, oude aanduidingen) gaan via `context.message_context_lines` onder het user-bericht mee, net als in v1 (#175). Sinds v2-7 (#174) meet de loop daarbij de duur van alle chat-calls en tool-uitvoeringen, het moment van de eerste zichtbare output en het tokenverbruik (`Usage`-events) — die reizen mee op het `TurnResult` naar de performance-store ([feedback reference](feedback.md)).
4. **Fasen** — elke event wordt gemapt naar een fase-tekst; `web/main.py` zet die in `job["phase"]` en de GUI pollt `/chat/status` zoals in v1.
5. **Conversation-store (#173)** — `web/main.py` slaat na elke geslaagde v2-beurt de vraag + het (van `[BRONCONFLICT]`-markers gezuiverde) antwoord op via `save_turn` en geeft vóór de beurt de eerdere beurten uit `turns` mee als `UserTurn`/`AssistantTurn`. Ook directe 200-beurten (bypass, aanvullingsvraag) staan in de store — alle beurten van het gesprek dus. Vervolgvragen houden daarmee context, ook na herstart van de app — er is geen platformconversatie-id nodig. Bij `FLOW=v2` initialiseert en purgt `create_app` de store bij het opstarten; de purge herhaalt bij elke feedback-POST (zelfde cadans als de feedback-retentie).

## Configuratie

| Env-var | Default | Betekenis |
| --- | --- | --- |
| `FLOW` | `v1` | `v2` schakelt de turn-loop in (zie componentkaart) |
| `TURN_MAX_ITERATIONS` | `5` | Iteratieplafond per beurt: aantal chat()-calls incl. tool-rondes; de geforceerde answer-ronde (zonder tools) telt daar als `+1` bovenop (#175) |
| `KNOWLEDGE_DB_PATH` | `app/data/knowledge-fts.db` | Pad van de FTS5-index-database |
| `KNOWLEDGE_CORPUS_ROOT` | `knowledge-documents/` naast `app/` | Corpus-root; in docker `/srv/knowledge-documents` (read-only mount) |
| `CONVERSATION_RETENTION_DAYS` | `2` | Retentie van de conversation-store; daarna purge op gespreksniveau (#173). Korter dan de 30 dagen van de feedback-retentie: een gesprek leeft maar één browsersessie |

Bij `FLOW=v2` bouwt `create_app` bij het opstarten de FTS5-index op via `knowledge.index.ensure_index` (herindexeert alleen als de vingerafdruk wijkt) en initialiseert én purgt het de conversation-store (`chat.conversation_store`, zelfde databasebestand als de feedback-store).

## Tests

| Bestand | Dekt |
| --- | --- |
| `app/tests/test_turn_loop.py` | tool-loop, force-answer (geforceerde ronde zonder tools + instructie, extra ronde na tool-calls in de geforceerde ronde), iteratieplafond, fasen uit eigen events (incl. `Usage` → geen fase-wissel), foutpaden, performance-metingen op `TurnResult` — via de fake adapter, geen netwerk |
| `app/tests/test_phases.py` | fase-mapping per event-type |
| `app/tests/test_agent_tools.py` | #172: tool-specs, corpus-scoping per `zoek_*`, `bereken_verzet` rekenkundig correct via de tool, bronvolgorde via gescripte tool-calls (regio→knwu-fallback, archief alleen bij wijzigingsvragen, websearch-uitleg), sturende-prompt-inhoud, smoke-test tegen het echte model (`SMOKE=1 pytest -m smoke`) |
| `app/tests/test_conversation_store.py` | #173: opslag en volgorde van beurten, purge op gespreksniveau, idempotente init — feedback-store-testpatroon |
| `app/tests/test_flow_v2.py` | HTTP-seam: v2-flow met corpus-tool en verzet-tool via de fake adapter, fasen in `/chat/status`, vervolgvragen met eerdere beurten uit de store, geschiedenis na herstart, geen gespreksinhoud in traces, v1 ongestoord |

```bash
.venv\Scripts\python -m pytest app/tests/test_agent_tools.py app/tests/test_conversation_store.py app/tests/test_flow_v2.py app/tests/test_turn_loop.py -q
```

## Zie ook

- [Componentkaart — `app/chat/`](../explanation/componentkaart.md)
- [Knowledge reference — FTS5-index en `knowledge/search.py`](knowledge.md)
- [Verzetadvies reference — `domain/verzet_tool.py` en `bereken_verzet`](verzetadvies.md)
- [ADR-0011 — v2, app-zijdse orkestratie](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md)
- [GLOSSARY.md](../../GLOSSARY.md) — termen als *turn-loop*, *sturende systeemprompt*, *corpus-tool*, *bronvolgorde*, *fase*, *conversation-store*
