"""Turn-loop van de v2-flow (ADR-0011, #169): de app-zijdse gespreksloop.

De loop roept de provider-neutrale `chat()`-functie aan, consumeert de eigen
events (`TextDelta`/`ToolCall`/`Done`/`Error`), voert tool-aanroepen zelf uit en
stuurt de resultaten terug het gesprek in — tot `Done` of `Error`, begrensd door
het iteratieplafond. Fasen worden ontleend aan deze eigen events via `on_event`
(zie chat/phases.py), niet aan provider-SSE-events.
"""

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from llm.events import (
    AssistantTurn,
    ChatFn,
    Done,
    Error,
    Event,
    TextDelta,
    ToolCall,
    ToolResultTurn,
    ToolSpec,
    Turn,
)


@dataclass(frozen=True)
class ExecutedTool:
    """Een uitgevoerde tool-aanroep met het resultaat dat terug het gesprek in ging."""

    call: ToolCall
    result: str


@dataclass(frozen=True)
class TurnResult:
    answer: str
    tool_calls: tuple[ExecutedTool, ...]
    iterations: int  # aantal chat()-calls in deze beurt


class TurnError(RuntimeError):
    """De beurt is gefaald: `Error`-event, gestrande stream of leeg antwoord."""


class IterationLimitExceeded(TurnError):
    """Het iteratieplafond is bereikt terwijl het model tool-aanroepen bleef doen."""


def run_turn(
    chat_fn: ChatFn,
    *,
    system: str,
    turns: Sequence[Turn],
    tools: Sequence[ToolSpec],
    execute_tool: Callable[[ToolCall], str],
    max_iterations: int,
    on_event: Callable[[Event], None] | None = None,
) -> TurnResult:
    """Draai één gebruikersbeurt door de turn-loop, zonder netwerk in deze module.

    `execute_tool(call)` geeft het tool-resultaat als tekst (een fout in de tool
    komt als `{"error": ...}` terug het gesprek in, zoals in v1). Bij elk event
    wordt `on_event(event)` aangeroepen (fase-mapping in de aanroeper).
    """
    history = list(turns)
    text_parts: list[str] = []
    executed: list[ExecutedTool] = []
    for iteration in range(1, max_iterations + 1):
        calls: list[ToolCall] = []
        try:
            for event in chat_fn(system, history, tools):
                if on_event is not None:
                    on_event(event)
                if isinstance(event, TextDelta):
                    text_parts.append(event.text)
                elif isinstance(event, ToolCall):
                    calls.append(event)
                elif isinstance(event, Done):
                    answer = event.answer or "".join(text_parts)
                    if not answer.strip():
                        raise TurnError("het model gaf een leeg antwoord")
                    return TurnResult(answer, tuple(executed), iteration)
                elif isinstance(event, Error):
                    raise TurnError(event.message)
        except TurnError:
            raise
        except Exception as exc:
            # een gestrande stream: de iterator zelf gooit
            raise TurnError(f"de stream strandde: {exc}") from exc
        if not calls:
            raise TurnError("de stream eindigde zonder Done-event")
        history.append(AssistantTurn("".join(text_parts), tuple(calls)))
        text_parts = []
        for call in calls:
            try:
                result = execute_tool(call)
            except Exception as exc:
                result = json.dumps(
                    {"error": f"tool '{call.name}' faalde in de app: {exc}"}, ensure_ascii=False
                )
            executed.append(ExecutedTool(call, result))
            history.append(ToolResultTurn(call.call_id, call.name, result))
    raise IterationLimitExceeded(
        f"iteratieplafond van {max_iterations} chat()-calls bereikt; "
        "het model bleef tool-aanroepen doen"
    )
