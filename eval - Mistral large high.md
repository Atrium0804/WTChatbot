| Eval                           | high | low-limit |
| ------------------------------ | ---- | --------- |
| knwu-actuele-versie-titel20    | 1m49 | 2m01      |
| knwu-categorie-jongen-2013     | 1m02 | 4m30      |
| club-router-fiets-kopen        | 1m06 | fail      |
| regio-hvh-kalender-2026        | 1m09 | 2m06      |
| regio-techniekwedstrijden-2026 | 1m20 | 1m23      |
| club-vertrouwenspersoon        |      |           |



## Mistral large high

### Overzicht

| Resultaat | Eval-case | Doorlooptijd |
| --- | --- | --- |
| FAIL | knwu-verzekering-dekking | 6m43 |
| OK | knwu-verzet-u15 | 0m00 |
| OK | knwu-verzet-u17 | 0m00 |
| OK | knwu-inschrijfgeld-jeugd | 1m32 |
| FAIL-FIXED | knwu-nk-dispensatie-u10 | 1m28 |
| OK | knwu-actuele-versie-titel20 | 1m49 |
| OK | knwu-contact | 4m19 |
| OK | knwu-categorie-jongen-2013 | 1m02 |
| OK | knwu-verheldering-licentie-via-router | 2m04 |
| OK | knwu-verheldering-categorie-via-router | 0m32 |
| OK | knwu-router-geboortejaar-als-vervolg | 0m43 |
| OK | knwu-router-licentie-na-clubvraag | 0m00 |
| OK | knwu-vervolg-alleen-meisjes-gecombineerde-categorie | 0m00 |
| OK | club-router-fiets-kopen | 1m06 |
| OK | regio-hvh-kalender-2026 | 1m09 |
| OK | regio-nk-kwalificatie | 2m48 |
| OK | regio-juiste-knwu-regio | 1m21 |
| OK | regio-techniekwedstrijden-2026 | 1m20 |
| FAIL | club-contributie-jeugd-2026 | 3m22 |
| OK | club-zmc-wanneer | 2m02 |
| OK | club-vertrouwenspersoon | 1m21 |
| OK | club-gedragscode | 1m18 |
| OK | knwu-b1-categorie-jongen-2015 | 2m10 |
| OK | knwu-b1-overzicht-geboortejaar-2014 | 0m00 |
| OK | knwu-leeftijd-in-jaren-kind-van-6 | 0m01 |
| OK | regio-b1-mnc-starttijden | 0m57 |
| OK | club-b1-zmc-kosten | 1m54 |
| FAIL | verzet-voldoet | 2m00 |
| OK | verzet-te-zwaar-blad | 1m23 |
| OK | verzet-te-licht | 0m58 |
| OK | verzet-alleen-wielmaat | 0m25 |
| OK | verzet-bypass-alleen-maximaal-verzet | 0m00 |
| OK | verzet-hulpaanbod-aangenomen | 0m26 |

Doorlooptijden zijn afgerond op hele seconden; de exacte waarden staan in de JSON.

### Console-uitvoer

```
[FAIL] knwu-verzekering-dekking (direct-knwu, 403219.0ms, 3 calls)
[OK ] knwu-verzet-u15 (bypass, 0.0ms, 0 calls)
[OK ] knwu-verzet-u17 (bypass, 15.0ms, 0 calls)
[OK ] knwu-inschrijfgeld-jeugd (direct-knwu, 92172.0ms, 3 calls)
[FAIL] knwu-nk-dispensatie-u10 (direct-knwu, 87938.0ms, 2 calls)
[OK ] knwu-actuele-versie-titel20 (direct-knwu, 109219.0ms, 3 calls)
[OK ] knwu-contact (direct-knwu, 258515.0ms, 2 calls)
[OK ] knwu-categorie-jongen-2013 (direct-knwu, 62266.0ms, 1 calls)
[OK ] knwu-verheldering-licentie-via-router (router, 123547.0ms, 2 calls)
[OK ] knwu-verheldering-categorie-via-router (router, 31687.0ms, 1 calls)
[OK ] knwu-router-geboortejaar-als-vervolg (bypass, 43203.0ms, 0 calls)
[OK ] knwu-router-licentie-na-clubvraag (bypass, 0.0ms, 0 calls)
[OK ] knwu-vervolg-alleen-meisjes-gecombineerde-categorie (bypass, 0.0ms, 0 calls)
[OK ] club-router-fiets-kopen (router, 66110.0ms, 2 calls)
[OK ] regio-hvh-kalender-2026 (direct-regio, 69312.0ms, 2 calls)
[OK ] regio-nk-kwalificatie (direct-knwu, 168094.0ms, 2 calls)
[OK ] regio-juiste-knwu-regio (direct-knwu, 80641.0ms, 3 calls)
[OK ] regio-techniekwedstrijden-2026 (direct-regio, 79515.0ms, 3 calls)
[FAIL] club-contributie-jeugd-2026 (direct-club, 202094.0ms, 0 calls)
[OK ] club-zmc-wanneer (direct-club, 122312.0ms, 3 calls)
[OK ] club-vertrouwenspersoon (direct-club, 80875.0ms, 2 calls)
[OK ] club-gedragscode (direct-club, 78454.0ms, 2 calls)
Intake-call mislukt (http_429); val terug op de router
[OK ] knwu-b1-categorie-jongen-2015 (router, 129875.0ms, 1 calls)
[OK ] knwu-b1-overzicht-geboortejaar-2014 (bypass, 0.0ms, 0 calls)
[OK ] knwu-leeftijd-in-jaren-kind-van-6 (router, 1484.0ms, 1 calls)
[OK ] regio-b1-mnc-starttijden (direct-regio, 56672.0ms, 5 calls)
[OK ] club-b1-zmc-kosten (direct-club, 113875.0ms, 2 calls)
[FAIL] verzet-voldoet (direct-verzet, 119734.0ms, 0 calls)
[OK ] verzet-te-zwaar-blad (direct-verzet, 83156.0ms, 1 calls)
[OK ] verzet-te-licht (direct-verzet, 58063.0ms, 1 calls)
[OK ] verzet-alleen-wielmaat (direct-verzet, 25266.0ms, 1 calls)
[OK ] verzet-bypass-alleen-maximaal-verzet (bypass, 0.0ms, 0 calls)
[OK ] verzet-hulpaanbod-aangenomen (direct-verzet, 26015.0ms, 1 calls)
```

### Samenvatting

```json
{
  "totaal": 33,
  "ok": 29,
  "pct": 87.9,
  "per_categorie": {
    "regio": {
      "ok": 5,
      "totaal": 5,
      "pct": 100.0
    },
    "club": {
      "ok": 5,
      "totaal": 6,
      "pct": 83.3
    },
    "knwu": {
      "ok": 19,
      "totaal": 22,
      "pct": 86.4
    }
  },
  "per_route": {
    "bypass": {
      "n": 7,
      "ok": 7,
      "gemiddelde_duur_ms": 6174.0,
      "llm_calls_totaal": 0
    },
    "direct-club": {
      "n": 5,
      "ok": 4,
      "gemiddelde_duur_ms": 119522.0,
      "llm_calls_totaal": 9
    },
    "direct-regio": {
      "n": 3,
      "ok": 3,
      "gemiddelde_duur_ms": 68499.7,
      "llm_calls_totaal": 10
    },
    "direct-verzet": {
      "n": 5,
      "ok": 4,
      "gemiddelde_duur_ms": 62446.8,
      "llm_calls_totaal": 4
    },
    "router": {
      "n": 5,
      "ok": 5,
      "gemiddelde_duur_ms": 70540.6,
      "llm_calls_totaal": 7
    },
    "direct-knwu": {
      "n": 8,
      "ok": 6,
      "gemiddelde_duur_ms": 157758.0,
      "llm_calls_totaal": 19
    }
  },
  "harde_gate": {
    "types": [
      "websearch"
    ],
    "ok": 0,
    "totaal": 1
  },
  "gate_gehaald": false
}
```

### FAIL - knwu-verzekering-dekking

