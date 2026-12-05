# LLM reference

> [!WARNING]
> Deze pagina is door AI gegenereerd en nog niet door een mens gereviewd.

Exacte details van het `app/llm/`-package: de provider-neutrale event-interface en de adapters (fake + Mistral Chat Completions). Zie ook de [componentkaart](../explanation/componentkaart.md), [ADR-0011](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md) en [GLOSSARY.md](../../GLOSSARY.md).

## Doel

Het `llm`-package is de LLM-aansluiting uit de componentkaart: één provider-neutrale seam (`chat(system, turns, tools) -> Iterator[Event]`) met per provider een adapter. De tool-loop draait in de app (`chat/turn_loop.py`), niet in de adapter — zo is de provider verwisselbaar (Mistral nu, Anthropic in fase 2) zonder de orkestratie aan te passen.

## Publieke interface

### `llm.events`

| Type | Velden | Betekenis |
| --- | --- | --- |
| `ToolCall` | `call_id`, `name`, `arguments` (JSON-string) | Eén tool-aanroep van het model |
| `TextDelta` | `text` | Een stukje antwoordtekst |
| `Done` | `answer` (leeg = geaccumuleerde deltas zijn het antwoord) | De stream is voltooid; beëindigt de beurt |
| `Error` | `message` | De stream is gefaald (netwerk, provider-fout, gestrande stream) |
| `Usage` | `prompt_tokens`, `completion_tokens` | Tokenverbruik van één chat-call (v2-7 #174); als event ge-yield vóór `Done`, gesommeerd door de turn-loop; geen fase-wissel |
| `Event` | type-alias | `TextDelta \| ToolCall \| Done \| Error \| Usage` |
| `UserTurn` / `AssistantTurn` / `ToolResultTurn` / `Turn` | — | De provider-neutrale gesprekshistorie |
| `ToolSpec` | `name`, `description`, `parameters` (JSON-schema) | Provider-neutrale tool-definitie |
| `ChatFn` | type-alias | `Callable[[str, Sequence[Turn], Sequence[ToolSpec]], Iterator[Event]]` |
| `parse_tool_arguments` | `(arguments) -> dict` | Gedeelde JSON-parse van tool-argumenten; `ValueError` bij ongeldige invoer |

Contract met de turn-loop: een tekst-ronde eindigt met `Done`; een tool-call-ronde eindigt ZONDER `Done` (de loop voert de tools uit en roept `chat()` opnieuw aan). Elke stream-fout komt als `Error`-event binnen.

### `llm.fake`

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `scripted_chat` | `(script) -> ChatFn` | Testdubbel: per `chat()`-call één ronde events (lijst of callable); na de laatste ronde een `Error`-event |
| `demo_adapter` | `() -> ChatFn` | Vaste, duidelijk gemarkeerde nep-antwoorden voor de demo zonder echte provider (stub-mode, `FLOW=v2`) |

### `llm.mistral`

| Functie | Signatuur | Betekenis |
| --- | --- | --- |
| `chat_completions_adapter` | `(*, api_key, base_url, model, reasoning, timeout=180) -> ChatFn` | Adapter over plain Chat Completions met streaming (#170); geen Agents/Conversations-platform |

## Hoe het werkt

1. **Request** — de adapter POST-t naar `/v1/chat/completions` met `stream: true`, `model` + `reasoning_effort` uit de omgevingsconfiguratie (`LLM_MODEL`/`LLM_REASONING`) en optioneel de tooldefinities. Sinds v2-7 (#174) met `stream_options: {"include_usage": true}`, zodat de afsluitende usage-chunk het tokenverbruik noemt.
2. **Event-mapping** — SSE-chunks worden vertaald naar de eigen events: content-deltas → `TextDelta`, tool-call-deltas (per index samengevoegd) → `ToolCall`, de usage-chunk → `Usage`, `[DONE]`/`finish_reason` → `Done`. Elke fout (HTTP-status, netwerk, afgebroken stream, error-chunk, stream zonder afsluit-event) wordt een `Error`-event — de turn-loop maakt er een nette foutmelding van.
3. **Geen provider-types** — deze module bevat alleen provider-neutrale data; Mistral-types blijven in de adapter.

## Configuratie

| Env-var | Default | Betekenis |
| --- | --- | --- |
| `LLM_MODEL` | (zie `web/config.py`) | Model voor de Chat Completions-call |
| `LLM_REASONING` | (zie `web/config.py`) | Reasoning-effort voor de Chat Completions-call |
| `MISTRAL_API_KEY` | — | Zonder key draait de fake demo-adapter (stub-mode) |

## Tests

| Bestand | Dekt |
| --- | --- |
| `app/tests/test_llm_mistral.py` | event-mapping (tekst, tool-calls, `Usage`), request-body, foutpaden als `Error`, turn-loop-integratie en de end-to-end v2-flow met gemonkeypte SSE-streams — offline |
| `app/tests/test_turn_loop.py` | de consumerzijde van de seam: events, tool-loop, `Usage`-som, timings |

```bash
.venv\Scripts\python -m pytest app/tests/test_llm_mistral.py -q
```

## Zie ook

- [Componentkaart — `app/llm/`](../explanation/componentkaart.md)
- [Chat reference — turn-loop en conversation-store](chat.md)
- [Feedback reference — performance-meting per beurt](feedback.md)
- [ADR-0011 — v2, app-zijdse orkestratie](../adr/0011-v2-een-agent-app-zijdse-orkestratie.md)
