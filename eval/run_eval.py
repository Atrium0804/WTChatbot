"""Eval-runner: launch-gate van de MVP.

Leest eval/evalset.yaml, stelt per vraag een nieuwe conversation met de
bijbehorende agent via de Mistral Conversations API (zelfde agent-instructies
als productie, offline — niet tegen de draaiende bot) en checkt:

- bron: een "Bron:"-regel in het antwoord matcht (na normalisatie) de `bron`
  of één van de alternatieven ("a | b")
- kernfeiten: elk token van elk item van `verwacht_antwoord` (gescheiden
  door ";") staat los in het antwoord (getallen en korte woorden heel,
  langere woorden als woordbegin; getallen/tijden genormaliseerd)
- `niet_in_antwoord` (optioneel, ";"-gescheiden): geen van die woorden mag
  in het antwoord staan (zelfde tokenmatching als de kernfeiten)
- `via: router` (optioneel): de vraag gaat naar de router-agent
  (MISTRAL_AGENT_ID) in plaats van de categorie-agent, dus end-to-end met
  handoff; de vraag telt mee in de score van zijn categorie
- `verwacht_route` (optioneel, #92): assert de productie-route van de app —
  `bypass` (deterministische lookup, 0 LLM-calls), `direct-<domein>`
  (direct-to-expert via de light intake) of `router`; mismatch = FAIL
- `verwacht_tool_aanroep` (optioneel, #152): `true`/`false` — de agent moet in
  de laatste beurt wel/niet een function call (bereken_verzet) doen
  (de runner voert die uit zoals de app); mismatch = FAIL
- `beurten` (optioneel): eerdere gebruikersberichten in dezelfde
  conversatie, vóór `vraag`; alleen het antwoord op `vraag` wordt gecheckt
- `verwachte_agent` (optioneel): naam van de agent die het antwoord op
  `vraag` moet geven (bv. knwu-agent); vangt een sticky handoff
- verheldering: geen bron-check; de kernfeiten (bv. geboortejaar, geslacht)
  moeten in de wedervraag van de bot staan

Elk bericht krijgt dezelfde contextregels als in productie (taalniveau per
bericht, datum bij de eerste beurt, categorie bij een geboortejaar;
app/web/context.py). Als datum geldt de `peildatum` uit evalset.yaml, niet de
rundatum. Het taalniveau komt uit het optionele veld `taalniveau`
per evalset-entry (default B1, de productiestandaard sinds #52). Per beurt
legt last_run.json vast welke agent antwoordde (`trace`).

Gate: globaal >= 90% en per categorie >= 90% correct met correcte bron;
type `websearch` is een harde 100%-gate (bij `--flow v2` uitgesloten, zie boven).
Resultaat naar eval/last_run.json (de laatste run) én eval/last_run_<flow>.json
(per-flow archief, #175 — zo blijven v1- en v2-runs naast elkaar staan);
exit-code 0 bij halen van de gate, anders 1.

Draai handmatig door de beheerder na elke library-update — NOOIT in CI
(geen live API-calls in CI). Zie docs/reference/eval-set.md.

Met `--selectie <naam>` draait de runner alleen de vragen van die benoemde
selectie uit evalset.yaml (bv. `--selectie snel`: 5 vragen met een stabiele
doorlooptijd van circa 1-2 min, voor een snelle v1/v2-vergelijking, #175) in
plaats van de hele set; in last_run.json staat dan `"selectie": "<naam>"` in de
summary. De gate (>= 90%) is alleen betekenisvol op de volledige set.

Met `--flow v1|v2` (#175) kies je welke flow gescoord wordt: `v1` (default) is
de huidige Mistral Conversations-API met agents; `v2` spiegelt de app-zijde
v2-flow (dezelfde deterministische pre-check, anders de turn-loop met de
Mistral Chat Completions-adapter en de corpus-tools, ADR-0011). Bij `v2`
worden `websearch`-cases uitgesloten mét toelichting (fase 1 van v2 heeft geen
websearch-tool), zodat de vergelijking met v1 eerlijk blijft. In last_run.json
staat de run onder `"flow": "<v1|v2>"`, naast `"selectie"` en
`"uitgesloten_voor_v2"` — v1- en v2-runs zijn zo naast elkaar te vergelijken.

Environment (uit .env in de repo-root; de file wint van shellvariabelen):
- MISTRAL_API_KEY               (verplicht)
- MISTRAL_AGENT_ID_KNWU / MISTRAL_AGENT_ID_REGIO / MISTRAL_AGENT_ID_CLUB
  (agent per categorie; fallback: MISTRAL_AGENT_ID)
- MISTRAL_AGENT_ID_VERZET       (verzet-agent voor route direct-verzet, #152)
- MISTRAL_CHAT_COMPLETIONS_URL (optioneel; default EU-endpoint
  https://api.eu.mistral.ai/v1/chat/completions — AVG). MISTRAL_CONVERSATIONS_URL
  (v1-agents) default US-endpoint: de EU-endpoint heeft geen /v1/conversations

Afhankelijkheden: pip install requests pyyaml python-dotenv
"""

import argparse
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import requests
import yaml
from dotenv import load_dotenv

EVAL_DIR = Path(__file__).parent
ENV_PATH = EVAL_DIR.parent / ".env"
sys.path.insert(0, str(EVAL_DIR.parent / "app"))

from web import context  # noqa: E402  (app-module: dezelfde contextregels als de proxy)
from web import function_calls  # noqa: E402  (#152: function-call-lus van de verzet-agent, zoals de app)
from web import intake  # noqa: E402  (#91: light intake, zelfde route-beslissing als de app)
from domain import knwu_categories  # noqa: E402
from domain import lookups  # noqa: E402  (#91: deterministische bypass, zelfde templates als de app)
from web import mistral_client  # noqa: E402
from domain import verzet_advies  # noqa: E402  (#152: rekenmodule; tests controleren de verwachte getallen)
from chat import agent as chat_agent  # noqa: E402  (#175 v2: sturende systeemprompt)
from chat import tools as chat_tools  # noqa: E402  (#175 v2: corpus-tools + bereken_verzet)
from chat import turn_loop  # noqa: E402  (#175 v2: app-zijde turn-loop)
from knowledge import index as knowledge_index  # noqa: E402  (#175 v2: FTS5-index)
from llm import events as llm_events  # noqa: E402  (#175 v2: provider-neutrale events)

