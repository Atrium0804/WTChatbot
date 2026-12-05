"""Provider-neutrale LLM-event-interface (ADR-0011; seam gespecificeerd in #170,
 voor het eerst gebouwd in de tracer bullet #169) — de enige nieuwe seam.

Een provider-adapter is een functie `chat(system, turns, tools) -> Iterator[Event]`
met events `TextDelta`, `ToolCall`, `Done`, `Error` en (optioneel, vóór `Done`)
`Usage` voor het tokenverbruik van de call. De tool-loop draait in de
app (`chat/turn_loop.py`), niet in de adapter. Deze module bevat alleen
provider-neutrale data: geen Mistral-/Anthropic-types.
"""

import json
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import TypeAlias


@dataclass(frozen=True)
class ToolCall:
    """Eén tool-aanroep van het model; `arguments` is een JSON-string."""

    call_id: str
    name: str
    arguments: str


def parse_tool_arguments(arguments: str) -> dict:
    """Parse de JSON-argumentenstring van een ToolCall naar een dict.

    Gedeeld door alle tool-uitvoerders (bv. domain/verzet_tool.py, chat/tools.py),
    zodat de foutmeldingen overal gelijk zijn. Gooit ValueError bij ongeldige invoer.
    """
    try:
        parsed = json.loads(arguments or "{}")
    except json.JSONDecodeError:
        raise ValueError("De argumenten zijn geen geldige JSON.") from None
    if not isinstance(parsed, dict):
        raise ValueError("De argumenten moeten een JSON-object zijn.")
    return parsed


@dataclass(frozen=True)
class TextDelta:
    """Een stukje antwoordtekst."""

    text: str


@dataclass(frozen=True)
class Usage:
    """Tokenverbruik van één chat-call (v2-7, #174): content-vrij, alleen aantallen.
    Als event in de stream ge-yield door adapters die usage meesturen (vóór Done);
    de turn-loop sommeert ze over alle calls. Geen fase-wissel."""

    prompt_tokens: int
    completion_tokens: int


@dataclass(frozen=True)
class Done:
    """De stream is voltooid. `answer` is de volledige tekst als de provider die
    in één keer meestuurt; leeg = de geaccumuleerde TextDelta's vormen het antwoord."""

    answer: str = ""


@dataclass(frozen=True)
class Error:
    """De stream is gefaald (netwerk, provider-fout, gestrande stream)."""

    message: str


Event: TypeAlias = TextDelta | ToolCall | Done | Error | Usage


@dataclass(frozen=True)
class UserTurn:
    content: str


@dataclass(frozen=True)
class AssistantTurn:
    """Een beurt van het model; `tool_calls` zijn de aanroepen die de app uitvoert."""

    content: str
    tool_calls: tuple[ToolCall, ...] = ()


@dataclass(frozen=True)
class ToolResultTurn:
    """Het resultaat van een tool-aanroep, terug het gesprek in."""

    call_id: str
    name: str
    content: str


Turn: TypeAlias = UserTurn | AssistantTurn | ToolResultTurn


@dataclass(frozen=True)
class ToolSpec:
    """Provider-neutrale tool-definitie; `parameters` is een JSON-schema."""

    name: str
    description: str
    parameters: dict


ChatFn: TypeAlias = Callable[[str, Sequence[Turn], Sequence[ToolSpec]], Iterator[Event]]
