"""Tests voor de Mistral Chat Completions-adapter (llm/mistral/, #170) — offline.

Geen netwerk: `requests.post` wordt gepatcht met gescripte SSE-streams. Dekt de
event-mapping (tekst, tool-aanroepen, Done), de request-body (model, reasoning,
messages, tools), de turn-loop-integratie (tool-resultaten terug het gesprek in
binnen het iteratieplafond), de foutpaden als `Error`-event en de end-to-end
v2-flow door de app met FLOW=v2.
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import pytest
import requests

os.environ["DATABASE_PATH"] = str(Path(tempfile.mkdtemp()) / "import-time.db")
os.environ["MISTRAL_API_KEY"] = ""
os.environ["MISTRAL_AGENT_ID"] = ""

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chat import turn_loop  # noqa: E402
from llm import events  # noqa: E402
from llm import mistral  # noqa: E402

BASE_URL = "https://api.test/v1/chat/completions"
TOOL = events.ToolSpec(
    name="bereken_verzet", description="test-tool", parameters={"type": "object"}
)


def _chunk(delta: dict, finish_reason: str | None = None) -> str:
    """Eén SSE-regel in chat-completions-formaat."""
    choice: dict = {"index": 0, "delta": delta}
    if finish_reason:
        choice["finish_reason"] = finish_reason
    return "data: " + json.dumps(
        {"id": "cmpl-1", "object": "chat.completion.chunk", "choices": [choice]}
    )


def _tool_delta(index: int, call_id: str = "", name: str = "", arguments: str = "") -> str:
    """Eén SSE-regel met een tool_calls-delta (id/naam maar één keer meegestuurd)."""
    tc: dict = {"index": index}
    if call_id:
        tc["id"] = call_id
        tc["type"] = "function"
    function: dict = {}
    if name:
        function["name"] = name
    if arguments:
        function["arguments"] = arguments
    if function:
        tc["function"] = function
    return _chunk({"tool_calls": [tc]})


class FakeResp:
    def __init__(self, lines, status: int = 200, text: str = "error-body"):
        self._lines = lines
        self.status_code = status
        self.text = text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")

    def iter_lines(self, decode_unicode=True):
        return iter(self._lines)


class DroppingResp(FakeResp):
    """Een stream die mid-stream wegvalt."""

    def iter_lines(self, decode_unicode=True):
        yield from self._lines[:1]
        raise requests.ConnectionError("verbinding weg")


def _adapter(**overrides) -> events.ChatFn:
    params: dict = {
        "api_key": "test-key",
        "base_url": BASE_URL,
        "model": "mistral-large-4",
        "reasoning": "low",
        "timeout": 30,
    }
    params.update(overrides)
    return mistral.chat_completions_adapter(**params)


def _collect(chat_fn: events.ChatFn, turns=None) -> list[events.Event]:
    return list(chat_fn("systeemprompt", turns or [events.UserTurn("vraag")], [TOOL]))


def test_tekst_stream_wordt_textdeltas_en_done():
    lines = [
        _chunk({"role": "assistant", "content": "Hallo "}),
        _chunk({"content": "wereld"}),
        _chunk({}, finish_reason="stop"),
        "data: [DONE]",
    ]
    with patch("requests.post", return_value=FakeResp(lines)) as post:
        result = _collect(_adapter())
    assert result == [events.TextDelta("Hallo "), events.TextDelta("wereld"), events.Done()]
    # request: plain chat completions met streaming, model + reasoning uit config
    assert post.call_args.args[0] == BASE_URL
    assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer test-key"
    assert post.call_args.kwargs["stream"] is True
    assert post.call_args.kwargs["timeout"] == (10, 30)
    body = post.call_args.kwargs["json"]
    assert body["model"] == "mistral-large-4"
    assert body["reasoning_effort"] == "low"
    assert body["stream"] is True
    assert body["messages"] == [
        {"role": "system", "content": "systeemprompt"},
        {"role": "user", "content": "vraag"},
    ]
    assert body["tools"] == [
        {
            "type": "function",
            "function": {
                "name": "bereken_verzet",
                "description": "test-tool",
                "parameters": {"type": "object"},
            },
        }
    ]


def test_reasoning_uit_config_in_body():
    with patch("requests.post", return_value=FakeResp(["data: [DONE]", _chunk({}, "stop")])) as post:
        _collect(_adapter(reasoning="medium"))
    assert post.call_args.kwargs["json"]["reasoning_effort"] == "medium"


def test_list_content_eerste_chunk_verliest_geen_prefix():
    """#175: Mistral streamt content soms als lijst parts — het eerste chunk is
    dan bv. [thinking, text]. Alleen text-delen overnemen; het begin van het
    antwoord mag niet verloren gaan (live capture: 'Ja, dit' zat in zo'n list)."""
    lines = [
        _chunk({"content": [{"type": "thinking", "thinking": [{"type": "text", "text": "even"}]},
                            {"type": "text", "text": "Ja, dit"}]}),
        _chunk({"content": " is de test"}),
        _chunk({}, finish_reason="stop"),
        "data: [DONE]",
    ]
    with patch("requests.post", return_value=FakeResp(lines)):
        result = _collect(_adapter())
    assert result == [
        events.TextDelta("Ja, dit"),
        events.TextDelta(" is de test"),
        events.Done(),
    ]


def test_bytes_regels_met_multibyte_teken_decoden_correct():
    """#175: de adapter leest bytes per SSE-regel en decodeert pas per complete
    regel — een multibyte teken (–) mag niet als U+FFFD eindigen."""
    lines = [
        ("data: " + json.dumps({"choices": [{"index": 0, "delta": {"content": "test – met"}}]})).encode("utf-8"),
        ("data: " + json.dumps({"choices": [{"index": 0, "delta": {"content": " streepje"}}], "finish_reason": "stop"})).encode("utf-8"),
        b"data: [DONE]",
    ]
    with patch("requests.post", return_value=FakeResp(lines)):
        result = _collect(_adapter())
    assert [e for e in result if isinstance(e, events.TextDelta)] == [
        events.TextDelta("test – met"),
        events.TextDelta(" streepje"),
    ]


def test_tool_call_stream_wordt_toolcall_zonder_done():
    # argumenten komen gefragmenteerd binnen; id en naam maar één keer
    lines = [
        _tool_delta(0, call_id="call_1", name="bereken_verzet", arguments='{"birth'),
        _tool_delta(0, arguments='_year": 2015}'),
        _chunk({}, finish_reason="tool_calls"),
        "data: [DONE]",
    ]
    with patch("requests.post", return_value=FakeResp(lines)):
        result = _collect(_adapter())
    # géén Done: de turn-loop voert de tool uit en roept chat() opnieuw aan
    assert result == [
        events.ToolCall("call_1", "bereken_verzet", '{"birth_year": 2015}')
    ]


def test_meerdere_tool_calls_in_een_stream_volgen_index_volgorde():
    def tc(index: int, call_id: str, name: str) -> dict:
        return {"index": index, "id": call_id, "type": "function",
                "function": {"name": name, "arguments": "{}"}}

    lines = [
        _chunk({"tool_calls": [tc(1, "call_b", "tweede"), tc(0, "call_a", "eerste")]}),
        _chunk({}, finish_reason="tool_calls"),
        "data: [DONE]",
    ]
    with patch("requests.post", return_value=FakeResp(lines)):
        result = _collect(_adapter())
    assert result == [
        events.ToolCall("call_a", "eerste", "{}"),
        events.ToolCall("call_b", "tweede", "{}"),
    ]


def test_turn_loop_krijgt_toolcall_en_stuurt_resultaat_terug_in_gesprek():
    tool_lines = [
        _tool_delta(0, call_id="call_1", name="bereken_verzet", arguments='{"birth_year": 2015}'),
        _chunk({}, finish_reason="tool_calls"),
        "data: [DONE]",
    ]
    text_lines = [_chunk({"content": "Het verzet is doorgerekend."}), _chunk({}, "stop"), "data: [DONE]"]
    with patch("requests.post", side_effect=[FakeResp(tool_lines), FakeResp(text_lines)]) as post:
        result = turn_loop.run_turn(
            _adapter(),
            system="systeemprompt",
            turns=[events.UserTurn("welk verzet?")],
            tools=[TOOL],
            execute_tool=lambda call: '{"resultaat": 6.5}',
            max_iterations=5,
        )
    assert result.answer == "Het verzet is doorgerekend."
    assert result.iterations == 2  # binnen het iteratieplafond gebleven
    assert [t.call.name for t in result.tool_calls] == ["bereken_verzet"]
    assert result.tool_calls[0].result == '{"resultaat": 6.5}'
    # tweede call kreeg assistant-turn (met tool_calls) + toolresultaat mee
    messages = post.call_args_list[1].kwargs["json"]["messages"]
    assert messages[-2] == {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {"id": "call_1", "type": "function",
             "function": {"name": "bereken_verzet", "arguments": '{"birth_year": 2015}'}}
        ],
    }
    assert messages[-1] == {
        "role": "tool",
        "tool_call_id": "call_1",
        "name": "bereken_verzet",
        "content": '{"resultaat": 6.5}',
    }