# Mistral API-endpoints, zoals in app/web/config.py: chat completions (intake +
# v2-adapter) gepind op de EU-endpoint (AVG); de v1 Conversations/agents-API
# bestaat alleen op de US-endpoint (op api.eu.mistral.ai is /v1/conversations
# een 404 — geverifieerd 2026-12-04).
API_URL = os.environ.get("MISTRAL_CONVERSATIONS_URL", "https://api.mistral.ai/v1/conversations")
CHAT_COMPLETIONS_URL = os.environ.get(
    "MISTRAL_CHAT_COMPLETIONS_URL", "https://api.eu.mistral.ai/v1/chat/completions"
)
INTAKE_MODEL = os.environ.get("MISTRAL_INTAKE_MODEL", "mistral-small-latest")
INTAKE_CONFIDENCE_THRESHOLD = float(os.environ.get("INTAKE_CONFIDENCE_THRESHOLD", "0.8"))
GATE_PCT = 90.0
HARD_GATE_TYPES = {"websearch"}
AGENT_ENV_PREFIX = "MISTRAL_AGENT_ID"


def normalize(text: str) -> str:
    """Lowercase, decimale punt/tijd-dubbelepunt -> komma, alleen [a-z0-9,] over.

    Zo matchen "085-070 19 00" en "+31 (0)85 070 1900" beide als "0850701900",
    "artikel 20.1.007" als "artikel20,1,007" en "11:05"/"11.05" als "11,05".
    """
    lowered = text.lower().replace(".", ",").replace(":", ",")
    return re.sub(r"[^a-z0-9,]", "", lowered)


def _load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_evalset(path: Path) -> list[dict]:
    return _load_yaml(path)["evalset"]


def load_selecties(path: Path) -> dict[str, list[str]]:
    """Benoemde selecties uit evalset.yaml: naam -> lijst entry-ids (#175)."""
    selecties = _load_yaml(path).get("selecties") or {}
    return {naam: list(ids) for naam, ids in selecties.items()}


def select_entries(entries: list[dict], selecties: dict[str, list[str]], naam: str) -> list[dict]:
    """Filter de evalset op een benoemde selectie, in evalset-volgorde.

    Een onbekende naam of een id dat niet in de evalset staat is een
    configuratiefout (RuntimeError) — geen stille lege run.
    """
    if naam not in selecties:
        raise RuntimeError(
            f"Onbekende selectie '{naam}': kies één van "
            f"{sorted(selecties) if selecties else 'geen selecties gedefinieerd in evalset.yaml'}"
        )
    ids = selecties[naam]
    bekend = {e["id"] for e in entries}
    onbekend = [i for i in ids if i not in bekend]
    if onbekend:
        raise RuntimeError(
            f"Selectie '{naam}' bevat id(s) die niet in de evalset staan: {onbekend}"
        )
    gekozen = set(ids)
    return [e for e in entries if e["id"] in gekozen]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """CLI van de runner. Strikt parsen: een tikfout in een flag (bv.
    --selectiee) moet hard falen, niet stilletjes de hele set draaien.
    Tests die main() aanroepen patchen sys.argv."""
    parser = argparse.ArgumentParser(
        description="Eval-runner (handmatig, nooit in CI). Zie docs/reference/eval-set.md."
    )
    parser.add_argument(
        "--selectie",
        metavar="NAAM",
        help="draai alleen de vragen van de benoemde selectie in evalset.yaml "
        "(bv. 'snel': 5 vragen met circa 1-2 min doorlooptijd voor een snelle "
        "vergelijking, #175) in plaats van de hele set",
    )
    parser.add_argument(
        "--flow",
        choices=["v1", "v2"],
        default="v1",
        help="welke flow scoren (#175): v1 = Mistral Conversations-agents (default), "
        "v2 = app-zijde turn-loop (ADR-0011); bij v2 worden websearch-cases "
        "uitgesloten met toelichting",
    )
    return parser.parse_args(argv)


WEBSEARCH_V2_REDEN = (
    "websearch is in fase 1 van v2 niet beschikbaar (geen websearch-tool; de agent "
    "legt uit en verwijst, ADR-0011/#167) — uitgesloten zodat de v1/v2-vergelijking "
    "eerlijk blijft"
)


def split_websearch_v2(entries: list[dict]) -> tuple[list[dict], list[dict]]:
    """#175: splits websearch-cases af voor een v2-run, mét toelichting per case.

    Geeft (overgebleven entries, uitgesloten [{id, type, reden}]).
    """
    over: list[dict] = []
    skipped: list[dict] = []
    for e in entries:
        if e["type"] in HARD_GATE_TYPES:
            skipped.append({"id": e["id"], "type": e["type"], "reden": WEBSEARCH_V2_REDEN})
        else:
            over.append(e)
    return over, skipped


def build_v2_chat_fn() -> llm_events.ChatFn:
    """De provider-adapter voor een v2-eval-run, zoals de app ze bouwt
    (web/main.py): Mistral Chat Completions met model/reasoning/timeout uit de
    omgevingsconfiguratie. Lazy import: main() laadt .env eerst (override=True),
    pas daarna mag web.config de env lezen."""
    from llm.mistral import adapter as llm_mistral  # noqa: E402
    from web import config  # noqa: E402

    return llm_mistral.chat_completions_adapter(
        api_key=config.MISTRAL_API_KEY,
        base_url=config.MISTRAL_CHAT_COMPLETIONS_URL,
        model=config.LLM_MODEL,
        reasoning=config.LLM_REASONING,
        timeout=config.LLM_TIMEOUT,
    )