```json
{
  "id": "knwu-verzekering-dekking",
  "categorie": "knwu",
  "type": "websearch",
  "taalniveau": "B2",
  "ok": false,
  "bron_gevonden": "https://kenniscentrum.knwu.nl/nl_NL/voor-renners/veelgestelde-vragen-nieuwe-structuur, geraadpleegd op 9 november 2026; https://kenniscentrum.knwu.nl/nl_NL/verzekeringen-leden-en-licentiehouders, geraadpleegd op 9 november 2026",
  "bron_ok": true,
  "missende_kernfeiten": [
    "Regionale wedstrijden"
  ],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-knwu",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent",
    "knwu-agent",
    "knwu-agent"
  ],
  "beurten": [],
  "vraag": "Wat is er verzekerd bij een Basis-licentie versus een Premium-licentie?",
  "verwacht_antwoord": "Regionale wedstrijden; Basis; Premium; wereldwijd",
  "verwachte_bron": "kenniscentrum.knwu.nl/verzekeringen",
  "versiedatum": "2026",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\n\nBij een KNWU Licentie U17 of 17+ zit het verschil in de verzekeringsdekking vooral in het geografische bereik van de wedstrijddekking:\n\n- **Basispakket**: je bent verzekerd op wedstrijden waar je met het basispakket mag starten (wedstrijden in Nederland). Je kunt niet starten in het buitenland en hebt geen UCI-ID.\n- **Premiumpakket**: je bent wereldwijd verzekerd met wedstrijddekking, dus ook bij wedstrijden in het buitenland. Daarnaast ontvang je gratis een fysieke licentiepas.\n\nVoor beide pakketten geldt hetzelfde: de aansprakelijkheidsverzekering is de enige verzekering waar alle licentiehouders op terug kunnen vallen. De KNWU heeft hiervoor een collectieve verzekering afgesloten met een secundaire (particulier) aansprakelijkheidsdekking, met een verzekerd bedrag van maximaal € 2.500.000 per voorval. Eigen risico: € 1.000 voor schade aan zaken en € 5.000 voor persoonlijk letsel. Je moet wel eerst je eigen AVP aanspreken; pas als die geen dekking biedt, kun je een beroep doen op de KNWU-dekking. Schade die renners onderling veroorzaken (bijvoorbeeld in een valpartij) valt hier niet onder.\n\nDaarnaast heeft de KNWU voor alle licentiehouders (ongeacht pakket) een collectieve ongevallenverzekering afgesloten; in 2026 wordt de premie door de KNWU vergoed, vanaf 2027 wordt deze doorberekend in de licentietarieven. De kortlopende reisverzekering blijft voor alle licentiehouders aanvullend beschikbaar.\n\nBron: https://kenniscentrum.knwu.nl/nl_NL/voor-renners/veelgestelde-vragen-nieuwe-structuur, geraadpleegd op 9 november 2026\nBron: https://kenniscentrum.knwu.nl/nl_NL/verzekeringen-leden-en-licentiehouders, geraadpleegd op 9 november 2026\n\nWil je dit antwoord in begrijpelijk Nederlands (B1) om te delen met leden of ouders?",
  "trace": [
    {
      "vraag": "Wat is er verzekerd bij een Basis-licentie versus een Premium-licentie?",
      "agents": [
        "knwu-agent",
        "knwu-agent",
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 44360.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 403219.0,
  "llm_calls": 3,
  "intake_ms": 43500.0
}
```

### OK - knwu-verzet-u15

```json
{
  "id": "knwu-verzet-u15",
  "categorie": "knwu",
  "type": "strikethrough",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "bypass",
  "verwachte_route": "bypass",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [],
  "beurten": [],
  "vraag": "Wat is het maximaal toegestane verzet voor jongens U15 bij wegwielrennen?",
  "verwacht_antwoord": "6,70; U15; artikel 20.1.007",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "**U15**\n\n### Wegwielrennen 2027 · Jongens · geboortejaar 2013\n- **Categorie:** U15 (oude cat. 7)\n- **Verzet:** 6,70 meter\n- **Licentie:** U17\n\nHeb je hulp nodig bij het controleren of aanpassen van het verzet van je fiets?\n\nBron: TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "trace": [],
  "route_reden": "regex_lookup",
  "duur_ms": 0.0,
  "llm_calls": 0,
  "intake_ms": 0.0
}
```

### OK - knwu-verzet-u17

```json
{
  "id": "knwu-verzet-u17",
  "categorie": "knwu",
  "type": "strikethrough",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "bypass",
  "verwachte_route": "bypass",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [],
  "beurten": [],
  "vraag": "Welk maximaal verzet geldt voor U17 (nieuwelingen) bij wegwielrennen?",
  "verwacht_antwoord": "7,68; U17; Nieuweling; artikel 20.1.007",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "**U17 Nieuweling**\n\n### Wegwielrennen 2027 · Jongens · geboortejaar 2011\n- **Categorie:** U17 Nieuweling (oude cat. n.v.t.)\n- **Verzet:** 7,68 meter\n- **Licentie:** U17\n\n### Wegwielrennen 2027 · Jongens · geboortejaar 2012\n- **Categorie:** U17 Nieuweling (oude cat. n.v.t.)\n- **Verzet:** 7,68 meter\n- **Licentie:** U17\n\n### Wegwielrennen 2027 · Meisjes · geboortejaar 2011\n- **Categorie:** U17 Nieuweling (oude cat. n.v.t.)\n- **Verzet:** 7,68 meter\n- **Licentie:** U17\n\n### Wegwielrennen 2027 · Meisjes · geboortejaar 2012\n- **Categorie:** U17 Nieuweling (oude cat. n.v.t.)\n- **Verzet:** 7,68 meter\n- **Licentie:** U17\n\nHeb je hulp nodig bij het controleren of aanpassen van het verzet van je fiets?\n\nBron: TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "trace": [],
  "route_reden": "regex_lookup",
  "duur_ms": 15.0,
  "llm_calls": 0,
  "intake_ms": 0.0
}
```

### OK - knwu-inschrijfgeld-jeugd

```json
{
  "id": "knwu-inschrijfgeld-jeugd",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "Nationale_Besluiten_20260918 - 2. WEGWIELRENNEN.md, versie 2026-09-18 (art. 2.1.1); Nationale_Besluiten_20260918 - 1. ALGEMEEN.md, versie 2026-09-18 (art. 1.6.2, N1.2.054.12); Handboek Veldrijden Jeugd 2026-2027.md, seizoen 2026-2027 (De inschrijving › Inschrijfgeld / Bijschrijven)",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-knwu",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent",
    "knwu-agent",
    "knwu-agent"
  ],
  "beurten": [],
  "vraag": "Wat zijn de geadviseerde inschrijfgelden voor jeugd- en nieuwelingenwedstrijden en wat geldt bij bijschrijven?",
  "verwacht_antwoord": "nihil; 3,50; 120 uur; 10",
  "verwachte_bron": "Nationale_Besluiten_20260918",
  "versiedatum": "2026-09-18",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\n\n**Geadviseerde inschrijfgelden (wegwielrennen)**\n\nVoor individuele wegwedstrijden (geen competitiewedstrijden) gelden geen maximale inschrijfgelden; de organisator bepaalt zelf de hoogte, maar de KNWU publiceert een adviestabel (bedragen per renner per dag/wedstrijdonderdeel, inclusief afdracht aan de KNWU):\n\n- Jeugd U7–U15 (M/V): nihil (let op: vakantiekampen € 5)\n- U17 Nieuwelingen (M/J): criterium € 3,50, individuele tijdrit € 3,50, één- of meerdaagse wegwedstrijd (geen competitie) € 10 per renner\n\n**Bijschrijven (wegwielrennen)**\n\n- Bij criteriums: inschrijving opent 7 weken voor de start, sluit 5 dagen (120 uur) voor de wedstrijd; bijschrijven is mogelijk tot 30 minuten voor de wedstrijd.\n- Bij bijschrijven binnen 120 uur voor aanvang van de wedstrijd mag de organisator het inschrijfgeld verhogen met maximaal € 10.\n- Bij één- en meerdaagse wegwedstrijden is bijschrijven niet mogelijk; de inschrijving sluit 14 dagen voor een vrije wedstrijd.\n\n**Jeugdveldritten**\n\n- Voor een jeugdveldrit geldt een maximaal inschrijfgeld van € 5 per wedstrijd.\n- Bijschrijven na sluiting van de inschrijving (via MijnKNWU) is mogelijk tot uiterlijk 45 minuten voor de start van de betreffende categorie; je start dan achteraan en betaalt € 5 bijschrijfgeld.\n\nBron: Nationale_Besluiten_20260918 - 2. WEGWIELRENNEN.md, versie 2026-09-18 (art. 2.1.1); Nationale_Besluiten_20260918 - 1. ALGEMEEN.md, versie 2026-09-18 (art. 1.6.2, N1.2.054.12); Handboek Veldrijden Jeugd 2026-2027.md, seizoen 2026-2027 (De inschrijving › Inschrijfgeld / Bijschrijven)\n\nWil je dit antwoord in begrijpelijk Nederlands (B1) om te delen met leden of ouders?",
  "trace": [
    {
      "vraag": "Wat zijn de geadviseerde inschrijfgelden voor jeugd- en nieuwelingenwedstrijden en wat geldt bij bijschrijven?",
      "agents": [
        "knwu-agent",
        "knwu-agent",
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 48843.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 92172.0,
  "llm_calls": 3,
  "intake_ms": 43329.0
}
```

