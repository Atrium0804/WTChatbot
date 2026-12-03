"""Fase-teksten van de v2-flow (#169): ontleend aan de eigen turn-loop-events.

Het GUI-mechanisme is ongewijzigd (polling op /chat/status); in de v2-flow komen
de fasen uit de events van de eigen turn-loop (`llm/events.py`) in plaats van uit
provider-SSE-events. Alleen de fasen-teksten zijn van de v1-mapping (web/phases.py)
losgekoppeld.
"""

from llm import events

PHASE_LEES = "Ik lees je vraag…"
PHASE_TOOL = "Ik voer een tool uit…"
PHASE_VERZET = "Ik bereken je verzet…"
PHASE_OPSTELLEN = "Ik stel je antwoord op…"
PHASE_KLAAR = "Klaar"
PHASE_FOUT = "Fout"

# tool-naam -> fase bij een ToolCall-event
TOOL_FASE = {
    "bereken_verzet": PHASE_VERZET,
}


def phase_for_event(event: events.Event) -> str:
    """Map één turn-loop-event naar de fase die de GUI toont."""
    if isinstance(event, events.TextDelta):
        return PHASE_OPSTELLEN
    if isinstance(event, events.ToolCall):
        return TOOL_FASE.get(event.name, PHASE_TOOL)
    if isinstance(event, events.Done):
        return PHASE_KLAAR
    return PHASE_FOUT  # Error