@dataclass(frozen=True)
class V2Setup:
    """Alles wat een v2-eval-run nodig heeft, gespiegeld aan de app-startup
    bij FLOW=v2 (web/main.py): provider-adapter, FTS5-index en iteratieplafond."""

    chat_fn: llm_events.ChatFn
    knowledge_db: str
    max_iterations: int


def _precheck_antwoord(
    decision: lookups.ReadyForBypass | lookups.NeedsInputForBypass, taalniveau: str
) -> tuple[str, str, str]:
    """De 0-call pre-check van de v2-flow (web/main.py): (route, route_reden, antwoord)."""
    if isinstance(decision, lookups.ReadyForBypass):
        return "bypass", "regex_lookup", lookups.render_answer(decision, taalniveau)
    return "aanvulling", "lookup_needs_input", lookups.render_clarification(decision)


def run_entry_v2(entry: dict, v2: V2Setup, *, today: date, rules: dict) -> dict:
    """Speel één eval-entry af via de v2-flow, gespiegeld aan app/web/main.py:
    per bericht de deterministische pre-check (`bypass`/`aanvulling`, 0 LLM-calls),
    anders de turn-loop (`chat/turn_loop.run_turn`) met de provider-adapter en de
    corpus-tools over de FTS5-index. Net als de app telt élke beurt mee in de
    history; alleen het antwoord op `vraag` wordt gecheckt.

    Geeft {"antwoord", "trace" (per beurt), "error", "route", "route_reden",
    "llm_calls", "first_output_ms"} — route/llm_calls/first_output_ms gaan over
    de laatste (gecheckte) beurt."""
    taalniveau = entry.get("taalniveau", "B1")
    # net als in de app (#175): taalniveau én datum (hier de peildatum) in de
    # system prompt — de datumregel is nodig voor date-afhankelijke antwoorden
    system = (
        f"{chat_agent.system_prompt()}\n\n{context.language_line(taalniveau)}"
        f"\n\n{context.date_line(today)}"
    )
    tools = chat_tools.tool_specs()

    def execute_tool(call: llm_events.ToolCall) -> str:
        return chat_tools.execute_tool(
            call, db_path=v2.knowledge_db, year=today.year, rules=rules
        )

    state: lookups.LookupState = lookups.NoLookupState()
    history: list[llm_events.Turn] = []
    trace: list[dict] = []
    route, route_reden = "", ""
    llm_calls = 0
    first_output_ms: float | None = None
    antwoord = ""
    messages = [*entry.get("beurten", []), entry["vraag"]]
    for number, message in enumerate(messages):
        offer = lookups.accepted_verzet_offer(message, state)
        decision = lookups.recognize_turn(
            message, state, today, rules, is_first_turn=number == 0
        )
        state = decision.next_state
        beurt_t0 = time.monotonic()
        calls: list[str] = []
        if isinstance(decision, (lookups.ReadyForBypass, lookups.NeedsInputForBypass)):
            route, route_reden, antwoord = _precheck_antwoord(decision, taalniveau)
            llm_calls = 0
            first_output_ms = round((time.monotonic() - beurt_t0) * 1000, 1)
        else:
            route, route_reden = "agent", "v2_turn_loop"
            # #175: dezelfde bericht-contextregels als in v1 (en in de app bij
            # FLOW=v2): categorie bij geboortejaar, geslacht, oude aanduidingen
            context_lines = context.message_context_lines(message, today, rules)
            if offer:
                context_lines.extend(lookups.verzet_offer_context(offer))
            user_message = context.add_context(message, context_lines)
            try:
                result = turn_loop.run_turn(
                    chat_fn=v2.chat_fn,
                    system=system,
                    turns=[*history, llm_events.UserTurn(user_message)],
                    tools=tools,
                    execute_tool=execute_tool,
                    max_iterations=v2.max_iterations,
                )
            except turn_loop.TurnError as exc:
                return {
                    "antwoord": "", "trace": trace, "error": str(exc), "route": route,
                    "route_reden": route_reden, "llm_calls": 0, "first_output_ms": None,
                }
            antwoord = result.answer
            calls = [t.call.name for t in result.tool_calls]
            llm_calls = result.iterations
            first_output_ms = result.first_output_ms
        trace.append({
            "vraag": message,
            "route": route,
            "function_calls": calls,
            "duur_ms": round((time.monotonic() - beurt_t0) * 1000, 1),
        })
        history.append(llm_events.UserTurn(message))
        history.append(llm_events.AssistantTurn(antwoord))
    return {
        "antwoord": antwoord, "trace": trace, "error": "", "route": route,
        "route_reden": route_reden, "llm_calls": llm_calls, "first_output_ms": first_output_ms,
    }


def load_peildatum(path: Path) -> date:
    """De `peildatum` van de evalset: de datum waarop de verwachte antwoorden
    kloppen. Live runner en offline tests rekenen er allebei mee."""
    value = _load_yaml(path).get("peildatum")
    if not isinstance(value, date):
        raise ValueError(f"{path.name}: 'peildatum' ontbreekt of is geen datum (JJJJ-MM-DD): {value!r}")
    return value


def agent_id_for(entry: dict) -> str:
    """Agent-id per evalvraag: `via: router` -> de router (end-to-end met
    handoff), anders de agent van de categorie (fallback: de router)."""
    categorie = entry["categorie"]
    if entry.get("via") == "router":
        key = os.environ.get("MISTRAL_AGENT_ID")
        if not key:
            raise RuntimeError(f"Geen router-id voor '{entry.get('id', categorie)}': zet MISTRAL_AGENT_ID")
        return key
    key = os.environ.get(f"MISTRAL_AGENT_ID_{categorie.upper()}") or os.environ.get(
        "MISTRAL_AGENT_ID"
    )
    if not key:
        raise RuntimeError(
            f"Geen agent-id voor categorie '{categorie}': zet "
            f"MISTRAL_AGENT_ID_{categorie.upper()} of MISTRAL_AGENT_ID"
        )
    return key


