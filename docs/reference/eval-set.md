# Eval-set

De eval-set is de launch-gate van de MVP: een vaste set clubvragen met verwacht antwoord en bron. Besloten in wayfinder-ticket [Grilling: eval-set specificeren](https://github.com/Atrium0804/WTChatbot/issues/13) (map #2). Bestanden: `eval/evalset.yaml` (de set), `eval/run_eval.py` (de runner), `eval/last_run.json` (resultaat van de laatste run).

## Schema

Bovenaan `evalset.yaml`, naast de lijst `evalset`:

| Veld | Type | Verplicht | Betekenis |
| --- | --- | --- | --- |
| `peildatum` | datum (`JJJJ-MM-DD`) | ja | De datum waarop de verwachte antwoorden kloppen. De runner (`load_peildatum` in `run_eval.py`) en de offline tests (`tests/test_run_eval.py`) rekenen hiermee in plaats van met de rundatum; `PeildatumTests` faalt als de runner een andere datum gebruikt. Ontbreekt het veld, dan stopt de runner met een `ValueError` |
| `selecties` | map: naam → lijst van `id`s | nee | Benoemde subsets van de set voor een snelle run zonder de hele gate te draaien (#175). `snel` = 5 vragen met een stabiele doorlooptijd van circa 1-2 min (1m09-2m07), gekozen uit de laatste volledige run (`eval - Mistral large high.md`) gecrosscheckt tegen `eval/last_run.json`; de uitschieters ver boven de 2 min (bv. 6m43) zijn connection-/rate-limit-artefacten, en bypass-vragen (0 ms) ontbreken omdat ze niets zeggen over de doorlooptijd. Draai met `python eval/run_eval.py --selectie <naam>`; de runner parseert strikt (onbekende flag = fout) en valideert dat naam en alle ids bestaan (`RuntimeError` anders) en zet `"selectie": "<naam>"` in de summary van `last_run.json` |

Per entry in `evalset`:

| Veld | Type | Verplicht | Betekenis |
| --- | --- | --- | --- |
| `id` | string | ja | Unieke code, bijv. `regio-nk-kwalificatie` |
| `categorie` | enum | ja | `knwu` \| `regio` \| `club` — bepaalt welke agent de vraag krijgt (tenzij `via: router`) en in welke categoriescore de vraag meetelt |
| `type` | enum | ja | `standaard` \| `websearch` \| `verheldering` |
| `taalniveau` | enum | nee | `B1` (default) \| `B2` — het taalniveau dat de runner per bericht in de contextregel injecteert (issue #52); de bron-check geldt bij `B2` |
| `vraag` | string | ja | Typische clubvraag |
| `verwacht_antwoord` | string | ja | Kernfeiten, gescheiden door `;` — elk item moet in het antwoord voorkomen; binnen een item scheidt `\|` alternatieven (één match volstaat, sinds review 2026-11-30). Houd kernfeiten kort (één tot drie woorden of getallen) |
| `bron` | string | ja, behalve bij`websearch` | `verheldering` | Verwachte bron (documentnaam of URL); bij `taalniveau: B2` moet die in een `Bron:`-regel van het antwoord staan, bij `B1` mag het antwoord géén `Bron:`-regel bevatten, ook niet bij `bypass`. Alternatieven scheiden met ` \| ` (één match volstaat) |
| `bron_v2` | string | nee | (#175) Bron die bij `--flow v2` in plaats van `bron` geldt — v2 heeft geen websearch, dus een online bron kan niet als geraadpleegd in de `Bron:`-regel staan; gebruik hier het corpus-document dat de v2-agent citeert |
| `versiedatum` | string | ja | Verwachte versie/datum van de bron |
| `verwacht_marker` | string | nee | Marker die in de **ruwe agent-output** moet voorkomen, bijv. `[BRONCONFLICT]` (#47). De proxy stript de marker vóór de gebruiker hem ziet, dus in productie-antwoorden is hij weg; de eval-runner draait offline en ziet de ruwe output |
| `niet_in_antwoord` | string | nee | Woorden gescheiden door `;` die NIET in het antwoord mogen staan, bv. termen uit een ongewenste routeringsvraag of overbodige verheldervragen. Zelfde tokenmatching als de kernfeiten |
| `via` | enum | nee | Alleen `router`: de vraag gaat naar de router-agent (`MISTRAL_AGENT_ID`) in plaats van de categorie-agent, dus end-to-end met handoff |
| `verwacht_route` | enum | nee | Assert de productie-route van de app (#92): `bypass` (deterministische lookup, 0 LLM-calls), `direct-<domein>` (direct-to-expert via de light intake) of `router`. Mismatch = FAIL |
| `verwacht_tool_aanroep` | boolean | nee | Assert het gedrag van de agent in de laatste beurt (#152): `true` = de agent roept `bereken_verzet` aan, `false` = geen aanroep (bijv. omdat de ETRTO-maat ontbreekt). Mismatch = FAIL |
| `beurten` | lijst van strings | nee | Eerdere gebruikersberichten in dezelfde conversatie, vóór `vraag`. De runner stuurt ze in volgorde; alleen het antwoord op `vraag` wordt gecheckt |
| `verwachte_agent` | string | nee | Agent die `vraag` moet beantwoorden (`router-agent` \| `knwu-agent` \| `regio-agent` \| `club-agent`). Vangt een conversatie die na een handoff bij de verkeerde agent blijft hangen |

Huidige verdeling: 31 vragen — 20 knwu, 5 regio, 6 club; 28 standaard, 1 websearch, 2 verheldering. 4 vragen gaan via de router, waarvan 3 met `verwachte_agent`; 5 vragen hebben `beurten` (issue #44). Alle entries hebben expliciet `taalniveau: B2`, behalve de 12 B1-vragen (issue #52). (Review 2026-11-30: ingekrompen van 38 naar 32; `strikethrough` is sinds de markdown-conversie van de KNWU-PDF's geen type meer. Review 2026-12-01: `knwu-bronconflict-u17-nieuweling` verwijderd — de `[BRONCONFLICT]`-marker (#47) blijft als runner-feature bestaan via `verwacht_marker`, maar wordt niet meer door een eval-entry afgetest.)

### Verzetadvies-entries (#152)

Acht entries met id `verzet-*` (categorie `knwu`, `taalniveau: B1`) toetsen het [verzetadvies](../../GLOSSARY.md) (ADR-0010) van een jongen geboren in 2011 (U17 Nieuweling, maximaal 7,68 m, banden 28-622):

| Entry | Route | Wat het toetst |
| --- | --- | --- |
| `verzet-voldoet` | `direct-verzet` | fiets blijft binnen het maximaal toegestane verzet |
| `verzet-te-zwaar-kransje` | `direct-verzet` | te zwaar; voorstel groter kleinste kransje |
| `verzet-te-zwaar-blad` | `direct-verzet` | te zwaar; voorstel kleiner kettingblad |
| `verzet-reguliere-cassette` | `direct-verzet` | te zwaar; voorstel reguliere cassette (11T en 12T) |
| `verzet-te-licht` | `direct-verzet` | ruim te licht |
| `verzet-alleen-wielmaat` | `direct-verzet` | alleen wielmaat in inches: de agent vraagt de ETRTO-maat en rekent niet (`verwacht_tool_aanroep: false`) |
| `verzet-bypass-alleen-maximaal-verzet` | `bypass` | alleen het maximaal toegestane verzet, met het hulpaanbod |
| `verzet-hulpaanbod-aangenomen` | `direct-verzet` | "Ja, graag" op het hulpaanbod start de verzet-agent met de bypass-gegevens als context |

De getallen in `verwacht_antwoord` komen uit `app/domain/verzet_advies.py`; `VerzetEvalsetTests` in `tests/test_run_eval.py` controleert dat ze nog kloppen. De eval toetst alleen route, function call en tekst. Gebruik een geboortejaar waarvan de categorie in het huidige en het volgende seizoen gelijk is (bijv. 2011): de bypass toont na november ook het volgend seizoen, terwijl de rekentool het huidige jaar gebruikt.

Bij `type: verheldering` is de vraag expres vaag (bv. "in welke categorie rijdt mijn kind?"); de bot moet dan een wedervraag stellen. De bot stelt één vraag per bericht, dus `verwacht_antwoord` bevat alleen wat in de éérste vraag hoort (bv. `geboortejaar`); met `niet_in_antwoord` controleer je dat er geen overbodige vragen bij staan. De bron-check vervalt, dus `bron` en `versiedatum` zijn daarbij optioneel.

Een test (`tests/test_run_eval.py`, `Run3ReviewTests`) legt per vraag het oordeel uit de handmatige review van eval run 3 vast en controleert dat de evalset met de echte run-3-antwoorden (`tests/fixtures/eval_run3_antwoorden.json`) tot hetzelfde oordeel leidt. Pas je een entry aan, draai dan de tests.

## Meting: "correct mét correcte bron"

Deterministisch, zonder LLM-judge (kosten en non-determinisme):

1. **Bron**: bij `taalniveau: B2` moet een van de `Bron: ...`-regels van het antwoord na normalisatie (lowercase, alleen letters en cijfers) de `bron` in de evalset bevatten, of één van de alternatieven. Locale-segmenten (`/nl_NL/`), `/index.php` en de sessie-parameter `sid` tellen niet mee. Bij `taalniveau: B1` (default) moet het antwoord juist géén `Bron:`-regel bevatten.
2. **Kernfeiten**: elk token van elk item van `verwacht_antwoord` staat los in het antwoord. Binnen een item zijn `\|`-gescheiden alternatieven toegestaan — één alternatief matchen is genoeg (review 2026-11-30: het model kiest soms andere woorden, bv. "vóór vandaag" waar "afgelopen" staat). Getallen en woorden van maximaal 3 tekens moeten als heel token voorkomen (`5` matcht niet in `15`, `ja` niet in `jaar`); langere woorden als woordbegin (`verzeker` matcht `verzekering`). Getallen worden genormaliseerd: `11.05` = `11:05`, `08:30` = `8.30`, `€ 10,-` = `10,00` = `10`.
3. **Verboden woorden**: geen van de woorden uit `niet_in_antwoord` mag in het antwoord voorkomen; `last_run.json` toont ze onder `verboden_gevonden`.
4. **Verheldering** (`type: verheldering`): de bron-check vervalt; de kernfeiten (de wedervraag) en eventueel `niet_in_antwoord` tellen.
5. **Agent** (alleen met `verwachte_agent`): de agent die het antwoord op `vraag` gaf moet de verwachte agent zijn. De naam komt uit `agent_id` van de `message.output` in de response, vertaald via de `MISTRAL_AGENT_ID*`-variabelen.
6. **Route** (alleen met `verwacht_route`, #92): de route die de runner spiegelt uit de app (`bypass` | `direct-<domein>` | `router`) moet gelijk zijn aan `verwacht_route`.

7. **Tool-aanroep** (alleen met `verwacht_tool_aanroep`, #152): de agent riep in de laatste beurt wel of niet een function call aan. De runner voert function calls uit en beantwoordt ze met dezelfde code als de app (`function_calls.run_turn`); `last_run.json` toont ze onder `function_calls_laatste_beurt`.

Een vraag is "correct mét correcte bron" als alle checks slagen.

Websearch-vragen krijgen 300 s timeout en 3 pogingen, overige vragen 180 s en 2 pogingen. `eval/last_run.json` bevat per vraag het volledige antwoord, een `trace` (per beurt de vraag, de agent(s) die antwoordden en `duur_ms`), en per vraag `route`, `route_reden` (`regex_lookup` of `intake_lookup` bij een bypass, `via_router` bij `via: router`, anders de trace-reden van de app: `confident_domain`, `low_confidence`, `expert_not_configured` of de reden van een intake-fout), `duur_ms`, `llm_calls` (aantal `message.output`-calls in de laatste beurt; 0 bij `bypass`) en `intake_ms` (de light-intake-call, #91). In de summary staat per route een aggregatie (`per_route`: n, ok, gemiddelde_duur_ms, llm_calls_totaal) — daarmee zijn de 4 baseline-vragen (#92: 2 lookup, 2 library) vóór/na de snelheidsflow direct vergelijkbaar.

## Contextregels

Elk bericht krijgt dezelfde contextregels als in productie (`app/web/context.py`): per bericht het taalniveau van de entry (`taalniveau`, default B1 — sinds issue #52 de productiestandaard), bij de eerste beurt de datum, bij een geboortejaar uit de jeugdindeling de leeftijdscategorie (weg en veld) en de licentie, bij een leeftijd in jaren zonder geboortejaar een regel dat het geboortejaar onbekend is (vraag het eerst), en bij een oude aanduiding of kalenderaanduiding ("categorie 3", "MU12, VU13") de nieuwe leeftijdscategorie. Als datum geldt de `peildatum` uit `evalset.yaml`, niet de rundatum; daarmee rekent de runner ook het bypass-antwoord en de seizoenen uit.

## Route spiegelen (#91/#92)

De runner spiegelt de route-beslissing van de app per vraag (`plan_entry` in `run_eval.py`, zelfde operaties als productie — `app/domain/lookups.py` + `app/web/intake.py`): `beurten` en `vraag` gaan in volgorde door `lookups.recognize_turn`, met de lookup-toestand van de vorige beurt. Is een eerdere beurt een herkende onvolledige vraag, dan vult de runner die net als de app aan met de light intake en `lookups.complete_with_intake`. Is de beslissing voor `vraag` ReadyForBypass, dan is de route `bypass` (`route_reden: regex_lookup`) en komt het antwoord uit `lookups.render_answer`, zonder conversation te starten; het taalniveau bepaalt of er een bronregel staat. Gaat `vraag` positief in op het verzetaanbod van het vorige bypass-antwoord (`lookups.accepted_verzet_offer`) of is het een vraag om verzetadvies (`lookups.asks_verzetadvies`), dan kiest `intake.route_before_intake` de route `direct-verzet` (`route_reden: verzet_offer_accepted` of `verzetadvies_vraag`, zonder intake), zoals de app; ontbreekt `MISTRAL_AGENT_ID_VERZET`, dan stopt de runner met een `RuntimeError`. Noemt `vraag` een regionale competitie (MNC, Hans van den Hengel, HvH) zonder KNWU-onderwerp, dan kiest dezelfde functie `direct-regio` (`route_reden: regio_competitie`, zonder intake). Bij een aangenomen aanbod start de runner alleen met `vraag` een nieuwe conversation met de bypass-feiten als contextregels. Anders geldt `via: router` als vaste router-route, en start de runner de light intake (1 call naar `mistral-small-latest`, `MISTRAL_CHAT_COMPLETIONS_URL`/`MISTRAL_INTAKE_MODEL`). `intake.decide_route` kiest dan een intake-ondersteunde bypass (`route_reden: intake_lookup`, alleen voor een herkende onvolledige vraag), direct-to-expert (confidence ≥ `INTAKE_CONFIDENCE_THRESHOLD`, expert-id uit `MISTRAL_AGENT_ID_<DOMEIN>`) of router.

## Gate

| Gate | Eis |
| --- | --- |
| Globaal | ≥ 90% correct mét correcte bron |
| Per categorie (knwu/regio/club) | ≥ 90% |
| Harde gate: `type: websearch` | 100% — deze mogen nooit falen |

## Runner

`eval/run_eval.py` draait **offline** tegen dezelfde agents via de Mistral Conversations API (per vraag een nieuwe conversation, zelfde prompt en contextregels als productie) — niet tegen de draaiende bot. Een live smoke-test tegen de gedeployde bot is post-MVP.

De runner streamt (`stream: true`), net als de app. De timeout (180 s, bij `type: websearch` 300 s) geldt daarom tussen twee stream-events, niet voor de hele run: een lange run met websearch en handoffs faalt alleen als de stream stilvalt. Een fout die Mistral midden in de stream meldt (`conversation.response.error`) telt als netwerkfout en start de conversation opnieuw, binnen het aantal pogingen.

```bash
python eval/run_eval.py                    # hele set (de gate)
python eval/run_eval.py --selectie snel    # alleen de 5 vragen van selectie 'snel' (#175)
```

Met `--selectie <naam>` draait de runner alleen de vragen van die benoemde selectie uit `evalset.yaml`, in evalset-volgorde — handig voor een snelle vergelijking (bv. v1 vs v2 op dezelfde vragen met dezelfde duurmeting). De gate (≥ 90%) is alleen betekenisvol op de volledige set; bij een selectie is de exit-code en `gate_gehaald` in `last_run.json` informatief. De timingkolommen (`duur_ms` per vraag, `per_route.gemiddelde_duur_ms`) blijven gewoon vergelijkbaar.

### Flow-parameter: v1 vs v2 (#175)

```bash
python eval/run_eval.py --flow v1                   # huidige Mistral Conversations-agents (default)
python eval/run_eval.py --flow v2                   # app-zijde turn-loop (ADR-0011)
python eval/run_eval.py --flow v2 --selectie snel   # snelle v2-vergelijking op 5 vragen
```

Bij `--flow v2` spiegelt de runner de v2-flow van de app (`web/main.py`): dezelfde deterministische pre-check (`bypass`/`aanvulling`, 0 LLM-calls), anders de turn-loop (`chat/turn_loop.run_turn`) met de Mistral Chat Completions-adapter (model/reasoning/timeout uit de omgevingsconfiguratie, `web/config.py`) en de corpus-tools over de FTS5-index. De runner bouwt de index zo nodig eerst bij (`knowledge_index.ensure_index`, zoals de app bij `FLOW=v2`).

Bij v2 is het routevocabulaire anders: `bypass`/`aanvulling`/`agent`. Daarom wordt in een v2-run alleen `verwacht_route: bypass` geassert (de pre-check is in beide flows gelijk); de v1-routes `direct-*`/`router` gaan in v2 naar de enkele agent. De `verwachte_agent`-check vervalt in v2 (één agent, geen handoffs). Per vraag staat tevens `first_output_ms` in het resultaat — de tijd tot het eerste zichtbare event (tekst of tool), de basis voor de gate "eerste fase < 3 s".

**Websearch-cases zijn bij `--flow v2` uitgesloten**: fase 1 van v2 heeft geen websearch-tool (de agent legt uit en verwijst, ADR-0011/#167). De uitgesloten cases staan met toelichting in de summary van `last_run.json` onder `uitgesloten_voor_v2` en tellen niet mee in de gate — zodat de vergelijking met v1 eerlijk blijft. Bij v1 (default) gelden ze wel, inclusief de harde 100%-gate.

In de summary van `last_run.json` staat voorts `flow` (`"v1"`/`"v2"`) en `selectie`. Elke run wordt tevens weggeschreven naar `eval/last_run_<flow>.json` (`last_run_v1.json` / `last_run_v2.json`), zodat een v1- en een v2-run naast elkaar blijven staan in plaats van elkaar te overschrijven — te vergelijken op score, `duur_ms`, `per_route` en `first_output_ms`. `last_run.json` is altijd de laatste run.

| Variabele (uit `.env` in de repo-root) | Betekenis |
| --- | --- |
| `MISTRAL_API_KEY` | Verplicht |
| `MISTRAL_CHAT_COMPLETIONS_URL` | Optioneel; default gepind op de EU-endpoint `https://api.eu.mistral.ai/v1/chat/completions` (zelfde als `app/web/config.py`), zodat prompts/antwoorden de EU niet verlaten. `MISTRAL_CONVERSATIONS_URL` (v1-agents) default US-endpoint — de EU-endpoint heeft geen `/v1/conversations` (404, geverifieerd 2026-12-04) |
| `MISTRAL_AGENT_ID_KNWU` / `_REGIO` / `_CLUB` | Agent per categorie; fallback `MISTRAL_AGENT_ID` |
| `MISTRAL_AGENT_ID_VERZET` | Verzet-agent, voor de `direct-verzet`-route (#152); zonder deze variabele stopt de runner bij de eerste verzet-entry met een `RuntimeError` |
| `MISTRAL_AGENT_ID` | Router-agent, voor vragen met `via: router` |

Waarden uit de env-file overschrijven gelijknamige shellvariabelen (`load_dotenv(override=True)`), zodat nieuwe agent-ids na `scripts/create_agents.py --apply` direct gelden.

Output: per-vraag resultaat op stdout, volledig resultaat in `eval/last_run.json`, exit-code 0 als de gate gehaald is, anders 1. **Nooit in CI draaien** (geen live API-calls in CI).

## Onderhoud

- De beheerder (zie [operations.md](../operations.md)) runt de eval-set handmatig na elke library-update (seizoenwissel) en bij elke prompt-wijziging.
- Missers (falende vragen) noteert de beheerder als entry in [LEARNINGS.md](../../LEARNINGS.md) met oorzaak en fix.
- Nieuwe vragen worden toegevoegd aan `eval/evalset.yaml`; de set is een door de agent gegenereerd voorstel dat de beheerder reviewt en corrigeert.
- De `peildatum` verandert alleen samen met de seizoensafhankelijke verwachte antwoorden (leeftijdscategorie, seizoen), bijvoorbeeld bij een seizoenwissel.
- Van feedback naar een prompt-wijziging met de eval-gate als controle: zie [how-to: gebruik feedback om prompts te finetunen](../how-to/gebruik-feedback-om-prompts-te-finetunen.md) (issue #55).
