"""Routecontract (#107, #117): één tabel voor bypass, direct-verzet of inhoudelijke route.

Elke regel in fixtures/routecontract.yaml is een gesprek; de test speelt het via
POST /chat af met een nep-Mistral (v1) of een fake provider-adapter (flow: v2, #169)
en controleert de route van elke beurt. Alleen de route wordt getoetst, niet de
antwoordtekst.
"""

import os
import sys
import tempfile
from datetime import date
from pathlib import Path

import pytest
import yaml

os.environ["DATABASE_PATH"] = str(Path(tempfile.mkdtemp()) / "import-time.db")
os.environ["MISTRAL_API_KEY"] = ""
os.environ["MISTRAL_AGENT_ID"] = ""

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from llm import events  # noqa: E402
from web import config  # noqa: E402
from web import intake  # noqa: E402
from web import mistral_client  # noqa: E402
from web.main import create_app  # noqa: E402

CONTRACT = yaml.safe_load((Path(__file__).parent / "fixtures" / "routecontract.yaml").read_text("utf-8"))
RULES = CONTRACT["regels"]


def _wait_for_job(client: TestClient, job_id: str, timeout: float = 30.0) -> dict:
    import time

    deadline = time.time() + timeout
    while time.time() < deadline:
        body = client.get(f"/chat/status/{job_id}").json()
        if body["status"] in ("done", "error"):
            return body
        time.sleep(0.01)
    raise AssertionError(f"job {job_id} werd niet done binnen {timeout}s")


def _install_fake_mistral(monkeypatch) -> tuple[list[dict], list[dict], dict]:
    """Mistral-mode met nep-intake en nep-agents; geef (intake-calls, agent-calls, intake-velden).

    De nep-intake geeft de velden die de beurt als `intake` meegeeft; zonder
    `intake` een neutraal resultaat (domein onbekend, confidence 0)."""
    intake_calls: list[dict] = []
    agent_calls: list[dict] = []
    turn_intake: dict = {}

    def classify_message(**kwargs):
        intake_calls.append(kwargs)
        return {**intake.FALLBACK, **turn_intake}

    def stream_answer(**kwargs):
        agent_calls.append(kwargs)
        return "mistral-conv-1", "antwoord"

    monkeypatch.setattr(config, "MISTRAL_API_KEY", "test-key")
    monkeypatch.setattr(config, "MISTRAL_AGENT_ID", "router-id")
    monkeypatch.setattr(config, "EXPERT_AGENT_IDS", {"knwu": "knwu-id", "verzet": "verzet-id"})
    monkeypatch.setattr(intake, "classify_message", classify_message)
    monkeypatch.setattr(mistral_client, "stream_answer", stream_answer)
    monkeypatch.setattr(mistral_client, "answer_question", stream_answer)
    return intake_calls, agent_calls, turn_intake


def _install_fake_v2(monkeypatch) -> tuple[object, list[int]]:
    """v2-mode (#169): FLOW=v2 met een fake provider-adapter; geef (chat_fn, adapter-calls)."""
    v2_calls: list[int] = []

    def chat(system, turns, tools):
        v2_calls.append(len(turns))
        yield events.TextDelta("v2 fake antwoord")
        yield events.Done()

    monkeypatch.setattr(config, "FLOW", "v2")
    return chat, v2_calls


@pytest.mark.parametrize("rule", RULES, ids=[rule["id"] for rule in RULES])
def test_routecontract(rule, tmp_path, monkeypatch):
    today = rule.get("vandaag", CONTRACT["vandaag"])
    if rule.get("flow") == "v2":
        chat_fn, v2_calls = _install_fake_v2(monkeypatch)
        client = TestClient(
            create_app(db_path=str(tmp_path / "t.db"), today=lambda: today, v2_chat_fn=chat_fn)
        )
        with client:
            _play_rule(client, rule, [], [], {}, v2_calls=v2_calls)
        return
    intake_calls, agent_calls, turn_intake = _install_fake_mistral(monkeypatch)
    # Eén blijvende event loop: background jobs stranden niet als een request-loop sluit.
    client = TestClient(create_app(db_path=str(tmp_path / "t.db"), today=lambda: today))
    with client:
        _play_rule(client, rule, intake_calls, agent_calls, turn_intake)


def _play_rule(
    client: TestClient,
    rule: dict,
    intake_calls: list[dict],
    agent_calls: list[dict],
    turn_intake: dict,
    v2_calls: list[int] | None = None,
) -> None:
    conversation_id = None
    for number, turn in enumerate(rule["beurten"], start=1):
        label = f"{rule['id']} beurt {number}: {turn['vraag']!r}"
        turn_intake.clear()
        turn_intake.update(turn.get("intake", {}))
        intake_before, agent_before = len(intake_calls), len(agent_calls)
        v2_before = len(v2_calls) if v2_calls is not None else 0
        payload = {"message": turn["vraag"], "client_id": "test-client"}
        if conversation_id:
            payload["conversation_id"] = conversation_id
        resp = client.post("/chat", json=payload)
        assert resp.status_code in (200, 202), f"{label}: {resp.text}"
        if resp.status_code == 200:
            # v1-200 heeft geen route-veld (altijd bypass); v2 (#169) wel
            route = resp.json().get("route", "bypass")
            conversation_id = resp.json()["conversation_id"]
            status = None
        else:
            status = _wait_for_job(client, resp.json()["job_id"])
            assert status["status"] == "done", f"{label}: {status}"
            if v2_calls is not None:
                route = status["route"]  # v2: 'agent' (of 'bypass') blijft zoals het is
            else:
                route = status["route"] if status["route"] in ("bypass", "direct-verzet") else "inhoudelijk"
            conversation_id = status["conversation_id"]
        assert route == turn["route"], f"{label}: verwachtte {turn['route']}, kreeg {route}"
        if v2_calls is not None:
            # #169: pre-check-routes zijn 0-call (adapter niet aangeroepen),
            # een agent-route draait precies één turn-loop-call
            if turn["route"] in ("bypass", "aanvulling"):
                assert resp.status_code == 200, f"{label}: pre-check moet direct 200 geven"
                assert len(v2_calls) == v2_before, f"{label}: pre-check deed een adapter-call"
            else:
                assert resp.status_code == 202, f"{label}: agent-route moet 202 geven"
                assert len(v2_calls) == v2_before + 1, f"{label}: turn-loop niet aangeroepen"
                assert status["route"] == "agent", f"{label}: v2-route is 'agent', kreeg {status['route']}"
            continue
        if turn["route"] == "direct-verzet":
            assert len(intake_calls) == intake_before, f"{label}: direct-verzet deed een intake-call"
            continue
        if turn["route"] != "bypass":
            continue
        assert len(agent_calls) == agent_before, f"{label}: bypass startte een agentgesprek"
        if "intake" not in turn:
            assert resp.status_code == 200, f"{label}: regex-bypass moet synchroon 200 geven"
            assert len(intake_calls) == intake_before, f"{label}: regex-bypass deed een LLM-call"
        else:
            assert len(intake_calls) - intake_before <= 1, f"{label}: meer dan één intake-call"
