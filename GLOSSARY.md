# WTChatbot

De kennischatbot voor wielrenclubs: beantwoordt vragen over KNWU-regelgeving, licenties, wedstrijden en clubzaken op basis van de eigen documenten (RAG), met het KNWU Kenniscentrum als online autoriteit.

**Wielie**:
De naam van de chatbot zoals gebruikers hem zien (webapp en PWA).
_Avoid_: "Wheely", "de app"

## Bronnen en routing

**Kenniscentrum**:
Het online KNWU-kenniscentrum (kenniscentrum.knwu.nl). Autoritaire bron voor **welke versie** van een reglement de nieuwste is (met versiedata en wijzigingsmemo's), en voor licentiepakketten/tarieven en verzekeringen. Voor de **inhoud** van een regel is de reglementstekst zelf leidend (Titel 20, Nationale Besluiten), ook boven de uitlegpagina's van het Kenniscentrum.
_Avoid_: "de KNWU-site", "de website van de KNWU" als vage aanduiding

**Bibliotheek (Library)**:
De documentverzameling in Mistral Studio waarover RAG-retrieval plaatsvindt. Elke club heeft er vier: de KNWU-bibliotheek, de Regio-library, de Club-library en een archief-library met oude versies (alleen voor wijzigingsvragen).
_Avoid_: doclib, documentmap (die termen horen bij de Vibe-spiegel, niet bij de chatbot)

**Regio-library**:
De regiodocumenten, Eerste bron voor vragen over regionale wedstrijden in regio Midden Ooost; vragen over wedstrijdregelgeving met expliciete fallback naar de KNWU-bibliotheek.

**Club-library**:
De clubdocumenten van WTC Woerden (ZMC, clubreglementen, WTC-jeugddocumenten en de Website-teksten). Enige bron voor clubvragen. Alleen de club-agent gebruikt deze library, ook als een document over KNWU- of regio-onderwerpen gaat.

**ZMC (Zaterdagmiddagcompetitie)**:
De clubcompetitie van WTC Woerden op zaterdagmiddag, met een eigen indeling in groepen op leeftijd en ervaring in plaats van de KNWU-leeftijdscategorieën. Niet de MNC. Info en reglement staan in de Club-library.

**MNC (Midden Nederland Competitie)**:
De regionale wedstrijdreeks in regio Midden. Er zijn twee MNC's: de MNC Veldrijden (cross) en de MNC wegwielrennen. Niet de ZMC. Hoort bij de Regio-library.

**MNC wegwielrennen**:
De MNC voor het wegwielrennen in regio Midden. Niet de MNC Veldrijden.
_Avoid_: Hans van den Hengel Competitie, HvH (gebruikers mogen deze namen wel gebruiken; de bot noemt het MNC wegwielrennen)

**Website-teksten**:
De pagina's van de jeugdsite van WTC Woerden, beheerd als markdown in de WebsiteWTCjeugd-repo. Gelden als actuele clubinformatie en staan in de Club-library. Vervangen het raadplegen van wtcwoerden.nl, dat de bot niet kan lezen.
_Avoid_: "wtcwoerden.nl" als bron in antwoorden, "de site"

**KNWU-bibliotheek**:
De nationale regelgevingsdocumenten (Titel 20, Nationale Besluiten, Handboek Veldrijden), alleen de hoofdstukken met algemene bepalingen, wegwielrennen en veldrijden. Enige toegestane bron, naast het Kenniscentrum, voor vragen over KNWU, landelijke of club/regio-overkoepelende wedstrijdregels en de organisatie van nationale wedstrijden en nationaal kampioenschappen (NK).

**Bronvolgorde**:
Vaste routering per vraagtype: KNWU-vragen alleen KNWU-bibliotheek en/of Kenniscentrum; regio-vragen (MNC Veldrijden, MNC wegwielrennen) eerst Regio-library (fallback KNWU); clubvragen alleen Club-library; wijzigingsvragen alleen het archief. In v1 afgedwongen door router/handoffs per library; in v2 (#172) door prompt steering naar de juiste corpus-tool van de enkele agent.
_Avoid_: "zoek overal", ongescopeerde retrieval



**Zichtbare revisies**:
Regelgeving-PDF's bevatten doorgestreepte (vervallen) en nieuw toegevoegde tekst door elkaar. Doorgestreepte tekst is nooit de huidige regel en wordt nooit geciteerd. De KNWU publiceert geen versie zonder zichtbare revisies.
_Avoid_: "de schone versie" (die bestaat niet; bedoel je onze eigen afgeleide tekst, zeg dan opgeschoonde versie)

**Opgeschoonde versie**:
De markdown die wij zelf van een KNWU-PDF met zichtbare revisies maken: doorgestreepte tekst eruit, rode tekst gemarkeerd als gewijzigd, tabellen als markdown-tabel en koppen met hun kopjespad; Titel 20 en de Nationale Besluiten staan er per hoofdstuk in, als één bestand per hoofdstuk. Staat in de actuele library in plaats van het PDF; het is geen officiële KNWU-publicatie.
_Avoid_: "schone versie", "gecleande PDF"

**Kopjespad**:
De reeks bovenliggende koppen die elke kop in een opgeschoonde versie meekrijgt (bijv. "2. WEGWIELRENNEN › … › NK Weg Jeugd › Landelijk Jeugd Toernooi(LJT)"), zodat een losse passage herkenbaar blijft naar discipline en paragraaf.
_Avoid_: "breadcrumb", "kopregel"

**Opschoonrapport**:
Het rapport dat `scripts/clean_pdf.py` naast elke opgeschoonde versie schrijft (`knowledge-documents/review/`): bovenaan de twijfelgevallen die een mens afvinkt, daaronder alle weggehaalde stukken per pagina met context en onderaan de gevonden koppen.

**Twijfelgeval**:
Een plek in het opschoonrapport waar het script mogelijk iets mist of te veel weghaalt: doorgehaalde letters of cijfers die niet rood zijn (een los doorgehaald opsommingsteken telt niet), een bijna-doorhaling (rode tekst met een lijn net buiten de doorhaalband, blijft staan), of rode tekst in een document zonder enige gevonden doorhaling.

**Knowledge-documents**:
De lokale bronmap (`knowledge-documents/`) met per library één submap (`knwu/`, `regio/`, `club/`, `archive/`). Bron van waarheid voor de sync naar de Mistral-libraries. Uitzondering: `review/` bevat opschoonrapporten en wordt nooit gesynct.
_Avoid_: "kennismap", "documentenmap"

**Sync**:
Het local → remote synchroniseren van `knowledge-documents/` met de bijbehorende Mistral-libraries: de submapnaam is gelijk aan de librarynaam, en remote documenten zonder lokale tegenhanger worden uit de actieve library verwijderd. Archiveren van oude versies gebeurt handmatig (zie ADR-0005).

## Architectuur en flow (snelheid)

**Agent-architectuur**:
Kern van ADR-0009: een kleine router-agent (`mistral-small-latest`) als voordeur, domeinexperts (knwu/regio/club/archief) op `mistral-large-latest`, direct expert→expert handoffs (geen return-handoff), geen aparte zoek-agents, en de app-side intake + deterministische bypass. Switchbaar via de active-pointer (`scripts/architectures/active`, #95).

**Route**:
De weg die een bericht door de app nimmt (#91): `bypass` (deterministische lookup, direct app-antwoord), `direct-<domein>` (direct-to-expert na intake met hoge confidence) of `router` (via de router-agent). Gelogd in `/chat/status` (`route`) en in de eval (`verwacht_route`, `per_route` in `last_run.json`). In de v2-flow (#169) is de inhoudelijke route `agent` (de enkele agent via de turn-loop) en kan de 0-call pre-check bovendien `aanvulling` opleveren (aanvullingsvraag bij een onvolledige lookup).

**Inhoudelijke route**:
Elke route behalve de deterministische bypass: `direct-<domein>` of `router`. Een agent stelt het antwoord op. Tegenhanger van de bypass; welke van de twee het wordt, hangt af van de intake.
_Avoid_: agent-route, "naar een agent"

**Routecontract**:
Eén tabel die per vraag of gesprek vastlegt welke route de app moet kiezen: deterministische bypass of inhoudelijke route. Elk reviewgeval over routering krijgt hier een regel, met de herkomst erbij.
_Avoid_: routetabel, bypass-lijst

**Gesprek**:
Eén chat in Wielie: alle beurten vanaf het eerste bericht, tot de gebruiker de pagina herlaadt of de app herstart. Bevat zowel bypass-antwoorden als antwoorden van een agent.
_Avoid_: conversatie (verwarrend met het agentgesprek), sessie

**Beurt**:
Eén bericht van de gebruiker plus het antwoord van de app. Een geweigerd bericht (te lang, te veel vragen per uur) is geen beurt.
_Avoid_: turn (in Nederlandse tekst), vraag (een beurt kan ook een kort antwoord zijn)

**Agentgesprek**:
Het deel van een gesprek dat een agent kent: alleen de beurten op de inhoudelijke route. Begint bij de eerste inhoudelijke beurt; bypass-antwoorden ziet de agent niet.
_Avoid_: Mistral-conversatie (als domeinterm), "het gesprek" als je alleen het agentdeel bedoelt

**Vervolgbericht**:
Een kort bericht dat alleen samen met de vorige beurt iets betekent, zoals "2014", "weg" of "alleen meisjes". Het hoort bij de vorige beurt: na een lookup vult of wijzigt het die lookup, na een antwoord van een agent gaat het naar de agent. Alleen als eerste beurt van een gesprek is een los gegeven een eigen lookup. Een vervolgbericht op een onvolledige lookup-vraag heet een **aanvulling**. Tegenhanger: de zelfstandige vraag, die op zichzelf te begrijpen is en niets van eerdere beurten erft.
_Avoid_: vervolgvraag (zegt niet of het bericht zelfstandig is), verdiepingsvraag

**Antwoord op een aanbod**:
Een vervolgbericht dat ingaat op een hulpaanbod in het vorige antwoord, zoals "ja graag" na "Heb je hulp nodig bij het controleren of aanpassen van het verzet van je fiets?". Bij een positief antwoord start het agentgesprek bij de verzet-agent, met de gegevens uit het bypass-antwoord (geboortejaar, geslacht, categorie, maximaal toegestaan verzet, bron en versie) als context. Een ander antwoord volgt de gewone weg.
Het aanbod staat alleen onder het bypass-antwoord op een initiële verzetvraag voor wegwielrennen en vervangt dan de slotvraag over het doorzoeken van de KNWU-documenten. Andere bypass-antwoorden blijven zonder aanbod: categorie- en licentievragen, gecombineerde vragen waarin verzet bijzaak is, en verzetvragen voor veldrijden (daar is het verzet vrij).

**Deterministische bypass**:
Een pure feitelijke lookup-vraag (leeftijdscategorie, licentie, maximaal verzet per discipline, oude categorie-indeling) beantwoordt de app zelf uit `app/domain/knwu_categories.json` met een overzicht met bron en versie — zonder agentgesprek; de Mistral-conversation start dan niet eens. Ook midden in een gesprek: bij een zelfstandige lookup-vraag, of bij een vervolgbericht op een eerdere lookup. Twee ingangen: de app herkent de vraag direct (geen enkele LLM-call), of de bypass volgt pas na de intake (één intake-call) bij een herkende vraag waarvan het geboortejaar alleen nog bevestigd moest worden. De intake vult nooit een gegeven aan dat de gebruiker niet zelf noemde, en maakt van een afgewezen vraag geen bypass.

**Intake (light-model intake)**:
Eén kleine LLM-call per bericht (`mistral-small-latest` via de Chat Completions API, `app/web/intake.py`) die het bericht als JSON classificeert: intentie, domein, discipline, geboortejaar, confidence. Bepaalt samen met de herkenning van de app (lookup, onvolledige lookup of geen lookup) de route.

**Direct-to-expert**:
De app start een conversatie direct bij de domeinexpert (via `MISTRAL_AGENT_ID_KNWU`/`_REGIO`/`_CLUB`/`_ARCHIEF`) als de intake het domein met confidence ≥ drempel (`INTAKE_CONFIDENCE_THRESHOLD`, default 0,8) bepaalt — de router-call wordt zo bespaard.

**Fase**:
De zichtbare stap in de typing-indicator (#93): "Ik lees je vraag…", "Ik bereken de leeftijdscategorie…", "Ik doorzoek de KNWU-regelgeving…", "Ik doorzoek de regio-/clubdocumenten…", "Ik raadpleeg kenniscentrum.knwu.nl…", "Ik stel je antwoord op…". De background-job zet SSE-events (`stream: true`) om in `job["phase"]` (`app/web/phases.py`); de UI pollt `/chat/status`. Bij een deterministische bypass géén fase — het antwoord verschijnt direct. In de v2-flow (#169) zet de turn-loop de eigen events om in de fase (`app/chat/phases.py`); het GUI-mechanisme (polling op `/chat/status`) is ongewijzigd.

**Turn-loop (v2)**:
De app-zijdse gespreksloop in `app/chat/turn_loop.py` (ADR-0011, #169): roept de provider-neutrale `chat(system, turns, tools)` aan, consumeert de eigen events (`TextDelta`/`ToolCall`/`Done`/`Error`), voert tool-aanroepen zelf uit en stuurt de resultaten terug het gesprek in — begrensd door het iteratieplafond (`TURN_MAX_ITERATIONS`). Vanaf de laatste iteratie is er een **force-answer**: de call draait zonder tool-definities, met een expliciete instructie als laatste user-bericht (#175); tool-aanroepen die het model dan tóch doet, leiden tot één extra geforceerde ronde vóórdat het plafond echt raise. Fasen worden aan deze eigen events ontleend, niet aan provider-SSE-events.

**Pre-check (v2)**:
De deterministische lookup als 0-call pre-check vóór de LLM-beurt in de v2-flow (#169): een complete lookup wordt direct beantwoord (bypass), een onvolledige lookup levert een aanvullingsvraag op, een niet-eligibel bericht gaat naar de turn-loop. De light-model intake wordt in de v2-flow niet meer aangeroepen.

**Aanvullingsvraag**:
Het 0-call antwoord van de pre-check bij een herkende onvolledige lookup (#169): de app vraagt het ontbrekende gegeven (doorgaans het geboortejaar) direct aan de gebruiker, in plaats van de intake te raadplegen. In v1 voltooide de intake die aanvulling.

**FLOW (feature flag)**:
Omgevingsvariabele `FLOW=v1|v2` voor de cutover naar v2 (ADR-0011, #167): `v1` is de bestaande Mistral-platform-flow, `v2` de eigen turn-loop met provider-adapter. Default `v1`; een ongeldige waarde is een configuratiefout (hard falen).

**Fake provider (scripted adapter)**:
`app/llm/fake.py`: een provider-adapter zonder netwerk die een script van events afspeelt. Maakt de v2-flow demoable met nep-antwoorden (#169) en de turn-loop testbaar zonder LLM-calls.

**Active-pointer**:
`scripts/architectures/active` — plat tekstbestand met de naam van de actieve architectuur-variant (`<naam>.json` in dezelfde map). Switchen = andere naam + redeploy; agent-namen blijven identiek, dus `.env`-ids blijven geldig (#95).

## Renners en wedstrijden

**Discipline**:
Het wieleronderdeel waarop een vraag of wedstrijd betrekking heeft. Wielie behandelt uitsluitend wegwielrennen en veldrijden; baanwielrennen valt buiten het domein.

**Leeftijdscategorie**:
De categorie waarin een renner start (bijv. U13, U17 Nieuweling). De categorie-indeling is gebaseerd op het geboortejaar. Wedstrijden kunnen gereden worden per categorie, of met meerdere categorieën tegelijk, waarbij jongens en meisjes van een verschillend geboortejaar samen rijden (bijv. jongens U9 en meisjes U10). Zo'n gecombineerde categorie wordt aangeduid met 'JO9/MO10' (jongens onder 9, meisjes onder 10); de KNWU-wedstrijdkalender schrijft dezelfde groep als 'MU9, VU10'.
_Avoid_: "categorie" zonder toevoeging, "klasse", "leeftijdsklasse"

**Oude categorie-indeling**:
De numerieke jeugdindeling van vóór 2026 (Categorie 1 t/m 7, daarna Nieuwelingen), die nog in regiodocumenten en bij ouders en trainers voorkomt. Elk nummer is een gecombineerde categorie van jongens en meisjes van een verschillend geboortejaar (bijv. categorie 3 = JO11/MO12); Categorie 0 bestaat niet. De vertaling staat in de Website-tekst *KNWU - leeftijdscategorieën*. De bot noemt een oude aanduiding altijd samen met de nieuwe, bijv. "categorie 3 (JO11/MO12)", zodat de bron herkenbaar blijft.
_Avoid_: "cat. 3" zonder de nieuwe aanduiding erbij

**Veldritseizoen**:
Het wedstrijdseizoen veldrijden, dat over twee kalenderjaren loopt (Titel 20: september t/m maart). Een renner rijdt het hele veldritseizoen in de leeftijdscategorie waarin hij per 1 januari van dat seizoen valt, in het najaar dus een categorie hoger dan op de weg (bv. een jongen geboren in 2015: U12 op de weg in 2026, U13 in het veldritseizoen 2026-2027).
_Avoid_: "winterseizoen", "crossseizoen" zonder jaartallen

**Peiljaar**:
Het kalenderjaar dat bepaalt in welke leeftijdscategorie een renner start: bij wegwielrennen het jaar van de wedstrijd, bij veldrijden het jaar waarin het veldritseizoen eindigt. De leeftijd voor de indeling is het peiljaar min het geboortejaar.
_Avoid_: "seizoensjaar"; "wedstrijdjaar" bij veldrijden


**Licentie**:
De wedstrijdlicentie die de KNWU aan een renner verleent; die geeft het startrecht. Welke licentie een renner nodig heeft, volgt alleen uit het geboortejaar, niet uit discipline of geslacht. Indeling seizoen 2026 (Titel 20, art. 20.0.002): **KNWU Licentie U13** (het jaar waarin je 5 t/m 12 wordt) en **KNWU Licentie U17** (13 t/m 16); vanaf 17 jaar de **KNWU Licentie 17+**. Namen en leeftijdsgrenzen kunnen per seizoen wijzigen (tot 2025: U15 en 15+); Titel 20 is leidend. Eén licentie omvat meerdere leeftijdscategorieën (bv. seizoen 2026: een jongen geboren in 2020 heeft een KNWU Licentie U13 en rijdt in leeftijdscategorie U7). Altijd een KNWU-licentie: ook als een regio- of clubdocument naar een licentie verwijst; regio's en clubs geven zelf geen licenties uit.
_Avoid_: "licentiecategorie" (de KNWU-bronnen gebruiken dat woord ook voor ploegklassen en de oktober-regeling), "licentietype", "regiolicentie"; alleen de U-aanduiding ("U13") als je de licentie bedoelt

**Licentiepakket**:
De variant van een licentie — Basis, Plus of Premium — die bepaalt welk buitenlands startrecht, welke verzekeringsdekking en welke extra's een renner heeft. Alleen de KNWU Licentie U17 en 17+ hebben pakketten; de KNWU Licentie U13 kent één variant.
_Avoid_: "pakket" zonder context, "licentiesoort"

**KNWU-lidmaatschap**:
Verplicht voor licentiehouders; zonder licentie voldoende voor alleen trainingen en clubactiviteiten (geen wedstrijden).

**Wedstrijdcategorie**:
De indeling van een wedstrijd naar niveau (bijv. Cat. II nationale wedstrijd, regionale wedstrijd).
_Avoid_: "categorie" zonder toevoeging

## Taal

**Taalniveau B1**:
Standaardniveau van alle antwoorden (gem. zinslengte 10-15 woorden, max 20). De app biedt een zichtbare keuze voor B2 ("Antwoorden: Uitgebreid"); de keuze staat in localStorage op het apparaat en de proxy injecteert er per bericht een contextregel van (issue #52).
_Avoid_: "makkelijke taal", "eenvoudig Nederlands"

**Taalniveau B2**:
Niveau op verzoek, gekozen in de app (gem. max 20 woorden, max 25). Bij elk B2-antwoord wordt actief aangeboden het (deel)antwoord naar B1 om te zetten, o.a. om te delen met ouders.

## Kwaliteit en beheer

**Verzin niets**:
De bot gebruikt alleen gezaghebbende bronnen en geeft alleen antwoorden die daarmee onderbouwd zijn. Hij verzint nooit regels, data of bedragen en doet geen aannames over wat de gebruiker niet gezegd heeft. Ontbreekt informatie, is de bron niet actueel of spreken bronnen elkaar tegen, zodat geen juist antwoord mogelijk is, dan zegt hij dat expliciet in het antwoord.
_Avoid_: "best guess", "waarschijnlijk" als antwoord zonder bron

**Bronconflict**:
Een verschil over dezelfde regel tussen de reglementstekst (Titel 20, Nationale Besluiten) en een andere bron, zoals een uitlegpagina van het Kenniscentrum. De bot antwoordt volgens de reglementstekst, noemt het verschil kort in het antwoord, en het verschil wordt zonder vraagtekst gesignaleerd aan de beheerder.
_Avoid_: "fout in de bron", "tegenstrijdigheid" als vage aanduiding

**Eval-set**:
Vaste set van ±20 typische clubvragen met verwacht antwoord en bron. Launch-gate: ≥90% correct; wordt her-run na elke Library-update.
_Avoid_: testset, testvragen (in deze context)

**Reviewronde**:
Eén keer handmatig de vaste scenario's (beginvraag plus vervolgvragen, afgeleid van eerdere negatieve feedback) doorlopen in de lokaal draaiende bot, met beoordeling via de feedbackknop, gevolgd door een AI-analyse van die feedback en goedgekeurde verbeteringen. Rondes herhalen tot geen scenario meer een duim omlaag krijgt; de scenario's voeden later de Eval-set.
_Avoid_: "testronde", "even testen"

**Feedbackgeschiedenis**:
De reeks laatste vraag/antwoord-paren (turns) van een conversatie die bij een duim-omlaag samen met de feedback wordt opgeslagen, puur voor triage — standaard de laatste 10 turns binnen één sessie. De laatste turn staat ook los als vraag/antwoord bij de feedback-row.
_Avoid_: "chatlog", "conversatielog", "de hele conversatie opslaan"

**Verzetadvies**:
De functie waarmee Wielie controleert of het verzet van de fiets van een renner binnen het maximaal toegestane verzet valt en een passend verzet adviseert: een kettingbladadvies, een cassetteadvies en een reguliere-cassetteadvies — ook als het huidige verzet ruim te licht is. Alleen voor wegwielrennen; de uitkomst vermeldt dat in een voetnoot. De rekensom is deterministisch (Python), nooit het taalmodel.
_Avoid_: Verzettenadvies, verzetcontrole (dat is de controle op een wedstrijd)

**Kettingblad**:
Het tandwiel voor aan de crank. Bij twee kettingbladen is het **buitenblad** het grootste en het **binnenblad** het kleinste; met één kettingblad heet de fiets **1x**.
_Avoid_: voorblad, groot/klein voorblad

**Optimale configuratie**:
Een combinatie van een geldig kleinste tandkransje (11 t/m 16T) met het grootste kettingblad waarbij het zwaarste verzet nog binnen het maximaal toegestane verzet valt. Het aantal tanden mag oneven zijn.

**Kettingbladadvies**:
Advies waarin alleen het kettingblad verandert en de cassette blijft: het grootste kettingblad dat bij het huidige kleinste tandkransje binnen het maximaal toegestane verzet valt. Bij twee kettingbladen kan het buitenblad wijzigen, alleen het binnenblad overblijven, of één nieuw kettingblad beide vervangen.

**Cassetteadvies**:
Advies waarin alleen de cassette verandert en het kettingblad blijft (of alleen het binnenblad overblijft): het kleinste geldige tandkransje dat binnen het maximaal toegestane verzet valt.

**Reguliere-cassetteadvies**:
Advies waarin kettingblad en cassette allebei veranderen: één kettingblad met een even aantal tanden en een reguliere cassette, waarvan het verzet het dichtst bij het maximaal toegestane verzet ligt. Vervalt als het kettingblad- of cassetteadvies al een reguliere cassette heeft.

**Zwaarste verzet**:
Het verzet van de fiets bij het grootste kettingblad en het kleinste tandkransje. Het mag niet boven het maximaal toegestane verzet uitkomen. Tegenhanger: **lichtste verzet** (kleinste kettingblad, grootste tandkransje).
_Avoid_: "maximale verzet" voor de fiets zelf (dat is het maximaal toegestane verzet)

**Bereik**:
De verhouding zwaarste verzet / lichtste verzet van een configuratie, als percentage (bijv. 320%). Bij één kettingblad is dat grootste / kleinste tandkransje. Een kleiner kettingblad of een cassette met een groter kleinste tandkransje verkleint het bereik.

**Wielomtrek**:
De afgerolde omtrek van het wiel in meters of millimeters, berekend uit de ETRTO-bandenmaat: π × (velgdiameter + 2 × banddikte).
_Avoid_: bandomtrek; de wielmaat in inches gebruiken om een verzet te berekenen

**ETRTO-bandenmaat**:
De gestandaardiseerde aanduiding op de bandzijkant: banddikte-velgdiameter in mm (bijv. 28-622). Verplichte invoer voor het verzetadvies.
_Avoid_: wielmaat (24", 26", 28") als invoer voor een berekening; dat is alleen een globale aanduiding

**Reguliere cassette**:
Cassette met een 11T of 12T als kleinste tandkransje, goed verkrijgbaar in de detailhandel. Bij het reguliere-cassetteadvies wint de variant die het dichtst bij het maximaal toegestane verzet uitkomt; bij gelijke stand 11T.

**Jeugdcassette**:
Cassette met een kleinste tandkransje van 13 t/m 16T; vaak op bestelling.

**Maximaal toegestaan verzet**:
De KNWU-regel voor de afstand die een fiets per volle pedaalomwenteling mag afleggen, uitgedrukt in meters. De toepasselijke regel wordt bepaald door discipline, geslacht, leeftijdscategorie en wedstrijdjaar of veldritseizoen; dezelfde leeftijdscategorie kan voor jongens en meisjes een ander maximaal toegestaan verzet hebben.
_Avoid_: "grens" (zegt niet of het de regel, de uitkomst of een afbakening bedoelt)

**Verzet**:
De afstand die een fiets aflegt bij één volle pedaalomwenteling, in meters — de gangbare term in de wielersport. De KNWU drukt het maximaal toegestane jeugdverzet uit in meters per omwenteling. De bandenmaat (via de wielomtrek) zet een tandwielverhouding om in verzet: `verzet (m) = wielomtrek (mm) × (tanden voor / tanden achter) / 1000`.
_Avoid_: "ontwikkeling" voor deze afstand; "verzet" voor de tandwielverhouding zelf (dat is de overbrenging, bijv. 52×14)

**Beheerder**:
De benoemde eindverantwoordelijke (plus vervanger) voor ntfy-alerts, feedback-triage (nu via `scripts/feedback_report.py`, zie [how-to: feedback raadplegen voor triage](docs/how-to/raadpleeg-feedback-voor-triage.md); permanent: `/admin/feedback`), Library-updates bij seizoenstart en het archief van oude versies. Staat met naam/rol in `docs/operations.md`.

## Delivery

**Webapp (PWA)**:
De chatbot als installeerbare webapp op de telefoon: manifest + service worker + iconen in `app/static/` installatie vereist HTTPS (zie ADR-0007).
_Avoid_: "app" (suggereert een store-app — via Capacitor is een apart post-MVP-pad), "bladwijzer", "link op het beginscherm"

## AI- en app-technieken

Uitleg voor niet-AI-lezers: zie [taalmodel en onderliggende technieken](docs/explanation/taalmodel-en-technieken.md) en [van vraag naar antwoord](docs/explanation/van-vraag-naar-antwoord.md).

**Taalmodel (LLM)**:
Een programma getraind op enorme hoeveelheden tekst dat een vervolg genereert op een gegeven invoer (prompt). Weet niets over de club uit zichzelf; alle clubkennis komt uit de documenten die het model bij de vraag krijgt (RAG).
_Avoid_: "de AI" als vage aanduiding; "het brein"

**Prompt**:
De volledige invoer naar het taalmodel: system prompt + gespreksgeschiedenis + de nieuwe vraag.

**System prompt**:
De vaste instructieregel bovenaan de prompt (wie de bot is, welke bronnen leidend zijn, toon, "verzin niets"). In v1 staat hij per platform-agent in `scripts/prompts/`; in v2 is er één **sturende systeemprompt** voor de enkele agent (`app/chat/prompts/agent-system.md`, #172).
_Avoid_: "de/ai prompt" als vage term; "instructions" in het Nederlands

**Sturende systeemprompt (v2)**:
De ene system prompt van de enkele v2-agent (`app/chat/prompts/agent-system.md`, #172), gedestilleerd uit de v1 router-/expert-prompts. Stuurt via **prompt steering** de tool-keuze: bronvolgorde per vraagtype (welke corpus-tool), archief alleen bij wijzigingsvragen, websearch-uitleg in fase 1.

**Corpus-tool (v2)**:
Een per-corpus zoektool van de enkele v2-agent over de FTS5-index: `zoek_knwu`, `zoek_regio`, `zoek_club`, `zoek_archief` (`app/chat/tools.py`, #171/#172). Elke tool scopeert strikt op één corpus; de bronvolgorde bepaalt welke tool de prompt steering kiest. Naast de corpus-tools zijn `lees_document` (alle chunks van één document in één keer, #176) en `bereken_verzet` tools van dezelfde agent.

**Token**:
De eenheid waarin een taalmodel tekst verwerkt en rekent (een woord of een deel ervan). Bepaalt zowel de kosten als de maximale lengte van invoer/uitvoer.

**Tool (function call)**:
Een functie die het model aan de app kan vragen uit te voeren (bijv. `bereken_verzet`); de app voert uit en stuurt het resultaat terug in het gesprek.

**Agent**:
Een AI-configuratie met eigen system prompt en kennis, plus optionele tools/handoffs op het Mistral-platform (v1: router + domeinexperts). In v2 (ADR-0011) is er één agent zonder platform.

**Handoff**:
Het doorgeven van een gesprek van de ene agent naar de andere binnen het Mistral-platform; elke handoff is een extra model-call met de hele geschiedenis — de hoofdoorzaak van v1-latency.
_Avoid_: "doorsturen" als vage term

**RAG (retrieval-augmented generation)**:
Het opzoeken van relevante documentstukken vóór het genereren, zodat het model antwoordt op basis van de eigen documenten in plaats van eigen "kennis".

**FTS (full-text search)**:
Zoeken op letterlijke woorden in een geïndexeerd corpus (SQLite FTS5 in v2) — te vergelijken met een inverted index. Alternatief: embeddings.

**Embedding**:
Een tekst omzetten in een vector (lijst getallen) die betekenis vangt, om semantisch te zoeken ("kettingblad" vindt "tandwielverhouding"). Nauwkeuriger bij parafrases, wel extra verwerking bij document-updates.

**Streaming (SSE)**:
Het live binnensturen van het antwoord als reeks events (server-sent events), in plaats van wachten tot het complete antwoord. Maakt fasen en time-to-first-token mogelijk.

**Event / TextDelta**:
Eén bericht in de stream. In de provider-neutrale v2-interface (`chat(...) -> Iterator[Event]`) zijn de soorten `TextDelta` (stukje antwoordtekst), `ToolCall`, `Done`, `Error` en `Usage` (tokenverbruik van de call, #174).

**Gespreksgeschiedenis**:
De eerdere berichten van een gesprek die bij elke call worden meegestuurd, zodat het model op volgvragen kan ingaan. In v1 bewaart Mistral deze (conversation_id); v2 bewaart de turns in de eigen SQLite-database (ADR-0011).

**Conversation-store (v2)**:
De eigen SQLite-opslag van alle beurten van een gesprek (`app/chat/conversation_store.py`, #173), onder de retentie met purge op gespreksniveau (standaard 2 dagen, korter dan de feedback-retentie). Levert de **gespreksgeschiedenis** voor vervolgvragen en vervangt daarmee de platformconversatie-id van v1.

**Prompt caching**:
Herhaalde invoer (system prompt, documenten) door de provider maar één keer laten verwerken; goedkoper en sneller. In deze app via `PROMPT_CACHE_KEY`.

**Stub-mode**:
Offline modus zonder API-key: `/chat` antwoordt met een duidelijk gemarkeerd `[STUB]`-voorbeeldantwoord, zodat je lokaal kunt ontwikkelen en testen.

**Latency / time-to-first-token**:
Doorlooptijd van een vraag; time-to-first-token is de tijd tot het eerste zichtbare stukje antwoord. v2-gate: p50 < 30s (ADR-0011).

**Performance-meting (v2)**:
De content-vrije cijfers per beurt (`app/feedback/performance.py`, #174): duur van de onderdelen (pre-check, LLM-calls, tools), aantal LLM-calls, tokenverbruik, route en het moment van de eerste zichtbare output. In de eigen SQLite (`turn_performance`), opvraagbaar via `/debug/performance`; de p50/p90-samenvatting is de basis voor de latency-acceptatiegate. Mislukte beurten staan met `ok = 0` en tellen niet mee in de samenvatting.

**Reverse proxy**:
De server vóór de app die HTTPS regelt en het verkeer doorstuurt (NPM op de NAS, Caddy op de VPS-doel).
