"""HTTP-tests voor de v2-flow (#169): FLOW=v2 via de bestaande /chat-routes.

Offline: de provider-adapter is de gescripte fake adapter (llm/fake.py).
Toetst: 0-call pre-check (bypass + aanvullingsvraag), turn-loop via 202+status,
fasen uit de eigen events, het foutpad en dat FLOW=v1 ongestoord blijft.
"""

import json
import os
import sys
import tempfile
import time
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import pytest

os.environ["DATABASE_PATH"] = str(Path(tempfile.mkdtemp()) / "import-time.db")
# v2-knowledge (#172): in tests wijst de FTS5-index en de corpus-root naar een
# lege tmp-map, zodat create_app geen echte index over knowledge-documents bouwt.
os.environ["KNOWLEDGE_DB_PATH"] = str(Path(tempfile.mkdtemp()) / "knowledge-fts.db")
os.environ["KNOWLEDGE_CORPUS_ROOT"] = str(Path(tempfile.mkdtemp()) / "leeg-corpus")
os.environ["MISTRAL_API_KEY"] = ""
os.environ["MISTRAL_AGENT_ID"] = ""

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from feedback import tracing  # noqa: E402
from chat import phases as chat_phases  # noqa: E402
from llm import events  # noqa: E402
from llm import fake  # noqa: E402
from web import config  # noqa: E402
from web.main import create_app  # noqa: E402


@pytest.fixture
def open_clients() -> Iterator[list[TestClient]]:
    """TestClients met één blijvende event loop; bij einde van de test sluiten.
    Zonder context krijgt elk request een eigen loop, waardoor een background
    chat-job kan stranden."""
    opened: list[TestClient] = []
    yield opened
    while opened:
        opened.pop().__exit__(None, None, None)


def make_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    open_clients: list[TestClient],
    chat_fn: events.ChatFn | None = None,
    script: Sequence[Any] | None = None,
    flow: str = "v2",
) -> TestClient:
    """TestClient met FLOW=flow. Standaard de demo-fake-adapter; geef `chat_fn`
    of `script` (een scripted_chat-script) voor een eigen fake adapter."""
    monkeypatch.setattr(config, "FLOW", flow)
    if chat_fn is None and script is not None:
        chat_fn = fake.scripted_chat(script)
    app = create_app(db_path=str(tmp_path / "test.db"), v2_chat_fn=chat_fn)
    client = TestClient(app)
    client.__enter__()
    open_clients.append(client)
    return client


def _poll(client: TestClient, job_id: str, timeout: float = 10.0) -> tuple[dict, list[str]]:
    """Poll /chat/status tot done/error; geef (eindbody, observed fasen)."""
    deadline = time.time() + timeout
    seen: list[str] = []
    while time.time() < deadline:
        body = client.get(f"/chat/status/{job_id}").json()
        if body.get("phase"):
            if not seen or seen[-1] != body["phase"]:
                seen.append(body["phase"])
        if body["status"] in ("done", "error"):
            return body, seen
        time.sleep(0.01)
    raise AssertionError(f"job {job_id} werd niet done binnen {timeout}s")


