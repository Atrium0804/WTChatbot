# Componentkaart

De app bestaat uit zeven componenten met elk een eigen interface en test-opervlak. Deze kaart is de gids voor elke wijziging: elk ticket benoemt de component die het aanraakt en de interface die het wijzigt. De v2-herinrichting (één agent, app-zijdse orkestratie) is
besloten in [ADR-0011](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md); de kaart hieronder beschrijft de huidige (v1) plek van elke module, het v2-doel en het verdict: **hergebruik**,
**verbeteren** of **rebuild**.

Termen als *route*, *intake*, *bypass*, *fase* en *seam* staan in [GLOSSARY.md](../../GLOSSARY.md); hoe een vraag vandaag geroute wordt in
[vraag-routing.md](vraag-routing.md).

## Samenhang

```mermaid
flowchart LR
    GUI[static/<br/>chat-UI/PWA] --> WEB[web/<br/>routes, jobs, security]
    WEB --> DOMAIN[domain/<br/>deterministische kern]
    WEB --> CHAT[chat/<br/>turn-loop, fasen, conversation-store]
    CHAT --> LLM[llm/<br/>neutrale event-interface + adapters]
    CHAT --> KNOW[knowledge/<br/>corpus + retrieval]
    CHAT --> DOMAIN
    WEB --> FB[feedback/<br/>store, tracing, performance]
```