def expert_agent_ids_from_env() -> dict[str, str]:
    """Domein -> expert-agent-id uit de env (zelfde vars als de app, #88)."""
    return {
        domein: os.environ.get(f"MISTRAL_AGENT_ID_{domein.upper()}", "")
        for domein in ("knwu", "regio", "club", "archief", "verzet")
    }


def classify_with_reason(message: str, api_key: str) -> tuple[dict, str, float]:
    """Light intake zoals de app; geef (intake-resultaat, fallback-reden, duur in ms)."""
    fallback_reason = ""

    def on_fallback(reason: str) -> None:
        nonlocal fallback_reason
        fallback_reason = reason

    t0 = time.monotonic()
    intake_result = intake.classify_message(
        api_key=api_key,
        base_url=CHAT_COMPLETIONS_URL,
        model=INTAKE_MODEL,
        message=message,
        timeout=30,
        on_fallback=on_fallback,
    )
    return intake_result, fallback_reason, round((time.monotonic() - t0) * 1000, 1)


def replay_beurt(
    message: str,
    state: lookups.LookupState,
    api_key: str,
    today: date,
    rules: dict,
    *,
    is_first_turn: bool,
) -> lookups.LookupState:
    """Volgende lookup-toestand na een eerdere beurt, zoals de app die vastlegt:
    een herkende onvolledige vraag krijgt de intake-aanvulling uit de job."""
    decision = lookups.recognize_turn(message, state, today, rules, is_first_turn=is_first_turn)
    if not isinstance(decision, lookups.NeedsInputForBypass):
        return decision.next_state
    intake_result, _, _ = classify_with_reason(message, api_key)
    return lookups.complete_with_intake(decision, intake_result, today, rules).next_state


def plan_entry(entry: dict, api_key: str, today: date, rules: dict) -> dict:
    """Spiegel de productie-route van de app per evalvraag (#91/#92/#136).

    Zelfde volgorde als app/web/main.py: `beurten` en `vraag` gaan in volgorde
    door lookups.recognize_turn (de lookup-toestand loopt mee, geen tekst
    plakken). Een ReadyForBypass-beslissing is een deterministische bypass (0
    LLM-calls, geen conversation); anders `via: router` (vaste router-route om
    end-to-end handoff te testen), anders de light intake (1 kleine call) met
    decide_route -> intake-ondersteunde bypass, direct-<domein> of router.
    `route_reden` gebruikt de trace-redenen van de app.
    """
    state: lookups.LookupState = lookups.NoLookupState()
    previous_turns = entry.get("beurten", [])
    for number, message in enumerate(previous_turns):
        state = replay_beurt(message, state, api_key, today, rules, is_first_turn=number == 0)
    decision = lookups.recognize_turn(
        entry["vraag"], state, today, rules, is_first_turn=not previous_turns
    )
    if isinstance(decision, lookups.ReadyForBypass):
        return {
            "route": "bypass", "route_reden": "regex_lookup", "agent_id": None,
            "lookup": decision, "intake_ms": 0.0, "offer": None,
        }
    expert_agent_ids = {k: v for k, v in expert_agent_ids_from_env().items() if v}
    # #150: verzetaanbod aangenomen of vraag om verzetadvies -> verzet-agent zonder intake, zoals de app
    offer = lookups.accepted_verzet_offer(entry["vraag"], state)
    early = intake.route_before_intake(
        message=entry["vraag"], decision=decision, offer=offer, expert_agent_ids=expert_agent_ids
    )
    if early is not None:
        route, reden = early
        return {
            "route": f"direct-{route.domein}",
            "route_reden": reden,
            "agent_id": route.agent_id,
            "lookup": None,
            "intake_ms": 0.0,
            "offer": offer,
        }
    if entry.get("via") == "router":
        return {
            "route": "router",
            "route_reden": "via_router",
            "agent_id": os.environ.get("MISTRAL_AGENT_ID"),
            "lookup": None,
            "intake_ms": 0.0,
            "offer": None,
        }
    intake_result, fallback_reason, intake_ms = classify_with_reason(entry["vraag"], api_key)
    route = intake.decide_route(
        decision=decision,
        today=today,
        rules=rules,
        intake_result=intake_result,
        expert_agent_ids=expert_agent_ids,
        threshold=INTAKE_CONFIDENCE_THRESHOLD,
    )
    reden = intake.route_reason(route, intake_result, expert_agent_ids, fallback_reason)
    if isinstance(route, intake.BypassRoute):
        return {
            "route": "bypass", "route_reden": reden, "agent_id": None,
            "lookup": route.lookup, "intake_ms": intake_ms, "offer": None,
        }
    if route.kind == "direct":
        return {
            "route": f"direct-{route.domein}",
            "route_reden": reden,
            "agent_id": route.agent_id,
            "lookup": None,
            "intake_ms": intake_ms,
            "offer": None,
        }
    return {
        "route": "router",
        "route_reden": reden,
        "agent_id": os.environ.get("MISTRAL_AGENT_ID"),
        "lookup": None,
        "intake_ms": intake_ms,
        "offer": None,
    }


def extract_text(outputs: list[dict]) -> str:
    """Plak de tekst-chunks van een Conversations-antwoord aan elkaar.

    Shape van POST /v1/conversations: outputs[]-entries met
    type == "message.output" en top-level "content" (string of list of
    chunks; alleen chunks met type == "text" zijn antwoordtekst).
    """
    texts = []
    for out in outputs:
        if out.get("type") != "message.output":
            continue
        content = out.get("content", "")
        if isinstance(content, str):
            texts.append(content)
        elif isinstance(content, list):
            for chunk in content:
                if isinstance(chunk, dict) and chunk.get("type") == "text":
                    texts.append(chunk.get("text", ""))
    return "\n".join(texts)


