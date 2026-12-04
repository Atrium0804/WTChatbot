"""WTChatbot MVP — FastAPI-proxy + static chat-UI.

Draait op de VPS achter Caddy (automatische HTTPS, zie Caddyfile/docker-compose.yml).
De Mistral API-key staat alleen in .env op de server. Zonder
MISTRAL_API_KEY/MISTRAL_AGENT_ID draait de app in stub-mode (duidelijk gemarkeerd)
— handig voor offline development en tests.

Flow per bericht (#88/#91/#93/#136): lookups.recognize_turn herkent de vraag
tegen het lookup-profiel van de conversatie -> ReadyForBypass: direct app-antwoord zonder
LLM-call; anders 202 + background job met light-model intake (web/intake.py), route
bypass (alleen een aangevulde onvolledige lookup), direct-to-expert of router,
en een streaming Mistral-call wier SSE-events de fase in /chat/status voeden
(web/phases.py).

Met FLOW=v2 (ADR-0011, #169/#170/#172) draait de v2-flow: dezelfde 0-call pre-check
(bypass direct, onvolledige lookup als aanvullingsvraag zonder intake-call),
daarna een background job met de eigen turn-loop (chat/turn_loop.py) en een
provider-adapter (llm/; in productie de echte Mistral Chat Completions-adapter,
zonder API-key de gescripte fake adapter). De enkele agent krijgt één sturende
systeemprompt (chat/agent.py) en de tools uit chat/tools.py (corpus-tools over de
FTS5-index + bereken_verzet), die de app zelf uitvoert. Fasen komen uit de eigen
events (chat/phases.py); /chat en /chat/status blijven ongewijzigd.

Run:  uvicorn web.main:app --host 0.0.0.0 --port 8000   (vanuit app/)
"""

import asyncio
import logging
import re
import time
import uuid
from collections import deque
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from web import config
from web import context
from web import function_calls
from web import intake
from domain import knwu_categories
from domain import lookups
from web import mistral_client
from web import phases
from feedback import performance
from feedback import store
from feedback import tracing
from chat import agent as chat_agent
from chat import conversation_store
from chat import phases as chat_phases
from chat import tools as chat_tools
from chat import turn_loop
from knowledge import index as knowledge_index
from llm import events as llm_events
from llm import fake as llm_fake
from llm.mistral import adapter as llm_mistral

STATIC_DIR = config.BASE_DIR / "static"

logger = logging.getLogger("uvicorn.error")


class ChatRequest(BaseModel):
    message: str = Field(default="", max_length=100_000)  # harde limiet checkt /chat zelf
    conversation_id: str = ""
    client_id: str = ""  # anonieme client-ID (random UUID), puur voor de rate limiter — geen IP-logging
    language_level: str = ""  # "B1" (standaard) of "B2"; ongeldige waarde wordt B1 (zie context.normalize_language_level)


class FeedbackRequest(BaseModel):
    conversation_id: str = ""
    rating: str  # "positive" | "negative"
    text: str = ""


@dataclass(frozen=True)
class ConversationLookup:
    """Lookup-toestand van één conversatie; `accepted_turn_count` stijgt per geaccepteerde beurt."""

    accepted_turn_count: int
    state: lookups.LookupState


@dataclass(frozen=True)
class LookupTurn:
    """Een geaccepteerde beurt die naar de job gaat, met de revisie waaronder
    zijn lookup-toestand is vastgelegd."""

    conversation_id: str
    accepted_turn_count: int
    decision: lookups.NeedsInputForBypass | lookups.NotEligibleForBypass
    verzet_offer: lookups.VerzetOffer | None = None


def rate_limit_ok(buckets: dict[str, list[float]], key: str, limit: int, window: int) -> bool:
    """In-memory rate limiter: maximaal `limit` requests per `window` seconden per key."""
    now = time.time()
    hits = [t for t in buckets.get(key, []) if now - t < window]
    buckets[key] = hits
    if len(hits) >= limit:
        return False
    hits.append(now)
    return True


BRONCONFLICT_RE = re.compile(r"^\s*\[BRONCONFLICT\]\s*(.+?)\s*$", re.MULTILINE)


def split_bronconflict_markers(answer: str) -> tuple[str, list[str]]:
    """Split [BRONCONFLICT]-markerregels van het antwoord (#47).

    Geef (antwoord zonder markerregels, lijst marker-inhoud per regel). De
    marker is een beheerderssignaal en wordt vóór de gebruiker het ziet uit
    het antwoord én de feedbackgeschiedenis gehaald.
    """
    markers = [m.group(1) for m in BRONCONFLICT_RE.finditer(answer)]
    if not markers:
        return answer, []
    stripped = BRONCONFLICT_RE.sub("", answer)
    stripped = re.sub(r"\n{3,}", "\n\n", stripped).strip()
    return stripped, markers


def stub_answer(message: str) -> str:
    return (
        "STUB (geen MISTRAL_API_KEY/MISTRAL_AGENT_ID geconfigureerd): "
        f'dit zou een antwoord zijn op: "{message[:120]}".\n\n'
        "Bron: stub (geen echte bron geraadpleegd)."
    )


