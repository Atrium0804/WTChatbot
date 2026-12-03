"""Provider-neutrale LLM-event-interface (ADR-0011; seam gespecificeerd in #170,
 voor het eerst gebouwd in de tracer bullet #169) — de enige nieuwe seam.

Een provider-adapter is een functie `chat(system, turns, tools) -> Iterator[Event]`
met events `TextDelta`, `ToolCall`, `Done` en `Error`. De tool-loop draait in de
app (`chat/turn_loop.py`), niet in de adapter. Deze module bevat alleen
provider-neutrale data: geen Mistral-/Anthropic-types.
"""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import TypeAlias


@dataclass(frozen=True)
class ToolCall:
    """Eén tool-aanroep van het model; `arguments` is een JSON-string."""

    call_id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class TextDelta:
    """Een stukje antwoordtekst."""

    text: str


@dataclass(frozen=True)
class Done:
    """De stream is voltooid. `answer` is de volledige tekst als de provider die
    in één keer meestuurt; leeg = de geaccumuleerde TextDelta's vormen het antwoord."""

    answer: str = ""


@dataclass(frozen=True)
class Error:
    """De stream is gefaald (netwerk, provider-fout, gestrande stream)."""

    message: str


Event: TypeAlias = TextDelta | ToolCall | Done | Error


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