def test_http_fout_wordt_error_event():
    with patch("requests.post", return_value=FakeResp([], status=401, text="unauthorized")):
        result = _collect(_adapter())
    assert len(result) == 1
    assert isinstance(result[0], events.Error)
    assert "401" in result[0].message and "unauthorized" in result[0].message


def test_netwerk_fout_wordt_error_event():
    with patch("requests.post", side_effect=requests.ConnectionError("weg")):
        result = _collect(_adapter())
    assert len(result) == 1
    assert isinstance(result[0], events.Error)
    assert "niet bereikbaar" in result[0].message


def test_timeout_wordt_error_event():
    with patch("requests.post", side_effect=requests.Timeout("traag")):
        result = _collect(_adapter())
    assert len(result) == 1
    assert isinstance(result[0], events.Error)
    assert "timeout" in result[0].message


def test_error_chunk_in_stream_wordt_error_event():
    lines = [_chunk({"content": "half"}), "data: " + json.dumps({"error": {"message": "rate limited"}})]
    with patch("requests.post", return_value=FakeResp(lines)):
        result = _collect(_adapter())
    assert result == [events.TextDelta("half"), events.Error("Mistral stream error: rate limited")]


def test_stream_die_mid_stream_wegvalt_wordt_error_event():
    lines = [_chunk({"content": "deel"}), _chunk({"content": "rest"}), "data: [DONE]"]
    with patch("requests.post", return_value=DroppingResp(lines)):
        result = _collect(_adapter())
    assert result == [events.TextDelta("deel"), events.Error("Mistral stream afgebroken: verbinding weg")]