### FAIL - knwu-nk-dispensatie-u10

```json
{
  "id": "knwu-nk-dispensatie-u10",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": false,
  "bron_gevonden": "TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (art. 20.0.005); Nationale_Besluiten_20260918 - 2. WEGWIELRENNEN.md, versie 2026-09-18 (sectie 2.4.3); Handboek Veldrijden Jeugd 2026-2027.md",
  "bron_ok": true,
  "missende_kernfeiten": [
    "BMX"
  ],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-knwu",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent",
    "knwu-agent"
  ],
  "beurten": [],
  "vraag": "Mag een renner van categorie U10 die dispensatie heeft om in een categorie lager te rijden, meedoen aan het NK?",
  "verwacht_antwoord": "ja; 20.0.005; U6 t/m U8",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\nJa. Een renner van U10 met dispensatie om in een lagere leeftijdscategorie (U9) te rijden, mag meedoen aan het NK in die lagere categorie.\n\nTitel 20, art. 20.0.005 bepaalt dat een dispensatie voor een lagere jeugdcategorie (maximaal 1 categorie verschil) betekent dat de renner ook mag deelnemen aan het Nationaal Kampioenschap in de categorie waarvoor de dispensatie is verleend. Alleen U6 t/m U8 zijn hiervoor uitgesloten — een U10-renner die naar U9 rijdt, valt daar niet onder. De Nationale Besluiten (sectie 2.4.3, NK Weg Jeugd, kopje Dispensatie) bevestigen dit: wie toestemming heeft om een U-categorie lager te rijden, dient ook in die lagere categorie deel te nemen aan het NK, met dezelfde uitsluiting van U6 t/m U8. Voor het NK veldrijden geldt volgens het Handboek Veldrijden Jeugd 2026-2027 dat deelname aan het NK mogelijk is in de categorie waarin men dat seizoen heeft gereden.\n\nLet op: de dispensatie vervalt als de renner in de lagere leeftijdscategorie in nationale wedstrijden bij de eerste vijf in de uitslag eindigt. Voor het NK op de weg moet de renner además geselecteerd zijn via de selectieprocedure.\n\nBron: TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (art. 20.0.005); Nationale_Besluiten_20260918 - 2. WEGWIELRENNEN.md, versie 2026-09-18 (sectie 2.4.3); Handboek Veldrijden Jeugd 2026-2027.md",
  "trace": [
    {
      "vraag": "Mag een renner van categorie U10 die dispensatie heeft om in een categorie lager te rijden, meedoen aan het NK?",
      "agents": [
        "knwu-agent",
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 44485.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 87938.0,
  "llm_calls": 2,
  "intake_ms": 43453.0
}
```

### OK - knwu-actuele-versie-titel20

```json
{
  "id": "knwu-actuele-versie-titel20",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "https://kenniscentrum.knwu.nl/nl_NL/regelgeving/reglementen-en-jaarlijkse-besluiten, geraadpleegd op 2026-11-09; TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-knwu",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent",
    "knwu-agent",
    "knwu-agent"
  ],
  "beurten": [],
  "vraag": "Welke versie van Titel 20 Jeugdwielrennen is leidend en waar controleer ik dat?",
  "verwacht_antwoord": "21 september 2026; kenniscentrum",
  "verwachte_bron": "kenniscentrum.knwu.nl/regelgeving",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\n\nDe leidende versie van Titel 20 Jeugdwielrennen is de versie van september 2026 (in mijn bibliotheek: versie per 21 september 2026). Op het KNWU Kenniscentrum staat op dit moment (geraadpleegd op maandag 9 november 2026) geen nieuwere versie: daar staat \"TITEL 20-Jeugd in de wielersport.pdf (versie september 2026)\". Mijn kopie is dus niet verouderd.\n\nDe actuele versie controleer je altijd op het KNWU Kenniscentrum, via de pagina https://kenniscentrum.knwu.nl/regelgeving (onder \"Reglementen\" → \"Algemeen\" staat Titel 20 vermeld met de versiedatum). Staat daar een recentere datum dan in je eigen kopie, dan is de Kenniscentrum-versie leidend.\n\nBron: https://kenniscentrum.knwu.nl/nl_NL/regelgeving/reglementen-en-jaarlijkse-besluiten, geraadpleegd op 2026-11-09; TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21",
  "trace": [
    {
      "vraag": "Welke versie van Titel 20 Jeugdwielrennen is leidend en waar controleer ik dat?",
      "agents": [
        "knwu-agent",
        "knwu-agent",
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 66016.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 109219.0,
  "llm_calls": 3,
  "intake_ms": 43203.0
}
```

### OK - knwu-contact

```json
{
  "id": "knwu-contact",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "https://www.knwu.nl/contact, geraadpleegd op 9 november 2026",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-knwu",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent",
    "knwu-agent"
  ],
  "beurten": [],
  "vraag": "Hoe kan ik de KNWU bereiken als ik conflicterende informatie tegenkom?",
  "verwacht_antwoord": "070; 1900; dinsdag; vrijdag; 8:30; 12:00",
  "verwachte_bron": "knwu.nl/contact",
  "versiedatum": "2026",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\nJe bereikt de KNWU als volgt:\n\n- **E-mail**: via het contactformulier op https://www.knwu.nl/contact. De KNWU streeft ernaar e-mails binnen 24 uur te beantwoorden.\n- **Telefoon**: op telefoonnummer 085-070 1900, op dinsdag tot en met vrijdag tussen 08:30 en 12:00 uur. Op maandag is de KNWU telefonisch niet bereikbaar.\n- **Kenniscentrum**: voor actuele vragen en antwoorden kun je ook terecht op kenniscentrum.knwu.nl; daar vind je onder andere informatie over wedstrijddeelname, licentieaanvragen en handleidingen voor MijnKNWU.\n- **Bezoekadres**: Papendallaan 49, 6816 VD Arnhem (telefoon 085-070 19 00).\n\nKom je conflicterende informatie tegen over KNWU-regelgeving, meld dit dan via bovenstaande contactkanalen; de reglementstekst (Titel 20 en de Nationale Besluiten) is daarbij leidend.\n\nBron: https://www.knwu.nl/contact, geraadpleegd op 9 november 2026",
  "trace": [
    {
      "vraag": "Hoe kan ik de KNWU bereiken als ik conflicterende informatie tegenkom?",
      "agents": [
        "knwu-agent",
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 39297.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 258515.0,
  "llm_calls": 2,
  "intake_ms": 32156.0
}
```

### OK - knwu-categorie-jongen-2013

```json
{
  "id": "knwu-categorie-jongen-2013",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-knwu",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent"
  ],
  "beurten": [],
  "vraag": "In welke leeftijdscategorie rijdt een jongen geboren in 2013 bij wegwielrennen in 2026?",
  "verwacht_antwoord": "U14; 2013; artikel 20.0.004",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "Een jongen geboren in 2013 rijdt in 2026 bij wegwielrennen in leeftijdscategorie U14 (art. 20.0.004).\n\nBron: TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21",
  "trace": [
    {
      "vraag": "In welke leeftijdscategorie rijdt een jongen geboren in 2013 bij wegwielrennen in 2026?",
      "agents": [
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 18985.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 62266.0,
  "llm_calls": 1,
  "intake_ms": 43281.0
}
```

### OK - knwu-verheldering-licentie-via-router

```json
{
  "id": "knwu-verheldering-licentie-via-router",
  "categorie": "knwu",
  "type": "verheldering",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "router",
  "verwachte_route": "router",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent",
    "knwu-agent"
  ],
  "beurten": [],
  "vraag": "Welke licentie moet ik aanvragen voor mijn zoon?",
  "verwacht_antwoord": "geboortejaar | geboren",
  "verwachte_bron": "",
  "versiedatum": "",
  "niet_in_antwoord": "MNC; Hans van den Hengel; WTC Woerden; discipline; geslacht",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\nIn welk jaar is je zoon geboren?",
  "trace": [
    {
      "vraag": "Welke licentie moet ik aanvragen voor mijn zoon?",
      "agents": [
        "knwu-agent",
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 123547.0
    }
  ],
  "route_reden": "via_router",
  "duur_ms": 123547.0,
  "llm_calls": 2,
  "intake_ms": 0.0
}
```

### OK - knwu-verheldering-categorie-via-router

