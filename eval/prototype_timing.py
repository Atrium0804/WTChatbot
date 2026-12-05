"""PROTOTYPE — weggooien na afloop, geen productiecode.

Antwoordt één vraag: is de voorgestelde keten (eigen FTS5-retrieval over de
Opgeschoonde versies + één Chat Completions-call met mistral-small-latest)
snelheidstechnisch haalbaar, vergeleken met de huidige direct-knwu expert-beurt
(mistral-large-latest + Bibliotheek-retrieval)?

Vergelijkt per evalvraag twee ketens met dezelfde intake (plan_entry):
  A: run_eval.run_conversation (huidige productieketen)
  B: FTS5-top-5-passages + 1 chat-completions-call mistral-small-latest
Print per vraag: tijden, llm_calls, beide antwoorden en een naïeve kernfeiten-check.

Draaien:  python eval/prototype_timing.py
"""

import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

EVAL_DIR = Path(__file__).parent
load_dotenv(EVAL_DIR.parent / ".env", override=True)
sys.path.insert(0, str(EVAL_DIR))

import run_eval  # noqa: E402  (hergebruik: plan_entry, run_conversation, load_evalset)

PROTOTYPE_IDS = sys.argv[1:] or ["knwu-actuele-versie-titel20", "knwu-categorie-jongen-2013"]
KNWU_DIR = EVAL_DIR.parent / "knowledge-documents" / "knwu"
SMALL_MODEL = os.environ.get("PROTOTYPE_SMALL_MODEL", "mistral-small-latest")
CHAT_URL = os.environ.get(
    "MISTRAL_CHAT_COMPLETIONS_URL", "https://api.eu.mistral.ai/v1/chat/completions"
)
TOP_K = 5

STOPWOORDEN = {
    "welke", "waar", "hoe", "wat", "wie", "van", "voor", "met", "bij", "dat",
    "die", "mijn", "jou", "jij", "niet", "wel", "ook", "een", "the", "and",
}


def chunk_file(path: Path) -> list[tuple[str, str, str]]:
    """(doc, kopjespad, alinea) per markdown-alinea; alinea's met hetzelfde
    kopjespad samen tot chunks van rond de 900 tekens."""
    text = path.read_text(encoding="utf-8-sig")
    heading: list[str] = []
    paragraphs: list[tuple[str, str]] = []
    buf: list[str] = []
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line.strip())
        if m:
            if buf:
                paragraphs.append(("›".join(heading), " ".join(buf)))
                buf = []
            level = len(m.group(1))
            heading = heading[: level - 1] + [m.group(2).strip()]
            continue
        stripped = line.strip()
        if stripped:
            buf.append(stripped)
        elif buf:
            paragraphs.append(("›".join(heading), " ".join(buf)))
            buf = []
    if buf:
        paragraphs.append(("›".join(heading), " ".join(buf)))

    chunks: list[tuple[str, str, str]] = []
    pad = ""
    tekst = ""
    for kop, alinea in paragraphs:
        if tekst and (kop != pad or len(tekst) > 900):
            chunks.append((path.name, pad, tekst))
            tekst = ""
        pad = kop
        tekst = f"{tekst} {alinea}".strip()
    if tekst:
        chunks.append((path.name, pad, tekst))
    return chunks


def build_index() -> tuple[sqlite3.Connection, float]:
    t0 = time.monotonic()
    db = sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE chunks USING fts5(doc, kopjespad, tekst)")
    rows = []
    for path in sorted(KNWU_DIR.glob("*.md")):
        rows.extend(chunk_file(path))
    db.executemany("INSERT INTO chunks(doc, kopjespad, tekst) VALUES (?,?,?)", rows)
    return db, (time.monotonic() - t0) * 1000


def search(db: sqlite3.Connection, vraag: str) -> list[tuple[str, str, str]]:
    words = re.findall(r"[a-zA-Z0-9]+", vraag.lower())
    terms = [w for w in dict.fromkeys(words) if len(w) >= 4 and w not in STOPWOORDEN]
    query = " OR ".join(terms) or "titel"
    rows = db.execute(
        "SELECT doc, kopjespad, tekst FROM chunks WHERE chunks MATCH ? "
        "ORDER BY bm25(chunks) LIMIT ?",
        (query, TOP_K),
    ).fetchall()
    return rows