def agent_names_from_env() -> dict[str, str]:
    """Agent-id -> naam uit de env-variabelen van create_agents.py:
    MISTRAL_AGENT_ID = router-agent, MISTRAL_AGENT_ID_<NAAM> = <naam>-agent."""
    names = {}
    for key, agent_id in os.environ.items():
        if not key.startswith(AGENT_ENV_PREFIX) or not agent_id:
            continue
        suffix = key[len(AGENT_ENV_PREFIX):].lstrip("_")
        names[agent_id] = f"{suffix.lower().replace('_', '-') or 'router'}-agent"
    return names


def answering_agents(outputs: list[dict], agent_names: dict[str, str]) -> list[str]:
    """Namen van de agents met een message.output in deze beurt (in volgorde)."""
    agents = []
    for out in outputs:
        if out.get("type") == "message.output":
            agent_id = out.get("agent_id") or "?"
            agents.append(agent_names.get(agent_id, agent_id))
    return agents


class StreamError(requests.RequestException):
    """Mistral meldde midden in de stream een fout (conversation.response.error)."""


def outputs_from_events(events) -> list[dict]:
    """Bouw de non-stream `outputs` op uit SSE-events: één message.output per
    bericht-id (met agent_id en de tekst-chunks), agent.handoff en function.call
    in volgorde van binnenkomst — zodat de rest van de runner niet verandert."""
    outputs: list[dict] = []
    messages: dict[str, dict] = {}
    calls: dict[str, dict] = {}
    for event, data in events:
        if event == "message.output.delta":
            message_id = str(data.get("id", ""))
            entry = messages.get(message_id)
            if entry is None:
                entry = {"type": "message.output", "agent_id": data.get("agent_id"), "content": ""}
                messages[message_id] = entry
                outputs.append(entry)
            content = data.get("content", "")
            if isinstance(content, str):
                entry["content"] += content
            elif isinstance(content, list):
                entry["content"] += "".join(
                    c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"
                )
        elif event == "agent.handoff.done":
            outputs.append({"type": "agent.handoff", **data})
        elif event == "function.call.delta":
            tool_call_id = str(data.get("tool_call_id", ""))
            call = calls.get(tool_call_id)
            if call is None:
                call = {"type": "function.call", "tool_call_id": tool_call_id, "name": "", "arguments": ""}
                calls[tool_call_id] = call
                outputs.append(call)
            call["name"] = call["name"] or str(data.get("name") or "")
            call["arguments"] += str(data.get("arguments") or "")
        elif event == "conversation.response.error":
            raise StreamError(f"Mistral stream error: {data.get('message', 'onbekende fout')}")
    return outputs


def send_message(
    message: str,
    api_key: str,
    timeout: int,
    agent_id: str | None = None,
    conversation_id: str | None = None,
) -> dict:
    """Start een conversation (agent_id) of zet er één voort (conversation_id) met
    streaming, zoals de app; geef de response in non-stream-vorm (conversation_id + outputs).

    `timeout` is de read-timeout tussen twee stream-events, niet voor de hele run
    (zelfde (connect, read)-tuple als app/mistral_client.stream_answer): een lange
    run met websearch en handoffs faalt alleen als de stream stilvalt.
    """
    url = f"{API_URL}/{conversation_id}" if conversation_id else API_URL
    body = {"inputs": message} if conversation_id else {"agent_id": agent_id, "inputs": message}
    with requests.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={**body, "stream": True},
        timeout=(10, timeout),
        stream=True,
    ) as resp:
        resp.raise_for_status()
        new_id = conversation_id or ""

        def events():
            nonlocal new_id
            for event, data in mistral_client.iter_events(resp):
                if event == "conversation.response.started":
                    new_id = data.get("conversation_id") or new_id
                yield event, data

        outputs = outputs_from_events(events())
    return {"conversation_id": new_id, "outputs": outputs}


TIMEOUT_EN_POGINGEN = {"websearch": (300, 3)}
STANDAARD_TIMEOUT_EN_POGINGEN = (180, 2)


def ask_with_retry(
    message: str,
    api_key: str,
    vraagtype: str = "standaard",
    attempts: int | None = None,
    agent_id: str | None = None,
    conversation_id: str | None = None,
) -> tuple[dict, str]:
    """Stuur het bericht met retry bij netwerkfouten; geef (response, error).

    Websearch-vragen draaien langer (meerdere tool-calls), dus ruimere
    read-timeout tussen stream-events en een extra poging.
    """
    timeout, default_attempts = TIMEOUT_EN_POGINGEN.get(vraagtype, STANDAARD_TIMEOUT_EN_POGINGEN)
    error = ""
    for _ in range(attempts or default_attempts):
        try:
            response = send_message(
                message, api_key, timeout, agent_id=agent_id, conversation_id=conversation_id
            )
            return response, ""
        except requests.RequestException as exc:
            error = f"{type(exc).__name__}: {str(exc)[:200]}"
    return {}, error


def _function_calls_in(outputs: list[dict]) -> list[mistral_client.FunctionCall]:
    calls = []
    for out in outputs:
        if out.get("type") != "function.call":
            continue
        arguments = out.get("arguments", "")
        if not isinstance(arguments, str):
            arguments = json.dumps(arguments)
        calls.append(
            mistral_client.FunctionCall(
                str(out.get("tool_call_id", "")), str(out.get("name", "")), arguments
            )
        )
    return calls


