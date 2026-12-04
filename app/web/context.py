"""Contextregels die de proxy aan een gebruikersbericht toevoegt.

De agents kennen de datum van vandaag niet en rekenen een geboortejaar niet
betrouwbaar om naar een categorie (issue #44). De proxy voegt daarom
deterministische contextregels toe onder het bericht van de gebruiker:
- bij elk bericht: het taalniveau van de gebruiker (B1 standaard, B2 als de
  app "Uitgebreid" meestuurt; issue #52);
- bij een nieuwe conversatie: de datum van vandaag;
- bij elk bericht met een geboortejaar: de leeftijdscategorie (weg en
  veld) en de licentie — ook als het geboortejaar buiten de jeugdindeling
  valt (dan: "valt buiten de jeugdindeling");
- bij een leeftijd in jaren ("kind van 6") zonder geboortejaar: dat het
  geboortejaar onbekend is en dat de agent eerst daarnaar vraagt (#82);
- bij elk bericht met een ondubbelzinnig geslachtswoord ("zoon", "dochter",
  "jongen", "meisje"): het geslacht, zodat agents er niet opnieuw naar
  vragen ("mijn zoon" is al een jongen);
- bij elk bericht met een oude aanduiding ("categorie 3", "cat. 3",
  "nieuwelingen") of een aanduiding uit de KNWU-wedstrijdkalender
  ("MU12, VU13"): de nieuwe leeftijdscategorie (issue #61).
Eval-runner (eval/run_eval.py) gebruikt dezelfde functies, zodat de eval
de productie-input spiegelt. De v2-flow (#175) zet taalniveau en datum in de
system prompt en voegt via `message_context_lines` dezelfde bericht-gebonden
regels onder het user-bericht als v1.
"""

import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

from domain import knwu_categories
from domain import message_recognition

TIMEZONE = ZoneInfo("Europe/Amsterdam")
CONTEXT_HEADER = "Contextregels van de app (geen tekst van de gebruiker):"
MAX_BIRTH_YEARS = 3
BIRTH_YEAR_PATTERN = re.compile(r"\b(?:19|20)\d{2}\b")
BIRTH_YEAR_KEYWORD = re.compile(r"\b(?:geboortejaar|geboren)\b", re.IGNORECASE)
# Een jaartal binnen dit aantal tekens na het sleutelwoord telt als geboortejaar.
KEYWORD_WINDOW = 20
WEEKDAYS = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]
MONTHS = [
    "januari", "februari", "maart", "april", "mei", "juni",
    "juli", "augustus", "september", "oktober", "november", "december",
]

def birth_years_for_age(age: int, today: date) -> list[int]:
    """Mogelijke geboortejaren bij een leeftijd in jaren (#82).

    Iemand van `age` jaar in `today.year` is geboren in today.year - age of
    today.year - age - 1 (vóór of na de verjaardag).
    """
    year = today.year
    return [year - age, year - age - 1]


def today_in_netherlands() -> date:
    return datetime.now(TIMEZONE).date()


def format_dutch_date(day: date) -> str:
    return f"{WEEKDAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1]} {day.year}"


def date_line(today: date) -> str:
    return (
        f"Vandaag is het {format_dutch_date(today)}. Data vóór vandaag liggen in "
        "het verleden: noem bij een vraag naar de volgende of komende wedstrijd "
        "alleen data vanaf vandaag."
    )


def _explicit_birth_year(message: str, year_str: str) -> bool:
    """Of het bericht dit jaartal expliciet als geboortejaar bedoelt.

    Kaal jaartal (het antwoord op de vraag naar het geboortejaar) of een
    jaartal vlak bij "geboortejaar"/"geboren" — ook als het buiten de
    jeugdindeling valt, zodat de contextregel "valt buiten de jeugdindeling"
    kan meegeven in plaats van dat het model een categorie verzint.
    """
    if message_recognition.is_bare_year_message(message):
        return True
    for match in BIRTH_YEAR_KEYWORD.finditer(message):
        window = message[match.end() : match.end() + KEYWORD_WINDOW]
        if year_str in window:
            return True
    return False