def test_stream_zonder_afsluit_event_is_error():
    lines = [_chunk({"content": "alleen tekst"})]  # geen [DONE], geen finish_reason
    with patch("requests.post", return_value=FakeResp(lines)):
        result = _collect(_adapter())
    assert isinstance(result[0], events.TextDelta)
    assert isinstance(result[1], events.Error)
    assert "onverwacht" in result[1].message


def test_ongeldige_regels_worden_overgeslagen():
    lines = ["data: {geen json", "", "comment: ping", _chunk({"content": "ok"}), _chunk({}, "stop"), "data: [DONE]"]
    with patch("requests.post", return_value=FakeResp(lines)):
        result = _collect(_adapter())
    assert result == [events.TextDelta("ok"), events.Done()]


def test_zonder_tools_geen_tools_in_body():
    with patch("requests.post", return_value=FakeResp([_chunk({}, "stop"), "data: [DONE]"])) as post:
        list(_adapter()("s", [events.UserTurn("vraag")], []))
    assert "tools" not in post.call_args.kwargs["json"]


# --- token-usage (v2-7, #174) ---


def _usage_regel(prompt: int, completion: int) -> str:
    """De afsluitende usage-chunk (choices leeg, usage gevuld) bij include_usage."""
    return "data: " + json.dumps(
        {
            "id": "cmpl-1",
            "object": "chat.completion.chunk",
            "choices": [],
            "usage": {"prompt_tokens": prompt, "completion_tokens": completion},
        }
    )


def test_usage_chunk_wordt_usage_event_voor_done():
    lines = [
        _chunk({"content": "antwoord"}),
        _chunk({}, finish_reason="stop"),
        _usage_regel(120, 45),
        "data: [DONE]",
    ]
    with patch("requests.post", return_value=FakeResp(lines)) as post:
        result = _collect(_adapter())
    assert result == [
        events.TextDelta("antwoord"),
        events.Usage(prompt_tokens=120, completion_tokens=45),
        events.Done(),
    ]
    # de adapter vraagt de usage expliciet aan
    assert post.call_args.kwargs["json"]["stream_options"] == {"include_usage": True}


def test_usage_in_tool_ronde_wordt_ook_doorgegeven():
    lines = [
        _tool_delta(0, call_id="call_1", name="bereken_verzet", arguments="{}"),
        _chunk({}, finish_reason="tool_calls"),
        _usage_regel(80, 12),
        "data: [DONE]",
    ]
    with patch("requests.post", return_value=FakeResp(lines)):
        result = _collect(_adapter())
    assert result == [
        events.ToolCall("call_1", "bereken_verzet", "{}"),
        events.Usage(prompt_tokens=80, completion_tokens=12),
    ]


