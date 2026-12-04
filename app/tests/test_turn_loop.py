"""Turn-loop-tests voor de v2-flow (#169) met de gescripte fake adapter — geen netwerk.

Dekt de tool-loop, het iteratieplafond, de fasen uit de eigen events en de
foutpaden (Error-event, gestrande stream, leeg antwoord, lege script).
"""

import json
import sys
import time
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chat import phases  # noqa: E402
from chat import turn_loop  # noqa: E402
from llm import events  # noqa: E402
from llm import fake  # noqa: E402

TOOL = events.ToolSpec(name="bereken_verzet", description="test-tool", parameters={})


def _call(call_id: str = "call-1", name: str = "bereken_verzet", arguments: str = "{}") -> events.ToolCall:
    return events.ToolCall(call_id=call_id, name=name, arguments=arguments)


def _run(
    script: Sequence[Iterable[events.Event]] | Callable[..., Iterable[events.Event]],
    *,
    max_iterations: int = 5,
    execute_tool: Callable[[events.ToolCall], str] | None = None,
    on_event: Callable[[events.Event], None] | None = None,
) -> turn_loop.TurnResult:
    return turn_loop.run_turn(
        fake.scripted_chat(script),
        system="systeem",
        turns=[events.UserTurn("vraag")],
        tools=[TOOL],
        execute_tool=execute_tool or (lambda call: '{"ok": true}'),
        max_iterations=max_iterations,
        on_event=on_event,
    )


def test_eenvoudig_antwoord_uit_textdeltas():
    result = _run([[events.TextDelta("Hallo "), events.TextDelta("wereld"), events.Done()]])
    assert result.answer == "Hallo wereld"
    assert result.iterations == 1
    assert result.tool_calls == ()


def test_done_met_volledig_antwoord_zonder_deltas():
    result = _run([[events.Done("compleet antwoord")]])
    assert result.answer == "compleet antwoord"
    # geen zichtbaar event (TextDelta/ToolCall) geweest: geen eerste-output-meting
    assert result.first_output_ms is None


def test_fasen_komen_uit_de_eigen_events():
    seen = []
    _run(
        [[events.TextDelta("stuk"), events.Done()]],
        on_event=lambda event: seen.append(phases.phase_for_event(event)),
    )
    assert seen == [phases.PHASE_OPSTELLEN, phases.PHASE_KLAAR]


def test_usage_event_geeft_geen_fasewissel():
    # v2-7: het Usage-event is geen fase — de GUI blijft in de huidige fase
    assert phases.phase_for_event(events.Usage(prompt_tokens=1, completion_tokens=1)) is None


def test_tool_loop_voert_call_uit_en_stuurt_resultaat_terug():
    calls_seen = []
    turns_seen = []

    def chat(system, turns, tools):
        turns_seen.append(list(turns))
        if len(turns_seen) == 1:
            yield events.ToolCall("call-1", "bereken_verzet", '{"birth_year": 2015}')
        else:
            yield events.TextDelta("Het verzet is Berekend.")
            yield events.Done()

    def execute_tool(call):
        calls_seen.append(call)
        return '{"resultaat": 6.5}'

    seen = []
    result = turn_loop.run_turn(
        chat,
        system="systeem",
        turns=[events.UserTurn("welk verzet 50/34 11-28 28-622?")],
        tools=[TOOL],
        execute_tool=execute_tool,
        max_iterations=5,
        on_event=lambda event: seen.append(phases.phase_for_event(event)),
    )
    assert result.answer == "Het verzet is Berekend."
    assert result.iterations == 2
    assert [c.call_id for c in calls_seen] == ["call-1"]
    assert result.tool_calls[0].result == '{"resultaat": 6.5}'
    # de tweede chat()-call kreeg de assistant-turn + toolresultaat mee
    second_turns = turns_seen[1]
    assert isinstance(second_turns[-2], events.AssistantTurn)
    assert second_turns[-2].tool_calls == (events.ToolCall("call-1", "bereken_verzet", '{"birth_year": 2015}'),)
    assert second_turns[-1] == events.ToolResultTurn("call-1", "bereken_verzet", '{"resultaat": 6.5}')
    # fasen: tool-fase bij de aanroep, daarna opstellen + klaar
    assert seen == [phases.PHASE_VERZET, phases.PHASE_OPSTELLEN, phases.PHASE_KLAAR]


def test_meerdere_tool_calls_in_een_ronde():
    def chat(system, turns, tools):
        if len(turns) == 1:
            yield _call("a", "bereken_verzet", "{}")
            yield _call("b", "bereken_verzet", "{}")
        else:
            yield events.Done("klaar met twee calls")

    result = turn_loop.run_turn(
        chat,
        system="s",
        turns=[events.UserTurn("vraag")],
        tools=[TOOL],
        execute_tool=lambda call: f'{{"id": "{call.call_id}"}}',
        max_iterations=5,
    )
    assert result.iterations == 2
    assert [t.call.call_id for t in result.tool_calls] == ["a", "b"]
    assert [t.result for t in result.tool_calls] == ['{"id": "a"}', '{"id": "b"}']