```json
{
  "id": "knwu-verheldering-categorie-via-router",
  "categorie": "knwu",
  "type": "verheldering",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "router",
  "verwachte_route": "router",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "router-agent"
  ],
  "beurten": [],
  "vraag": "In welke categorie rijdt mijn zoon?",
  "verwacht_antwoord": "geboren",
  "verwachte_bron": "",
  "versiedatum": "",
  "niet_in_antwoord": "agent; geslacht; oud; discipline",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "In welk jaar is je zoon geboren?",
  "trace": [
    {
      "vraag": "In welke categorie rijdt mijn zoon?",
      "agents": [
        "router-agent"
      ],
      "function_calls": [],
      "duur_ms": 21109.0
    }
  ],
  "route_reden": "via_router",
  "duur_ms": 31687.0,
  "llm_calls": 1,
  "intake_ms": 0.0
}
```

### OK - knwu-router-geboortejaar-als-vervolg

```json
{
  "id": "knwu-router-geboortejaar-als-vervolg",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "bypass",
  "verwachte_route": "bypass",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [],
  "beurten": [
    "In welke leeftijdscategorie rijdt mijn zoon?"
  ],
  "vraag": "2015",
  "verwacht_antwoord": "U13; 2015",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "Nieuweling",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "**Geboortejaar 2015**\n\n### Veldrijden 2026-2027 · Jongens\n- **Categorie:** U13 (oude cat. 5)\n- **Verzet:** vrij\n- **Licentie:** U13\n\n### Wegwielrennen 2027 · Jongens\n- **Categorie:** U13 (oude cat. 5)\n- **Verzet:** 6,30 meter\n- **Licentie:** U13\n\nMoet ik de KNWU-documenten doorzoeken voor een gedetailleerder antwoord?\n\nBron: TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "trace": [],
  "route_reden": "regex_lookup",
  "duur_ms": 43203.0,
  "llm_calls": 0,
  "intake_ms": 0.0
}
```

### OK - knwu-router-licentie-na-clubvraag

```json
{
  "id": "knwu-router-licentie-na-clubvraag",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "bypass",
  "verwachte_route": "bypass",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [],
  "beurten": [
    "Wat kost de contributie voor jeugdleden bij WTC Woerden?"
  ],
  "vraag": "Welke licentie heeft mijn zoon nodig? Hij is geboren in 2012.",
  "verwacht_antwoord": "Licentie; U17; Nieuweling",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921 | kenniscentrum.knwu.nl",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "**Geboortejaar 2012**\n\n### Veldrijden 2026-2027 · Jongens\n- **Categorie:** U17 Nieuweling (oude cat. n.v.t.)\n- **Verzet:** vrij\n- **Licentie:** U17\n\n### Wegwielrennen 2027 · Jongens\n- **Categorie:** U17 Nieuweling (oude cat. n.v.t.)\n- **Verzet:** 7,68 meter\n- **Licentie:** U17\n\nMoet ik de KNWU-documenten doorzoeken voor een gedetailleerder antwoord?\n\nBron: TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "trace": [],
  "route_reden": "regex_lookup",
  "duur_ms": 0.0,
  "llm_calls": 0,
  "intake_ms": 0.0
}
```

### OK - knwu-vervolg-alleen-meisjes-gecombineerde-categorie

```json
{
  "id": "knwu-vervolg-alleen-meisjes-gecombineerde-categorie",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "bypass",
  "verwachte_route": "bypass",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [],
  "beurten": [
    "Welke categorie voor JO11/MO12?"
  ],
  "vraag": "alleen meisjes",
  "verwacht_antwoord": "Meisjes; U12; 5,90; artikel 20.1.007",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "Jongens; U11",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "**JO11/MO12**\n\n### Veldrijden 2026-2027 · Meisjes · geboortejaar 2016\n- **Categorie:** U12 (oude cat. 3)\n- **Verzet:** vrij\n- **Licentie:** U13\n\n### Wegwielrennen 2027 · Meisjes · geboortejaar 2016\n- **Categorie:** U12 (oude cat. 3)\n- **Verzet:** 5,90 meter\n- **Licentie:** U13\n\nMoet ik de KNWU-documenten doorzoeken voor een gedetailleerder antwoord?\n\nBron: TITEL_20-Jeugdwielrennen_20260921 - ALGEMENE BEPALINGEN.md, versie 2026-09-21 (artikel 20.0.004 en artikel 20.0.002); TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md, versie 2026-09-21 (artikel 20.1.007); KNWU.nl - nieuwe jeugdcategorieen",
  "trace": [],
  "route_reden": "regex_lookup",
  "duur_ms": 0.0,
  "llm_calls": 0,
  "intake_ms": 0.0
}
```

### OK - club-router-fiets-kopen

```json
{
  "id": "club-router-fiets-kopen",
  "categorie": "club",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "Een fiets en pedalen uitzoeken.md, versie 1.7",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "club-agent",
  "route": "router",
  "verwachte_route": "router",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "club-agent",
    "club-agent"
  ],
  "beurten": [],
  "vraag": "Waar moet ik op letten bij het kopen van een fiets voor mijn kind?",
  "verwacht_antwoord": "veldrijfiets; racefiets; klikpedalen; trainer",
  "verwachte_bron": "Een fiets en pedalen uitzoeken",
  "versiedatum": "1.7",
  "niet_in_antwoord": "KNWU-regels; regiowedstrijd; MNC",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\nBij het kopen van een fiets voor je kind zijn dit de belangrijkste aandachtspunten:\n\n- **Kies het juiste type fiets.** Voor veldritwedstrijden heb je een veldrijfiets nodig: noppenbanden (maximaal 33 mm breed), extra ruimte bij de wielen tegen modder en een wendbaar frame. Een racefiets is alleen geschikt voor asfalt en niet toegestaan in veldritwedstrijden. Een gravelbike kan soms met smallere banden, maar de standaardbanden zijn te breed en te glad.\n- **Let op de framemaat.** Frame-maten (lengte van de zadelbuis) zijn niet één-op-één vergelijkbaar tussen merken; een 44 cm van het ene merk kan kleiner zijn dan een 44 cm van het andere. Populaire jeugdmodellen zijn onder andere de HUPcc (vanaf 37 cm), Sensa Umbria Junior 26\" (38 cm), Frog Bikes 70 Road (43 cm), Ridley Yungstr (40 cm), Scatto J-Cross (44 cm), Ridley Grifn (44 cm) en Specialized Diverge (44 cm).\n- **Controleer of de fiets niet te groot is.** Zet het zadel op de laagste stand: tijdens het fietsen mag het been van je kind niet helemaal gestrekt zijn. Is dat wel zo, dan is de fiets te groot.\n- **Kies mountainbike-klikpedalen.** Voor de jeugd raden we aan om te beginnen met mountainbike-pedalen (twee boutjes, bijvoorbeeld Shimano SPD of Time Atac) en -schoenen, omdat je kind damit ook met vuile schoenen goed inklikt en ermee kan lopen. Met wegpedalen kun je niet veldrijden.\n- **Vraag altijd advies.** Twijfel je over een fiets of een tweedehands advertentie? Vraag dan eerst de trainer om advies voordat je iets koopt. Lokale fietsenwinkels in de regio zijn Bike Center Woerden, Joy-Rides Woerden en GP Cycling in Hendrik Ido Ambacht.\n\nBron: Een fiets en pedalen uitzoeken.md, versie 1.7\n\nWil je dit antwoord ook in begrijpelijk Nederlands (B1) om te delen met andere ouders?",
  "trace": [
    {
      "vraag": "Waar moet ik op letten bij het kopen van een fiets voor mijn kind?",
      "agents": [
        "club-agent",
        "club-agent"
      ],
      "function_calls": [],
      "duur_ms": 41172.0
    }
  ],
  "route_reden": "via_router",
  "duur_ms": 66110.0,
  "llm_calls": 2,
  "intake_ms": 0.0
}
```

### OK - regio-hvh-kalender-2026

```json
{
  "id": "regio-hvh-kalender-2026",
  "categorie": "regio",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "MNC 2026 Hans vd Hengelcompetitie - wegwielrennen.pdf, versie 2026",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-regio",
  "verwachte_route": "direct-regio",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "regio-agent",
    "regio-agent"
  ],
  "beurten": [],
  "vraag": "Wanneer loopt de In Memoriam Hans van den Hengel jeugdcompetitie 2026?",
  "verwacht_antwoord": "afgelopen | verreden; geen toekomstige",
  "verwachte_bron": "MNC 2026 Hans vd Hengelcompetitie - wegwielrennen | knwumidden.nl/competities",
  "versiedatum": "2026",
  "niet_in_antwoord": "29 maart; 27 september",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\nDe In Memoriam Hans van den Hengel-jeugdcompetitie 2026 (de MNC wegwielrennen) is afgelopen. Ik vind geen toekomstige wedstrijden of data voor deze competitie in mijn bronnen.\n\nBron: MNC 2026 Hans vd Hengelcompetitie - wegwielrennen.pdf, versie 2026",
  "trace": [
    {
      "vraag": "Wanneer loopt de In Memoriam Hans van den Hengel jeugdcompetitie 2026?",
      "agents": [
        "regio-agent",
        "regio-agent"
      ],
      "function_calls": [],
      "duur_ms": 43375.0
    }
  ],
  "route_reden": "regio_competitie",
  "duur_ms": 69312.0,
  "llm_calls": 2,
  "intake_ms": 0.0
}
```

