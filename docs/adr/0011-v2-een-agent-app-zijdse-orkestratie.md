---
status: accepted
---

# v2: één agent, app-zijdse orkestratie, provider-neutrale LLM-interface

Productieantwoorden duurden 1 tot 4+ minuten (metingen in `eval - Mistral large high.md`, december 2026). De timing-experimenten (`eval-low`, `eval-low-limit`, reasoning high/low) toonden dat model- en completion-tuning dat niet structureel fixt: de dominante latency zit
in het Mistral-agentplatform zelf — router → handoff → expert zijn meerdere serverzijdige model-calls vóór de eerste tekst, en hosted websearch was de langzaamste route. Bovendien pint de platformarchitectuur de app vast op Mistral: gespreksgeschiedenis, retrieval (libraries) en websearch bestaan daarbuiten niet.

Besluit (grill 2026-12, zie issue #162): v2 vervangt het agentplatform door **één agent** via plain chat completions, met **app-zijdse orkestratie**. De provider-neutrale interface is een event-stream — `chat(system, turns, tools) -> Iterator[Event]` met`TextDelta`/`ToolCall`/`Done`/`Error` — en de tool-loop draait in de app (max. iteraties in config). 

Retrieval wordt app-zijdig **FTS5** over het eigen corpus; embeddings alleen als eigen opvolgticket wanneer de eval-set aantoont dat FTS tekortschiet. De light-model intake vervalt (deterministische lookups blijven als 0-call pre-check) en websearch vervalt in fase 1 (evalset-cases uitgeschakeld met toelichting; app-side zoektool incl. allowlist is een fase-2 ticket). Gesprekshistorie wordt volledig in de eigen SQLite opgeslagen onder de bestaande 30-dagen-retentie/-purge. De acceptatiegate: evalset-score ≥ huidige productie, eerste zichtbare fase < 3s, p50 < 30s, p90 < 60s. Cutover via feature flag (`FLOW=v1/v2`);
de v1-flow verdwijnt als opruimticket na een groene productieweek. 

De Anthropic-adapter komt pas ná de gate, tegen dezelfde seam. De packagestructuur wordt de componentkaart zelf: `app/web/`, `app/chat/`, `app/llm/`, `app/knowledge/`, `app/domain/`, `app/feedback/`, `app/static/` (zie [componentkaart](../explanation/componentkaart.md)).

## Considered options

- **Latency fixen binnen het agentplatform (reasoning/config-tuning)** — verworpen: de
  timing-experimenten lieten zien dat dit hooguit 20–30% brengt en dat reasoning-*high*
  op meerdere cases sneller was dan *low*; de platform-handoffs blijven de kostenpost.
- **Provider-switch als dunne adapter over de Conversations API** — verworpen: handoffs,
  library-RAG en hosted websearch bestaan niet bij Anthropic; zonder orkestratie te
  verhuizen is de switch niet eerlijk en de latency niet opgelost.
- **Beide providers tegelijk bouwen** — verworpen: eerst de gate halen met één provider,
  anders debug je twee harde problemen tegelijk; de neutraal opgeschreven interface maakt
  de tweede adapter een klein ticket.
- **Clean slate in een nieuwe repo** — verworpen: de deterministische kern, GUI,
  eval-harness en feedback-store zijn hergebruik per import; een parallelle v2-flow op
  een v2-branch in dezelfde repo houdt v1 ongestoord deploybaar.

## Consequences

- Vervangt bij de cutover ADR-0009 (router/experts-handoffs) en ADR-0010
  (verzet-agent); de deterministische bypass uit #91 blijft bestaan. ADR-0004
  (websearch-allowlist) rust tot de app-side zoektool er is.
- Privacy-verschuiving: chat-inhoud staat voortaan in de eigen DB (voorheen alleen bij
  duim-omlaag-feedback) — de privacy-notitie in de UI wordt bij de cutover bijgewerkt.
- Mistral-platformprovisioning (`scripts/create_agents.py`, `sync_libraries.py`,
  `scripts/architectures/`) wordt vanaf de v2-ontwikkeling niet meer uitgebreid en valt
  weg met de v1-opruiming.
- De eval-runner krijgt een flow-/provider-param zodat v1 en v2 (en later Mistral vs
  Anthropic) op dezelfde evalset te scoren zijn; de latency-meting per turn (intake,
  LLM-calls, tools) wordt onderdeel van de tracing (#162 besluit 7).
- De componentkaart in `docs/explanation/componentkaart.md` is de structurele gids;
  `AGENTS.md` verwijst ernaar in plaats van inhoud te dupliceren.
