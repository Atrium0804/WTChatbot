"""Tests voor de tools van de enkele v2-agent (#172): corpus-tools + bereken_verzet.

Offline: de corpus-tools draaien tegen een fixture-FTS5-index in tmp_path; de
prompt-sturing en het tool-gebruik worden getestet via de gescripte fake adapter
(bronvolgorde), plus een smoke-test tegen het echte model (skip zonder MISTRAL_API_KEY).
"""

import json
import os
import sys
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chat import agent as chat_agent  # noqa: E402
from chat import tools as chat_tools  # noqa: E402
from chat import turn_loop  # noqa: E402
from domain import knwu_categories  # noqa: E402
from knowledge import index as knowledge_index  # noqa: E402
from llm import events  # noqa: E402
from llm import fake  # noqa: E402

RULES = knwu_categories.load_rules()
YEAR = 2026


@pytest.fixture()
def fts_db(tmp_path: Path) -> Path:
    """Mini-corpus + FTS5-index in tmp_path; geeft het db-pad terug."""
    root = tmp_path / "knowledge-documents"
    (root / "knwu").mkdir(parents=True)
    (root / "knwu" / "TITEL_20 - HOOFDSTUK 1.md").write_text(
        "# WEDSTRIJDEN ALGEMEEN\n\n"
        "Maximaal toegestaan verzet wegwielrennen jeugd U12: 5,90 meter (art. 20.1.007).\n"
        "Verzekering is verplicht bij deelname aan KNWU-wedstrijden.\n",
        encoding="utf-8",
    )
    (root / "regio").mkdir(parents=True)
    (root / "regio" / "MNC Reglement Veldrijden 2026.md").write_text(
        "# MNC Veldrijden\n\nDe MNC veldritcompetitie start om 10:00 uur op zaterdag.\n",
        encoding="utf-8",
    )
    (root / "club").mkdir(parents=True)
    (root / "club" / "Trainingen.md").write_text(
        "# Trainingen\n\nJeugdtraining is op dinsdag en donderdag van 18:00 tot 19:30 uur.\n",
        encoding="utf-8",
    )
    (root / "archief").mkdir(parents=True)
    (root / "archief" / "TITEL_20-Jeugdwielrennen_20250921.md").write_text(
        "# OUDE VERSIE Titel 20 (2025)\n\nIn 2025 was het maximaal verzet voor U12 nog 6,10 meter.\n",
        encoding="utf-8",
    )
    db = tmp_path / "knowledge-fts.db"
    knowledge_index.build_index(db, root)
    return db


def _call(name: str, arguments: str = "{}", call_id: str = "call-1") -> events.ToolCall:
    return events.ToolCall(call_id=call_id, name=name, arguments=arguments)


def _run_tool(db: Path, call: events.ToolCall) -> str:
    return chat_tools.execute_tool(call, db_path=db, year=YEAR, rules=RULES)


# --- tool-specs ------------------------------------------------------------


def test_tool_specs_bevatten_vier_corpus_tools_lees_document_en_bereken_verzet():
    specs = chat_tools.tool_specs()
    names = [spec.name for spec in specs]
    assert names == ["zoek_knwu", "zoek_regio", "zoek_club", "zoek_archief", "lees_document", "bereken_verzet"]
    assert list(chat_tools.tool_names()) == names  # tool_names is consistent met de specs
    for spec in chat_tools.tool_specs()[:4]:
        assert spec.parameters["required"] == ["query"]
        assert spec.parameters["properties"]["query"]["type"] == "string"
    assert chat_tools.tool_specs()[4].parameters["required"] == ["document"]  # lees_document (#176)
    assert "birth_year" in chat_tools.tool_specs()[5].parameters["required"]


def test_elke_zoek_tool_beschrijft_zijn_bronvolgorde():
    specs = {spec.name: spec.description for spec in chat_tools.tool_specs()}
    assert "ALLEEN" in specs["zoek_knwu"] and "KNWU" in specs["zoek_knwu"]
    assert "EERST" in specs["zoek_regio"] and "zoek_knwu" in specs["zoek_regio"]
    assert "ALLEEN" in specs["zoek_club"]
    assert "ALLEEN" in specs["zoek_archief"] and "wijzigingsvragen" in specs["zoek_archief"]


# --- corpus-tools: dispatch en corpus-scoping -------------------------------


