# Web reference

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gereviewd.

Exacte details van het `app/web/`-package: de FastAPI-proxy met routes, security, job-model en configuratie. Zie ook de [componentkaart](../explanation/componentkaart.md), [ADR-0011](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md) en [GLOSSARY.md](../../GLOSSARY.md).

## Doel

Het `web`-package is de HTTP-laag van de app: FastAPI-proxy die `/chat`, `/chat/status`, `/feedback`, `/healthz` en `/debug` serveert, de security-headers zet, de rate limiter draait en de chat-jobs als background tasks plant. In v1 orkestreert het de Mistral-platform-flow (intake + agents); met `FLOW=v2` (ADR-0011, #169/#170/#172) start het dezelfde 0-call pre-check en draait de eigen turn-loop (`chat/`) in de background job, met de sturende systeemprompt en de tools uit `chat/tools.py`. De GUI (`static/`) pollt `/chat/status` ongewijzigd in beide flows.

## Publieke interface

### Routes

| Route | Methode | Betekenis |
| --- | --- | --- |
| `/chat` | POST | `{message, conversation_id, client_id, language_level}` → direct 200 (bypass/aanvullingsvraag/stub, in v2 met `route` in het body) of 202 + `job_id` voor een background job |
| `/chat/status/{job_id}` | GET | `{status, phase, route?, answer?/error?, performance?}` — de GUI pollt hierop; sinds v2-7 (#174) draagt de done/error-status het content-vrije performance-veld mee |
| `/feedback` | POST | duim omhoog/omlaag; content alleen bij duim-omlaag (`feedback/store.py`) |
| `/healthz` | GET | `mistral_configured`/`mistral_reachable` |
| `/debug`, `/debug/traces`, `/debug/performance` | GET | lokaal debug-paneel (alleen met `LOCAL_DEBUG_TRACES=1`); `/debug/performance` geeft de metingen per beurt plus de p50/p90-samenvatting |

### `web.main.create_app`

| Parameter | Betekenis |
| --- | --- |
| `db_path` | SQLite-pad van de feedback-store en de conversation-store (default `DATABASE_PATH`) |
| `today` | datumfunctie (testdubbel) |
| `v2_chat_fn` | provider-adapter voor de v2-flow (tests injecteren hier de fake adapter); zonder key de echte Mistral-adapter, anders `llm.fake.demo_adapter()` |
| `knowledge_db_path` | override voor `KNOWLEDGE_DB_PATH` (tests); bij `FLOW=v2` bouwt `create_app` de FTS5-index op via `knowledge.index.ensure_index` |

### Configuratie (`web/config.py`, env-variabelen)

| Env-var | Default | Betekenis |
| --- | --- | --- |
| `FLOW` | `v1` | `v2` schakelt de eigen turn-loop in; ongeldige waarde = hard falen |
| `TURN_MAX_ITERATIONS` | `5` | iteratieplafond van de v2-turn-loop |
| `LLM_MODEL` / `LLM_REASONING` / `LLM_TIMEOUT` | `mistral-large-4` / `low` / `180` | v2 Mistral Chat Completions-adapter (#170) |
| `KNOWLEDGE_DB_PATH` | `app/data/knowledge-fts.db` | FTS5-index-database van de corpus-tools (#172) |
| `KNOWLEDGE_CORPUS_ROOT` | `knowledge-documents/` naast `app/` | corpus-root; in docker `/srv/knowledge-documents` (read-only mount in `docker-compose.yml`) |
| `MISTRAL_API_KEY` / `MISTRAL_AGENT_ID` / `MISTRAL_AGENT_ID_*` | leeg | v1 platform-flow; leeg = stub-mode |
| `DATABASE_PATH` | `app/data/wtchat.db` | feedback-store én conversation-store (v2-6, #173) |
| `RATE_LIMIT_PER_HOUR` | `20` | rate limiter per `client_id` |
| `FEEDBACK_RETENTION_DAYS` | `30` | retentie/purge van feedback |
| `CONVERSATION_RETENTION_DAYS` | `2` | retentie/purge van de conversation-store, op gespreksniveau (#173); korter dan de feedback-retentie |
| `PURGE_INTERVAL_SECONDS` | `3600` | interval van de periodieke purge-lus (beide stores) |

Zie `.env example` in de repo-root voor de volledige lijst.

## Hoe het werkt (v2-flow, `FLOW=v2`)

```mermaid
flowchart LR
    POST[/POST /chat] --> PRE{0-call pre-check<br/>lookups.recognize_turn}
    PRE -->|complete lookup| BYPASS[200 bypass]
    PRE -->|onvolledige lookup| AANV[200 aanvullingsvraag]
    PRE -->|niet-eligibel| JOB[202 + background job]
    JOB --> LOOP[chat/turn_loop.py<br/>sturende prompt + tools]
    LOOP --> TOOLS[chat/tools.py<br/>zoek_* over FTS5 + bereken_verzet]
    LOOP --> LLM[llm/ provider-adapter]
    JOB --> STATUS[/GET /chat/status/{job_id}]
```

1. **Pre-check (0 LLM-calls)** — `lookups.recognize_turn` herkent de beurt: complete lookup → direct `bypass`-antwoord (200, in v2 met `route: "bypass"`); onvolledige lookup → `aanvulling` (200); anders 202 + job.
2. **Background job** — `_run_chat_job_v2` draait `turn_loop.run_turn` off-loop met de sturende systeemprompt (`chat/agent.py` + taalniveau- en datumregel; #175) en onder het user-bericht dezelfde bericht-contextregels als in v1 (`context.message_context_lines`: categorie/licentie bij een geboortejaar, geslacht bij "zoon"/"dochter", oude aanduidingen — plus eventueel de aangenomen verzetaanbod-context). De tools (`chat/tools.tool_specs()`) en `chat_tools.execute_tool` als executor (FTS5-index via `KNOWLEDGE_DB_PATH`, `bereken_verzet` via `domain/verzet_tool.py`). De eerdere beurten van het gesprek komen uit de conversation-store (`chat/conversation_store.py`, #173): elke geslaagde beurt — inclusief directe 200-beurten zoals bypass en aanvullingsvraag — wordt daar opgeslagen en vóór de beurt meegegeven als `UserTurn`/`AssistantTurn`, zodat vervolgvragen context behouden — ook na herstart van de app — zonder enige platformconversatie-id. De purge draait op dezelfde cadans als de feedback-retentie (opstarten + elke feedback-POST) én periodiek via de purge-lus in de lifespan van de app (`PURGE_INTERVAL_SECONDS`, default 1 uur, voor beide stores). Tool-aanroepen worden getraceerd als `function_call` (alleen toolnaam + status + content-vrije trace-velden, #149).
3. **Fasen** — de events van de turn-loop gaan via `chat/phases.py` naar `job["phase"]`; `/chat/status` leest ze zoals in v1. Een gefaalde beurt eindigt in `status: "error"` met een nette foutmelding.

De v1-flow (`FLOW=v1`) draait ongestoord door hetzelfde bestand: intake + Mistral-agents + handoffs, met `web/function_calls.py` als function-call-lus (gedeelde tool-uitvoering in `domain/verzet_tool.py`).

## Tests

| Bestand | Dekt |
| --- | --- |
| `app/tests/test_flow_v2.py` | HTTP-seam voor FLOW=v2: bypass/aanvulling als 0-call 200, turn-loop via 202+status, corpus-tool en `bereken_verzet` via de fake adapter, fasen, foutpaden, vervolgvragen met geschiedenis uit de conversation-store, v1 ongestoord |
| `app/tests/test_conversation_store.py` | #173: de conversation-store zelf (zie [chat.md](chat.md)) |
| `app/tests/test_app.py`, `test_routecontract.py`, `test_intake.py`, `test_function_calls.py`, `test_mistral_client.py`, `test_tracing.py`, `test_debug_panel.py`, `test_context.py` | v1-routes, routecontract, intake, function-calls, Mistral-client, tracing, debug-paneel, contextregels |
| `app/tests/test_agent_tools.py` | de v2-tools zelf (zie [chat.md](chat.md)) |

Browser-tests (Playwright, marker `browser`) dekken de GUI-laag boven deze routes.

```bash
.venv\Scripts\python -m pytest app/tests -m "not browser and not pdf" -q
```

## Zie ook

- [Componentkaart — `app/web/`](../explanation/componentkaart.md)
- [Chat reference — turn-loop, prompt en tools](chat.md)
- [Knowledge reference — FTS5-index](knowledge.md)
- [Vraag-routing (v1)](../explanation/vraag-routing.md)
- [ADR-0011 — v2, app-zijdse orkestratie](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md)
- [GLOSSARY.md](../../GLOSSARY.md) — termen als *route*, *fase*, *bypass*, *pre-check*, *FLOW*