`domain/`, `web/`, `feedback/` en `static/` zijn de daadwerkelijke packages (v2-1, #168). `chat/` (turn-loop, fasen, agent-prompt) en `llm/` (event-interface + fake adapter) bestaan sinds v2-2 (#169, tracer bullet met fake provider); `knowledge/` (FTS5-index + per-corpus zoekfunctie) sinds v2-4 (#171).

## Componenten

### `app/domain/` — deterministische kern

- **v1:** `verzet_advies.py`, `knwu_categories.py`, `message_recognition.py`, `lookups.py` + `knwu_categories.json`. Antwoorden leeftijdscategorie-, licentie- en verzetvragen zonder LLM-call (route `bypass`).
- **Interface:** pure functies; invoer gebruikersbericht + lookup-toestand, uitvoer antwoord of `NeedsInput`. Sinds v2-5 (#172) staat de gedeelde tool-uitvoering van `bereken_verzet` in `verzet_tool.py` (schema + validatie + `Outcome`), hergebruikt door `web/function_calls.py` (v1) en `chat/tools.py` (v2).
- **v2-verdict: hergebruik** — ongewijzigd; de v2-agent gebruikt `bereken_verzet` als tool.

### `app/web/` — proxy

- **v1:** `main.py` — routes (`/chat`, `/feedback`, `/healthz`, `/chat/status`), security headers, rate limit, background-jobs, turn-orkestratie.
- **v2-verdict: verbeteren** — blijft FastAPI-proxy; orkestratie verhuist naar `chat/`, zelf blijft routes + security + job-model. Nieuw: `FLOW`-feature flag voor de cutover; sinds v2-5 (#172) ook de wiring van de agent-tools en de FTS5-index (`KNOWLEDGE_DB_PATH`/`KNOWLEDGE_CORPUS_ROOT`). Details: [reference/web.md](../reference/web.md).

### `app/chat/` — gespreksloop

- **v1:** geen eigen module — gesprek wordt beheerd door Mistral (`conversation_id`); fasen (`phases.py`) mappen platform-SSE-events; `context.py` injecteert contextregels.
- **v2:** wordt de kern: eigen turn-loop (system-prompt, turns, tools, max. iteraties), conversation-store (volledige turns in SQLite, purge op gespreksniveau — ADR-0011), fasen ontleend aan eigen events i.p.v. provider-events.
- **v2-verdict: rebuild.** Sinds #169 (tracer bullet) bestaan `turn_loop.py` (tool-loop + iteratieplafond), `phases.py` (fasen uit eigen events) en `agent.py` + `prompts/agent-system.md`; sinds v2-5 (#172) is dat de **sturende systeemprompt** (gedestilleerd uit de v1 router-/expert-prompts) en `tools.py` met de tools van de enkele agent: corpus-tools `zoek_knwu`/`zoek_regio`/`zoek_club`/`zoek_archief` over de FTS5-index (prompt steering volgens de bronvolgorde), sinds #176 ook `lees_document` (alle chunks van één document) en sinds #177 multi-query in de prompt; plus `bereken_verzet`. Sinds v2-6 (#173) bewaart `conversation_store.py` de volledige beurten van een gesprek in de eigen SQLite (purge op gespreksniveau onder de 2-dagen-retentie, korter dan de feedback-retentie); de turn-loop krijgt eerdere beurten uit de store mee, zodat vervolgvragen context behouden zonder platformconversatie-id. Details: [reference/chat.md](../reference/chat.md).

### `app/llm/` — LLM-aansluiting

- **v1:** `mistral_client.py` — dunne laag over de Conversations API (streaming, function-calls, handoff-semanticiek).
- **v2:** neutrale event-interface `chat(system, turns, tools) -> Iterator[Event]` (`TextDelta`/`ToolCall`/`Done`/`Error`) met per provider een adapter (`mistral/` eerste, `anthropic/` ná de gate). Tool-loop in de app, niet in de adapter.
- **v2-verdict: rebuild.** Sinds #169 bestaat de provider-neutrale interface in `llm/events.py` plus de gescripte fake adapter (`llm/fake.py`, demo + testdubbel); sinds #170 (v2-3) is de echte Mistral Chat Completions-adapter er in `llm/mistral/` (model/reasoning via `LLM_MODEL`/`LLM_REASONING` in de omgevingsconfiguratie). Details: [reference/llm.md](../reference/llm.md).

### `app/knowledge/` — kennis en retrieval

- **v1:** geen app-module — retrieval woont in Mistral-libraries, gevoed door `scripts/sync_libraries.py` uit `knowledge-documents/`.
- **v2:** corpus blijft `knowledge-documents/` (pipeline ongewijzigd); retrieval is app-zijdig SQLite **FTS5** (`index.py` bouwt de index, `search.py` biedt per-corpus zoekfuncties `zoek_knwu`/`zoek_regio`/`zoek_club`/`zoek_archief`); embeddings alleen als de eval-set aantoont dat FTS tekortschiet (ADR-0011). Sinds v2-4 (#171). Details: [reference/knowledge.md](../reference/knowledge.md).
- **v2-verdict: rebuild** (nieuw).

### `app/feedback/` — logging en tracking

- **v1:** `store.py` (SQLite-feedback, alleen content bij duim-omlaag, retentie/purge), `tracing.py` (content-vrije routing-traces).
- **v2:** performance-tracking per turn: duur van intake, LLM-calls en tools, plus aantal calls/tokens en route (#162 besluit 7) — sinds v2-7 (#174) gebouwd als `performance.py` (content-vrije `turn_performance`-tabel, p50/p90-samenvatting voor de acceptatiegate, `/debug/performance` achter de bestaande loopback-gate). De gesprekshistorie zelf staat sinds v2-6 (#173) in de conversation-store van `chat/` (zelfde SQLite-bestand en purge-patroon, eigen 2-dagen-retentie; privacy-notitie in de UI bij de cutover bijgewerkt). Details: [reference/feedback.md](../reference/feedback.md).
- **v2-verdict: verbeteren.**

### `app/static/` — GUI/PWA

- **v1 = v2:** `index.html`, `viewport.js`, PWA (manifest, service worker, icons).
- **v2-verdict: hergebruik** — alleen de fasen-teksten veranderen van inhoud, niet van mechanisme (polling op `/chat/status`).

## Vervalt of vervangt in v2

- De light-model intake (`intake.py`) vervalt — de 0-call lookups blijven als pre-check.
- De router-agent, handoffs en per-expert-prompts (`scripts/prompts/`) worden één sturende system-prompt voor de enkele agent (prompt steering naar de juiste tools).
- Websearch vervalt in fase 1 (ADR-0011); app-side zoektool + allowlist is een fase-2 ticket.
- Platformprovisioning (`scripts/create_agents.py`, `sync_libraries.py`, `scripts/architectures/`) wordt niet meer onderhouden en valt weg met de v1-opruiming.
