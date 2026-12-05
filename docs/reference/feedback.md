# Feedback reference

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gereviewd.

Exacte details van het `app/feedback/`-package: de feedback-store, de content-vrije routing-traces en de performance-meting per beurt (v2-7 #174). Zie ook de [componentkaart](../explanation/componentkaart.md), [ADR-0011](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md) en [GLOSSARY.md](../../GLOSSARY.md).

## Doel

Het `feedback`-package is het logging- en trackingcomponent uit de componentkaart. Het bevat drie stores met elk een eigen privacy-afspraak:

1. **Feedback-store** (`store.py`) — duim-omhoog/omlaag; content (vraag/antwoord) wordt **alleen** bij duim-omlaag opgeslagen (ADR-0008).
2. **Routing-traces** (`tracing.py`) — content-vrije traces per beurt voor terminal-logging en het opt-in lokale debug-paneel.
3. **Performance-store** (`performance.py`, v2-7 #174) — content-vrije meting per beurt: duur per onderdeel, aantal LLM-calls, tokenverbruik en route, als basis voor de latency-acceptatiegate ("eerste fase < 3 s", p50/p90).

## Publieke interface

### `feedback.store`

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `init_db` | `(db_path) -> None` | Maak de `feedback`-tabel (idempotent) + migratie |
| `save_feedback` | `(db_path, *, rating, conversation_id="", question="", answer="", text="", history=None) -> None` | Sla feedback op volgens de privacy-regel per rating (`positive` = kale teller, `negative` = met content + history, `bronconflict` = alleen de markerregel) |
| `purge_old` | `(db_path, retention_days) -> int` | Verwijder feedback ouder dan de retentie |
| `all_feedback` | `(db_path) -> list[dict]` | Alle feedback-rows (voor rapportage) |

### `feedback.tracing`

| Onderdeel | Signatuur | Betekenis |
| --- | --- | --- |
| `Trace` | `(conversation_id) -> Trace` | Eén content-vrije trace; `record(event, **fields)`, `stream_event(event, data, current_agent)`, `snapshot()`, `elapsed_ms()` |
| `TraceStore` | `(enabled) -> TraceStore` | Rolling window van de laatste 100 traces; `start(conversation_id)`, `snapshot()` |
| `local_debug_allowed` | `(request, enabled) -> bool` | Opt-in + directe loopback-toegang (geen proxy-headers) |
| `Trace.elapsed_ms` | `() -> float` | Verlopen tijd sinds de start van de beurt (v2-7) |

`record` accepteert alleen vaste diagnostische velden (`FIELDS`: `route`, `reason`, `agent`, `previous_agent`, `tool`, `confidence`, `duration_ms`, `input`, `outcome`, en sinds v2-7 `llm_calls`, `llm_ms`, `tool_ms`, `first_output_ms`, `prompt_tokens`, `completion_tokens`); elk ander veld is een fout — zo lekken er geen API-payloads of gespreksinhoud in de traces.

### `feedback.performance` (v2-7 #174)

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `init_db` | `(db_path) -> None` | Maak de `turn_performance`-tabel (idempotent) |
| `record_turn` | `(db_path, *, conversation_id, route, ok=True, precheck_ms=None, llm_ms=None, tool_ms=None, llm_calls=None, first_output_ms=None, prompt_tokens=None, completion_tokens=None, total_ms=None) -> None` | Leg de meting van één beurt vast; alleen cijfers, nooit inhoud |
| `turns` | `(db_path, limit=200) -> list[dict]` | De meest recente metingen, nieuwste eerst |
| `summary` | `(db_path, limit=200) -> dict` | p50/p90 van `total_ms` en `first_output_ms` over de laatste geslaagde beurten (`ok = 1`); `count` erbij |
| `purge_old` | `(db_path, retention_days) -> int` | Verwijder metingen ouder dan de retentie |

## Hoe het werkt

```mermaid
flowchart LR
    WEB[web/main.py] -->|save_feedback| FB[(feedback.store)]
    WEB -->|record| TR[feedback.tracing<br/>in-memory, opt-in]
    WEB -->|record_turn| PERF[(feedback.performance<br/>SQLite, v2-7)]
    TR --> DBG["/debug, /debug/traces,<br/>/debug/performance"]
    PERF --> DBG
```

1. **Performance-meting (v2-7)** — in de v2-flow legt elke beurt een rij vast:
   - `precheck_ms`: de 0-call pre-check (lookup-herkenning + routedecisie) in de `/chat`-handler, gemeten sinds de start van de beurt;
   - `llm_ms` / `tool_ms`: totale duur van alle `chat()`-calls respectievelijk tool-uitvoeringen, gemeten in `chat/turn_loop.py` en teruggekomen op het `TurnResult`;
   - `llm_calls`: het aantal `chat()`-calls (= iteraties van de turn-loop);
   - `first_output_ms`: tijd tot het eerste zichtbare event (`TextDelta` of `ToolCall`) — de basis voor de acceptatiegate "eerste fase < 3 s". Bij een beurt die zonder zichtbaar event eindigt is de waarde `None`; bij de directe 0-call beurten (bypass, aanvullingsvraag) is het directe antwoord zelf de eerste zichtbare output, dus daar staat de responstijd;
   - `prompt_tokens` / `completion_tokens`: som van het tokenverbruik over alle calls van de beurt (dus het *totale* verbruik, geen per-call uitsplitsing); adapters leveren die als `Usage`-event vóór `Done` (de Mistral-adapter vraagt ze aan met `stream_options: {"include_usage": true}`);
   - `route`: `bypass`, `aanvulling` of `agent`; `ok = 0` bij een mislukte beurt — daarvan zijn de onderdeel-tijden en het tokenverbruik onbekend en staan alleen `precheck_ms` en `total_ms` vast; de samenvatting rekent alleen over geslaagde beurten.
   Ook de 0-call beurten (bypass, aanvullingsvraag) worden gemeten, met `llm_calls = 0`.
2. **Opvragen voor beheer/analyse** — `/debug/performance` (achter dezelfde opt-in loopback-gate als `/debug/traces`) geeft de recente metingen plus de p50/p90-samenvatting. Daarnaast draagt `/chat/status` de meting van de eigen job mee in het veld `performance` (content-vrij). De meting is content-vrij: opvragen vereist geen database-inzicht in gespreksinhoud en de rijen bevatten geen vraag-, antwoord- of tool-inhoud.
3. **Retentie** — de performance-store purgeert op dezelfde cadans als de feedback-store (bij opstarten, bij elke feedback-POST en periodiek via de purge-lus; default 30 dagen). De traces zijn in-memory (rolling window van 100) en alleen gevuld bij `LOCAL_DEBUG_TRACES`.
4. **v1-flow** — de feedback-store en de routing-traces werken ongewijzigd voor v1; de performance-store wordt alleen gevuld in de v2-flow (het instrumentatie-punt zit in de v2-job en de v2-direct-routes).

## Configuratie

| Env-var | Default | Betekenis |
| --- | --- | --- |
| `FEEDBACK_RETENTION_DAYS` | `30` | Retentie van feedback én performance-metingen |
| `FEEDBACK_HISTORY_TURNS` | `10` | Aantal turns in de feedbackgeschiedenis bij duim-omlaag |
| `FEEDBACK_MAX_TEXT_LENGTH` | `2000` | Kapping van opgeslagen teksten |
| `LOCAL_DEBUG_TRACES` | uit | Opt-in voor het debug-paneel en de `/debug/*`-endpoints |
| `PURGE_INTERVAL_SECONDS` | `3600` | Cadans van de periodieke purge-lus |

## Tests

| Bestand | Dekt |
| --- | --- |
| `app/tests/test_performance.py` | v2-7: opslag, query, samenvatting (p50/p90), purge, idempotente init, content-vrijheid |
| `app/tests/test_tracing.py` | traces: offline integratie, privacy, begrensde opslag, loopback-gate (incl. `/debug/performance`) |
| `app/tests/test_flow_v2.py` | HTTP-seam: meting na agent-/bypass-/aanvullingsbeurt, mislukte beurt met `ok = 0`, content-vrije performance-trace, `/debug/performance` |

```bash
.venv\Scripts\python -m pytest app/tests/test_performance.py app/tests/test_tracing.py -q
```

## Zie ook

- [Componentkaart — `app/feedback/`](../explanation/componentkaart.md)
- [Chat reference — turn-loop en conversation-store](chat.md)
- [ADR-0011 — v2, app-zijdse orkestratie](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md)
- [GLOSSARY.md](../../GLOSSARY.md) — termen als *performance-meting*, *latency*, *routing-trace*