def find_birth_years(message: str, today: date, rules: dict) -> list[int]:
    """Jaartallen in het bericht die als geboortejaar bedoeld zijn.

    Een jaartal telt mee als het dit kalenderjaar of in het veldritseizoen
    een leeftijdscategorie oplevert; zo triggert "NK 2026" niets. Daarnaast
    telt een kaal jaartal of een jaartal bij "geboortejaar"/"geboren" altijd
    mee, ook buiten de jeugdindeling.
    """
    _, season_end = knwu_categories.cyclocross_season(today)
    birth_years: list[int] = []
    for match in BIRTH_YEAR_PATTERN.findall(message):
        year = int(match)
        in_youth = knwu_categories.age_category(year, today.year, rules) or (
            knwu_categories.age_category(year, season_end, rules)
        )
        if (in_youth or _explicit_birth_year(message, match)) and year not in birth_years:
            birth_years.append(year)
    return birth_years[:MAX_BIRTH_YEARS]


def category_line(birth_year: int, today: date, rules: dict) -> str:
    outside = "valt buiten de jeugdindeling"
    season_start, season_end = knwu_categories.cyclocross_season(today)
    road = knwu_categories.age_category(birth_year, today.year, rules) or outside
    cross = knwu_categories.age_category(birth_year, season_end, rules) or outside
    licence = knwu_categories.licence(birth_year, today.year, rules) or "geen jeugdlicentie"
    age_article = rules["leeftijdscategorieen"]["artikel"]
    licence_article = rules["licenties"]["artikel"]
    return (
        f"Geboortejaar {birth_year}, berekend door de app uit {rules['bron']} "
        f"(versie {rules['versie']}): leeftijdscategorie wegwielrennen {today.year}: {road}; "
        f"leeftijdscategorie veldrijden seizoen {season_start}-{season_end}: {cross} "
        f"(de categorie per 1 januari {season_end}) (artikel {age_article}); "
        f"licentie {today.year}: {licence} (artikel {licence_article}). "
        "Gebruik deze waarden en reken de categorie niet zelf uit."
    )


def gender_line(gender: str) -> str:
    return (
        f"Geslacht: {gender}, herkend door de app uit het bericht. "
        "Gebruik dit geslacht en vraag er niet opnieuw naar."
    )


def old_category_line(number: int, rules: dict) -> str | None:
    if number == 0:
        first = knwu_categories.old_category_groups(1, rules) or []
        notation = " en ".join(
            knwu_categories.combined_notation(g.get("jongens"), g.get("meisjes")) for g in first
        )
        return (
            'Oude aanduiding "categorie 0" bestaat niet; de oude indeling begint bij '
            f"categorie 1 ({notation})."
        )
    groups = knwu_categories.old_category_groups(number, rules)
    if not groups:
        return None
    notation = " en ".join(
        knwu_categories.combined_notation(g.get("jongens"), g.get("meisjes")) for g in groups
    )
    return (
        f'Oude aanduiding "categorie {number}" = categorie {number} ({notation}): '
        f"{_boys_and_girls(groups, rules)}."
    )


def _boys_and_girls(groups: list[dict], rules: dict) -> str:
    """Bijvoorbeeld "jongens U8 en U9, meisjes U9 en U10"."""
    parts = []
    for sex in ("jongens", "meisjes"):
        names = [
            name
            for g in groups
            if g.get(sex) and (name := knwu_categories.category_name(g[sex], rules))
        ]
        if names:
            parts.append(f"{sex} {' en '.join(names)}")
    return ", ".join(parts)


def calendar_line(boys: int | None, girls: int | None, rules: dict) -> str | None:
    """"MU12, VU13" -> JO12/MO13; None als een aanduiding buiten de jeugdindeling valt."""
    group = {"jongens": boys, "meisjes": girls}
    if any(age and not knwu_categories.category_name(age, rules) for age in group.values()):
        return None
    label = ", ".join(
        part for part in (f"MU{boys}" if boys else "", f"VU{girls}" if girls else "") if part
    )
    return (
        f'Kalenderaanduiding "{label}" = {knwu_categories.combined_notation(boys, girls)}: '
        f"{_boys_and_girls([group], rules)}."
    )