def test_zoek_knwu_vindt_alleen_knwu_documenten(fts_db):
    result = json.loads(_run_tool(fts_db, _call("zoek_knwu", '{"query": "maximaal toegestaan verzet U12 wegwielrennen"}')))
    assert result["corpus"] == "knwu"
    assert result["hits"], "verwacht treffers in het knwu-corpus"
    assert all(h["document"].endswith(".md") for h in result["hits"])
    assert any("5,90" in h["snippet"] for h in result["hits"])
    assert all("Trainingen" not in h["document"] for h in result["hits"])
    doc = result["hits"][0]
    assert set(doc.keys()) == {"document", "version", "snippet", "kopjespad"}  # #175: kopjespad per chunk


def test_zoek_regio_club_en_archief_scoping(fts_db):
    regio = json.loads(_run_tool(fts_db, _call("zoek_regio", '{"query": "veldritcompetitie startijd zaterdag"}')))
    assert regio["hits"] and any("MNC" in h["document"] for h in regio["hits"])
    club = json.loads(_run_tool(fts_db, _call("zoek_club", '{"query": "wanneer is de jeugdtraining"}')))
    assert club["hits"] and any("Trainingen" in h["document"] for h in club["hits"])
    archief = json.loads(_run_tool(fts_db, _call("zoek_archief", '{"query": "maximaal verzet U12 oude versie"}')))
    assert archief["hits"] and any("6,10" in h["snippet"] for h in archief["hits"])
    # een clubvraag in het archief geeft geen clubtreffer
    leeg = json.loads(_run_tool(fts_db, _call("zoek_archief", '{"query": "jeugdtraining dinsdag"}')))
    assert leeg["hits"] == []
    assert "Geen treffers" in leeg["note"]


def test_zoek_tool_foutpaden(fts_db):
    assert "error" in json.loads(_run_tool(fts_db, _call("zoek_knwu", '{"query": ""}')))
    assert "error" in json.loads(_run_tool(fts_db, _call("zoek_knwu", "{}")))
    assert "error" in json.loads(_run_tool(fts_db, _call("zoek_knwu", "geen json")))
    assert "error" in json.loads(_run_tool(fts_db, _call("zoek_knwu", '["query"]')))
    assert "error" in json.loads(_run_tool(fts_db, _call("zoek_knwu", '{"query": "x", "limit": "vijf"}')))
    assert "Onbekende tool" in json.loads(_run_tool(fts_db, _call("zoek_web", '{"query": "x"}')))["error"]


def test_zoek_tool_beperkt_limit(fts_db):
    result = json.loads(_run_tool(fts_db, _call("zoek_knwu", '{"query": "verzet", "limit": 99}')))
    assert len(result["hits"]) <= chat_tools.MAX_HITS_PER_QUERY


# --- lees_document (#176-E) --------------------------------------------------


def test_lees_document_geeft_alle_chunks(fts_db):
    assert chat_tools.LEES_DOCUMENT in chat_tools.tool_names()
    result = json.loads(_run_tool(fts_db, _call("lees_document", '{"document": "TITEL_20 - HOOFDSTUK 1"}')))
    assert result["tool"] == "lees_document"
    assert result["n_chunks"] >= 1
    assert result["chunks"][0]["document"] == "TITEL_20 - HOOFDSTUK 1.md"
    assert any("5,90" in c["content"] for c in result["chunks"])
    assert all("kopjespad" in c for c in result["chunks"])


def test_lees_document_corpus_filter_en_foutpaden(fts_db):
    gefilterd = json.loads(_run_tool(fts_db, _call("lees_document", '{"document": "TITEL_20", "corpus": "club"}')))
    assert gefilterd["n_chunks"] == 0 and "note" in gefilterd
    assert "error" in json.loads(_run_tool(fts_db, _call("lees_document", '{}')))
    assert "error" in json.loads(_run_tool(fts_db, _call("lees_document", '{"document": "x", "corpus": "onbekend"}')))


# --- bereken_verzet als tool van de ene agent ------------------------------

VERZET_ARGS = json.dumps({
    "birth_year": 2012,  # U15 in 2026, max 6,70 m
    "gender": "jongens",
    "chainring": 50,
    "smallest_sprocket": 11,
    "largest_sprocket": 28,
    "tire_width_mm": 28,
    "rim_diameter_mm": 622,
})


