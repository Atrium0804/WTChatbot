"""De `bereken_verzet`-tool: gedeelde uitvoering voor de v1- en v2-flow (#172).

Schema-validatie + aanroep van de deterministische kern (`domain/verzet_advies.py`).
Wordt hergebruikt door `web/function_calls.py` (v1, platform-function-calls) en
`chat/tools.py` (v2, tool van de enkele agent) — de rekenlogica staat dus maar
één keer in de repo. Fouten komen als `{"error": ...}` terug, zodat de
aanroepende agent de gebruiker kan bijsturen.
"""

import json
import logging
from dataclasses import asdict, dataclass
from typing import Literal

from domain import verzet_advies

logger = logging.getLogger(__name__)

BEREKEN_VERZET = "bereken_verzet"

DESCRIPTION = (
    "Berekent het verzet van een fiets voor wegwielrennen: wielomtrek, zwaarste en "
    "lichtste verzet, bereik, topsnelheid en het maximaal toegestane verzet voor de "
    "leeftijdscategorie, met een kettingbladadvies, cassetteadvies en "
    "reguliere-cassetteadvies."
)

# Het JSON-schema van de tool-argumenten; v1 verpakt dit in BEREKEN_VERZET_TOOL
# (OpenAI-stijl), v2 zet het direct in de provider-neutrale ToolSpec.
PARAMETERS = {
    "type": "object",
    "properties": {
        "birth_year": {"type": "integer", "description": "Geboortejaar van de renner."},
        "gender": {"type": "string", "enum": ["jongens", "meisjes"]},
        "chainring": {
            "type": "integer",
            "description": "Tanden van het buitenblad (of het enige kettingblad).",
        },
        "small_chainring": {
            "type": "integer",
            "description": "Tanden van het binnenblad; weglaten bij één kettingblad (1x).",
        },
        "smallest_sprocket": {
            "type": "integer",
            "description": "Tanden van het kleinste tandkransje van de cassette.",
        },
        "largest_sprocket": {
            "type": "integer",
            "description": "Tanden van het grootste tandkransje van de cassette.",
        },
        "tire_width_mm": {
            "type": "integer",
            "description": "Banddikte uit de ETRTO-maat, bv. 28 bij 28-622.",
        },
        "rim_diameter_mm": {
            "type": "integer",
            "description": "Velgdiameter uit de ETRTO-maat, bv. 622 bij 28-622.",
        },
    },
    "required": [
        "birth_year",
        "gender",
        "chainring",
        "smallest_sprocket",
        "largest_sprocket",
        "tire_width_mm",
        "rim_diameter_mm",
    ],
    "additionalProperties": False,
}

Status = Literal["ok", "invalid_input", "error", "limit"]


@dataclass(frozen=True)
class Outcome:
    """Resultaat voor de agent plus een samenvatting zonder persoonsgegevens voor de trace."""

    result: str
    status: Status
    trace_input: str = ""
    trace_outcome: str = ""


def error(message: str, status: Status, trace_input: str = "", trace_outcome: str = "") -> Outcome:
    return Outcome(
        json.dumps({"error": message}, ensure_ascii=False), status, trace_input, trace_outcome
    )


def schema_error(arguments: dict, parameters: dict) -> tuple[str, str] | None:
    """Geef (argumentnaam, foutmelding) voor het eerste ongeldige argument."""
    properties = parameters["properties"]
    for name in arguments.keys() - properties.keys():
        return name, f"Onbekend argument '{name}'; gebruik alleen {', '.join(properties)}."
    for name in parameters["required"]:
        if arguments.get(name) is None:
            return name, f"Argument '{name}' ontbreekt."
    for name, value in arguments.items():
        spec = properties[name]
        if value is None and name not in parameters["required"]:
            continue
        if spec["type"] == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
            return name, f"Argument '{name}' moet een geheel getal zijn, niet {value!r}."
        if spec["type"] == "string" and not isinstance(value, str):
            return name, f"Argument '{name}' moet tekst zijn, niet {value!r}."
        if "enum" in spec and value not in spec["enum"]:
            return name, (
                f"Argument '{name}' moet een van {', '.join(spec['enum'])} zijn, niet {value!r}."
            )
    return None


def setup_summary(arguments: dict) -> str:
    """Bv. "50/34 11-28 28-622"; zonder geboortejaar en geslacht."""
    chainrings = str(arguments["chainring"])
    if arguments.get("small_chainring") is not None:
        chainrings += f"/{arguments['small_chainring']}"
    return (
        f"{chainrings} {arguments['smallest_sprocket']}-{arguments['largest_sprocket']} "
        f"{arguments['tire_width_mm']}-{arguments['rim_diameter_mm']}"
    )


def execute_bereken_verzet(arguments: dict, *, year: int, rules: dict) -> Outcome:
    """Voer de tool uit op het geparseerde argument-object; fouten als `{"error": ...}`."""
    invalid = schema_error(arguments, PARAMETERS)
    if invalid:
        name, message = invalid
        return error(message, "invalid_input", trace_outcome=f"ongeldig argument: {name}")
    summary = setup_summary(arguments)
    advice = verzet_advies.advise(**arguments, year=year, rules=rules)
    if isinstance(advice, verzet_advies.InvalidInput):
        scrubbed = advice.message.replace(str(arguments["birth_year"]), "[geboortejaar]")
        return error(advice.message, "invalid_input", summary, scrubbed)
    verdict = "toegestaan" if advice.current.within_limit else "te zwaar"
    return Outcome(
        json.dumps({"discipline": "weg", **asdict(advice)}, ensure_ascii=False),
        "ok",
        summary,
        f"{advice.category} max {advice.limit_m} m: {advice.current.heaviest_gear_m} m {verdict}",
    )


def execute(arguments_json: str, *, year: int, rules: dict) -> Outcome:
    """Voer de tool uit op de ruwe JSON-argumentenstring van het model."""
    try:
        arguments = json.loads(arguments_json or "{}")
    except json.JSONDecodeError:
        return error("De argumenten zijn geen geldige JSON.", "invalid_input")
    if not isinstance(arguments, dict):
        return error("De argumenten moeten een JSON-object zijn.", "invalid_input")
    try:
        return execute_bereken_verzet(arguments, year=year, rules=rules)
    except Exception:
        logger.exception("bereken_verzet faalde onverwacht")
        return error("De berekening is mislukt door een fout in de app.", "error")