def play_conversation(
    entry: dict,
    agent_id: str,
    api_key: str,
    today: date,
    rules: dict,
    agent_names: dict[str, str],
    offer: lookups.VerzetOffer | None = None,
) -> dict:
    """Speel `beurten` + `vraag` één keer af in een nieuwe conversation, met de
    contextregels van de proxy; geef het laatste antwoord, de trace per beurt
    en een error. Geen retry per beurt: na een timeout kan Mistral het bericht
    al verwerkt hebben, dus opnieuw posten zou de conversatie vervuilen.

    Function calls van de agent (bereken_verzet) worden uitgevoerd en
    beantwoord zoals in de app (#152). Bij een aangenomen verzetaanbod (`offer`)
    start alleen `vraag` een nieuwe conversation met de bypass-feiten als
    context: de eerdere beurten waren in productie een bypass zonder agent."""
    conversation_id = None
    trace: list[dict] = []
    outputs: list[dict] = []
    messages = [entry["vraag"]] if offer else entry.get("beurten", []) + [entry["vraag"]]
    for message in messages:
        beurt_t0 = time.monotonic()
        lines = context.build_context_lines(
            message,
            today,
            rules,
            new_conversation=conversation_id is None,
            language_level=entry.get("taalniveau", "B1"),
        )
        if offer:
            lines.extend(lookups.verzet_offer_context(offer))
        called: list[str] = []

        def send(
            inputs: mistral_client.Inputs,
            conv_id: str | None,
            on_function_call,
        ) -> tuple[str, str]:
            nonlocal outputs
            response, error = ask_with_retry(
                inputs,  # type: ignore[arg-type]  (ook function.result-lijsten)
                api_key,
                vraagtype=entry["type"],
                attempts=1,
                agent_id=None if conv_id else agent_id,
                conversation_id=conv_id,
            )
            if error:
                raise RuntimeError(error)
            outputs = response.get("outputs", [])
            for call in _function_calls_in(outputs):
                on_function_call(call)
            return response.get("conversation_id") or conv_id or "", extract_text(outputs)

        try:
            conversation_id, _ = function_calls.run_turn(
                send=send,
                message=context.add_context(message, lines),
                conversation_id=conversation_id,
                execute=lambda call: function_calls.execute(call, year=today.year, rules=rules),
                on_outcome=lambda call, _outcome: called.append(call.name),
            )
        except RuntimeError as exc:
            return {"antwoord": "", "trace": trace, "error": str(exc), "duur_ms": 0.0}
        trace.append({
            "vraag": message,
            "agents": answering_agents(outputs, agent_names),
            "function_calls": called,
            "duur_ms": round((time.monotonic() - beurt_t0) * 1000, 1),
        })
    return {"antwoord": extract_text(outputs), "trace": trace, "error": ""}


def run_conversation(
    entry: dict,
    agent_id: str,
    api_key: str,
    today: date,
    rules: dict,
    agent_names: dict[str, str],
    offer: lookups.VerzetOffer | None = None,
) -> dict:
    """Speel de conversation af; bij een netwerkfout start hij helemaal opnieuw
    (zelfde aantal pogingen als ask_with_retry voor dit vraagtype)."""
    _, attempts = TIMEOUT_EN_POGINGEN.get(entry["type"], STANDAARD_TIMEOUT_EN_POGINGEN)
    run: dict = {}
    for _ in range(attempts):
        run = play_conversation(entry, agent_id, api_key, today, rules, agent_names, offer)
        if not run["error"]:
            break
    return run


def extract_bron(antwoord: str) -> str:
    """Geef alle 'Bron: ...'-regels uit het antwoord, samengevoegd met '; '."""
    matches = re.findall(r"^\s*Bron:\s*(.+)$", antwoord, flags=re.MULTILINE)
    return "; ".join(m.strip() for m in matches)


def bron_key(text: str) -> str:
    """Alfanumerieke sleutel voor bronvergelijking (URL's en bestandsnamen).

    Locale-segmenten (/nl_NL/), /index.php en de sessie-parameter sid tellen
    niet mee.
    """
    lowered = text.lower()
    lowered = re.sub(r"/[a-z]{2}_[a-z]{2}(?=/)", "", lowered)
    lowered = re.sub(r"/index\.php", "", lowered)
    lowered = re.sub(r"[?&]sid=\w+", "", lowered)
    return re.sub(r"[^a-z0-9]", "", lowered)


def bron_match(expected: str, bron_line: str) -> bool:
    """Match als één van de alternatieven ("a | b") in de Bron-regel staat."""
    line = bron_key(bron_line)
    for alternatief in expected.split("|"):
        exp = bron_key(alternatief)
        if exp and line and (exp in line or line in exp):
            return True
    return False


def _canoniek(token: str) -> str:
    """Token canoniek: "art" -> "artikel" (review 2026-11-12: modellen schrijven
    "art. 20.1.007" waar de evalset "artikel 20.1.007" verwacht), en getal-token
    canoniek: voorloopnullen weg, nul-decimalen weg (08,30->8,30; 10,00->10)."""
    if token == "art":
        return "artikel"
    if not token[0].isdigit():
        return token
    parts = [p.lstrip("0") or "0" for p in token.split(",")]
    while len(parts) > 1 and parts[-1] == "0":
        parts.pop()
    return ",".join(parts)


def tokens(text: str) -> list[str]:
    """Woorden en getallen; decimale punt/tijd-dubbelepunt tussen cijfers -> komma."""
    lowered = re.sub(r"(?<=\d)[.:](?=\d)", ",", text.lower())
    return [_canoniek(t) for t in re.findall(r"[a-z0-9]+(?:,[0-9]+)*", lowered)]


KORT_WOORD = 3


def kernfeit_gevonden(feit: str, antwoord: str) -> bool:
    """Elk token van het kernfeit staat los in het antwoord.

    Getallen en korte woorden (<= KORT_WOORD tekens) moeten als heel token
    voorkomen ("5" niet in "15", "ja" niet in "jaar"); langere woorden als
    woordbegin, zodat stammen als "verzeker" ook "verzekering" matchen.
    """
    antwoord_tokens = set(tokens(antwoord))
    for token in tokens(feit):
        if token[0].isdigit() or len(token) <= KORT_WOORD:
            if token not in antwoord_tokens:
                return False
        elif not any(t.startswith(token) for t in antwoord_tokens):
            return False
    return True


def match_kernfeit_item(item: str, antwoord: str) -> bool:
    """Eén kernfeit-item: op "|" gesplitst zijn het alternatieven — één match volstaat
    (review 2026-11-30: modellen kiezen soms andere woorden, bv. "vóór vandaag"
    waar de set "afgelopen" verwacht)."""
    return any(kernfeit_gevonden(alt.strip(), antwoord) for alt in item.split("|") if alt.strip())



