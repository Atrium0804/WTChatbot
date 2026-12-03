# Van vraag naar antwoord: de hele pipeline uitgelegd

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gerereviewd.

Deze pagina legt uit wat er gebeurt tussen "gebruiker typt een vraag" en "gebruiker leest
het antwoord", geschreven voor beheerders met een technische achtergrond (bijvoorbeeld
data engineering) maar zonder voorkennis van web-apps of AI. De termen staan in het
[GLOSSARY.md](../../GLOSSARY.md); de componenten en hun interfaces in de
[componentkaart](componentkaart.md); de technische route-keuzes in
[hoe een vraag geroute wordt](vraag-routing.md).

## Het systeem in vogelvlucht

De chatbot is een **webserver met een chatpagina ervoor** die via een API met een AI-model
praat:

```mermaid
flowchart LR
    B["Browser / PWA<br/>(static/)"] -->|"HTTPS via reverse proxy (NPM)"| W["Webserver<br/>(app/main.py)"]
    W -->|"vraag + gespreksgeschiedenis"| A["AI-provider<br/>(Mistral Conversations API)"]
    A -->|"antwoord streamt binnen"| W
    W -->|"antwoord + fasen"| B
    W --> D["SQLite-database<br/>(app/data/wtchat.db)"]
    W --> T["Tracing / debug<br/>(app/tracing.py)"]
```

Vergelijking met een data-landschap: de webserver is de ** serving layer** (zoals een
API-laag bovenop een database), de SQLite-database is de **bron van waarheid voor
feedback en gespreksstate**, en de AI-provider is een **externe service** die je aanroept
met een prompt en die streaming output teruggeeft — vergelijkbaar met een externe
compute-service in een pipeline.

## Stap voor stap: één bericht

1. **De gebruiker stuurt een bericht.** De browser doet `POST /chat` naar de webserver.
2. **Deterministische pre-check.** Sommige vragen beantwoordt de app zelf, zonder AI:
   leeftijdscategorie, licentie, maximaal toegestaan verzet. Dat is een **lookup in een
   JSON-bestand** (`app/knwu_categories.json`) — te vergelijken met een cache-hit: 0
   externe calls, direct antwoord. Zie `deterministische bypass` in het GLOSSARY.
3. **Anders: 202 + achtergrondtaak.** De webserver zegt "aanvaard" (HTTP 202) en start een
   achtergrondjob. De browser pollt ondertussen `GET /chat/status/{job_id}` om de
   voortgang (fase) op te halen — de pagina toont "Ik doorzoek de KNWU-regelgeving…".
4. **Intake (light model).** Eerst één kleine, goedkope AI-call die de vraag
   classificeert (KNWU / regio / club / verzet). Op basis daarvan kiest de app de route:
   direct naar de juiste expert-agent, of via de router-agent.
5. **De hoofd-call naar de AI.** De app stuurt de prompt + de gespreksgeschiedenis naar
   de Mistral Conversations API met `stream: true`. Het antwoord komt binnen als een
   **SSE-stream** (server-sent events): kleine events die de app vertaalt naar fasen en
   tekst. Als de agent een **tool** wil gebruiken (bijvoorbeeld `bereken_verzet`), pauzeert
   de stream, voert de app de tool uit (pure Python, `app/function_calls.py`), stuurt het
   resultaat terug, en de agent gaat verder — maximaal 3 tool-aanroepen per beurt.
6. **Antwoord terug naar de browser.** De tekst wordt opgebouwd uit de stream; bij B2-vragen
   moet het antwoord een `Bron:`-regel bevatten met de gebruikte bron.
7. **Opslag.** Feedback (duim omlaag + toelichting) gaat naar de SQLite-database
   (`app/store.py`), met een retentie van 30 dagen. Routing-trace (zonder inhalt) gaat
   naar `app/tracing.py` voor debugging.

## Waar state woont

| State | Woont in | Opmerking |
| --- | --- | --- |
| Gespreksgeschiedenis (v1) | Bij Mistral (`conversation_id`) | v2 verhuist dit naar de eigen database (ADR-0011) |
| Lookup-toestand (bypass) | In het geheugen van de app, per conversatie | |
| Feedback + retentie | SQLite op de server (`app/data/wtchat.db`) | alleen content bij duim-omlaag |
| Routing-traces | In het geheugen + optioneel lokaal debugpaneel | content-vrij |
| Kennisdocumenten | `knowledge-documents/` in de repo → Mistral-libraries | v2: eigen corpus + FTS5-retrieval |

## Beheerworkflows op hoofdlijnen

- **Deployen:** `scripts/deploy-nas.ps1 -Apply -Up` kopieert de app naar de NAS; zie
  [zet de app op de server](../how-to/zet-de-app-op-de-server.md).
- **Kennis bijwerken:** documenten in `knowledge-documents/` → sync naar de libraries, zie
  [synchroniseer libraries](../how-to/synchroniseer-libraries.md).
- **Kwaliteit bewaken:** de eval-set draaien, zie [draai de eval-gate](../how-to/draai-de-eval-gate.md).
- **Meldingen bekijken:** `scripts/feedback_report.py` en `scripts/trace_conversation.py`,
  zie [raadpleeg feedback voor triage](../how-to/raadpleeg-feedback-voor-triage.md) en
  [bekijk lokale routing-traces](../how-to/bekijk-lokale-routing-traces.md).

## Volgende stap

De onderliggende AI-concepten (taalmodel, prompt, tool, RAG, streaming) staan uitgelegd in
[taalmodel en onderliggende technieken](taalmodel-en-technieken.md).