def test_zonder_usage_chunk_geen_usage_event():
    with patch("requests.post", return_value=FakeResp([_chunk({}, "stop"), "data: [DONE]"])):
        result = _collect(_adapter())
    assert result == [events.Done()]


def test_turn_loop_foutpad_via_error_event_endigt_in_turn_error():
    with patch("requests.post", return_value=FakeResp([], status=500, text="server error")):
        with pytest.raises(turn_loop.TurnError, match="500"):
            turn_loop.run_turn(
                _adapter(),
                system="s",
                turns=[events.UserTurn("vraag")],
                tools=[TOOL],
                execute_tool=lambda call: "{}",
                max_iterations=5,
            )


# --- end-to-end: FLOW=v2 door de app met de echte adapter (offline stream) ---


def _poll(client, job_id: str, timeout: float = 10.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        body = client.get(f"/chat/status/{job_id}").json()
        if body["status"] in ("done", "error"):
            return body
        time.sleep(0.01)
    raise AssertionError(f"job {job_id} werd niet done binnen {timeout}s")


def _v2_app(tmp_path, monkeypatch):
    """App met FLOW=v2 en een API-key: zonder v2_chat_fn bouwt create_app de
    echte Mistral-adapter uit de (gemonkeypatchte) config."""
    from web import config
    from web.main import create_app

    monkeypatch.setattr(config, "FLOW", "v2")
    monkeypatch.setattr(config, "MISTRAL_API_KEY", "test-key")
    return create_app(db_path=str(tmp_path / "test.db")), config


def _post_vraag(client, message: str = "Hoe zit het met de verzekering?") -> dict:
    resp = client.post("/chat", json={"message": message, "client_id": "c"})
    assert resp.status_code == 202
    return _poll(client, resp.json()["job_id"])


def test_app_v2_flow_streamt_tekst_van_mistral_adapter(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    app, config = _v2_app(tmp_path, monkeypatch)
    lines = [
        _chunk({"content": "Echt "}),
        _chunk({"content": "antwoord uit de stream."}),
        _chunk({}, finish_reason="stop"),
        "data: [DONE]",
    ]
    with patch("requests.post", return_value=FakeResp(lines)) as post, TestClient(app) as client:
        body = _post_vraag(client)
    assert body["status"] == "done"
    assert body["route"] == "agent"
    assert body["answer"] == "Echt antwoord uit de stream."
    # de adapter stuurde model + reasoning uit de omgevingsconfiguratie mee
    sent = post.call_args.kwargs["json"]
    assert sent["model"] == config.LLM_MODEL
    assert sent["reasoning_effort"] == config.LLM_REASONING


def test_app_v2_flow_tool_call_bereikt_turn_loop_en_keer_terug(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    app, _config = _v2_app(tmp_path, monkeypatch)
    args = json.dumps({
        "birth_year": 2015, "gender": "jongens", "chainring": 50,
        "smallest_sprocket": 11, "largest_sprocket": 28,
        "tire_width_mm": 28, "rim_diameter_mm": 622,
    })
    tool_lines = [
        _tool_delta(0, call_id="call_1", name="bereken_verzet", arguments=args[:20]),
        _tool_delta(0, arguments=args[20:]),
        _chunk({}, finish_reason="tool_calls"),
        "data: [DONE]",
    ]
    text_lines = [_chunk({"content": "Je verzet is doorgerekend."}), _chunk({}, "stop"), "data: [DONE]"]
    with patch("requests.post", side_effect=[FakeResp(tool_lines), FakeResp(text_lines)]) as post:
        with TestClient(app) as client:
            body = _post_vraag(client)
    assert body["status"] == "done"
    assert body["answer"] == "Je verzet is doorgerekend."
    # twee chat-calls: tool-ronde + tekst-ronde; het toolresultaat ging terug het gesprek in
    assert post.call_count == 2
    messages = post.call_args_list[1].kwargs["json"]["messages"]
    assert messages[-1]["role"] == "tool"
    assert messages[-1]["tool_call_id"] == "call_1"
    # de app voerde bereken_verzet echt uit; het resultaat ging terug het gesprek in
    assert "discipline" in messages[-1]["content"]


def test_app_v2_flow_stream_fout_eindigt_in_nette_foutmelding(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    app, _config = _v2_app(tmp_path, monkeypatch)
    with patch("requests.post", return_value=FakeResp([], status=500, text="server error")):
        with TestClient(app) as client:
            body = _post_vraag(client)
    assert body["status"] == "error"
    assert "Er ging iets mis" in body["error"]
    assert "500" in body["error"]