def check_entry(
    entry: dict,
    antwoord: str,
    trace: list[dict] | None = None,
    route: str = "",
    flow: str = "v1",
) -> dict:
    """Beoordeel het antwoord op `vraag`; `trace` (per beurt de agents) is
    nodig voor de `verwachte_agent`-check; `route` (#92) voor de
    `verwacht_route`-check (bypass | direct-<domein> | router).

    Bij `flow="v2"` (#175) is het routevocabulaire bypass/aanvulling/agent:
    alleen `verwacht_route: bypass` wordt geassert (de deterministische
    pre-check is in beide flows gelijk), de v1-routes direct-*/router gaan in
    v2 naar de enkele agent; de `verwachte_agent`-check vervalt (v2 heeft één
    agent, geen handoffs)."""
    trace = trace or []
    bron_line = extract_bron(antwoord)
    norm_antwoord = normalize(antwoord)
    feits = [f.strip() for f in entry["verwacht_antwoord"].split(";") if f.strip()]
    missing = [f for f in feits if not match_kernfeit_item(f, antwoord)]
    # optioneel `verwacht_marker` (#47): bv. "[BRONCONFLICT]" — moet in de RUWE
    # agent-output staan (de proxy stript de marker pas voor de gebruiker)
    marker = entry.get("verwacht_marker", "")
    marker_gevonden = bool(marker) and normalize(marker) in norm_antwoord
    verboden = [w.strip() for w in entry.get("niet_in_antwoord", "").split(";") if w.strip()]
    verboden_gevonden = [w for w in verboden if kernfeit_gevonden(w, antwoord)]
    # type `verheldering` checkt alleen de kernfeiten (de bot stelt een
    # wedervraag); de bron-check vervalt. Bij taalniveau B2 (default B1,
    # issue #52) moet de bron in een "Bron:"-regel staan; bij B1 mag het
    # antwoord géén Bron-regel bevatten; alleen B2-antwoorden tonen een bron.
    level = entry.get("taalniveau", "B1")
    # #175: bij flow=v2 kan een aparte bron verwacht zijn (bron_v2), bv. omdat
    # v2 geen websearch heeft en een online bron niet als geraadpleegd citeert
    bron_verwacht = entry.get("bron", "")
    if flow == "v2" and entry.get("bron_v2"):
        bron_verwacht = entry["bron_v2"]
    if entry.get("type") == "verheldering":
        bron_ok = True
    elif level == "B2":
        bron_ok = bron_match(bron_verwacht, bron_line)
    else:
        bron_ok = bron_line == ""
    agents_laatste_beurt = trace[-1].get("agents", []) if trace else []
    verwachte_agent = entry.get("verwachte_agent", "")
    # v2 (#175) heeft één agent zonder handoffs: de agent-check is v1-only
    agent_ok = flow == "v2" or (not verwachte_agent or (verwachte_agent in agents_laatste_beurt))
    # #92: `verwacht_route` assert de productie-route van de app (bypass | direct-<domein> | router).
    # Bij flow=v2 (#175) alleen de bypass-pre-check asserten; direct-*/router zijn
    # v1-routes en gaan in v2 naar de enkele agent (route "agent"/"aanvulling").
    verwachte_route = entry.get("verwacht_route", "")
    if flow == "v2" and verwachte_route != "bypass":
        verwachte_route = ""
    route_ok = not verwachte_route or (route == verwachte_route)
    # #152: `verwacht_tool_aanroep` assert dat de agent in de laatste beurt wel/niet rekende
    verwacht_tool = entry.get("verwacht_tool_aanroep")
    tool_calls = trace[-1].get("function_calls", []) if trace else []
    tool_ok = verwacht_tool is None or verwacht_tool == bool(tool_calls)
    ok = (
        bron_ok
        and agent_ok
        and (not marker or marker_gevonden)
        and not missing
        and not verboden_gevonden
        and route_ok
        and tool_ok
    )
    return {
        "id": entry["id"],
        "categorie": entry["categorie"],
        "type": entry["type"],
        "taalniveau": level,
        "ok": ok,
        "bron_gevonden": bron_line,
        "bron_ok": bron_ok,
        "missende_kernfeiten": missing,
        "verboden_gevonden": verboden_gevonden,
        "agent_ok": agent_ok,
        "verwachte_agent": verwachte_agent,
        "route": route,
        "verwachte_route": entry.get("verwacht_route", ""),
        "route_ok": route_ok,
        "verwacht_tool_aanroep": verwacht_tool,
        "tool_ok": tool_ok,
        "function_calls_laatste_beurt": tool_calls,
        "agents_laatste_beurt": agents_laatste_beurt,
        # Volledige trace per vraag: wat verwacht werd + wat de agent teruggaf.
        "beurten": entry.get("beurten", []),
        "vraag": entry["vraag"],
        "verwacht_antwoord": entry["verwacht_antwoord"],
        "verwachte_bron": bron_verwacht,
        "versiedatum": entry.get("versiedatum", ""),
        "niet_in_antwoord": entry.get("niet_in_antwoord", ""),
        "verwacht_marker": marker,
        "marker_gevonden": marker_gevonden,
        "antwoord": antwoord,
        "trace": trace,
    }


def pct(n_ok: int, n_total: int) -> float:
    return round(100.0 * n_ok / n_total, 1) if n_total else 0.0


