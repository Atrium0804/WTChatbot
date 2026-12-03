"""Gescripte fake provider-adapter: testdubbel voor de v2-flow (#169/#170).

Geen netwerk: een script is een reeks rondes, elke ronde een lijst events die de
adapter bij één `chat()`-call afspeelt. Na de laatste ronde volgt een `Error`-event,
zodat een verkeerd script in een nette fout eindigt in plaats van een lege stream.

`demo_adapter()` is de adapter waarmee de v2-flow demoable is zonder echte
provider (stub-mode, zonder MISTRAL_API_KEY): een vast, duidelijk gemarkeerd
nep-antwoord. De echte provider-adapter is `llm/mistral/` (#170).
"""

from collections.abc import Callable, Iterable, Sequence
from typing import TypeAlias

from llm.events import ChatFn, Done, Error, Event, TextDelta, ToolSpec, Turn

# Een script: per chat()-call één ronde events, óf een callable die per call de
# events bepaalt (handig als het script afhangt van de turns, bv. tool-resultaten).
Script: TypeAlias = Sequence[Iterable[Event]] | Callable[[str, Sequence[Turn], Sequence[ToolSpec]], Iterable[Event]]


def scripted_chat(script: Script) -> ChatFn:
    """Maak een ChatFn uit een script. Bij een lijst-rondes wordt elke call de
    volgende ronde; bij een callable wordt die per call aangeroepen."""
    if callable(script):
        def chat(system: str, turns: Sequence[Turn], tools: Sequence[ToolSpec]):
            yield from script(system, turns, tools)
        return chat
    rounds = [list(round_events) for round_events in script]
    state = {"index": 0}

    def chat(system: str, turns: Sequence[Turn], tools: Sequence[ToolSpec]):
        if state["index"] >= len(rounds):
            yield Error(f"fake adapter: script leeg na {len(rounds)} ronde(n)")
            return
        yield from rounds[state["index"]]
        state["index"] += 1

    return chat


def demo_adapter() -> ChatFn:
    """Vaste nep-antwoorden voor de demo van de v2-flow (FLOW=v2); geen echte LLM."""
    def chat(system: str, turns: Sequence[Turn], tools: Sequence[ToolSpec]):
        last = turns[-1].content if turns else ""
        yield TextDelta(
            "[FAKE v2-adapter — geen echte LLM-call] "
            f'Dit is een gescript antwoord op: "{last[:120]}".\n\n'
            "Bron: fake adapter (tracer bullet, #169)."
        )
        yield Done()

    return chat
