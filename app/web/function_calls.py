"""Function calls van de Mistral-agents uitvoeren in de app (#149, ADR-0010).

`execute` voert één function call uit; `run_turn` herhaalt het gesprek met
Mistral tot de agent een antwoord geeft. Elke fout gaat als toolresultaat
`{"error": ...}` terug naar de agent, zodat die de gebruiker kan bijsturen.

De gedeelde tool-uitvoering (schema + deterministische kern) staat in
`domain/verzet_tool.py` (#172), zodat de v2-flow (`chat/tools.py`) dezelfde
`bereken_verzet` hergebruikt zonder duplicatie.
"""

import logging
from collections.abc import Callable

from domain import verzet_tool
from web.mistral_client import FunctionCall, Inputs

logger = logging.getLogger(__name__)

BEREKEN_VERZET = verzet_tool.BEREKEN_VERZET
KNOWN_FUNCTIONS = frozenset({BEREKEN_VERZET})
MAX_CALLS_PER_TURN = 3
# Na de limiet krijgt elke call een limietfout; dit begrenst het aantal rondes.
MAX_ROUNDS_PER_TURN = MAX_CALLS_PER_TURN + 3

# v1 verpakt het gedeelde schema (domain/verzet_tool.PARAMETERS) in een
# OpenAI-stijl function-tooldefinitie voor het Mistral-platform.
BEREKEN_VERZET_TOOL = {
    "type": "function",
    "function": {
        "name": BEREKEN_VERZET,
        "description": verzet_tool.DESCRIPTION,
        "parameters": verzet_tool.PARAMETERS,
    },
}

# Gedeelde types uit domain/verzet_tool, hier her-exporteerd voor de v1-callers.
Status = verzet_tool.Status
Outcome = verzet_tool.Outcome


class TooManyRoundsError(RuntimeError):
    """De agent bleef function calls doen; het Mistral-gesprek wacht nog op een resultaat."""


def execute(call: FunctionCall, *, year: int, rules: dict) -> Outcome:
    """Voer één function call uit; fouten komen terug als `{"error": ...}`."""
    if call.name != BEREKEN_VERZET:
        return verzet_tool.error(f"Onbekende functie '{call.name}'.", "error")
    return verzet_tool.execute(call.arguments, year=year, rules=rules)


Send = Callable[[Inputs, str | None, Callable[[FunctionCall], None]], tuple[str, str]]


def run_turn(
    *,
    send: Send,
    message: str,
    conversation_id: str | None,
    execute: Callable[[FunctionCall], Outcome],
    on_outcome: Callable[[FunctionCall, Outcome], None],
) -> tuple[str, str]:
    """Eén gebruikersbeurt: stuur het bericht en beantwoord function calls tot de agent antwoordt.

    `send(inputs, conversation_id, on_function_call)` geeft (conversation_id,
    tekst). Hooguit MAX_CALLS_PER_TURN calls worden uitgevoerd; latere calls
    krijgen een limietfout. Na MAX_ROUNDS_PER_TURN rondes met calls stopt de
    beurt met TooManyRoundsError.
    """
    inputs: Inputs = message
    executed = 0
    for _ in range(MAX_ROUNDS_PER_TURN):
        calls: list[FunctionCall] = []
        conversation_id, text = send(inputs, conversation_id, calls.append)
        if not calls:
            return conversation_id, text
        results = []
        for call in calls:
            if executed < MAX_CALLS_PER_TURN:
                outcome = execute(call)
                executed += 1
            else:
                outcome = verzet_tool.error(
                    f"Maximaal {MAX_CALLS_PER_TURN} berekeningen per beurt; "
                    "geef antwoord met de resultaten die je hebt.",
                    "limit",
                )
            on_outcome(call, outcome)
            results.append(
                {"type": "function.result", "tool_call_id": call.tool_call_id, "result": outcome.result}
            )
        inputs = results
    raise TooManyRoundsError("de agent bleef functieaanroepen doen")
