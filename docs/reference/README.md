# Reference

Exacte, opzoekbare details: tools, configuratie, environment variables, eval-set. Zie de [documentatiegids](../DOCUMENTATION_GUIDE.md).

- [Eval-set](eval-set.md) — schema, gate en runner van de launch-gate (`eval/`)
- [Categorieoverzicht](categorieoverzicht.md) — invoer, beslissingen, seizoensregels, lookup-toestand, verzetdata en antwoordvorm van de gecombineerde bypass
- [Verzetadvies](verzetadvies.md) — routes, herkenning, verzetaanbod, rekentool `bereken_verzet` (invoergrenzen, formules, voorstellen) en configuratie (ADR-0010)
- [Libraries-sync](libraries-sync.md) — CLI, config-schema, sync-regels en exit-codes van `scripts/sync_libraries.py` en het read-only workspace-overzicht `scripts/list_libraries.py`
- [Knowledge](knowledge.md) — publieke interface, interne werking en tests van het `app/knowledge/`-package (FTS5-retrieval over het eigen corpus, v2-4 #171)
- [Chat](chat.md) — publieke interface, interne werking en tests van het `app/chat/`-package (turn-loop, fasen, sturende systeemprompt en agent-tools, v2-2 #169 / v2-5 #172)
- [Web](web.md) — routes, security, job-model en configuratie van het `app/web/`-package (v1-proxy + `FLOW=v2`-cutover)