def old_designation_lines(message: str, rules: dict) -> list[str]:
    """Contextregels voor oude en kalender-aanduidingen; leeg als er geen in staat."""
    lines = [
        old_category_line(number, rules)
        for number in message_recognition.old_category_numbers(message)
    ]
    if message_recognition.has_nieuweling_mention(message):
        name = rules["oude_categorie_indeling"]["nieuwelingen"]
        lines.append(f'Oude aanduiding "nieuwelingen" = {name}.')
    for boys, girls in message_recognition.calendar_categories(message):
        lines.append(calendar_line(boys, girls, rules))
    unique: list[str] = []
    for line in lines:
        if line and line not in unique:
            unique.append(line)
    return unique


LANGUAGE_LEVELS = ("B1", "B2")


def normalize_language_level(level: str) -> str:
    """Alleen B1/B2 gaan door; alles anders (incl. leeg) is de standaard B1."""
    return level if level in LANGUAGE_LEVELS else "B1"


def language_line(level: str) -> str:
    return f"Voor deze gebruiker is vastgesteld taalniveau: {normalize_language_level(level)}"


def unknown_birth_year_line(age: int, today: date) -> str:
    """Leeftijd in jaren zonder geboortejaar: het geboortejaar is ambigu, dus vraag het (#82).

    Vervangt de categorieregels voor beide mogelijke geboortejaren: met die
    regels gaf het model soms een antwoord voor beide jaren in plaats van te
    vragen.
    """
    later, earlier = birth_years_for_age(age, today)
    return (
        f"De gebruiker noemde een leeftijd ({age} jaar), geen geboortejaar. Het "
        f"geboortejaar is daarmee onbekend ({earlier} of {later}), en dus ook de "
        "leeftijdscategorie en de licentie. Stel eerst alleen de vraag \"In welk jaar "
        "is hij/zij geboren?\". Geef nog geen antwoord en noem geen leeftijdscategorie, "
        "licentie of mogelijk geboortejaar."
    )


def message_context_lines(message: str, today: date, rules: dict) -> list[str]:
    """Contextregels die alléén afhangen van het bericht (géén taal/datumregel).

    Geboortejaar -> categorie/licentie, leeftijd in jaren -> geboortejaar
    onbekend (#82), geslachtswoord -> geslacht, oude/kalender-aanduidingen ->
    nieuwe categorie. De v1-flow voegt deze onder elk bericht via
    `build_context_lines`; de v2-flow (#175) zet taal + datum in de system
    prompt en gebruikt deze functie voor de regels onder het user-bericht.
    """
    lines: list[str] = []
    birth_years = find_birth_years(message, today, rules)
    for birth_year in birth_years:
        lines.append(category_line(birth_year, today, rules))
    # Leeftijd in jaren ("kind van 6") zonder geboortejaar -> vraag het geboortejaar (#82)
    if not birth_years:
        for age in message_recognition.find_ages_in_years(message):
            lines.append(unknown_birth_year_line(age, today))
    gender = message_recognition.gender_in_message(message)
    if gender is not None:
        lines.append(gender_line(gender))
    lines.extend(old_designation_lines(message, rules))
    return lines


def build_context_lines(
    message: str,
    today: date,
    rules: dict,
    new_conversation: bool,
    language_level: str = "B1",
) -> list[str]:
    lines = [language_line(language_level)]
    if new_conversation:
        lines.append(date_line(today))
    lines.extend(message_context_lines(message, today, rules))
    return lines


def add_context(message: str, lines: list[str]) -> str:
    """Zet de contextregels onder het bericht, zodat de router eerst de vraag leest."""
    if not lines:
        return message
    bullets = "\n".join(f"- {line}" for line in lines)
    return f"{message}\n\n{CONTEXT_HEADER}\n{bullets}"