def test_v2_bypass_is_0_call_direct_200(tmp_path, monkeypatch, open_clients):
    calls = []

    def spy(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        calls.append(1)
        yield events.Done("mag niet gebeuren")

    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=spy)
    resp = client.post("/chat", json={"message": "In welke categorie rijdt een jongen uit 2015?", "client_id": "c"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["route"] == "bypass"
    assert "Categorie" in body["answer"]
    assert calls == []  # pre-check = 0 LLM-calls


def test_v2_aanvullingsvraag_zonder_intake_call(tmp_path, monkeypatch, open_clients):
    client = make_client(tmp_path, monkeypatch, open_clients)
    resp = client.post("/chat", json={"message": "Welk verzet mag ik?", "client_id": "c"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["route"] == "aanvulling"
    # #175: de aanvulingsvraag gebruikt dezelfde kale geboortejaar-vraag als de
    # sturende systeemprompt ("In welk jaar is hij/zij geboren?")
    assert "geboren" in body["answer"]
    # de follow-up voltooit de lookup als 0-call bypass (zelfde gesprek)
    resp2 = client.post(
        "/chat",
        json={"message": "2015", "client_id": "c", "conversation_id": body["conversation_id"]},
    )
    assert resp2.status_code == 200
    assert resp2.json()["route"] == "bypass"
    assert "Categorie" in resp2.json()["answer"]


def test_v2_inhoudelijke_vraag_draait_turn_loop_met_fake_adapter(tmp_path, monkeypatch, open_clients):
    client = make_client(tmp_path, monkeypatch, open_clients)  # demo_adapter
    resp = client.post("/chat", json={"message": "Hoe zit het met de verzekering?", "client_id": "c"})
    assert resp.status_code == 202
    body, _seen = _poll(client, resp.json()["job_id"])
    assert body["status"] == "done"
    assert body["route"] == "agent"
    assert "FAKE v2-adapter" in body["answer"]
    assert body["phase"] == chat_phases.PHASE_KLAAR
    # tussentijdse fasen uit de eigen events dekt de langzame-adapter-test hieronder


def test_v2_fasen_volgen_tool_en_tekst_events(tmp_path, monkeypatch, open_clients):
    def slow_chat(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        if len(turns) == 1:
            yield events.ToolCall("call-1", "bereken_verzet", "{}")
            time.sleep(0.3)  # laat de poll de tool-fase zien
        else:
            yield events.TextDelta("Het verzet is doorgerekend.")
            time.sleep(0.3)
            yield events.Done()

    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=slow_chat)

    resp = client.post("/chat", json={"message": "verzet van mijn fiets", "client_id": "c"})
    assert resp.status_code == 202
    body, seen = _poll(client, resp.json()["job_id"])
    assert body["status"] == "done"
    assert body["route"] == "agent"
    assert chat_phases.PHASE_VERZET in seen
    assert chat_phases.PHASE_OPSTELLEN in seen
    assert seen[-1] == chat_phases.PHASE_KLAAR


def test_v2_foutpad_geeft_nette_foutmelding(tmp_path, monkeypatch, open_clients):
    script = [[events.Error("de provider is onbereikbaar")]]
    client = make_client(tmp_path, monkeypatch, open_clients, script=script)
    resp = client.post("/chat", json={"message": "hoe zit het met X?", "client_id": "c"})
    assert resp.status_code == 202
    body, seen = _poll(client, resp.json()["job_id"])
    assert body["status"] == "error"
    assert body["phase"] == chat_phases.PHASE_FOUT
    assert "Er ging iets mis" in body["error"]
    assert "onbereikbaar" in body["error"]
    assert seen[-1] == chat_phases.PHASE_FOUT


def test_v2_gestrande_beurt_geeft_foutmelding(tmp_path, monkeypatch, open_clients):
    def gestrand(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        yield events.TextDelta("half antwoord…")
        raise ConnectionError("stream weg")

    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=gestrand)

    resp = client.post("/chat", json={"message": "vraag", "client_id": "c"})
    body, _ = _poll(client, resp.json()["job_id"])
    assert body["status"] == "error"
    assert "Er ging iets mis" in body["error"]
    assert "stream strandde" in body["error"]


def test_v2_iteratieplafond_in_de_chat(tmp_path, monkeypatch, open_clients):
    script = [[events.ToolCall(f"c{i}", "bereken_verzet", "{}")] for i in range(10)]
    client = make_client(tmp_path, monkeypatch, open_clients, script=script)
    monkeypatch.setattr(config, "TURN_MAX_ITERATIONS", 2)
    resp = client.post("/chat", json={"message": "blijf tools aanroepen", "client_id": "c"})
    body, _ = _poll(client, resp.json()["job_id"])
    assert body["status"] == "error"
    assert "iteratieplafond" in body["error"]


def test_v2_agent_gebruikt_corpus_tools_uit_eigen_fts5_index(tmp_path, monkeypatch, open_clients):
    """#172: de enkele agent krijgt de sturende prompt + alle tools; een gescripte
    zoek_knwu-aanroep levert treffers uit de eigen FTS5-index (route `agent`)."""
    from knowledge import index as knowledge_index

    root = tmp_path / "corpus"
    (root / "knwu").mkdir(parents=True)
    (root / "knwu" / "TITEL_20 - TESTHOOFDSTUK.md").write_text(
        "# TESTHOOFDSTUK\n\nVerzekering is verplicht bij deelname aan KNWU-wedstrijden.\n",
        encoding="utf-8",
    )
    kdb = tmp_path / "knowledge-fts.db"
    knowledge_index.build_index(kdb, root)
    monkeypatch.setattr(config, "KNOWLEDGE_DB_PATH", str(kdb))
    monkeypatch.setattr(config, "KNOWLEDGE_CORPUS_ROOT", str(root))

    seen_systems = []

    def script(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        seen_systems.append(system)
        names = [t.name for t in tools]
        assert names == ["zoek_knwu", "zoek_regio", "zoek_club", "zoek_archief", "lees_document", "bereken_verzet"]
        if len(turns) == 1:
            yield events.ToolCall("z1", "zoek_knwu", '{"query": "verzekering KNWU wedstrijd verplicht"}')
            time.sleep(0.3)  # laat de poll de zoek-fase zien
        else:
            hits = json.loads(turns[-1].content)
            document = hits["hits"][0]["document"]
            yield events.TextDelta(f"Ja, volgens {document} is een verzekering verplicht.")
            time.sleep(0.3)
            yield events.Done()

    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=fake.scripted_chat(script))
    resp = client.post("/chat", json={"message": "Moet ik verzekerd zijn bij een KNWU-wedstrijd?", "client_id": "c"})
    assert resp.status_code == 202
    body, seen = _poll(client, resp.json()["job_id"])
    assert body["status"] == "done"
    assert body["route"] == "agent"
    assert "TITEL_20 - TESTHOOFDSTUK.md" in body["answer"]
    assert chat_phases.PHASE_ZOEK in seen  # de corpus-tool gaf de zoek-fase
    # de sturende systeemprompt ging mee naar de adapter
    assert "zoek_archief" in seen_systems[0] and "bronvolgorde" in seen_systems[0].lower()
    # #175: de datumregel zit in de v2-system prompt (nodig voor date-afhankelijke antwoorden)
    assert "Vandaag is het" in seen_systems[0]


def test_v2_verzetvraag_gaat_door_bereken_verzet_tool(tmp_path, monkeypatch, open_clients):
    """#172: bereken_verzet werkt als tool van de ene agent (hergebruik deterministische kern)."""
    args = json.dumps({
        "birth_year": 2012, "gender": "jongens", "chainring": 50,
        "smallest_sprocket": 11, "largest_sprocket": 28,
        "tire_width_mm": 28, "rim_diameter_mm": 622,
    })

    def script(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        if len(turns) == 1:
            yield events.ToolCall("v1", "bereken_verzet", args)
            time.sleep(0.3)  # laat de poll de verzet-fase zien
        else:
            result = json.loads(turns[-1].content)
            yield events.TextDelta(
                f"Zwaarste verzet {result['current']['heaviest_gear_m']} m, "
                f"max toegestaan {result['limit_m']} m: te zwaar."
            )
            time.sleep(0.3)
            yield events.Done()

    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=fake.scripted_chat(script))
    resp = client.post("/chat", json={"message": "Is 50/11-28 te zwaar voor een jongen uit 2012?", "client_id": "c"})
    assert resp.status_code == 202
    body, seen = _poll(client, resp.json()["job_id"])
    assert body["status"] == "done"
    assert "9.68" in body["answer"] and "6.7" in body["answer"]
    assert chat_phases.PHASE_VERZET in seen


def test_v2_agent_beurt_krijgt_bericht_contextregels_zoals_v1(tmp_path, monkeypatch, open_clients):
    """#175: net als in v1 gaan de bericht-contextregels (categorie bij een
    geboortejaar, geslacht bij "zoon") onder het user-bericht mee de turn-loop in."""

    seen_turns: list[Sequence[events.Turn]] = []

    def spy(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        seen_turns.append(list(turns))
        yield events.Done("antwoord")

    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=spy)
    resp = client.post(
        "/chat",
        json={
            "message": (
                "Mijn zoon is geboren in 2011. Zijn fiets heeft een kettingblad van 42, "
                "een cassette 12-28 en banden 28-622. Mag hij hiermee een wegwedstrijd rijden?"
            ),
            "client_id": "c",
        },
    )
    assert resp.status_code == 202
    body, _ = _poll(client, resp.json()["job_id"])
    assert body["status"] == "done"
    assert body["route"] == "agent"
    user_turn = seen_turns[0][-1]
    assert isinstance(user_turn, events.UserTurn)
    assert "Contextregels van de app" in user_turn.content
    assert "Geboortejaar 2011" in user_turn.content
    assert "Geslacht: jongens" in user_turn.content
    # taalniveau en datum staan in de system prompt, niet in het user-bericht
    assert "taalniveau" not in user_turn.content


def test_v1_flow_blijft_ongestoord(tmp_path, monkeypatch, open_clients):
    # FLOW=v1 (default): zonder Mistral-config = stub-mode, direct 200 zonder job
    # en zonder v2-adapter; de v2-branch wordt niet genomen.
    client = make_client(tmp_path, monkeypatch, open_clients, flow="v1")
    resp = client.post("/chat", json={"message": "Hoe zit het met de verzekering?", "client_id": "c"})
    assert resp.status_code == 200
    assert "STUB" in resp.json()["answer"]
    assert "route" not in resp.json()  # v1-200 heeft geen route-veld


def test_v1_bypass_heeft_geen_route_veld(tmp_path, monkeypatch, open_clients):
    client = make_client(tmp_path, monkeypatch, open_clients, flow="v1")
    resp = client.post("/chat", json={"message": "In welke categorie rijdt een jongen uit 2015?", "client_id": "c"})
    assert resp.status_code == 200
    assert "route" not in resp.json()
    assert "Categorie" in resp.json()["answer"]


def test_v2_vervolgvraag_krijgt_eerdere_beurten_mee(tmp_path, monkeypatch, open_clients):
    """#173: de tweede beurt van hetzelfde gesprek krijgt de eerdere beurten uit
    de conversation-store mee als UserTurn/AssistantTurn — vervolgvragen houden
    context zonder enige platformconversatie-id."""
    calls: list[list[events.Turn]] = []

    def spy(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        calls.append(list(turns))
        yield events.TextDelta(f"antwoord {len(calls)}")
        yield events.Done()

    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=spy)
    resp1 = client.post("/chat", json={"message": "eerste vraag", "client_id": "c"})
    assert resp1.status_code == 202
    body1, _ = _poll(client, resp1.json()["job_id"])
    assert body1["status"] == "done"
    conv_id = body1["conversation_id"]

    resp2 = client.post("/chat", json={"message": "tweede vraag", "client_id": "c", "conversation_id": conv_id})
    assert resp2.status_code == 202
    body2, _ = _poll(client, resp2.json()["job_id"])
    assert body2["status"] == "done"

    assert len(calls[0]) == 1  # eerste beurt: alleen de nieuwe vraag
    assert len(calls[1]) == 3  # tweede beurt: vraag 1, antwoord 1, vraag 2
    eerste_vraag, eerste_antwoord, tweede_vraag = calls[1]
    assert isinstance(eerste_vraag, events.UserTurn) and eerste_vraag.content == "eerste vraag"
    assert isinstance(eerste_antwoord, events.AssistantTurn) and eerste_antwoord.content == "antwoord 1"
    assert isinstance(tweede_vraag, events.UserTurn) and tweede_vraag.content == "tweede vraag"


def test_v2_geschiedenis_overleeft_herstart(tmp_path, monkeypatch, open_clients):
    """#173: het gesprek blijft begrijpelijk na herstart van de app — de
    geschiedenis komt uit de store, niet uit het geheugen."""
    calls: list[list[events.Turn]] = []

    def spy(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        calls.append(list(turns))
        yield events.TextDelta(f"antwoord {len(calls)}")
        yield events.Done()

    client1 = make_client(tmp_path, monkeypatch, open_clients, chat_fn=spy)
    resp1 = client1.post("/chat", json={"message": "eerste vraag", "client_id": "c"})
    body1, _ = _poll(client1, resp1.json()["job_id"])
    assert body1["status"] == "done"

    # herstart: nieuwe app-instantie op dezelfde database
    client2 = make_client(tmp_path, monkeypatch, open_clients, chat_fn=spy)
    resp2 = client2.post(
        "/chat",
        json={"message": "tweede vraag", "client_id": "c", "conversation_id": body1["conversation_id"]},
    )
    assert resp2.status_code == 202
    body2, _ = _poll(client2, resp2.json()["job_id"])
    assert body2["status"] == "done"
    assert len(calls[1]) == 3
    assert isinstance(calls[1][0], events.UserTurn) and calls[1][0].content == "eerste vraag"
    assert isinstance(calls[1][1], events.AssistantTurn) and calls[1][1].content == "antwoord 1"


# --- performance-meting per beurt (v2-7, #174) ---


def test_v2_performance_meting_na_agent_beurt(tmp_path, monkeypatch, open_clients):
    from feedback import performance

    client = make_client(tmp_path, monkeypatch, open_clients)  # demo_adapter
    resp = client.post("/chat", json={"message": "Hoe zit het met de verzekering?", "client_id": "c"})
    body, _ = _poll(client, resp.json()["job_id"])
    assert body["status"] == "done"
    # het job-overzicht (/chat/status) draagt de content-vrije meting mee
    assert body["performance"]["route"] == "agent"
    assert body["performance"]["llm_calls"] == 1
    assert body["performance"]["ok"] is True
    assert body["performance"]["total_ms"] > 0.0
    rows = performance.turns(str(tmp_path / "test.db"))
    assert len(rows) == 1
    row = rows[0]
    assert row["route"] == "agent"
    assert row["ok"] == 1
    assert row["llm_calls"] == 1  # de demo-adapter antwoordt in één chat-call
    assert row["total_ms"] > 0.0
    assert row["precheck_ms"] is not None
    assert row["first_output_ms"] is not None
    # zonder echte provider geen usage: kolommen blijven leeg, niet 0
    assert row["prompt_tokens"] is None and row["completion_tokens"] is None


def test_v2_performance_bypass_en_aanvulling_zijn_0_call_beurten(tmp_path, monkeypatch, open_clients):
    from feedback import performance

    client = make_client(tmp_path, monkeypatch, open_clients)
    resp = client.post(
        "/chat", json={"message": "In welke categorie rijdt een jongen uit 2015?", "client_id": "c"}
    )
    assert resp.status_code == 200
    resp2 = client.post("/chat", json={"message": "Welk verzet mag ik?", "client_id": "c"})
    assert resp2.status_code == 200
    rows = performance.turns(str(tmp_path / "test.db"))
    assert sorted(r["route"] for r in rows) == ["aanvulling", "bypass"]
    assert all(r["llm_calls"] == 0 for r in rows)
    assert all(r["ok"] == 1 for r in rows)
    assert all(r["total_ms"] is not None for r in rows)
    # het directe antwoord is hier de eerste zichtbare output (== responstijd)
    assert all(r["first_output_ms"] is not None for r in rows)


def test_v2_performance_mislukte_beurt_ok_0(tmp_path, monkeypatch, open_clients):
    from feedback import performance

    client = make_client(
        tmp_path, monkeypatch, open_clients, script=[[events.Error("provider weg")]]
    )
    resp = client.post("/chat", json={"message": "Hoe zit het met de verzekering?", "client_id": "c"})
    body, _ = _poll(client, resp.json()["job_id"])
    assert body["status"] == "error"
    assert body["performance"]["ok"] is False  # ook in het job-overzicht
    rows = performance.turns(str(tmp_path / "test.db"))
    assert len(rows) == 1
    assert rows[0]["ok"] == 0
    assert rows[0]["route"] == "agent"


def test_v2_performance_trace_event_is_content_vrij(tmp_path, monkeypatch, open_clients):
    VRAAG = "uniekevraag-perf-trace-789"

    def chat(system, turns, tools):
        yield events.TextDelta("antwoord")
        yield events.Done()

    monkeypatch.setattr(config, "FLOW", "v2")
    monkeypatch.setattr(config, "LOCAL_DEBUG_TRACES", True)
    app = create_app(db_path=str(tmp_path / "test.db"), v2_chat_fn=fake.scripted_chat(chat))
    client = TestClient(app, base_url="http://127.0.0.1", client=("127.0.0.1", 50000))
    client.__enter__()
    open_clients.append(client)
    resp = client.post("/chat", json={"message": VRAAG, "client_id": "c"})
    _poll(client, resp.json()["job_id"])
    snapshot = json.dumps(client.get("/debug/traces").json()["traces"])
    assert "performance" in snapshot  # de meting zit in de trace
    assert VRAAG not in snapshot and "antwoord" not in snapshot


def test_v2_debug_performance_geeft_metingen_en_samenvatting(tmp_path, monkeypatch, open_clients):
    monkeypatch.setattr(config, "FLOW", "v2")
    monkeypatch.setattr(config, "LOCAL_DEBUG_TRACES", True)
    app = create_app(db_path=str(tmp_path / "test.db"))
    client = TestClient(app, base_url="http://127.0.0.1", client=("127.0.0.1", 50000))
    client.__enter__()
    open_clients.append(client)
    resp = client.post(
        "/chat", json={"message": "In welke categorie rijdt een jongen uit 2015?", "client_id": "c"}
    )
    assert resp.status_code == 200
    data = client.get("/debug/performance").json()
    assert len(data["performance"]) == 1
    assert data["summary"]["count"] == 1
    assert data["performance"][0]["route"] == "bypass"


def test_v2_traces_bevatten_geen_gespreksinhoud(tmp_path, monkeypatch, open_clients):
    """#173: ook met de conversation-store staan vraag- en antwoordteksten niet
    in de traces (zelfde privacy-afspraak als de feedback-store, #149)."""
    VRAAG = "uniekevraag-in-de-trace-123"
    ANTWOORD = "uniekantwoord-in-de-trace-456"

    def chat(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        yield events.TextDelta(ANTWOORD)
        yield events.Done()

    stores = []

    class SpyStore(tracing.TraceStore):
        def __init__(self, enabled: bool):
            super().__init__(enabled)
            stores.append(self)

    monkeypatch.setattr(tracing, "TraceStore", SpyStore)
    monkeypatch.setattr(config, "LOCAL_DEBUG_TRACES", True)
    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=chat)
    resp = client.post("/chat", json={"message": VRAAG, "client_id": "c"})
    assert resp.status_code == 202
    body, _ = _poll(client, resp.json()["job_id"])
    assert body["status"] == "done"

    snapshot = json.dumps([store.snapshot() for store in stores])
    assert VRAAG not in snapshot
    assert ANTWOORD not in snapshot


def test_v2_purge_bij_feedback_post_verwijdert_oude_gesprekken(tmp_path, monkeypatch, open_clients):
    """#173: zelfde purge-cadans als de feedback-store — bij opstarten én bij
    elke feedback-POST, dus ook terwijl het proces doorloopt."""
    from chat import conversation_store as cstore
    from datetime import datetime, timedelta, timezone
    import sqlite3 as s3

    client = make_client(tmp_path, monkeypatch, open_clients)
    db = str(tmp_path / "test.db")
    old = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
    with s3.connect(db) as conn:
        conn.execute(
            "INSERT INTO conversation_turns (conversation_id, seq, question, answer, timestamp)"
            " VALUES ('oud', 1, 'oude vraag', 'oud antwoord', ?)",
            (old,),
        )
    assert len(cstore.turns(db, "oud")) == 1
    client.post("/feedback", json={"rating": "positive"})
    assert cstore.turns(db, "oud") == []


def test_v2_periodieke_purge_verwijdert_oude_gesprekken_zonder_feedback(tmp_path, monkeypatch, open_clients):
    """#173: de retentie mag niet afhangen van feedback-POST's — de purge-lus
    draait periodiek (PURGE_INTERVAL_SECONDS), ook als niemand feedback geeft."""
    from chat import conversation_store as cstore
    from datetime import datetime, timedelta, timezone
    import sqlite3 as s3

    monkeypatch.setattr(config, "PURGE_INTERVAL_SECONDS", 0.1)
    client = make_client(tmp_path, monkeypatch, open_clients)
    db = str(tmp_path / "test.db")
    old = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    with s3.connect(db) as conn:
        conn.execute(
            "INSERT INTO conversation_turns (conversation_id, seq, question, answer, timestamp)"
            " VALUES ('oud', 1, 'oude vraag', 'oud antwoord', ?)",
            (old,),
        )
    deadline = time.time() + 5
    while time.time() < deadline and cstore.turns(db, "oud"):
        time.sleep(0.05)
    assert cstore.turns(db, "oud") == []


def test_v2_opgeslagen_antwoord_is_gekapd_op_2000_tekens(tmp_path, monkeypatch, open_clients):
    """#173: zelfde tekstlimiet als de feedbackgeschiedenis (FEEDBACK_MAX_TEXT_LENGTH)."""
    from chat import conversation_store as cstore

    def lang(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        yield events.TextDelta("x" * 5000)
        yield events.Done()

    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=lang)
    resp = client.post("/chat", json={"message": "vraag", "client_id": "c"})
    body, _ = _poll(client, resp.json()["job_id"])
    assert body["status"] == "done"
    db = str(tmp_path / "test.db")
    turns = cstore.turns(db, body["conversation_id"])
    assert len(turns) == 1
    assert len(turns[0]["answer"]) == 2000


def test_v2_bypass_en_aanvullingsbeurten_staan_in_de_geschiedenis(tmp_path, monkeypatch, open_clients):
    """#173: 'alle beurten' — ook directe 200-beurten (aanvullingsvraag, bypass)
    worden opgeslagen en als geschiedenis aan de turn-loop meegegeven."""
    calls: list[list[events.Turn]] = []

    def spy(system: str, turns: Sequence[events.Turn], tools: Sequence[events.ToolSpec]) -> Iterator[events.Event]:
        calls.append(list(turns))
        yield events.TextDelta("agent-antwoord")
        yield events.Done()

    client = make_client(tmp_path, monkeypatch, open_clients, chat_fn=spy)
    resp1 = client.post("/chat", json={"message": "Welk verzet mag ik?", "client_id": "c"})
    assert resp1.status_code == 200  # aanvullingsvraag, 0-call
    conv_id = resp1.json()["conversation_id"]
    resp2 = client.post("/chat", json={"message": "En hoe zit het met de verzekering?", "client_id": "c", "conversation_id": conv_id})
    assert resp2.status_code == 202
    body, _ = _poll(client, resp2.json()["job_id"])
    assert body["status"] == "done"
    # geschiedenis: aanvullingsvraag + het aanvullingsantwoord, dan de nieuwe beurt
    assert len(calls[0]) == 3
    assert isinstance(calls[0][0], events.UserTurn) and calls[0][0].content == "Welk verzet mag ik?"
    assert isinstance(calls[0][1], events.AssistantTurn) and "geboren" in calls[0][1].content