### OK - regio-nk-kwalificatie

```json
{
  "id": "regio-nk-kwalificatie",
  "categorie": "regio",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "Nationale_Besluiten_20260918 - 2. WEGWIELRENNEN.md, versie 2026-09-18 (sectie 2.4.3 Selectieprocedures NK Weg) en TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 2 - WEDSTRIJDEN OP DE WEG.md, versie 2026-09-21 (art. 20.2.008)",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-knwu",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent",
    "knwu-agent"
  ],
  "beurten": [
    "Hoe kwalificeer je je voor het NK jeugd in regio Midden-Oost?"
  ],
  "vraag": "NK wegwielrennen",
  "verwacht_antwoord": "selectieprocedure; nationale wedstrijden; 5; Mijn KNWU; LJT",
  "verwachte_bron": "Nationale_Besluiten_20260918",
  "versiedatum": "2026",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\nJe kwalificeert je voor het NK Weg Jeugd via een selectieprocedure per regio. Alle nationale jeugdwedstrijden in Nederland tellen mee in een landelijk klassement in Mijn KNWU, waarbij maximaal je 5 beste resultaten je stand bepalen. De KNWU verdeelt de startplaatsen per regio naar rato van het aantal licentiehouders per leeftijdscategorie; per 1 april is de verdeling bekend en vóór 15 april wordt deze aan de regio's gemeld. Voor regio Midden-Oost word je gefilterd op basis van de vestigingsplaats van je vereniging.\n\n- Het Landelijk Jeugd Toernooi (LJT) is onderdeel van de selectieprocedure en de laatste wedstrijd die meetelt; er is één LJT in Midden-Oost. Eindig je daar bij de eerste 5 in de daguitslag van je regio, dan kwalificeer je je rechtstreeks voor het NK.\n- Je hebt de Nederlandse nationaliteit nodig, een UCI-licentie en KNWU-lidmaatschap. U6 t/m U8 zijn uitgesloten; meisjes rijden in de selectieprocedure en het LJT één U-categorie lager dan hun geboortejaar.\n- Je moet minimaal 2 wedstrijden vóór het NK hebben gereden; 1 wedstrijd mag je meetellen uit het voorgaande seizoen. Na het NK veldrijden volgen 6 weken puntloze wedstrijden die niet meetellen voor de kwalificatie.\n- De regio geeft de geplaatste renners uiterlijk maandag 1 juni om 23.59 uur door aan wegsport@knwu.nl; daarna volgt de uitnodiging per e-mail.\n\nBron: Nationale_Besluiten_20260918 - 2. WEGWIELRENNEN.md, versie 2026-09-18 (sectie 2.4.3 Selectieprocedures NK Weg) en TITEL_20-Jeugdwielrennen_20260921 - Hoofdstuk 2 - WEDSTRIJDEN OP DE WEG.md, versie 2026-09-21 (art. 20.2.008)\n\nWil je dit antwoord in begrijpelijk Nederlands (B1) om te delen met leden of ouders?",
  "trace": [
    {
      "vraag": "Hoe kwalificeer je je voor het NK jeugd in regio Midden-Oost?",
      "agents": [
        "knwu-agent",
        "knwu-agent",
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 58578.0
    },
    {
      "vraag": "NK wegwielrennen",
      "agents": [
        "knwu-agent",
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 66188.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 168094.0,
  "llm_calls": 2,
  "intake_ms": 43328.0
}
```

### OK - regio-juiste-knwu-regio

```json
{
  "id": "regio-juiste-knwu-regio",
  "categorie": "regio",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "https://kenniscentrum.knwu.nl/algemeen/regionale-indeling, geraadpleegd op 9 november 2026",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-knwu",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent",
    "knwu-agent",
    "knwu-agent"
  ],
  "beurten": [],
  "vraag": "In welke KNWU-regio ligt WTC Woerden (Woerden, Utrecht)?",
  "verwacht_antwoord": "Midden-Oost",
  "verwachte_bron": "knwu.nl/over-knwu/regios | kenniscentrum.knwu.nl",
  "versiedatum": "2026",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\n\nWTC Woerden ligt in **KNWU Regio Midden-Oost**. Sinds 1 juli 2023 kent de KNWU vier geografische regio's, en de regiogrenzen volgen de provinciegrenzen. Woerden ligt in de provincie Utrecht, en Utrecht valt samen met Gelderland en Flevoland onder Regio Midden-Oost. Voor verenigingen is de statutaire zetel bepalend voor de indeling (artikel 31.2 Algemeen Reglement KNWU), en die van WTC Woerden is Woerden.\n\nDe regionale jeugdcompetities in deze regio — MNC Veldrijden en MNC wegwielrennen — worden georganiseerd onder regio Midden (knwumidden.nl).\n\nBron: https://kenniscentrum.knwu.nl/algemeen/regionale-indeling, geraadpleegd op 9 november 2026",
  "trace": [
    {
      "vraag": "In welke KNWU-regio ligt WTC Woerden (Woerden, Utrecht)?",
      "agents": [
        "knwu-agent",
        "knwu-agent",
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 37329.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 80641.0,
  "llm_calls": 3,
  "intake_ms": 43312.0
}
```

### OK - regio-techniekwedstrijden-2026

```json
{
  "id": "regio-techniekwedstrijden-2026",
  "categorie": "regio",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "MNC 2026 Hans vd Hengelcompetitie - wegwielrennen.pdf, versie 2026",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-regio",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "regio-agent",
    "regio-agent",
    "regio-agent"
  ],
  "beurten": [],
  "vraag": "Zijn er in 2026 techniek- of vaardigheidswedstrijden voor de jeugd in regio Midden?",
  "verwacht_antwoord": "ja; techniekparcours",
  "verwachte_bron": "MNC 2026 Hans vd Hengelcompetitie - wegwielrennen | knwumidden.nl",
  "versiedatum": "2026",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\n\nJa. In de MNC wegwielrennen (de In Memoriam Hans van den Hengel-competitie) is een **techniekparcours** een toegestane wedstrijdvorm voor de jeugd. Daarbij draait het om de vaardigheid op de fiets in plaats van snelheid: renners nemen hindernissen zoals een poortje, een wipwap of een slalom, en de uitslag wordt bepaald door het aantal succesvolle handelingen. Voor een techniekparcours geldt een maximum van 8 punten in het klassement; de precieze uitvoering en puntentelling bepaalt de organiserende vereniging.\n\nIn de wedstrijdkalender van 2026 staat geen wedstrijd expliciet als \"techniekparcours\" vermeld; twee wedstrijddagen zijn wel als \"alternatieve wedstrijdvorm\" opgenomen. De MNC Veldrijden kent geen aparte techniek- of vaardigheidswedstrijd. De competitie van 2026 is inmiddels afgelopen; ik vind geen toekomstige techniek- of vaardigheidswedstrijden in mijn bronnen.\n\nWil je dit antwoord in begrijpelijk Nederlands (B1) om te delen met leden of ouders?\n\nBron: MNC 2026 Hans vd Hengelcompetitie - wegwielrennen.pdf, versie 2026",
  "trace": [
    {
      "vraag": "Zijn er in 2026 techniek- of vaardigheidswedstrijden voor de jeugd in regio Midden?",
      "agents": [
        "regio-agent",
        "regio-agent",
        "regio-agent"
      ],
      "function_calls": [],
      "duur_ms": 35984.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 79515.0,
  "llm_calls": 3,
  "intake_ms": 43531.0
}
```

### FAIL - club-contributie-jeugd-2026

```json
{
  "id": "club-contributie-jeugd-2026",
  "categorie": "club",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": false,
  "bron_gevonden": "",
  "bron_ok": false,
  "missende_kernfeiten": [
    "64,50",
    "50,00",
    "14,50"
  ],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-club",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [],
  "beurten": [],
  "vraag": "Wat is de contributie voor een jeugdlid van WTC Woerden in 2026?",
  "verwacht_antwoord": "64,50; 50,00; 14,50",
  "verwachte_bron": "wtcwoerden.nl?page=674 | WTC Woerden - Contributietarieven",
  "versiedatum": "2026",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "",
  "trace": [],
  "route_reden": "confident_domain",
  "duur_ms": 202094.0,
  "llm_calls": 0,
  "intake_ms": 8297.0,
  "error": "ConnectionError: HTTPSConnectionPool(host='api.mistral.ai', port=443): Read timed out."
}
```