# User-facing foutmelding bij een gefaalde chat-job; gedeeld door de v1- en v2-flow.
FOUTMELDING_OPHALEN = "Er ging iets mis bij het ophalen van het antwoord. Probeer het opnieuw."


def create_app(
    db_path: Optional[str] = None,
    today: Callable[[], date] = context.today_in_netherlands,
    v2_chat_fn: llm_events.ChatFn | None = None,
    knowledge_db_path: Optional[str] = None,
) -> FastAPI:
    db = db_path or config.DATABASE_PATH
    store.init_db(db)
    store.purge_old(db, config.FEEDBACK_RETENTION_DAYS)
    category_rules = knwu_categories.load_rules()
    # #88/#91: expert-ids voor direct-to-expert; agent-id -> naam voor de fase-mapping
    expert_agent_ids = {k: v for k, v in config.EXPERT_AGENT_IDS.items() if v}
    agent_names = {agent_id: f"{domein}-agent" for domein, agent_id in expert_agent_ids.items()}
    if config.MISTRAL_AGENT_ID:
        agent_names[config.MISTRAL_AGENT_ID] = "router-agent"

    async def _periodic_purge() -> None:
        """Purge beide stores periodiek: opstarten + feedback-POST dekken de
        retentie alleen bij een druk gespreksritme; de lus garandeert dat oude
        feedback én oude gesprekken verdwijnen, ook in rust."""
        while True:
            await asyncio.sleep(config.PURGE_INTERVAL_SECONDS)
            try:
                store.purge_old(db, config.FEEDBACK_RETENTION_DAYS)
                if config.FLOW == "v2":
                    conversation_store.purge_old(db, config.CONVERSATION_RETENTION_DAYS)
                    performance.purge_old(db, config.FEEDBACK_RETENTION_DAYS)
                logger.info("periodieke purge gedraaid")
            except Exception as exc:
                # huishoudwerk: een faalende run mag de app niet neerhalen
                logger.warning("periodieke purge faalde: %s", exc)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        purge_task = asyncio.create_task(_periodic_purge())
        yield
        purge_task.cancel()

    app = FastAPI(title="WTChatbot", lifespan=lifespan)
    # In-memory state: conversaties, feedbackgeschiedenis per conversatie (rolling
    # window van de laatste FEEDBACK_HISTORY_TURNS turns, voor feedback-koppeling),
    # rate-limit buckets.
    state: dict = {"conversations": {}, "history": {}, "buckets": {}, "jobs": {}}
    # #136: lookup-toestand per conversatie, los van de feedbackgeschiedenis.
    lookup_states: dict[str, ConversationLookup] = {}
    # De event loop houdt alleen een zwakke referentie naar tasks; zonder sterke
    # referentie kan een lopende chat-job door de garbage collector verdwijnen.
    background_tasks: set[asyncio.Task] = set()
    traces = tracing.TraceStore(enabled=config.LOCAL_DEBUG_TRACES)
    # #169/#170 v2-flow: provider-adapter voor de turn-loop. In productie is dat
    # de echte Mistral Chat Completions-adapter (#170); zonder MISTRAL_API_KEY de
    # gescripte demo-fake (stub-mode, duidelijk gemarkeerd). Tests injecteren via
    # `v2_chat_fn` een eigen scripted adapter en blijven zo offline.
    if v2_chat_fn is not None:
        chat_fn_v2 = v2_chat_fn
    elif config.MISTRAL_API_KEY:
        chat_fn_v2 = llm_mistral.chat_completions_adapter(
            api_key=config.MISTRAL_API_KEY,
            base_url=config.MISTRAL_CHAT_COMPLETIONS_URL,
            model=config.LLM_MODEL,
            reasoning=config.LLM_REASONING,
            timeout=config.LLM_TIMEOUT,
        )
    else:
        chat_fn_v2 = llm_fake.demo_adapter()
    # #172 v2-5: de tools van de enkele agent — vier corpus-tools over de FTS5-index
    # plus bereken_verzet (chat/tools.py). Bij FLOW=v2 is de index bij het opstarten
    # al opgebouwd (ensure_index herindexeert alleen als de vingerafdruk wijkt).
    v2_tools = chat_tools.tool_specs()
    knowledge_db = knowledge_db_path or config.KNOWLEDGE_DB_PATH
    if config.FLOW == "v2":
        knowledge_index.ensure_index(knowledge_db, config.KNOWLEDGE_CORPUS_ROOT)
        # v2-6 (#173): conversation-store voor de volledige gesprekshistorie,
        # zelfde DB en purge-patroon als de feedback-store (retentie:
        # CONVERSATION_RETENTION_DAYS, default 2 dagen).
        # v2-7 (#174): performance-store voor de content-vrije meting per beurt.
        conversation_store.init_db(db)
        conversation_store.purge_old(db, config.CONVERSATION_RETENTION_DAYS)
        performance.init_db(db)
        performance.purge_old(db, config.FEEDBACK_RETENTION_DAYS)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        # Let op: expres GEEN X-Frame-Options. Post-MVP iframe-embed: FRAME_ANCESTORS
        # verbreden naar de clubsite-origin (zie config.py, issue #14).
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            # worker-src/manifest-src voor de PWA (service worker + manifest, issue #35)
            "worker-src 'self'; "
            "manifest-src 'self'; "
            f"frame-ancestors {config.FRAME_ANCESTORS}; "
            "base-uri 'self'; form-action 'self'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        # Cache-Control: API-antwoorden nooit cachen; html/manifest/sw.js altijd
        # revalideren (no-cache); statische assets (icons, afbeeldingen) kort cachen.
        path = request.url.path
        if path == "/debug" or path.startswith("/debug/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Content-Security-Policy"] = response.headers[
                "Content-Security-Policy"
            ].replace(f"frame-ancestors {config.FRAME_ANCESTORS}", "frame-ancestors 'none'")
            response.headers["X-Frame-Options"] = "DENY"
        if request.method == "GET":
            if path in ("/", "/sw.js", "/manifest.webmanifest") or path.endswith(".html"):
                response.headers["Cache-Control"] = "no-cache"
            elif path.startswith("/icons/") or path.rsplit(".", 1)[-1].lower() in (
                "png", "jpg", "jpeg", "webp", "svg", "ico", "gif",
            ):
                response.headers["Cache-Control"] = "public, max-age=3600"
        return response

    def _record_turn(conversation_id: str, message: str, answer: str) -> str:
        """[BRONCONFLICT]-markers als feedback opslaan en de turn in de
        feedbackgeschiedenis bewaren; geef het antwoord zonder markers terug.
        Bij FLOW=v2 gaat dezelfde beurt (vraag + gemarkeerd-gezuiverd antwoord)
        ook in de conversation-store (v2-6, #173): de v1-flow slaat gespreksinhoud
        ongewijzigd alleen bij duim-omlaag op."""
        answer, bronconflicts = split_bronconflict_markers(answer)
        for marker in bronconflicts:
            store.save_feedback(
                db,
                rating="bronconflict",
                conversation_id=conversation_id,
                text=marker[: config.FEEDBACK_MAX_TEXT_LENGTH],
            )
        turns = state["history"].setdefault(
            conversation_id, deque(maxlen=config.FEEDBACK_HISTORY_TURNS)
        )
        turns.append({"question": message, "answer": answer})
        if config.FLOW == "v2":
            # antwoordlimiet zoals in de feedbackgeschiedenis (FEEDBACK_MAX_TEXT_LENGTH)
            conversation_store.save_turn(
                db,
                conversation_id,
                question=message,
                answer=answer[: config.FEEDBACK_MAX_TEXT_LENGTH],
            )
        return answer

    def _record_performance(
        conversation_id: str,
        route: str,
        trace: tracing.Trace,
        *,
        ok: bool = True,
        precheck_ms: float,
        llm_ms: float | None = None,
        tool_ms: float | None = None,
        llm_calls: int | None = None,
        first_output_ms: float | None = None,
        usage: llm_events.Usage | None = None,
    ) -> dict:
        """v2-7 (#174): leg de content-vrije performance-meting van één beurt vast —
        in de performance-store én als performance-event in de trace (patroon van
        de routing-traces, alleen aantallen/duur). Geef de meting terug voor het
        job-overzicht in /chat/status."""
        metrics = {
            "route": route,
            "ok": ok,
            "precheck_ms": round(precheck_ms, 1),
            "llm_ms": round(llm_ms, 1) if llm_ms is not None else None,
            "tool_ms": round(tool_ms, 1) if tool_ms is not None else None,
            "llm_calls": llm_calls,
            "first_output_ms": (
                round(first_output_ms, 1) if first_output_ms is not None else None
            ),
            "prompt_tokens": usage.prompt_tokens if usage else None,
            "completion_tokens": usage.completion_tokens if usage else None,
            "total_ms": round(trace.elapsed_ms(), 1),
        }
        performance.record_turn(
            db,
            conversation_id=conversation_id,
            route=route,
            ok=ok,
            precheck_ms=metrics["precheck_ms"],
            llm_ms=metrics["llm_ms"],
            tool_ms=metrics["tool_ms"],
            llm_calls=llm_calls,
            first_output_ms=metrics["first_output_ms"],
            prompt_tokens=metrics["prompt_tokens"],
            completion_tokens=metrics["completion_tokens"],
            total_ms=metrics["total_ms"],
        )
        trace.record(
            "performance",
            llm_calls=llm_calls,
            llm_ms=metrics["llm_ms"],
            tool_ms=metrics["tool_ms"],
            first_output_ms=metrics["first_output_ms"],
            prompt_tokens=metrics["prompt_tokens"],
            completion_tokens=metrics["completion_tokens"],
        )
        return metrics

    def _accept_lookup_turn(
        conversation_id: str, message: str, today_date: date
    ) -> tuple[lookups.BypassDecision, int, lookups.VerzetOffer | None]:
        """Herken de beurt en leg de volgende lookup-toestand direct vast.

        Synchroon, zonder await: een latere beurt ziet altijd deze toestand.
        Geeft ook het verzetaanbod waarop deze beurt positief ingaat (#150).
        """
        previous = lookup_states.get(conversation_id) or ConversationLookup(
            0, lookups.NoLookupState()
        )
        offer = lookups.accepted_verzet_offer(message, previous.state)
        decision = lookups.recognize_turn(
            message,
            previous.state,
            today_date,
            category_rules,
            is_first_turn=previous.accepted_turn_count == 0,
        )
        accepted_turn_count = previous.accepted_turn_count + 1
        lookup_states[conversation_id] = ConversationLookup(accepted_turn_count, decision.next_state)
        return decision, accepted_turn_count, offer

    def _publish_lookup_state(turn: LookupTurn, next_state: lookups.LookupState) -> bool:
        """Compare-and-set: alleen de job van de laatst geaccepteerde beurt mag
        de lookup-toestand bijwerken. Synchroon, zonder await tussen check en set."""
        current = lookup_states.get(turn.conversation_id)
        if current is None or current.accepted_turn_count != turn.accepted_turn_count:
            return False
        lookup_states[turn.conversation_id] = ConversationLookup(turn.accepted_turn_count, next_state)
        return True

    def _direct_response(
        conversation_id: str,
        message: str,
        answer: str,
        trace: tracing.Trace,
        route: str | None = None,
    ) -> JSONResponse:
        """Synchroon 200-antwoord: stub-mode óf deterministische bypass (#91).
        `route` (alleen gezet in de v2-flow, #169) komt in het body zodat het
        routecontract de pre-check-route van een 200-antwoord kan toetsen."""
        answer = _record_turn(conversation_id, message, answer)
        trace.record("done")
        body: dict = {"conversation_id": conversation_id, "answer": answer}
        if route is not None:
            body["route"] = route
        return JSONResponse(body, headers={"X-Trace-ID": trace.id})

    async def _route_after_intake(
        turn: LookupTurn, message: str, today_date: date, trace: tracing.Trace
    ) -> tuple[intake.Route, str]:
        """#91: light intake (1 kleine call) + lookup-beslissing bepalen de route."""
        intake_started = time.monotonic()
        fallback_reason = ""

        def on_intake_fallback(reason: str) -> None:
            nonlocal fallback_reason
            fallback_reason = reason

        intake_result = await run_in_threadpool(
            intake.classify_message,
            api_key=config.MISTRAL_API_KEY,
            base_url=config.MISTRAL_CHAT_COMPLETIONS_URL,
            model=config.MISTRAL_INTAKE_MODEL,
            message=message,
            timeout=config.INTAKE_TIMEOUT,
            on_fallback=on_intake_fallback,
        )
        trace.record(
            "intake",
            confidence=intake_result["confidence"],
            duration_ms=round((time.monotonic() - intake_started) * 1000, 1),
            reason=fallback_reason or "classified",
        )
        route = intake.decide_route(
            decision=turn.decision,
            today=today_date,
            rules=category_rules,
            intake_result=intake_result,
            expert_agent_ids=expert_agent_ids,
            threshold=config.INTAKE_CONFIDENCE_THRESHOLD,
        )
        reason = intake.route_reason(route, intake_result, expert_agent_ids, fallback_reason)
        return route, reason

    async def _run_chat_job(
        job_id: str,
        turn: LookupTurn,
        message: str,
        context_message: str,
        mistral_conv_id: str | None,
        today_date: date,
        language_level: str,
        trace: tracing.Trace,
    ) -> None:
        """Background task (#85 + #91/#93): light intake + route + streaming
        Mistral-call off-loop; SSE-events worden omgezet in job["phase"].
        De /chat/status endpoint leest die state. Een aangevulde lookup werkt
        de lookup-toestand alleen bij als de revisie van `turn` nog de nieuwste is (#136)."""
        conversation_id = turn.conversation_id
        job = state["jobs"][job_id]
        job["status"] = "working"
        job["phase"] = phases.PHASE_LEES
        try:
            early = intake.route_before_intake(
                message=message,
                decision=turn.decision,
                offer=turn.verzet_offer,
                expert_agent_ids=expert_agent_ids,
            )
            if early is not None:
                route, route_reason = early
            else:
                route, route_reason = await _route_after_intake(turn, message, today_date, trace)
            if isinstance(turn.decision, lookups.NeedsInputForBypass) and not _publish_lookup_state(
                turn, route.lookup.next_state
            ):
                trace.record("lookup_state", reason="stale_revision")
            job["route"] = route.kind
            if isinstance(route, intake.AgentRoute) and route.kind == "direct":
                job["route"] = f"direct-{route.domein}"
            trace.record("route", route=job["route"], reason=route_reason)
            if isinstance(route, intake.BypassRoute):
                # aangevulde lookup met complete data: direct app-antwoord,
                # de Mistral-conversation start niet (#88/#91)
                job["phase"] = phases.PHASE_BEREKEN
                answer = lookups.render_answer(route.lookup, language_level)
                new_conv_id = mistral_conv_id or ""
            else:
                agent_id = route.agent_id or config.MISTRAL_AGENT_ID
                current_agent = agent_names.get(agent_id, "")
                job["phase"] = phases.fase_voor_startagent(current_agent)
                trace.record(
                    "agent_request",
                    agent=current_agent or "unknown",
                    reason="continue_conversation" if mistral_conv_id else "new_conversation",
                )
                observed_agent = "" if mistral_conv_id else current_agent

                def on_event(event: str, data: dict) -> None:
                    nonlocal current_agent, observed_agent
                    event_agent_id = data.get("agent_id")
                    if isinstance(event_agent_id, str) and event_agent_id in agent_names:
                        observed_agent = agent_names[event_agent_id]
                    trace.stream_event(event, data, observed_agent)
                    if event == "agent.handoff.done":
                        next_agent = data.get("next_agent_name")
                        observed_agent = (
                            next_agent if isinstance(next_agent, str) and next_agent in tracing.AGENTS else ""
                        )
                    elif event == "message.output.done":
                        trace.record("agent_output", agent=observed_agent or "unknown")
                    mapping = phases.phase_for_event(event, data, current_agent)
                    if mapping is not None:
                        new_phase, current_agent = mapping
                        job["phase"] = new_phase

                def send(
                    inputs: mistral_client.Inputs,
                    conv_id: str | None,
                    on_function_call: Callable[[mistral_client.FunctionCall], None],
                ) -> tuple[str, str]:
                    request = {
                        "api_key": config.MISTRAL_API_KEY,
                        "agent_id": agent_id,
                        "base_url": config.MISTRAL_CONVERSATIONS_URL,
                        "message": inputs,
                        "conversation_id": conv_id or None,
                        "metadata": {"app_conversation_id": conversation_id},
                        "prompt_cache_key": config.PROMPT_CACHE_KEY,
                        "on_function_call": on_function_call,
                    }
                    try:
                        return mistral_client.stream_answer(**request, on_event=on_event)
                    except mistral_client.StreamStartError:
                        # stream startte niet: val terug op de non-streaming call (#93)
                        job["phase"] = phases.PHASE_OPSTELLEN
                        trace.record("stream_fallback", reason="stream_start_error")
                        return mistral_client.answer_question(**request)

                def execute(call: mistral_client.FunctionCall) -> function_calls.Outcome:
                    job["phase"] = phases.FUNCTION_FASE.get(call.name, job["phase"])
                    return function_calls.execute(call, year=today_date.year, rules=category_rules)

                def on_outcome(
                    call: mistral_client.FunctionCall, outcome: function_calls.Outcome
                ) -> None:
                    # #149: setup en uitkomst, nooit geboortejaar of geslacht
                    trace.record(
                        "function_call",
                        tool=call.name if call.name in function_calls.KNOWN_FUNCTIONS else "unknown",
                        reason=outcome.status,
                        input=outcome.trace_input,
                        outcome=outcome.trace_outcome,
                    )

                try:
                    new_conv_id, answer = await run_in_threadpool(
                        function_calls.run_turn,
                        send=send,
                        message=context_message,
                        conversation_id=mistral_conv_id or None,
                        execute=execute,
                        on_outcome=on_outcome,
                    )
                except function_calls.TooManyRoundsError:
                    # dat Mistral-gesprek wacht nog op een functieresultaat: begin opnieuw
                    state["conversations"].pop(conversation_id, None)
                    raise
            if not answer.strip():
                # bv. een agent die alleen "thinking" teruggeeft: liever een foutmelding dan een leeg antwoord
                raise RuntimeError("het model gaf een leeg antwoord")
            if new_conv_id:
                state["conversations"][conversation_id] = new_conv_id
            answer = _record_turn(conversation_id, message, answer)
            job["status"] = "done"
            job["phase"] = phases.PHASE_KLAAR
            job["answer"] = answer
            job["conversation_id"] = conversation_id
            trace.record("done")
        except asyncio.CancelledError:
            trace.record("cancelled", reason="job_cancelled")
            raise
        except Exception as exc:
            job["status"] = "error"
            job["phase"] = phases.PHASE_FOUT
            job["error"] = f"{FOUTMELDING_OPHALEN} ({exc})"
            trace.record("error", reason=type(exc).__name__)

    async def _run_chat_job_v2(
        job_id: str,
        turn: LookupTurn,
        message: str,
        language_level: str,
        today_date: date,
        trace: tracing.Trace,
        precheck_ms: float,
    ) -> None:
        """#169/#170/#172 v2-flow: de turn-loop draait in de app (chat/turn_loop.py) met de
        provider-adapter (Mistral Chat Completions, llm/mistral/). De agent krijgt de
        sturende systeemprompt (chat/agent.py) en de tools (chat/tools.py: corpus-tools
        over de FTS5-index + bereken_verzet); de app voert ze zelf uit. Fasen komen uit
        de eigen events van de turn-loop (chat/phases.py); /chat/status leest ze zoals
        in v1. Een gefaalde of gestrande beurt eindigt in een nette foutmelding.
        Sinds v2-7 (#174) levert elke beurt een content-vrije performance-meting op."""
        conversation_id = turn.conversation_id
        job = state["jobs"][job_id]
        job["status"] = "working"
        job["phase"] = chat_phases.PHASE_LEES
        job["route"] = "agent"
        trace.record("route", route="agent", reason="v2_turn_loop")

        def on_event(event: llm_events.Event) -> None:
            phase = chat_phases.phase_for_event(event)
            if phase is not None:
                job["phase"] = phase
            if isinstance(event, llm_events.Error):
                trace.record("llm_error", reason=event.message)

        def execute_tool(call: llm_events.ToolCall) -> str:
            def on_outcome(call: llm_events.ToolCall, outcome: chat_tools.ToolOutcome) -> None:
                # #149: het toolresultaat zelf nooit loggen (kan persoonsgegevens
                # bevatten, bv. geboortejaar); net als in v1 alleen de content-vrije
                # trace-velden (setup/uitkomst) traceren
                trace.record(
                    "function_call",
                    tool=call.name if call.name in chat_tools.tool_names() else "unknown",
                    reason=outcome.status,
                    input=outcome.trace_input,
                    outcome=outcome.trace_outcome,
                )
            return chat_tools.execute_tool(
                call,
                db_path=knowledge_db,
                year=today_date.year,
                rules=category_rules,
                on_outcome=on_outcome,
            )

        try:
            # net als in v1: taalniveau, datum en eventuele bypass-feiten uit een
            # aangenomen verzetaanbod gaan als contextregels mee de beurt in
            # (#175: de datumregel is nodig voor de "geen data in het verleden"-regel
            # in de sturende systeemprompt)
            system = (
                f"{chat_agent.system_prompt()}\n\n{context.language_line(language_level)}"
                f"\n\n{context.date_line(today_date)}"
            )
            # #175: dezelfde bericht-contextregels als in v1 gaan onder het bericht
            # mee (categorie bij een geboortejaar, geslacht bij "zoon", oude
            # aanduidingen); taalniveau + datum staan al in de system prompt
            context_lines = context.message_context_lines(message, today_date, category_rules)
            if turn.verzet_offer:
                context_lines.extend(lookups.verzet_offer_context(turn.verzet_offer))
            user_message = context.add_context(message, context_lines)
            # v2-6 (#173): eerdere beurten van dit gesprek komen uit de eigen
            # conversation-store (vraag + antwoord, oudste eerst) — vervolgvragen
            # behouden context zonder enige platformconversatie-id.
            history: list[llm_events.Turn] = []
            for saved in conversation_store.turns(db, conversation_id):
                history.append(llm_events.UserTurn(saved["question"]))
                history.append(llm_events.AssistantTurn(saved["answer"]))
            result = await run_in_threadpool(
                turn_loop.run_turn,
                chat_fn_v2,
                system=system,
                turns=[*history, llm_events.UserTurn(user_message)],
                tools=v2_tools,
                execute_tool=execute_tool,
                max_iterations=config.TURN_MAX_ITERATIONS,
                on_event=on_event,
            )
            answer = _record_turn(conversation_id, message, result.answer)
            job["status"] = "done"
            job["phase"] = chat_phases.PHASE_KLAAR
            job["answer"] = answer
            job["conversation_id"] = conversation_id
            job["performance"] = _record_performance(
                conversation_id,
                "agent",
                trace,
                precheck_ms=precheck_ms,
                llm_ms=result.llm_ms,
                tool_ms=result.tool_ms,
                llm_calls=result.iterations,
                first_output_ms=result.first_output_ms,
                usage=result.usage,
            )
            trace.record("done")
        except asyncio.CancelledError:
            trace.record("cancelled", reason="job_cancelled")
            raise
        except Exception as exc:
            job["status"] = "error"
            job["phase"] = chat_phases.PHASE_FOUT
            job["error"] = f"{FOUTMELDING_OPHALEN} ({exc})"
            # v2-7: ook de mislukte beurt telt mee (ok=0; de samenvatting rekent
            # alleen over geslaagde beurten; de onderdeel-tijden zijn onbekend)
            job["performance"] = _record_performance(
                conversation_id, job["route"], trace, ok=False, precheck_ms=precheck_ms
            )
            trace.record("error", reason=type(exc).__name__)

    def _new_job(initial_phase: str) -> str:
        """Registreer een pending background-job (#85); geef de job_id terug."""
        job_id = uuid.uuid4().hex
        state["jobs"][job_id] = {
            "status": "pending",
            "phase": initial_phase,
            "created_at": time.time(),
        }
        return job_id

    def _spawn_job(
        job_id: str, job_coro, trace: tracing.Trace, conversation_id: str
    ) -> JSONResponse:
        """Start de chat-job in een background task en geef het 202-antwoord (#85)."""
        job_task = asyncio.create_task(job_coro)
        background_tasks.add(job_task)
        job_task.add_done_callback(background_tasks.discard)
        return JSONResponse(
            {"job_id": job_id, "conversation_id": conversation_id},
            status_code=202,
            headers={"X-Trace-ID": trace.id},
        )

    def _chat_v2(
        conversation_id: str,
        message: str,
        decision: lookups.NeedsInputForBypass | lookups.NotEligibleForBypass,
        accepted_turn_count: int,
        verzet_offer: lookups.VerzetOffer | None,
        language_level: str,
        today_date: date,
        trace: tracing.Trace,
    ) -> JSONResponse:
        """#169 v2-flow: de deterministische pre-check blijft een 0-call pre-check —
        een onvolledige lookup wordt een aanvullingsvraag (geen intake-call meer);
        pas daarna draait de turn-loop met de provider-adapter in een background job."""
        if isinstance(decision, lookups.NeedsInputForBypass):
            trace.record("route", route="aanvulling", reason="lookup_needs_input")
            answer = lookups.render_clarification(decision)
            # v2-7 (#174): de 0-call aanvullingsbeurt telt ook mee; het antwoord
            # zelf is hier de eerste zichtbare output (== responstijd)
            eerste_output = trace.elapsed_ms()
            _record_performance(
                conversation_id,
                "aanvulling",
                trace,
                precheck_ms=eerste_output,
                llm_calls=0,
                first_output_ms=eerste_output,
            )
            return _direct_response(conversation_id, message, answer, trace, route="aanvulling")
        job_id = _new_job(chat_phases.PHASE_LEES)
        return _spawn_job(
            job_id,
            _run_chat_job_v2(
                job_id,
                LookupTurn(conversation_id, accepted_turn_count, decision, verzet_offer),
                message,
                language_level,
                today_date,
                trace,
                precheck_ms=trace.elapsed_ms(),
            ),
            trace,
            conversation_id,
        )

    @app.post("/chat")
    async def chat(payload: ChatRequest):
        message = payload.message.strip()
        if not message:
            return JSONResponse({"error": "Stuur een vraag mee."}, status_code=400)
        if len(message) > config.MAX_QUESTION_LENGTH:
            return JSONResponse(
                {"error": f"Je vraag is te lang (maximaal {config.MAX_QUESTION_LENGTH} tekens)."},
                status_code=413,
            )
        if not rate_limit_ok(
            state["buckets"],
            payload.client_id.strip() or "unknown",
            config.RATE_LIMIT_PER_HOUR,
            config.RATE_WINDOW_SECONDS,
        ):
            return JSONResponse(
                {"error": "Te veel vragen in één uur. Probeer het later opnieuw."},
                status_code=429,
            )
        conversation_id = payload.conversation_id.strip() or uuid.uuid4().hex
        trace = traces.start(conversation_id)
        today_date = today()
        decision, accepted_turn_count, verzet_offer = _accept_lookup_turn(
            conversation_id, message, today_date
        )
        # #91/#136: herkende lookup met complete data -> direct app-antwoord
        # (0 LLM-calls, géén job/fase), ook midden in een bestaand gesprek
        if isinstance(decision, lookups.ReadyForBypass):
            trace.record("route", route="bypass", reason="regex_lookup")
            answer = lookups.render_answer(decision, payload.language_level)
            route = "bypass" if config.FLOW == "v2" else None
            if config.FLOW == "v2":
                # v2-7 (#174): de 0-call bypass telt ook mee; het antwoord zelf is
                # hier de eerste zichtbare output (== responstijd)
                eerste_output = trace.elapsed_ms()
                _record_performance(
                    conversation_id,
                    "bypass",
                    trace,
                    precheck_ms=eerste_output,
                    llm_calls=0,
                    first_output_ms=eerste_output,
                )
            return _direct_response(conversation_id, message, answer, trace, route=route)
        if config.FLOW == "v2":
            return _chat_v2(
                conversation_id,
                message,
                decision,
                accepted_turn_count,
                verzet_offer,
                payload.language_level,
                today_date,
                trace,
            )
        if config.MISTRAL_API_KEY and config.MISTRAL_AGENT_ID:
            # #85: 202 + job-id; intake + Mistral-call draaien in een background task.
            # de verzet-agent kent het eerdere gesprek niet: nieuwe conversatie met de bypass-feiten
            mistral_conv_id = None if verzet_offer else state["conversations"].get(conversation_id)
            context_lines = context.build_context_lines(
                message,
                today_date,
                category_rules,
                new_conversation=not mistral_conv_id,
                language_level=payload.language_level,
            )
            if verzet_offer:
                context_lines.extend(lookups.verzet_offer_context(verzet_offer))
            job_id = _new_job(phases.PHASE_LEES)
            return _spawn_job(
                job_id,
                _run_chat_job(
                    job_id,
                    LookupTurn(conversation_id, accepted_turn_count, decision, verzet_offer),
                    message,
                    context.add_context(message, context_lines),
                    mistral_conv_id,
                    today_date,
                    payload.language_level,
                    trace,
                ),
                trace,
                conversation_id,
            )
        # stub-mode: synchroon antwoord (handig voor offline development en tests)
        trace.record("route", route="stub", reason="mistral_not_configured")
        return _direct_response(conversation_id, message, stub_answer(message), trace)

    @app.get("/debug")
    async def debug_panel(request: Request):
        if not tracing.local_debug_allowed(request, config.LOCAL_DEBUG_TRACES):
            return JSONResponse({"error": "Niet gevonden."}, status_code=404)
        return FileResponse(config.BASE_DIR / "debug.html")

    @app.get("/debug/traces")
    async def debug_traces(request: Request):
        if not tracing.local_debug_allowed(request, config.LOCAL_DEBUG_TRACES):
            return JSONResponse({"error": "Niet gevonden."}, status_code=404)
        return {"traces": traces.snapshot()}

    @app.get("/debug/performance")
    async def debug_performance(request: Request):
        """v2-7 (#174): de performance-metingen per beurt, opvraagbaar voor
        beheer/analyse achter dezelfde opt-in loopback-gate als de traces —
        zonder database-inzicht in gespreksinhoud (de meting is content-vrij)."""
        if not tracing.local_debug_allowed(request, config.LOCAL_DEBUG_TRACES):
            return JSONResponse({"error": "Niet gevonden."}, status_code=404)
        performance.init_db(db)  # ook zonder FLOW=v2 opvraagbaar (lege tabel)
        return {"performance": performance.turns(db), "summary": performance.summary(db)}

    @app.get("/chat/status/{job_id}")
    async def chat_status(job_id: str):
        """#85: poll-endpoint voor de achtergrond-job van /chat. Geeft status +
        phase terug; bij 'done' ook het antwoord, bij 'error' de foutmelding."""
        job = state["jobs"].get(job_id)
        if not job:
            return JSONResponse({"error": "Onbekende job."}, status_code=404)
        result: dict = {"status": job["status"], "phase": job.get("phase", "")}
        if job.get("route"):
            result["route"] = job["route"]
        if job["status"] == "done":
            result["answer"] = job.get("answer", "")
            result["conversation_id"] = job.get("conversation_id", "")
            if job.get("performance"):
                # v2-7: de content-vrije meting hoort bij het job-overzicht
                result["performance"] = job["performance"]
        elif job["status"] == "error":
            result["error"] = job.get("error", "Er ging iets mis.")
            if job.get("performance"):
                result["performance"] = job["performance"]
        return result

    @app.post("/feedback")
    async def feedback(payload: FeedbackRequest):
        """Content wordt ALLEEN opgeslagen bij duim-omlaag: de feedbackgeschiedenis
        (laatste FEEDBACK_HISTORY_TURNS turns, oudste eerst) plus de laatste turn
        los in question/answer en de toelichting. Bij duim-omhoog alleen een teller."""
        if payload.rating not in ("positive", "negative"):
            return JSONResponse(
                {"error": "rating moet 'positive' of 'negative' zijn."}, status_code=400
            )
        if payload.rating == "negative":
            turns = list(state["history"].get(payload.conversation_id, []))[
                -config.FEEDBACK_HISTORY_TURNS:
            ]
            history = [
                {
                    "question": t["question"],
                    "answer": t["answer"][: config.FEEDBACK_MAX_TEXT_LENGTH],
                }
                for t in turns
            ]
            last = turns[-1] if turns else {}
            store.save_feedback(
                db,
                rating="negative",
                conversation_id=payload.conversation_id,
                question=last.get("question", ""),
                answer=last.get("answer", "")[: config.FEEDBACK_MAX_TEXT_LENGTH],
                text=payload.text[: config.FEEDBACK_MAX_TEXT_LENGTH],
                history=history,
            )
        else:
            store.save_feedback(db, rating="positive")
        store.purge_old(db, config.FEEDBACK_RETENTION_DAYS)
        if config.FLOW == "v2":
            # zelfde purge-cadans voor de conversation-store (v2-6, #173) en de
            # performance-store (v2-7, #174)
            conversation_store.purge_old(db, config.CONVERSATION_RETENTION_DAYS)
            performance.purge_old(db, config.FEEDBACK_RETENTION_DAYS)
        return {"ok": True}

    @app.get("/healthz")
    async def healthz():
        configured = bool(config.MISTRAL_API_KEY and config.MISTRAL_AGENT_ID)
        reachable = False
        if configured:
            # idem: blocking requests.get off-loop (#80)
            reachable = await run_in_threadpool(
                mistral_client.check_reachable,
                api_key=config.MISTRAL_API_KEY,
                base_url=config.MISTRAL_CONVERSATIONS_URL,
            )
        return {
            "status": "ok",
            "mistral_configured": configured,
            "mistral_reachable": reachable,
        }

    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app


app = create_app()
