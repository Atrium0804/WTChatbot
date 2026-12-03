"""Fase-teksten van de v2-flow (#169): ontleend aan de eigen turn-loop-events.

Het GUI-mechanisme is ongewijzigd (polling op /chat/status); in de v2-flow komen
de fasen uit de events van de eigen turn-loop (`llm/events.py`) in plaats van uit
provider-SSE-events. Alleen de fasen-teksten zijn van de v1-mapping (web/phases.py)
losgekoppeld.
"""

from llm import events

PHASE_LEES = "Ik lees je vraag…"
PHASE_ZOEK = "Ik doorzoek de documenten…"
PHASE_TOOL = "Ik voer een tool uit…"
PHASE_VERZET = "Ik bereken je verzet…"
PHASE_OPSTELLEN = "Ik stel je antwoord op…"
PHASE_KLAAR = "Klaar"
PHASE_FOUT = "Fout"

# tool-naam -> fase bij een ToolCall-event
TOOL_FASE = {
    "zoek_knwu": PHASE_ZOEK,
    "zoek_regio": PHASE_ZOEK,
    "zoek_club": PHASE_ZOEK,
    "zoek_archief": PHASE_ZOEK,
    "bereken_verzet": PHASE_VERZET,
}


def phase_for_event(event: events.Event) -> str | None:
    """Map één turn-loop-event naar de fase die de GUI toont; `None` = geen
    fase-wissel (het Usage-event van v2-7 is geen fase)."""
    if isinstance(event, events.TextDelta):
        return PHASE_OPSTELLEN
    if isinstance(event, events.ToolCall):
        return TOOL_FASE.get(event.name, PHASE_TOOL)
    if isinstance(event, events.Done):
        return PHASE_KLAAR
    if isinstance(event, events.Usage):
        return None
    return PHASE_FOUT  # Error
