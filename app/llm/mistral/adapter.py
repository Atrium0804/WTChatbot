"""Mistral-adapter voor de provider-neutrale event-interface (ADR-0011, #170).

Plain Chat Completions met streaming (POST /v1/chat/completions, `stream: true`) —
geen Agents/Conversations-platform. De adapter vertaalt de SSE-chunks naar de
eigen events (`TextDelta`/`ToolCall`/`Done`/`Error`); de tool-loop draait in de
app (`chat/turn_loop.py`), niet hier.

Contract met de turn-loop: een tool-call-ronde eindigt ZONDER `Done`-event (de
loop voert de tools uit en roept `chat()` opnieuw aan); een tekst-ronde eindigt
met `Done`. Elke stream-fout (HTTP, netwerk, afgebroken stream, error-chunk)
komt als `Error`-event binnen, zodat de turn-loop er een nette foutmelding van
maakt.
"""

import json
import logging
from collections.abc import Iterator, Sequence

import requests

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
    UserTurn,
)

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 180  # read-timeout; connect-timeout staat vast op 10s (zie v1)
CONNECT_TIMEOUT = 10


def _error(message: str) -> Error:
    """Log de fout op de LLM-grens en geef het Error-event terug (CODING_PRINCIPLES:
    log op grenzen, niet in elke functie; geen secrets)."""
    logger.warning("mistral chat-completions: %s", message)
    return Error(message)


def _messages(system: str, turns: Sequence[Turn]) -> list[dict]:
    """Zet de provider-neutrale turns om in Chat Completions-messages."""
    messages: list[dict] = [{"role": "system", "content": system}]
    for turn in turns:
        if isinstance(turn, UserTurn):
            messages.append({"role": "user", "content": turn.content})
        elif isinstance(turn, AssistantTurn):
            msg: dict = {"role": "assistant", "content": turn.content or None}
            if turn.tool_calls:
                msg["tool_calls"] = [
                    {
                        "id": call.call_id,
                        "type": "function",
                        "function": {"name": call.name, "arguments": call.arguments},
                    }
                    for call in turn.tool_calls
                ]
            messages.append(msg)
        elif isinstance(turn, ToolResultTurn):
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": turn.call_id,
                    "name": turn.name,
                    "content": turn.content,
                }
            )
    return messages


def _tool_defs(tools: Sequence[ToolSpec]) -> list[dict]:
    """Zet de provider-neutrale ToolSpecs om in function-tooldefinities."""
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            },
        }
        for tool in tools
    ]


def _stream(
    *,
    api_key: str,
    base_url: str,
    model: str,
    reasoning: str,
    timeout: int,
    system: str,
    turns: Sequence[Turn],
    tools: Sequence[ToolSpec],
) -> Iterator[Event]:
    """Eén streaming chat-completions-call; yield de eigen events."""
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body: dict = {
        "model": model,
        "messages": _messages(system, turns),
        "stream": True,
        "reasoning_effort": reasoning,
        # v2-7 (#174): vraag het tokenverbruik mee als afsluitende usage-chunk
        "stream_options": {"include_usage": True},
    }
    if tools:
        body["tools"] = _tool_defs(tools)
    try:
        resp = requests.post(
            base_url, headers=headers, json=body, timeout=(CONNECT_TIMEOUT, timeout), stream=True
        )
    except requests.Timeout:
        yield _error(f"Mistral API timeout na {timeout}s — probeer het opnieuw")
        return
    except requests.RequestException as exc:
        yield _error(f"Mistral API niet bereikbaar: {exc}")
        return
    try:
        resp.raise_for_status()
    except requests.HTTPError:
        yield _error(f"Mistral API error {resp.status_code}: {resp.text[:200]}")
        return

    # tool_calls streamen als deltas per index; id/naam komen maar één keer mee
    calls: dict[int, dict] = {}
    saw_done = False
    saw_finish = False
    usage: Usage | None = None
    try:
        # #175: lees bytes per regel en decodeer elke complete regel als UTF-8 —
        # iter_lines(decode_unicode=True) decodeert per netwerk-chunk, waardoor een
        # multibyte teken dat over een chunk-grens split U+FFFD wordt
        for raw in resp.iter_lines(decode_unicode=False):
            line = raw.decode("utf-8") if isinstance(raw, bytes) else raw
            if not line or not line.startswith("data:"):
                continue
            data = line[len("data:"):].strip()
            if data == "[DONE]":
                saw_done = True
                break
            try:
                chunk = json.loads(data)
            except json.JSONDecodeError:
                continue
            error = chunk.get("error")
            if isinstance(error, dict) and error.get("message"):
                yield _error(f"Mistral stream error: {error['message']}")
                return
            usage_data = chunk.get("usage")
            if isinstance(usage_data, dict) and usage_data.get("prompt_tokens") is not None:
                usage = Usage(
                    prompt_tokens=int(usage_data["prompt_tokens"]),
                    completion_tokens=int(usage_data.get("completion_tokens") or 0),
                )
            for choice in chunk.get("choices") or []:
                delta = choice.get("delta") or {}
                content = delta.get("content")
                if isinstance(content, str) and content:
                    yield TextDelta(content)
                elif isinstance(content, list):
                    # #175: Mistral streamt content soms als lijst parts — het
                    # EERSTE chunk is dan bv. [thinking, text]; alleen de
                    # text-delen overnemen, anders gaat het begin van het
                    # antwoord verloren (alleen str-content werd geaccepteerd)
                    text = "".join(
                        part.get("text", "")
                        for part in content
                        if isinstance(part, dict) and part.get("type") == "text"
                    )
                    if text:
                        yield TextDelta(text)
                for tc in delta.get("tool_calls") or []:
                    index = tc.get("index", 0)
                    call = calls.setdefault(index, {"id": "", "name": "", "args": []})
                    if tc.get("id"):
                        call["id"] = str(tc["id"])
                    function = tc.get("function") or {}
                    if function.get("name"):
                        call["name"] = str(function["name"])
                    if function.get("arguments"):
                        call["args"].append(str(function["arguments"]))
                if choice.get("finish_reason"):
                    saw_finish = True
    except requests.RequestException as exc:
        yield _error(f"Mistral stream afgebroken: {exc}")
        return

    if calls:
        # tool-call-ronde: géén Done — de turn-loop voert de calls uit en gaat verder
        for index in sorted(calls):
            call = calls[index]
            yield ToolCall(
                call_id=call["id"], name=call["name"], arguments="".join(call["args"])
            )
        if usage is not None:
            yield usage
        return
    if saw_done or saw_finish:
        if usage is not None:
            yield usage
        yield Done()
    else:
        yield _error("de stream eindigde onverwacht zonder afsluit-event")


def chat_completions_adapter(
    *,
    api_key: str,
    base_url: str,
    model: str,
    reasoning: str,
    timeout: int = DEFAULT_TIMEOUT,
) -> ChatFn:
    """Maak de Mistral-adapter: een `chat(system, turns, tools) -> Iterator[Event]`
    over plain Chat Completions met streaming (#170)."""

    def chat(system: str, turns: Sequence[Turn], tools: Sequence[ToolSpec]) -> Iterator[Event]:
        yield from _stream(
            api_key=api_key,
            base_url=base_url,
            model=model,
            reasoning=reasoning,
            timeout=timeout,
            system=system,
            turns=turns,
            tools=tools,
        )

    return chat
