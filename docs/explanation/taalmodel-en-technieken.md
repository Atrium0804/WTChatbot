# Taalmodel en onderliggende technieken, uitgelegd

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gereviewd.

Deze pagina legt de AI- en app-technieken achter de chatbot uit zonder voorkennis. Elke
term staat ook in het [GLOSSARY.md](../../GLOSSARY.md). De beslissingen erachter staan
in de [ADR's](../adr/) — in het bijzonder [ADR-0011](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md)
voor de v2-architectuur.

## Het taalmodel (LLM)

Een **taalmodel** (LLM, large language model) is een programma dat is getraind op enorme
hoeveelheden tekst en daardoor een vervolg kan voorspellen op een gegeven tekst. Je geeft
het een **prompt** (invoertekst) en het genereert token voor token een antwoord. Een
**token** is zo'n stuk tekst (een woord, of een deel van een woord) — net zoals een
woord in een database een record is, is een token de eenheid waarin het model rekent en
waarmee je betaalt.

Belangrijke eigenschappen:

- Het model **weet niets** van de club: alles wat het weet over KNWU-regels komt uit de
  documenten die je hem geeft (zie **RAG** hieronder). Daarom staat in de prompt de regel
  "verzin niets".
- **Instellingen (completion args)**: `temperature` (0 = voorspelbaar, vastberaden),
  `reasoning_effort` (hoeveel interne "denkstappen" het model neemt — trager maar
  preciezer), `max_tokens` (maximale lengte van het antwoord). In deze app configurable
  via env-vars en de architectuur-variant (`scripts/architectures/`).

## Prompt en system prompt

De **prompt** is alles wat je het model stuurt: de **system prompt** (de vaste
instructies: wie de bot is, welke bronnen leidend zijn, welke toon) plus de
**gespreksgeschiedenis** (eerdere berichten) plus de nieuwe vraag. De system prompt staat
in `scripts/prompts/` per agent. De prompt is als de "code" van de applicatie: wijzigingen
ertaan zijn prompt-engineering en worden via de eval-set gecheckt.

## Tools (function calling)

Een model kan niet zelf rekenen of bestanden lezen. Met **tools** (ook: function calling)
vraagt het model de app om een functie uit te voeren — bijvoorbeeld `bereken_verzet` — en
krijgt het resultaat terug om in het antwoord te verwerken. De tool-definities en de
uitvoering staan in `app/web/function_calls.py`; de rekentool zelf in `app/domain/verzet_advies.py`.

## Streaming (SSE) en events

In plaats van te wachten tot het hele antwoord klaar is, streamt de provider het antwoord
**live** via **SSE** (server-sent events): een doorlopende stroom HTTP-berichten. Elk
bericht is een **event** — in de eigen interface van v2 bijvoorbeeld `TextDelta` (een
stukje antwoordtekst), `ToolCall` (het model wil een tool), `Done`, `Error`. De app
vertaalt die events naar de fase-teksten in de UI. Voordeel: de gebruiker ziet binnen
seconden al dat de bot bezig is (**time-to-first-token**, onderdeel van de
latency-doelstelling).

## RAG: de bot laten opzoeken in documenten

**RAG** (retrieval-augmented generation) betekent: in plaats van alle documenten in de
prompt te proppen, zoekt het systeem eerst de relevante stukken op en geeft alleen die
mee. In v1 gebeurt dat door het Mistral-platform (**libraries**: documentverzamelingen waar
het platform in zoekt). In v2 (ADR-0011) doet de app het zelf: documenten uit
`knowledge-documents/` worden geïndexeerd in een **FTS5**-index (voltekst-zoekmachine van
SQLite, te vergelijken met een inverted index die je zelf beheert) en de agent krijgt een
zoek-tool. **Embeddings** (semantisch zoeken op betekenis via vectoren) zijn de
alternative; de eval-set bepaalt of FTS volstaat.

## Agents en handoffs (v1) vs één agent (v2)

In v1 zijn er **meerdere agents** (router, knwu, regio, club, archief, verzet), elk met
eigen prompt en library. Een **handoff** is het doorgeven van het gesprek van de ene agent
naar de andere — elke handoff is een extra model-call met de hele geschiedenis als input,
en dat was de hoofdoorzaak van de traagheid (1–4 minuten per antwoord). In v2 is er **één
agent** met één prompt; de "routing" gebeurt via de prompt (welke tool/zoekopdracht) en
door de app zelf. Zie ADR-0011.

## Prompt caching

De system prompt en documenten veranderen zelden, maar zitten in elke call. **Prompt
caching** betekent dat de provider die herhaalde invoer maar één keer verwerkt (goedkoper
en sneller). In deze app via `PROMPT_CACHE_KEY` (staat standaard uit bij agent-conversaties).

## Prompt caching, eval-set en latency als kwaliteitsmaten

- De **eval-set** (`eval/evalset.yaml`) is de geautomatiseerde test-suite van de chatbot:
  een vaste set echte clubvragen met verwacht antwoord en bron. De runner
  (`eval/run_eval.py`) stelt elke vraag aan de bot en checkt bron + kernfeiten. De
  **gate** is ≥ 90% correct per categorie (websearch-vragen 100%). Te vergelijken met een
  CI-testsuite die moet slagen vóór een release.
- **Latency** is de doorlooptijd van een vraag. Gemeten per fase in de traces; de
  v2-doelstelling is p50 < 30s (ADR-0011).

## Webserver-zijde in het kort

De app is een **FastAPI**-webserver (`app/web/main.py`): routes (`POST /chat`,
`POST /feedback`, `GET /healthz`, `GET /chat/status/{job_id}`), rate-limiting,
security-headers en een SQLite-database (`app/feedback/store.py`). Draait als Docker-container
achter een reverse proxy (NPM op de NAS, Caddy op de VPS-doel). Zonder API-key draait de
app in **stub-mode** met gemarkeerde nenantwoorden, zodat je offline kunt ontwikkelen.
