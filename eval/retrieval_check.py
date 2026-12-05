"""Offline retrieval-check: staat elk kernfeit van een eval-case in de top-N treffers?

Deterministisch en snel (geen LLM, geen netwerk): doorzoekt de FTS5-index
direct met de vraag van elke evalset-entry en scoort per case welke
kernfeiten (uit `verwacht_antwoord`) in de top-N snippets zitten.

Gebruik dit om retrieval-wijzigingen (query-strategie, LIKE-fallback,
kopjespad-index, doc-fetch) te A/B-testen vóór een live eval-run (#177-Q8).

Gebruik:
    python eval/retrieval_check.py                     # alle cases, limit 10
    python eval/retrieval_check.py --selectie snel     # alleen de snelle selectie
    python eval/retrieval_check.py --limit 5           # top-5 in plaats van top-10
    python eval/retrieval_check.py --no-like           # baseline zonder LIKE-fallback
    python eval/retrieval_check.py --limit 5 --limit 10  # beide limits vergelijken

Output: markdown-tabel per case + samenvatting. NOOIT in CI (leest de
gegenereerde index; eval-achtig, altijd handmatig draaien — zie
docs/how-to/draai-de-eval-gate.md).
"""

import argparse
import sys
from pathlib import Path

import yaml

EVAL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL_DIR.parent / "app"))

from knowledge import search  # noqa: E402

DEFAULT_DB = EVAL_DIR.parent / "app" / "data" / "knowledge-fts.db"


def _kernfeiten(case: dict) -> list[str]:
    raw = str(case.get("verwacht_antwoord") or "")
    return [k.strip() for k in raw.split(";") if k.strip()]


def _corpus_voor(case: dict) -> str:
    bron = str(case.get("bron") or "").lower()
    if "archief" in bron or case.get("type") == "strikethrough":
        return "archief"
    return str(case.get("categorie") or "knwu")


def _query_voor(case: dict) -> str:
    beurten = case.get("beurten") or []
    return " ".join([str(case.get("vraag") or ""), *map(str, beurten)]).strip()


def check_case(db_path: Path, case: dict, limit: int, use_like: bool) -> dict:
    corpus = _corpus_voor(case)
    query = _query_voor(case)
    hits = search.search_corpus(db_path, corpus, query, limit=limit, use_like=use_like)
    snippets = "\n".join(h.snippet.lower() for h in hits)
    missend = [k for k in _kernfeiten(case) if k.lower() not in snippets]
    return {
        "id": case.get("id"),
        "corpus": corpus,
        "totaal": len(_kernfeiten(case)),
        "missend": missend,
        "ok": not missend and bool(_kernfeiten(case)),
        "top_doc": hits[0].document if hits else "-",
        "n_hits": len(hits),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selectie", default=None, help="naam van een selectie uit evalset.yaml")
    ap.add_argument("--limit", type=int, action="append", default=None, help="top-N (meerdere keren mag)")
    ap.add_argument("--no-like", action="store_true", help="baseline zonder LIKE-substring-fallback")
    ap.add_argument("--db", default=str(DEFAULT_DB), help="pad naar de FTS5-index")
    args = ap.parse_args()

    limits = args.limit or [10]
    db_path = Path(args.db)
    if not db_path.exists():
        print(f"index niet gevonden: {db_path} — bouw eerst de index (app/knowledge)", file=sys.stderr)
        return 2

    data = yaml.safe_load((EVAL_DIR / "evalset.yaml").read_text(encoding="utf-8"))
    cases = data["evalset"]
    if args.selectie:
        ids = set(data.get("selecties", {}).get(args.selectie, []))
        cases = [c for c in cases if c.get("id") in ids]

    for limit in limits:
        rows = [check_case(db_path, c, limit, use_like=not args.no_like) for c in cases]
        n_ok = sum(1 for r in rows if r["ok"])
        print(f"\n## retrieval_check — limit={limit} like={not args.no_like} — {n_ok}/{len(rows)} cases alle kernfeiten in top-{limit}")
        print("\n| case | corpus | kernfeiten in top-N | missend | top document |")
        print("|---|---|---|---|---|")
        for r in rows:
            status = f"{r['totaal'] - len(r['missend'])}/{r['totaal']}"
            print(f"| {r['id']} | {r['corpus']} | {status} | {', '.join(r['missend']) or '-'} | {r['top_doc'][:50]} |")
        fails = [r for r in rows if not r["ok"]]
        if fails:
            print("\nCases zónder alle kernfeiten in top-N: " + ", ".join(r["id"] for r in fails))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