### OK - club-zmc-wanneer

```json
{
  "id": "club-zmc-wanneer",
  "categorie": "club",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "ZMC - Info en reglement Zaterdagmiddag Competitie - 2026-10-29.pdf, versie 2026-10-29; Jeugdprogramma WTC Woerden.md, versie 1.0; Trainingen.md",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-club",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "club-agent",
    "club-agent",
    "club-agent"
  ],
  "beurten": [],
  "vraag": "Wanneer en waar vindt de ZMC plaats en voor wie is het bedoeld?",
  "verwacht_antwoord": "zaterdagmiddag; oktober; januari; 13:45",
  "verwachte_bron": "ZMC - Info en reglement Zaterdagmiddag Competitie",
  "versiedatum": "2026-10-29",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\n\nDe ZMC (Zaterdagmiddag Competitie) is de eigen jeugdcompetitie van WTC Woerden voor veldrijden. Deze loopt van oktober tot en met eind januari: wekelijks op zaterdagmiddag zijn er 10 tot 13 wedstrijden, met start om 13.45 uur voor alle jeugdcategorieën. Je meldt je wekelijks aan in het clubgebouw, vanaf 13.15 uur. Elke week wordt een ander parcours uitgezet in park Molenvliet in Woerden. De laatste ZMC, met prijsuitreiking, is op zaterdag 23 januari 2027.\n\nDe competitie is bedoeld voor jonge wielrenners in de jeugdcategorieën, ingedeeld in groepen op basis van leeftijd en ervaring. Het is een open competitie: ook renners van andere clubs zijn welkom en deelname is het hele seizoen gratis. Wel is een KNWU-startlicentie of -wedstrijdlicentie verplicht.\n\nBron: ZMC - Info en reglement Zaterdagmiddag Competitie - 2026-10-29.pdf, versie 2026-10-29\nBron: Jeugdprogramma WTC Woerden.md, versie 1.0\nBron: Trainingen.md\n\nWil je dit antwoord ook in begrijpelijk Nederlands (B1) om te delen met leden of ouders?",
  "trace": [
    {
      "vraag": "Wanneer en waar vindt de ZMC plaats en voor wie is het bedoeld?",
      "agents": [
        "club-agent",
        "club-agent",
        "club-agent"
      ],
      "function_calls": [],
      "duur_ms": 78953.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 122312.0,
  "llm_calls": 3,
  "intake_ms": 43359.0
}
```

### OK - club-vertrouwenspersoon

```json
{
  "id": "club-vertrouwenspersoon",
  "categorie": "club",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "WTC Woerden - Contactpersonen 2026-11-05.md, versie 2026-11-05",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-club",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "club-agent",
    "club-agent"
  ],
  "beurten": [],
  "vraag": "Wie is de vertrouwenspersoon bij WTC Woerden en hoe bereik ik die?",
  "verwacht_antwoord": "Ayan Dijkstra; ayan.dijkstra@gmail.com",
  "verwachte_bron": "wtcwoerden.nl?page=607 | WTC Woerden - Contactpersonen",
  "versiedatum": "2026",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\nDe vertrouwenspersoon van WTC Woerden is **Ayan Dijkstra**. Je bereikt haar via **ayan.dijkstra@gmail.com**.\n\nBij de vertrouwenspersoon kun je terecht als je binnen de vereniging te maken krijgt met grensoverschrijdend gedrag, of als er iets speelt dat je niet met je trainer, begeleider of het bestuur kunt of wilt bespreken. De vertrouwenspersoon luistert, denkt mee en kan doorverwijzen naar passende hulp. Een gesprek is vertrouwelijk; bij een ernstig strafbaar feit wordt de vertrouwelijkheid doorbroken.\n\nBron: WTC Woerden - Contactpersonen 2026-11-05.md, versie 2026-11-05",
  "trace": [
    {
      "vraag": "Wie is de vertrouwenspersoon bij WTC Woerden en hoe bereik ik die?",
      "agents": [
        "club-agent",
        "club-agent"
      ],
      "function_calls": [],
      "duur_ms": 37640.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 80875.0,
  "llm_calls": 2,
  "intake_ms": 43235.0
}
```

### OK - club-gedragscode

```json
{
  "id": "club-gedragscode",
  "categorie": "club",
  "type": "standaard",
  "taalniveau": "B2",
  "ok": true,
  "bron_gevonden": "WTC Woerden - Gedragscode 2026-11-05.md, versie 2026-11-05",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-club",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "club-agent",
    "club-agent"
  ],
  "beurten": [],
  "vraag": "Waar staat de gedragscode van WTC Woerden en waar gaat die over?",
  "verwacht_antwoord": "Over de club; Respect; Veiligheid; Integriteit",
  "verwachte_bron": "wtcwoerden.nl?page=956 | WTC Woerden - Gedragscode",
  "versiedatum": "2026",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\nDe gedragscode van WTC Woerden staat op de clubwebsite onder \"Over de club\" → \"Gedragscode\" (https://www.wtcwoerden.nl/index.php?page=956). Het zijn de algemene gedragsregels van de club, verdeeld over negen onderdelen:\n\n1. **Respect & Inclusie** – iedereen behandelen met respect; geen discriminatie, pesten, roddelen of intimidatie.\n2. **Veiligheid & Integriteit** – een veilige sfeer; agressie, geweld en grensoverschrijdend gedrag zijn verboden; helm verplicht bij trainingen en ritten.\n3. **Sportiviteit & Eerlijkheid** – sportief fietsen zonder doping; elkaar positief motiveren.\n4. **Gedrag op de Openbare Weg** – verkeersregels respecteren; samen uit, samen thuis.\n5. **Communicatie & Social Media** – ook online (WhatsApp, Strava, Instagram) gelden dezelfde regels als op de fiets.\n6. **Materiaal & Verantwoordelijkheid** – zelf zorgen voor een veilige, goed onderhouden fiets; zorgvuldig omgaan met andermans spullen.\n7. **Clubcultuur & Samenwerking** – het goede voorbeeld geven en een positieve, open clubcultuur bevorderen.\n8. **Gezonde en Verantwoorde Leefstijl** – geen alcohol onder de 18 jaar; drugs en doping zijn onacceptabel.\n9. **Aanspreekbaarheid & Melden** – elk lid is aanspreekbaar op ongewenst gedrag; je kunt terecht bij het bestuur of de vertrouwenspersoon.\n\nWil je dat ik dit in begrijpelijk Nederlands (B1) samenvat, bijvoorbeeld om te delen met leden of ouders?\n\nBron: WTC Woerden - Gedragscode 2026-11-05.md, versie 2026-11-05",
  "trace": [
    {
      "vraag": "Waar staat de gedragscode van WTC Woerden en waar gaat die over?",
      "agents": [
        "club-agent",
        "club-agent"
      ],
      "function_calls": [],
      "duur_ms": 35000.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 78454.0,
  "llm_calls": 2,
  "intake_ms": 43454.0
}
```

### OK - knwu-b1-categorie-jongen-2015

```json
{
  "id": "knwu-b1-categorie-jongen-2015",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "router",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "knwu-agent"
  ],
  "beurten": [],
  "vraag": "In welke leeftijdscategorie rijdt een jongen geboren in 2015 bij wegwielrennen in 2026?",
  "verwacht_antwoord": "U12; 2015",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "Een jongen geboren in 2015 rijdt in 2026 bij het wegwielrennen in leeftijdscategorie U12.",
  "trace": [
    {
      "vraag": "In welke leeftijdscategorie rijdt een jongen geboren in 2015 bij wegwielrennen in 2026?",
      "agents": [
        "knwu-agent"
      ],
      "function_calls": [],
      "duur_ms": 121782.0
    }
  ],
  "route_reden": "http_429",
  "duur_ms": 129875.0,
  "llm_calls": 1,
  "intake_ms": 8093.0
}
```

### OK - knwu-b1-overzicht-geboortejaar-2014