def small_answer(api_key: str, entry: dict, passages: list[tuple[str, str, str]],
                 context_lines: list[str]) -> tuple[str, float]:
    """Eén Chat Completions-call; eerst met reasoning_effort laag, zonder
    dat veld als de API het weigert (PROTOTYPE-robustheid)."""
    taalniveau = entry.get("taalniveau", "B1")
    system = (
        f"Je bent de kennischatbot van een wielrenclub. Antwoord in het Nederlands, "
        f"taalniveau {taalniveau}. Gebruik uitsluitend de gegeven passages en contextregels. "
        "Citeer nooit doorgestreepte (vervallen) tekst. Noem altijd de bron "
        "(documentnaam met kopjespad) en de versie. Als de passages het antwoord "
        "niet bevatten, zeg dat dan eerlijk. "
        "Het online KNWU-kenniscentrum (kenniscentrum.knwu.nl) is de autoriteit "
        "voor welke versie van een reglement de nieuwste is."
    )
    user_parts = [entry["vraag"], "", "Contextregels:"]
    user_parts += [f"- {line}" for line in context_lines]
    user_parts.append("\nPassages:")
    for i, (doc, kop, tekst) in enumerate(passages, 1):
        user_parts.append(f"[{i}] {doc} › {kop}\n{tekst}")
    body = {
        "model": SMALL_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": "\n".join(user_parts)},
        ],
        "temperature": 0,
    }
    laatste = ""
    pogingen = [{"reasoning_effort": "low"}] * 3 + [{}] * 3
    for i, extra in enumerate(pogingen):
        call_t0 = time.monotonic()
        try:
            resp = requests.post(
                CHAT_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                json={**body, **extra},
                timeout=120,
            )
            laatste = f"HTTP {resp.status_code}: {resp.text[:300]}"
            if resp.status_code == 429:
                time.sleep(15 + 15 * (i % 3))
                continue
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"], (time.monotonic() - call_t0) * 1000
        except requests.RequestException as exc:
            laatste = f"{laatste} | {exc}"
            time.sleep(5)
    raise RuntimeError(f"chat-completions-call mislukt: {laatste}")


def kernfeiten_ok(antwoord: str, verwacht: str) -> bool:
    norm = run_eval.normalize
    return all(norm(item) in norm(antwoord) for item in verwacht.split(";"))


def main() -> int:
    api_key = os.environ.get("MISTRAL_API_KEY")
    if not api_key:
        print("MISTRAL_API_KEY ontbreekt")
        return 1
    from web import context  # app-module, run_eval heeft sys.path al gezet
    from domain import knwu_categories

    today = run_eval.load_peildatum(EVAL_DIR / "evalset.yaml")
    rules = knwu_categories.load_rules()
    entries = {e["id"]: e for e in run_eval.load_evalset(EVAL_DIR / "evalset.yaml")}
    agent_names = run_eval.agent_names_from_env()

    db, index_ms = build_index()
    print(f"PROTOTYPE — index over {KNWU_DIR.name}: {index_ms:.0f} ms "
          f"({db.execute('SELECT count(*) FROM chunks').fetchone()[0]} chunks)", flush=True)

    alleen_b = "--alleen-b" in sys.argv

    for entry_id in PROTOTYPE_IDS:
        entry = entries[entry_id]
        print(f"\n=== {entry_id} ===", flush=True)
        print(f"vraag: {entry['vraag']}", flush=True)

        if alleen_b:
            plan = {"route": "?", "route_reden": "overgeslagen (--alleen-b)",
                    "intake_ms": 0.0, "agent_id": None, "offer": None}
        else:
            t0 = time.monotonic()
            plan = run_eval.plan_entry(entry, api_key, today, rules)
            print(f"route: {plan['route']} ({plan['route_reden']}), intake: {plan['intake_ms']:.0f} ms, "
                  f"totaal inclusief intake: {(time.monotonic() - t0) * 1000:.0f} ms", flush=True)

        # A: huidige keten (expert-beurt op mistral-large-latest)
        run = {"trace": [], "antwoord": "", "error": "overgeslagen (--alleen-b)"}
        if not alleen_b:
            run = run_eval.run_conversation(
                entry, plan["agent_id"], api_key, today, rules, agent_names, plan["offer"]
            )
        a_duur = sum(t["duur_ms"] for t in run["trace"])
        a_calls = len(run["trace"][-1]["agents"]) if run["trace"] else 0
        print(f"A huidig : {a_duur:.0f} ms, {a_calls} agent-berichten, error={run['error'] or 'geen'}",
              flush=True)
        print(f"A antwoord: {run['antwoord'][:400]}", flush=True)
        print(f"A kernfeiten ({entry['verwacht_antwoord']}): "
              f"{'OK' if kernfeiten_ok(run['antwoord'], entry['verwacht_antwoord']) else 'MIS'}",
              flush=True)

        # B: voorgestelde keten (eigen retrieval + 1 kleine LLM-call)
        t1 = time.monotonic()
        passages = search(db, entry["vraag"])
        retrieval_ms = (time.monotonic() - t1) * 1000
        lines = context.build_context_lines(
            entry["vraag"], today, rules, new_conversation=True,
            language_level=entry.get("taalniveau", "B1"),
        )
        antwoord_b, llm_ms = small_answer(api_key, entry, passages, lines)
        print(f"B nieuw   : retrieval {retrieval_ms:.0f} ms + LLM {llm_ms:.0f} ms "
              f"(+ intake {plan['intake_ms']:.0f} ms)", flush=True)
        print(f"B antwoord: {antwoord_b[:400]}", flush=True)
        print(f"B kernfeiten ({entry['verwacht_antwoord']}): "
              f"{'OK' if kernfeiten_ok(antwoord_b, entry['verwacht_antwoord']) else 'MIS'}", flush=True)
        print("B passages:", flush=True)
        for doc, kop, tekst in passages:
            print(f"  - {doc} › {kop} ({len(tekst)} tekens)", flush=True)

    print("\nPROTOTYPE klaar — vergeet niet dit bestand weer te verwijderen.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