def test_iteratieplafond_gooit_na_max_iterations():
    # elke ronde eindigt met een tool-call: de loop mag niet oneindig doorgaan
    script = [[_call(f"call-{i}")] for i in range(10)]
    with pytest.raises(turn_loop.IterationLimitExceeded, match="iteratieplafond"):
        _run(script, max_iterations=3)


def test_iteratieplafond_telt_elke_chat_call():
    calls = []

    def chat(system, turns, tools):
        calls.append(1)
        yield _call(f"call-{len(calls)}")

    with pytest.raises(turn_loop.IterationLimitExceeded):
        turn_loop.run_turn(
            chat,
            system="s",
            turns=[events.UserTurn("vraag")],
            tools=[TOOL],
            execute_tool=lambda call: "{}",
            max_iterations=2,
        )
    # #175: het plafond telt elke chat()-call, inclusief de extra geforceerde
    # ronde ná het plafond (max_iterations + 1) waarin het model tóch calls deed
    assert len(calls) == 3


def test_laatste_iteratie_krijgt_geen_tools_en_moet_antwoorden():
    """#175 force-answer: de laatste chat()-call draait zonder tool-definities,
    zodat een model dat bleef tool-aanroepen alsnog een antwoord geeft."""
    seen_tools: list[list] = []

    def chat(system, turns, tools):
        seen_tools.append(list(tools))
        if len(seen_tools) < 3:
            yield _call(f"call-{len(seen_tools)}")
        else:
            assert tools == []  # laatste ronde: geen tools
            yield events.TextDelta("definitief antwoord")
            yield events.Done()

    result = turn_loop.run_turn(
        chat,
        system="s",
        turns=[events.UserTurn("vraag")],
        tools=[TOOL],
        execute_tool=lambda call: "{}",
        max_iterations=3,
    )
    assert result.answer == "definitief antwoord"
    assert result.iterations == 3
    assert [len(t) for t in seen_tools] == [1, 1, 0]


def test_geforceerde_ronde_krijgt_instructie_als_laatste_user_turn():
    """#175: de geforceerde ronde (zonder tools) stuurt FORCE_ANSWER_MESSAGE mee
    als laatste user-bericht, zodat het model een definitief antwoord geeft."""
    seen: list[tuple[list, list]] = []

    def chat(system, turns, tools):
        seen.append((list(tools), list(turns)))
        if len(seen) == 1:
            yield _call("call-1")
        else:
            yield events.Done("antwoord na force-answer")

    result = turn_loop.run_turn(
        chat,
        system="s",
        turns=[events.UserTurn("vraag")],
        tools=[TOOL],
        execute_tool=lambda call: "{}",
        max_iterations=2,
    )
    assert result.answer == "antwoord na force-answer"
    assert result.iterations == 2
    tools_last, turns_last = seen[-1]
    assert tools_last == []
    assert isinstance(turns_last[-1], events.UserTurn)
    assert turns_last[-1].content == turn_loop.FORCE_ANSWER_MESSAGE
    # de originele vraag staat er nog vóór
    assert turns_last[0] == events.UserTurn("vraag")


def test_toolcalls_in_geforceerde_ronde_krijgen_nog_een_extra_ronde():
    """#175: doet het model tóch tool-aanroepen in de geforceerde ronde (zonder
    tool-definities), dan worden die uitgevoerd en volgt één extra geforceerde
    ronde — in plaats van direct IterationLimitExceeded met een lege beurt."""
    seen_tools: list[list] = []

    def chat(system, turns, tools):
        seen_tools.append(list(tools))
        if len(seen_tools) < 3:
            yield _call(f"call-{len(seen_tools)}")
        else:
            yield events.TextDelta("definitief antwoord na extra ronde")
            yield events.Done()

    result = turn_loop.run_turn(
        chat,
        system="s",
        turns=[events.UserTurn("vraag")],
        tools=[TOOL],
        execute_tool=lambda call: f'{{"id": "{call.call_id}"}}',
        max_iterations=2,
    )
    assert result.answer == "definitief antwoord na extra ronde"
    assert result.iterations == 3  # plafond (2) + één extra geforceerde ronde
    assert [len(t) for t in seen_tools] == [1, 0, 0]
    assert [t.call.call_id for t in result.tool_calls] == ["call-1", "call-2"]


def test_iteratieplafond_gooit_als_ook_de_extra_ronde_toolcalls_doet():
    script = [[_call(f"call-{i}")] for i in range(10)]
    with pytest.raises(turn_loop.IterationLimitExceeded, match="iteratieplafond"):
        _run(script, max_iterations=2)