def test_bereken_verzet_rekenkundig_correct_via_tool(fts_db):
    result = json.loads(_run_tool(fts_db, _call("bereken_verzet", VERZET_ARGS)))
    assert result["discipline"] == "weg"
    assert result["category"] == "U15"
    assert result["limit_m"] == 6.7
    assert result["current"]["heaviest_gear_m"] == 9.68
    assert result["current"]["within_limit"] is False
    assert result["current"]["top_speed_kmh"] == 58.1


def test_bereken_verzet_ongeldige_invoer_geeft_error(fts_db):
    args = json.dumps({**json.loads(VERZET_ARGS), "rim_diameter_mm": 700})
    result = json.loads(_run_tool(fts_db, _call("bereken_verzet", args)))
    assert "error" in result
    assert "velgdiameter" in result["error"]
    # enum-validatie
    args = json.dumps({**json.loads(VERZET_ARGS), "gender": "onbekend"})
    assert "error" in json.loads(_run_tool(fts_db, _call("bereken_verzet", args)))
    # ontbrekend verplicht argument
    args = json.dumps({k: v for k, v in json.loads(VERZET_ARGS).items() if k != "birth_year"})
    result = json.loads(_run_tool(fts_db, _call("bereken_verzet", args)))
    assert "error" in result and "birth_year" in result["error"]


# --- prompt-sturing: bronvolgorde via de fake adapter -----------------------


def _run_turn(
    script: Sequence[Iterable[events.Event]] | Callable[..., Iterable[events.Event]],
    db: Path,
    message: str = "vraag",
) -> turn_loop.TurnResult:
    return turn_loop.run_turn(
        fake.scripted_chat(script),
        system=chat_agent.system_prompt(),
        turns=[events.UserTurn(message)],
        tools=chat_tools.tool_specs(),
        execute_tool=lambda call: chat_tools.execute_tool(call, db_path=db, year=YEAR, rules=RULES),
        max_iterations=5,
    )


def test_regio_vraag_zoekt_eerst_regio_dan_fallback_knwu(fts_db):
    def script(system, turns, tools):
        if len(turns) == 1:
            yield events.ToolCall("r1", "zoek_regio", '{"query": "MNC veldrit startijd"}')
        elif len(turns) == 3:
            # na het regio-resultaat geen sluitend antwoord -> fallback knwu
            yield events.ToolCall("r2", "zoek_knwu", '{"query": "NKNK eisen Nationale Besluiten"}')
        else:
            yield events.TextDelta("Antwoord uit regio + knwu.")
            yield events.Done()

    result = _run_turn(script, fts_db, message="Wanneer start de MNC veldrit en welke NK-eisen gelden?")
    assert [t.call.name for t in result.tool_calls] == ["zoek_regio", "zoek_knwu"]
    regio_result = json.loads(result.tool_calls[0].result)
    assert regio_result["corpus"] == "regio" and regio_result["hits"]
    assert "MNC" in regio_result["hits"][0]["document"]
    assert result.answer == "Antwoord uit regio + knwu."
    assert result.iterations == 3


def test_knwu_vraag_gebruikt_alleen_knwu_nooit_andere_corpusen(fts_db):
    def script(system, turns, tools):
        if len(turns) == 1:
            yield events.ToolCall("k1", "zoek_knwu", '{"query": "verzekering bij KNWU wedstrijden"}')
        else:
            yield events.TextDelta("Verzekering is verplicht.")
            yield events.Done()

    result = _run_turn(script, fts_db, message="Moet ik verzekerd zijn bij een KNWU-wedstrijd?")
    assert [t.call.name for t in result.tool_calls] == ["zoek_knwu"]
    hits = json.loads(result.tool_calls[0].result)["hits"]
    assert any("Verzekering" in h["snippet"] for h in hits)


def test_wijzigingsvraag_raadpleegt_alleen_archief(fts_db):
    def script(system, turns, tools):
        if len(turns) == 1:
            yield events.ToolCall("a1", "zoek_archief", '{"query": "maximaal verzet U12 oude versie 2025"}')
        else:
            yield events.TextDelta("In 2025 was het 6,10 m, nu 5,90 m.")
            yield events.Done()

    result = _run_turn(script, fts_db, message="Wat is er veranderd in het maximaal toegestane verzet voor U12?")
    assert [t.call.name for t in result.tool_calls] == ["zoek_archief"]
    hits = json.loads(result.tool_calls[0].result)["hits"]
    assert hits and any("6,10" in h["snippet"] for h in hits)