def main(argv: list[str] | None = None) -> int:
    # override=True: na create_agents.py --apply staan nieuwe agent-ids in .env,
    # terwijl de shell vaak nog de oude (verwijderde) ids heeft → anders 404.
    load_dotenv(ENV_PATH, override=True)
    api_key = os.environ.get("MISTRAL_API_KEY")
    if not api_key:
        raise RuntimeError("MISTRAL_API_KEY ontbreekt")
    args = parse_args(argv)
    flow = args.flow
    alle_entries = load_evalset(EVAL_DIR / "evalset.yaml")
    entries = alle_entries
    if args.selectie:
        entries = select_entries(
            alle_entries, load_selecties(EVAL_DIR / "evalset.yaml"), args.selectie
        )
        print(f"selectie '{args.selectie}': {len(entries)} van {len(alle_entries)} vragen")
    # #175: bij flow=v2 vallen de websearch-cases eruit, mét toelichting
    uitgesloten: list[dict] = []
    if flow == "v2":
        entries, uitgesloten = split_websearch_v2(entries)
        for s in uitgesloten:
            print(f"[SKIP] {s['id']} (type {s['type']} uitgesloten voor v2: {s['reden']})")
        print(f"flow v2: {len(entries)} van {len(alle_entries)} vragen (websearch uitgesloten)")
    today = load_peildatum(EVAL_DIR / "evalset.yaml")
    rules = knwu_categories.load_rules()
    agent_names = agent_names_from_env()
    # v2 (#175): provider-adapter + FTS5-index één keer opbouwen, zoals de app
    # bij FLOW=v2 bij het opstarten doet (web/main.py)
    v2_setup: V2Setup | None = None
    if flow == "v2":
        from web import config as app_config  # noqa: E402  (lazy: na load_dotenv)

        knowledge_index.ensure_index(app_config.KNOWLEDGE_DB_PATH, app_config.KNOWLEDGE_CORPUS_ROOT)
        v2_setup = V2Setup(
            chat_fn=build_v2_chat_fn(),
            knowledge_db=app_config.KNOWLEDGE_DB_PATH,
            max_iterations=app_config.TURN_MAX_ITERATIONS,
        )
    results = []
    for entry in entries:
        # #92: spiegel de productie-route (bypass / direct-<domein> / router)
        t0 = time.monotonic()
        if flow == "v2":
            # #175: v2-flow gespiegeld aan de app: pre-check + turn-loop
            assert v2_setup is not None
            run = run_entry_v2(entry, v2_setup, today=today, rules=rules)
            plan = {"route": run["route"], "route_reden": run["route_reden"], "intake_ms": 0.0}
        else:
            plan = plan_entry(entry, api_key, today, rules)
            if plan["route"] == "bypass":
                # bypass: geen conversation, antwoord uit dezelfde app-functie als
                # productie (0 LLM-calls voor de vraag; bij intake_lookup 1 intake-call)
                run = {
                    "antwoord": lookups.render_answer(plan["lookup"], entry.get("taalniveau", "B1")),
                    "trace": [],
                    "error": "",
                    "llm_calls": 0,
                }
            else:
                run = run_conversation(
                    entry, plan["agent_id"], api_key, today, rules, agent_names, plan["offer"]
                )
                run["llm_calls"] = len(run["trace"][-1]["agents"]) if run["trace"] else 0
        result = check_entry(entry, run["antwoord"], run["trace"], route=plan["route"], flow=flow)
        result["route"] = plan["route"]
        result["route_reden"] = plan["route_reden"]
        result["duur_ms"] = round((time.monotonic() - t0) * 1000, 1)
        result["llm_calls"] = run.get("llm_calls", 0)
        result["intake_ms"] = plan["intake_ms"]
        result["first_output_ms"] = run.get("first_output_ms")
        if run["error"]:
            result["ok"] = False
            result["error"] = run["error"]
        results.append(result)
        print(f"[{'OK ' if result['ok'] else 'FAIL'}] {entry['id']} ({plan['route']}, {result['duur_ms']}ms, {result['llm_calls']} calls)")

    total = len(results)
    ok = sum(1 for r in results if r["ok"])
    per_categorie = {}
    for cat in {r["categorie"] for r in results}:
        subset = [r for r in results if r["categorie"] == cat]
        per_categorie[cat] = {
            "ok": sum(1 for r in subset if r["ok"]),
            "totaal": len(subset),
            "pct": pct(sum(1 for r in subset if r["ok"]), len(subset)),
        }
    hard = [r for r in results if r["type"] in HARD_GATE_TYPES]
    hard_ok = sum(1 for r in hard if r["ok"])
    # #92: aggregatie per route, zodat de 4 baseline-vragen vóór/na de
    # snelheidsflow direct vergelijkbaar zijn (duur_ms, llm_calls, route)
    per_route: dict[str, dict] = {}
    for route in {r.get("route", "") for r in results}:
        subset = [r for r in results if r.get("route", "") == route]
        per_route[route] = {
            "n": len(subset),
            "ok": sum(1 for r in subset if r["ok"]),
            "gemiddelde_duur_ms": round(
                sum(r.get("duur_ms", 0) for r in subset) / len(subset), 1
            ) if subset else 0.0,
            "llm_calls_totaal": sum(r.get("llm_calls", 0) for r in subset),
        }
    summary = {
        "flow": flow,
        "selectie": args.selectie or None,
        "uitgesloten_voor_v2": uitgesloten,
        "totaal": total,
        "ok": ok,
        "pct": pct(ok, total),
        "per_categorie": per_categorie,
        "per_route": per_route,
        "harde_gate": {"types": sorted(HARD_GATE_TYPES), "ok": hard_ok, "totaal": len(hard)},
        "gate_gehaald": (
            pct(ok, total) >= GATE_PCT
            and all(c["pct"] >= GATE_PCT for c in per_categorie.values())
            and hard_ok == len(hard)
        ),
    }
    payload = json.dumps({"summary": summary, "resultaten": results}, indent=2, ensure_ascii=False)
    # #175: last_run.json = de laatste run (ongewijzigd); last_run_<flow>.json is
    # het per-flow archief, zodat een v1- en een v2-run naast elkaar blijven staan
    (EVAL_DIR / "last_run.json").write_text(payload, encoding="utf-8")
    (EVAL_DIR / f"last_run_{flow}.json").write_text(payload, encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if summary["gate_gehaald"] else 1


if __name__ == "__main__":
    sys.exit(main())