def test_error_event_wordt_turn_error():
    with pytest.raises(turn_loop.TurnError, match="provider weigerde de call"):
        _run([[events.Error("provider weigerde de call")]])


def test_fout_in_execute_tool_gaat_als_error_resultaat_terug():
    def chat(system, turns, tools):
        if len(turns) == 1:
            yield _call("kapot")
        else:
            tool_result = turns[-1]
            yield events.Done(f"tool meldde: {tool_result.content}")

    def execute_tool(call):
        raise ValueError("boom")

    result = turn_loop.run_turn(
        chat,
        system="s",
        turns=[events.UserTurn("vraag")],
        tools=[TOOL],
        execute_tool=execute_tool,
        max_iterations=5,
    )
    payload = json.loads(result.answer.removeprefix("tool meldde: "))
    assert "error" in payload and "boom" in payload["error"]


def test_gestrande_stream_wordt_turn_error():
    def chat(system, turns, tools):
        yield events.TextDelta("half …")
        raise ConnectionError("verbinding weg")

    with pytest.raises(turn_loop.TurnError, match="stream strandde"):
        turn_loop.run_turn(
            chat, system="s", turns=[events.UserTurn("vraag")], tools=[],
            execute_tool=lambda call: "{}", max_iterations=5,
        )


def test_stream_zonder_done_is_een_fout():
    with pytest.raises(turn_loop.TurnError, match="zonder Done"):
        _run([[events.TextDelta("alleen tekst, geen Done")]])


def test_leeg_antwoord_is_een_fout():
    with pytest.raises(turn_loop.TurnError, match="leeg antwoord"):
        _run([[events.Done()]])


def test_script_leeg_na_laatste_ronde_geeft_error_event():
    # de turn-loop roept chat() opnieuw aan na een tool-call; een leeg script
    # eindigt dan in een nette fout in plaats van een stille lege stream
    with pytest.raises(turn_loop.TurnError, match="script leeg"):
        _run([[_call()]], max_iterations=5)


def test_on_event_krijgt_elke_event():
    seen = []
    _run([[events.TextDelta("a"), events.ToolCall("x", "onbekende_tool", "{}"), events.Done("klaar")]],
         on_event=seen.append)
    assert [type(e) for e in seen] == [events.TextDelta, events.ToolCall, events.Done]
    # onbekende tool krijgt de generieke tool-fase
    assert phases.phase_for_event(seen[1]) == phases.PHASE_TOOL


# --- performance-metingen op het TurnResult (v2-7, #174) ---


def test_resultaat_bevat_metingen_zonder_tools():
    result = _run([[events.TextDelta("Hallo"), events.Done()]])
    assert result.llm_ms >= 0.0
    assert result.tool_ms == 0.0  # geen tool-aanroepen in deze beurt
    # eerste zichtbare output (basis voor "eerste fase < 3 s"): de TextDelta
    assert result.first_output_ms >= 0.0
    assert result.usage is None  # de fake geeft geen usage mee


def test_metingen_tellen_over_meerdere_chat_calls_en_tool_calls():
    def chat(system, turns, tools):
        if len(turns) == 1:
            # 100 ms: ruim boven de timergranulariteit, zodat de meting > 0 is
            time.sleep(0.1)
            yield _call("call-1")
        else:
            yield events.Done("klaar")

    def execute_tool(call):
        time.sleep(0.1)
        return '{"ok": true}'

    result = turn_loop.run_turn(
        fake.scripted_chat(chat),
        system="s",
        turns=[events.UserTurn("vraag")],
        tools=[TOOL],
        execute_tool=execute_tool,
        max_iterations=5,
    )
    assert result.iterations == 2
    assert result.llm_ms >= 50.0  # de sleep in de chat()-ronde zit in de meting
    assert result.tool_ms >= 50.0  # de sleep in execute_tool zit in de meting
    # eerste zichtbare output is hier de ToolCall (de tool-fase), ná de chat-sleep
    assert 50.0 <= result.first_output_ms <= result.llm_ms


def test_usage_wordt_gesommeerd_over_chat_calls():
    def chat(system, turns, tools):
        if len(turns) == 1:
            yield events.Usage(prompt_tokens=10, completion_tokens=4)
            yield _call("call-1")
        else:
            yield events.Usage(prompt_tokens=30, completion_tokens=6)
            yield events.Done("klaar")

    result = turn_loop.run_turn(
        fake.scripted_chat(chat),
        system="s",
        turns=[events.UserTurn("vraag")],
        tools=[TOOL],
        execute_tool=lambda call: "{}",
        max_iterations=5,
    )
    assert result.usage == events.Usage(prompt_tokens=40, completion_tokens=10)