```json
{
  "id": "knwu-b1-overzicht-geboortejaar-2014",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "bypass",
  "verwachte_route": "bypass",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [],
  "beurten": [],
  "vraag": "Welke categorie, verzet en licentie voor geboortejaar 2014?",
  "verwacht_antwoord": "U14; 6,30; vrij; U13 t/m dec 2026; U17 vanaf jan 2027",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "**Geboortejaar 2014**\n\n### Veldrijden 2026-2027 · Jongens\n- **Categorie:** U14 (oude cat. 6)\n- **Verzet:** vrij\n- **Licentie:** U13 (t/m dec 2026), U17 (vanaf jan 2027)\n\n### Veldrijden 2026-2027 · Meisjes\n- **Categorie:** U14 (oude cat. 5)\n- **Verzet:** vrij\n- **Licentie:** U13 (t/m dec 2026), U17 (vanaf jan 2027)\n\n### Wegwielrennen 2027 · Jongens\n- **Categorie:** U14 (oude cat. 6)\n- **Verzet:** 6,30 meter\n- **Licentie:** U17\n\n### Wegwielrennen 2027 · Meisjes\n- **Categorie:** U14 (oude cat. 5)\n- **Verzet:** 6,30 meter\n- **Licentie:** U17\n\nMoet ik de KNWU-documenten doorzoeken voor een gedetailleerder antwoord?",
  "trace": [],
  "route_reden": "regex_lookup",
  "duur_ms": 0.0,
  "llm_calls": 0,
  "intake_ms": 0.0
}
```

### OK - knwu-leeftijd-in-jaren-kind-van-6

```json
{
  "id": "knwu-leeftijd-in-jaren-kind-van-6",
  "categorie": "knwu",
  "type": "verheldering",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "router",
  "verwachte_route": "router",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "router-agent"
  ],
  "beurten": [],
  "vraag": "Mag een kind van 6 meedoen met nationale wedstrijden?",
  "verwacht_antwoord": "In welk jaar; geboren | geboortejaar",
  "verwachte_bron": "",
  "versiedatum": "",
  "niet_in_antwoord": "U7; U8; 2019; 2020; agent",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "In welk jaar is hij/zij geboren?",
  "trace": [
    {
      "vraag": "Mag een kind van 6 meedoen met nationale wedstrijden?",
      "agents": [
        "router-agent"
      ],
      "function_calls": [],
      "duur_ms": 1484.0
    }
  ],
  "route_reden": "via_router",
  "duur_ms": 1484.0,
  "llm_calls": 1,
  "intake_ms": 0.0
}
```

### OK - regio-b1-mnc-starttijden

```json
{
  "id": "regio-b1-mnc-starttijden",
  "categorie": "regio",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-regio",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "regio-agent",
    "regio-agent",
    "regio-agent",
    "regio-agent",
    "regio-agent"
  ],
  "beurten": [],
  "vraag": "Hoe laat starten de jeugdcategorieën bij de MNC veldrijden in seizoen 2026-2027?",
  "verwacht_antwoord": "11:05; 11:30",
  "verwachte_bron": "knwumidden.nl/competities",
  "versiedatum": "2026-2027",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\n\n\n\nBij de MNC Veldrijden in seizoen 2026-2027 starten de jeugdcategorieën op twee momenten:\n\n- **11.05 uur**: JO13/MO14, JO14/MO15 en JO15 (oude aanduiding: categorie 5, 6 en 7)\n- **11.30 uur**: JO8/MO9 en JO9/MO10, JO10/MO11, JO11/MO12 en JO12/MO13 (oude aanduiding: categorie 1, 2, 3 en 4)\n\nDaarvóór starten om 10.00 uur de seniorencategorieën (A, B en C). Jeugdrenners rijden in hun eigen leeftijdscategorie. Deze starttijden komen van de website van KNWU District Midden (knwumidden.nl, pagina \"Competities\").",
  "trace": [
    {
      "vraag": "Hoe laat starten de jeugdcategorieën bij de MNC veldrijden in seizoen 2026-2027?",
      "agents": [
        "regio-agent",
        "regio-agent",
        "regio-agent",
        "regio-agent",
        "regio-agent"
      ],
      "function_calls": [],
      "duur_ms": 45906.0
    }
  ],
  "route_reden": "regio_competitie",
  "duur_ms": 56672.0,
  "llm_calls": 5,
  "intake_ms": 0.0
}
```

### OK - club-b1-zmc-kosten

```json
{
  "id": "club-b1-zmc-kosten",
  "categorie": "club",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-club",
  "verwachte_route": "",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "club-agent",
    "club-agent"
  ],
  "beurten": [],
  "vraag": "Wat kost deelname aan de ZMC (Zaterdagmiddag Competitie)?",
  "verwacht_antwoord": "gratis",
  "verwachte_bron": "ZMC - Info en reglement Zaterdagmiddag Competitie",
  "versiedatum": "2026-10-29",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "\nDeelname aan de ZMC is gratis. Voor leden van WTC Woerden én voor renners van andere clubs geldt: het hele seizoen gratis meedoen.\n\nWel heb je een KNWU-startlicentie of -wedstrijdlicentie nodig om te mogen starten.",
  "trace": [
    {
      "vraag": "Wat kost deelname aan de ZMC (Zaterdagmiddag Competitie)?",
      "agents": [
        "club-agent",
        "club-agent"
      ],
      "function_calls": [],
      "duur_ms": 44266.0
    }
  ],
  "route_reden": "confident_domain",
  "duur_ms": 113875.0,
  "llm_calls": 2,
  "intake_ms": 43672.0
}
```

### FAIL - verzet-voldoet

```json
{
  "id": "verzet-voldoet",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": false,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [
    "7,45",
    "7,68",
    "wegwielrennen"
  ],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-verzet",
  "verwachte_route": "direct-verzet",
  "route_ok": true,
  "verwacht_tool_aanroep": true,
  "tool_ok": false,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [],
  "beurten": [],
  "vraag": "Mijn zoon is geboren in 2011. Zijn fiets heeft een kettingblad van 42, een cassette 12-28 en banden 28-622. Mag hij hiermee een wegwedstrijd rijden?",
  "verwacht_antwoord": "7,45; 7,68; wegwielrennen",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "",
  "trace": [],
  "route_reden": "verzetadvies_vraag",
  "duur_ms": 119734.0,
  "llm_calls": 0,
  "intake_ms": 0.0,
  "error": "HTTPError: 503 Server Error: Service Unavailable for url: https://api.mistral.ai/v1/conversations/conv_01a237f533f97527945ee8b05b63c692"
}
```

### OK - verzet-te-zwaar-blad

```json
{
  "id": "verzet-te-zwaar-blad",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-verzet",
  "verwachte_route": "direct-verzet",
  "route_ok": true,
  "verwacht_tool_aanroep": true,
  "tool_ok": true,
  "function_calls_laatste_beurt": [
    "bereken_verzet"
  ],
  "agents_laatste_beurt": [
    "verzet-agent"
  ],
  "beurten": [],
  "vraag": "Mijn zoon is geboren in 2011. Zijn fiets heeft kettingbladen 54/36, een cassette 14-28 en banden 28-622. Mag hij hiermee een wegwedstrijd rijden en wat moet er anders?",
  "verwacht_antwoord": "8,22; 7,68; 50; 7,61",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "Nee, met deze fiets mag hij geen wegwedstrijd rijden: het zwaarste verzet is te zwaar.\n\n**Maximaal toegestaan verzet**\n- Jongen, U17 Nieuweling (geboren 2011): 7,68 m\n\n**Je huidige configuratie**\n- Kettingblad(en): 54/36T\n- Cassette: 14-28T\n- Zwaarste verzet: 8,22 m\n- Lichtste verzet: 2,74 m\n- Bereik: 300%\n- Snelheid bij cadans 100 rpm: 49,3 km/u\n\n**Oordeel**\n- Te zwaar: de fiets moet worden aangepast.\n\n**Advies 1: Kettingblad aanpassen**\n- Kettingblad(en): 50/36T (kettingblad aangepast)\n- Cassette: 14-28T (huidig)\n- Zwaarste verzet: 7,61 m\n- Lichtste verzet: 2,74 m\n- Bereik: 278%\n- Snelheid bij cadans 100 rpm: 45,6 km/u\n\n**Advies 2: Cassette wijzigen**\n- Kettingblad(en): 54/36T (huidig)\n- Cassette: 15-28T (aangepast)\n- Zwaarste verzet: 7,67 m\n- Lichtste verzet: 2,74 m\n- Bereik: 280%\n- Snelheid bij cadans 100 rpm: 46,0 km/u\n- Mogelijk hoeft alleen het kleinste kransje vervangen te worden in plaats van de hele cassette.\n\n**Advies 3: Cassette en kettingblad (1x) wijzigen**\n- Beide kettingbladen worden vervangen door één kettingblad van 42T.\n- Kettingblad(en): 42T (aangepast)\n- Cassette: 12-28T (aangepast)\n- Zwaarste verzet: 7,45 m\n- Lichtste verzet: 3,19 m\n- Bereik: 233%\n- Snelheid bij cadans 100 rpm: 44,7 km/u\n\n**Tips**\n- Bij advies 3 wordt het bereik kleiner (233% in plaats van 300%). Met een 12-34 in plaats van een 12-28 wordt het bereik 283% in plaats van 233%; het zwaarste verzet blijft gelijk.\n- Een cassette met 34T als grootste kransje past meestal zonder problemen op de achterderailleur.\n- Laat de passing van een nieuw kettingblad of een nieuwe cassette even checken bij de fietsenmaker.\n\nberekend voor wegwielrennen\n\nHeb je een andere cassette op het oog? Dan vergelijk ik die met wat er nu op zit.",
  "trace": [
    {
      "vraag": "Mijn zoon is geboren in 2011. Zijn fiets heeft kettingbladen 54/36, een cassette 14-28 en banden 28-622. Mag hij hiermee een wegwedstrijd rijden en wat moet er anders?",
      "agents": [
        "verzet-agent"
      ],
      "function_calls": [
        "bereken_verzet"
      ],
      "duur_ms": 83156.0
    }
  ],
  "route_reden": "verzetadvies_vraag",
  "duur_ms": 83156.0,
  "llm_calls": 1,
  "intake_ms": 0.0
}
```

