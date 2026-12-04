"""Turn-loop van de v2-flow (ADR-0011, #169): de app-zijdse gespreksloop.

De loop roept de provider-neutrale `chat()`-functie aan, consumeert de eigen
events (`TextDelta`/`ToolCall`/`Done`/`Error`), voert tool-aanroepen zelf uit en
stuurt de resultaten terug het gesprek in — tot `Done` of `Error`, begrensd door
het iteratieplafond. De laatste iteratie draait zonder tool-definities, zodat het
model moet antwoorden in plaats van opnieuw tool-aanroepen te doen (#175).
Fasen worden ontleend aan deze eigen events via `on_event`
(zie chat/phases.py), niet aan provider-SSE-events.
"""

import json
import time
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
    Usage,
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
    # performance-metingen (v2-7, #174): content-vrij, alleen duur/aantallen
    llm_ms: float = 0.0  # totale duur van alle chat()-calls
    tool_ms: float = 0.0  # totale duur van alle tool-uitvoeringen
    first_output_ms: float | None = None  # tijd tot eerste zichtbaar event (TextDelta/ToolCall)
    usage: Usage | None = None  # som van het tokenverbruik over alle calls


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
    turn_started = time.monotonic()
    llm_ms = 0.0
    tool_ms = 0.0
    first_output_ms: float | None = None
    usage: Usage | None = None
    for iteration in range(1, max_iterations + 1):
        calls: list[ToolCall] = []
        # #175: de laatste iteratie gaat zonder tool-definities, zodat het model
        # geen tool-aanroep meer kán doen en moet antwoorden (force-answer) —
        # in plaats van tot het iteratieplafond tool-rondes te blijven draaien
        call_tools = tools if iteration < max_iterations else []
        call_started = time.monotonic()
        try:
            for event in chat_fn(system, history, call_tools):
                if isinstance(event, Usage):
                    if usage is None:
                        usage = event
                    else:
                        usage = Usage(
                            prompt_tokens=usage.prompt_tokens + event.prompt_tokens,
                            completion_tokens=usage.completion_tokens + event.completion_tokens,
                        )
                    if on_event is not None:
                        on_event(event)
                    continue
                if first_output_ms is None and isinstance(event, (TextDelta, ToolCall)):
                    # eerste zichtbare fase (tekst of tool) — basis voor "eerste fase < 3 s"
                    first_output_ms = (time.monotonic() - turn_started) * 1000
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
                    return TurnResult(
                        answer,
                        tuple(executed),
                        iteration,
                        llm_ms=llm_ms + (time.monotonic() - call_started) * 1000,
                        tool_ms=tool_ms,
                        first_output_ms=first_output_ms,
                        usage=usage,
                    )
                elif isinstance(event, Error):
                    raise TurnError(event.message)
        except TurnError:
            raise
        except Exception as exc:
            # een gestrande stream: de iterator zelf gooit
            raise TurnError(f"de stream strandde: {exc}") from exc
        llm_ms += (time.monotonic() - call_started) * 1000
        if not calls:
            raise TurnError("de stream eindigde zonder Done-event")
        history.append(AssistantTurn("".join(text_parts), tuple(calls)))
        text_parts = []
        for call in calls:
            tool_started = time.monotonic()
            try:
                result = execute_tool(call)
            except Exception as exc:
                result = json.dumps(
                    {"error": f"tool '{call.name}' faalde in de app: {exc}"}, ensure_ascii=False
                )
            tool_ms += (time.monotonic() - tool_started) * 1000
            executed.append(ExecutedTool(call, result))
            history.append(ToolResultTurn(call.call_id, call.name, result))
    raise IterationLimitExceeded(
        f"iteratieplafond van {max_iterations} chat()-calls bereikt; "
        "het model bleef tool-aanroepen doen"
    )