def test_clubvraag_gebruikt_alleen_club(fts_db):
    def script(system, turns, tools):
        if len(turns) == 1:
            yield events.ToolCall("c1", "zoek_club", '{"query": "wanneer training jeugd"}')
        else:
            yield events.TextDelta("Dinsdag en donderdag 18:00-19:30.")
            yield events.Done()

    result = _run_turn(script, fts_db, message="Wanneer is de jeugdtraining van WTC Woerden?")
    assert [t.call.name for t in result.tool_calls] == ["zoek_club"]


def test_verzetvraag_gaat_via_bereken_verzet_tool(fts_db):
    def script(system, turns, tools):
        if len(turns) == 1:
            yield events.ToolCall("v1", "bereken_verzet", VERZET_ARGS)
        else:
            tool_result = json.loads(turns[-1].content)
            yield events.TextDelta(f"Te zwaar: zwaarste verzet {tool_result['current']['heaviest_gear_m']} m tegen max {tool_result['limit_m']} m.")
            yield events.Done()

    result = _run_turn(script, fts_db, message="Is mijn verzet met 50T en 11-28 te zwaar voor een jongen uit 2012?")
    assert [t.call.name for t in result.tool_calls] == ["bereken_verzet"]
    assert "9.68" in result.answer and "6.7" in result.answer


def test_websearch_vraag_krijgt_uitleg_zonder_tool(fts_db):
    script = [[
        events.TextDelta(
            "Zoeken op het web is in deze fase van Wielie niet beschikbaar. "
            "Raadpleeg zelf https://kenniscentrum.knwu.nl/verzekeringen."
        ),
        events.Done(),
    ]]
    result = _run_turn(script, fts_db, message="Wat kost een KNWU licentie in 2026? op het web?")
    assert result.tool_calls == ()
    assert "niet beschikbaar" in result.answer


# --- de sturende systeemprompt zelf -----------------------------------------


def test_systeemprompt_bevat_sturing_naar_alle_tools_en_bronvolgorde():
    prompt = chat_agent.system_prompt()
    for name in ("zoek_knwu", "zoek_regio", "zoek_club", "zoek_archief", "lees_document", "bereken_verzet"):
        assert name in prompt
    # bronvolgorde
    assert "ALLEEN `zoek_knwu`" in prompt
    assert "EERST `zoek_regio`" in prompt
    assert "ALLEEN `zoek_club`" in prompt
    assert "ALLEEN `zoek_archief`" in prompt
    # archief-regels
    assert "NOOIT bij actuele vragen" in prompt
    # websearch fase 1
    assert "niet beschikbaar" in prompt


# --- smoke-test tegen het echte model (alleen met MISTRAL_API_KEY) ----------

@pytest.mark.smoke
@pytest.mark.skipif(
    not (os.environ.get("SMOKE") and os.environ.get("MISTRAL_API_KEY")),
    reason="smoke-run alleen met SMOKE=1 én MISTRAL_API_KEY (draai lokaal: SMOKE=1 pytest -m smoke)",
)
def test_smoke_echte_model_v2_flow_met_corpus_tools(tmp_path):
    """Smoke-run (#172): één echte chat-call via de Mistral-adapter met de tools.

    Alleen lokaal, expliciet met SMOKE=1 (CI slaat over). Geen secrets in de test.
    """
    from llm.mistral import adapter as llm_mistral
    from web import config

    corpus_root = Path(config.KNOWLEDGE_CORPUS_ROOT)
    db = tmp_path / "smoke-fts.db"
    if corpus_root.is_dir():
        knowledge_index.ensure_index(db, corpus_root)

    chat_fn = llm_mistral.chat_completions_adapter(
        api_key=config.MISTRAL_API_KEY,
        base_url=config.MISTRAL_CHAT_COMPLETIONS_URL,
        model=config.LLM_MODEL,
        reasoning=config.LLM_REASONING,
        timeout=config.LLM_TIMEOUT,
    )
    result = turn_loop.run_turn(
        chat_fn,
        system=chat_agent.system_prompt(),
        turns=[events.UserTurn("Moet ik als jeugdrenner verzekerd zijn bij een KNWU-wedstrijd?")],
        tools=chat_tools.tool_specs(),
        execute_tool=lambda call: chat_tools.execute_tool(call, db_path=db, year=YEAR, rules=RULES),
        max_iterations=5,
    )
    assert result.answer.strip()
    assert any(t.call.name == "zoek_knwu" for t in result.tool_calls)