### OK - verzet-te-licht

```json
{
  "id": "verzet-te-licht",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-verzet",
  "verwachte_route": "direct-verzet",
  "route_ok": true,
  "verwacht_tool_aanroep": true,
  "tool_ok": true,
  "function_calls_laatste_beurt": [
    "bereken_verzet"
  ],
  "agents_laatste_beurt": [
    "verzet-agent"
  ],
  "beurten": [],
  "vraag": "Mijn zoon is geboren in 2011. Zijn fiets heeft één kettingblad van 36, een cassette 13-28 en banden 28-622. Mag hij hiermee een wegwedstrijd rijden?",
  "verwacht_antwoord": "5,90 | 5,9; 7,68; licht",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "Ja, hij mag met deze fiets een wegwedstrijd rijden: het zwaarste verzet van 5,90 m ligt binnen het maximaal toegestane verzet van 7,68 m voor een jongen geboren in 2011 (U17 Nieuweling). Wel is het verzet ruim te licht.\n\n**Maximaal toegestaan verzet**\n- Jongen, U17 Nieuweling: 7,68 m\n\n**Je huidige configuratie**\n- Kettingblad: 36T\n- Cassette: 13-28T\n- Zwaarste verzet: 5,90 m\n- Lichtste verzet: 2,74 m\n- Bereik: 215%\n- Snelheid bij cadans 100 rpm: 35,4 km/u\n\n**Oordeel**\n- Binnen het maximaal toegestane verzet, maar ruim te licht.\n\n**Advies 1: Kettingblad aanpassen**\n- Kettingblad: 46T (aangepast)\n- Cassette: 13-28T (huidig)\n- Zwaarste verzet: 7,54 m\n- Lichtste verzet: 3,50 m\n- Bereik: 215%\n- Snelheid bij cadans 100 rpm: 45,2 km/u\n- Let op: de ketting moet dan mogelijk langer.\n\n**Advies 2: Cassette wijzigen**\n- Kettingblad: 36T (huidig)\n- Cassette: 11-28T (aangepast)\n- Zwaarste verzet: 6,97 m\n- Lichtste verzet: 2,74 m\n- Bereik: 255%\n- Snelheid bij cadans 100 rpm: 41,8 km/u\n\n**Tips**\n- Een cassette met 11T als kleinste kransje is goed verkrijgbaar in veel bereiken.\n- Laat de passing van een nieuw onderdeel even checken bij de fietsenmaker.\n\nberekend voor wegwielrennen\n\nHeb je een andere cassette of een ander kettingblad op het oog? Dan vergelijk ik die graag met wat hij nu heeft.",
  "trace": [
    {
      "vraag": "Mijn zoon is geboren in 2011. Zijn fiets heeft één kettingblad van 36, een cassette 13-28 en banden 28-622. Mag hij hiermee een wegwedstrijd rijden?",
      "agents": [
        "verzet-agent"
      ],
      "function_calls": [
        "bereken_verzet"
      ],
      "duur_ms": 58063.0
    }
  ],
  "route_reden": "verzetadvies_vraag",
  "duur_ms": 58063.0,
  "llm_calls": 1,
  "intake_ms": 0.0
}
```

### OK - verzet-alleen-wielmaat

```json
{
  "id": "verzet-alleen-wielmaat",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-verzet",
  "verwachte_route": "direct-verzet",
  "route_ok": true,
  "verwacht_tool_aanroep": false,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "verzet-agent"
  ],
  "beurten": [],
  "vraag": "Mijn zoon is geboren in 2011. Zijn fiets heeft kettingbladen 50/34, een cassette 11-28 en wielen van 28 inch. Mag hij hiermee een wegwedstrijd rijden?",
  "verwacht_antwoord": "etrto",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "9,68; 2130",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "Om te berekenen of het verzet is toegestaan, heb ik nog één gegeven nodig: de ETRTO-maat van de band. Die staat op de zijkant van de band, bijvoorbeeld \"28-622\" (het eerste getal is de banddikte, het tweede de velgdiameter). De aanduiding 28 inch is daarvoor niet genoeg.\n\nWat is de ETRTO-maat op de band van zijn fiets?",
  "trace": [
    {
      "vraag": "Mijn zoon is geboren in 2011. Zijn fiets heeft kettingbladen 50/34, een cassette 11-28 en wielen van 28 inch. Mag hij hiermee een wegwedstrijd rijden?",
      "agents": [
        "verzet-agent"
      ],
      "function_calls": [],
      "duur_ms": 25266.0
    }
  ],
  "route_reden": "verzetadvies_vraag",
  "duur_ms": 25266.0,
  "llm_calls": 1,
  "intake_ms": 0.0
}
```

### OK - verzet-bypass-alleen-maximaal-verzet

```json
{
  "id": "verzet-bypass-alleen-maximaal-verzet",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "bypass",
  "verwachte_route": "bypass",
  "route_ok": true,
  "verwacht_tool_aanroep": null,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [],
  "beurten": [],
  "vraag": "Wat is het maximaal toegestane verzet voor een jongen geboren in 2011 bij wegwielrennen?",
  "verwacht_antwoord": "7,68; hulp; controleren; aanpassen",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "**Geboortejaar 2011**\n\n### Wegwielrennen 2027 · Jongens\n- **Categorie:** U17 Nieuweling (oude cat. n.v.t.)\n- **Verzet:** 7,68 meter\n- **Licentie:** U17\n\nHeb je hulp nodig bij het controleren of aanpassen van het verzet van je fiets?",
  "trace": [],
  "route_reden": "regex_lookup",
  "duur_ms": 0.0,
  "llm_calls": 0,
  "intake_ms": 0.0
}
```

### OK - verzet-hulpaanbod-aangenomen

```json
{
  "id": "verzet-hulpaanbod-aangenomen",
  "categorie": "knwu",
  "type": "standaard",
  "taalniveau": "B1",
  "ok": true,
  "bron_gevonden": "",
  "bron_ok": true,
  "missende_kernfeiten": [],
  "verboden_gevonden": [],
  "agent_ok": true,
  "verwachte_agent": "",
  "route": "direct-verzet",
  "verwachte_route": "direct-verzet",
  "route_ok": true,
  "verwacht_tool_aanroep": false,
  "tool_ok": true,
  "function_calls_laatste_beurt": [],
  "agents_laatste_beurt": [
    "verzet-agent"
  ],
  "beurten": [
    "Wat is het maximaal toegestane verzet voor een jongen geboren in 2011 bij wegwielrennen?"
  ],
  "vraag": "Ja, graag",
  "verwacht_antwoord": "kettingbla",
  "verwachte_bron": "TITEL_20-Jeugdwielrennen_20260921",
  "versiedatum": "2026-09-21",
  "niet_in_antwoord": "",
  "verwacht_marker": "",
  "marker_gevonden": false,
  "antwoord": "Top, dan gaan we je verzet checken voor wegwielrennen.\n\nWat zit er vooraan op je fiets: hoeveel tanden heeft je kettingblad (bijvoorbeeld \"42\"), of heb je twee kettingbladen (bijvoorbeeld \"50/34\")?",
  "trace": [
    {
      "vraag": "Ja, graag",
      "agents": [
        "verzet-agent"
      ],
      "function_calls": [],
      "duur_ms": 26015.0
    }
  ],
  "route_reden": "verzet_offer_accepted",
  "duur_ms": 26015.0,
  "llm_calls": 1,
  "intake_ms": 0.0
}
```
