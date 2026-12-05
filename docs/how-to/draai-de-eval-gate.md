# Draai de eval-gate

Deze how-to legt uit hoe je de eval-set draait: de geautomatiseerde test-suite waarmee je
controleert of de chatbot goed genoeg antwoordt vóór je een wijziging live zet. Het
schema van de set staat in [eval-set (reference)](../reference/eval-set.md).

## Voorwaarden

- Lokale clone met `.env` met geldige `MISTRAL_API_KEY` en agent-ID's (de runner loaded
  `.env` met `override=True`)
- De productie-agents zijn actueel (`scripts/create_agents.py --apply`, zie
  [maak of update productie-agents](maak-of-update-productie-agents.md)) — anders krijg je 404's
- **Nooit in CI draaien**: de eval-set doet live API-calls en kost geld

## Stappen

1. **Kies de set.** Standaard draait de runner `eval/evalset.yaml`. Na een
   library-update draai je de gate opnieuw (launch-gate, zie ADR-0005).

2. **Draai de runner** vanuit de repo-root:

   ```powershell
   .\.venv\Scripts\python eval/run_eval.py
   ```

   Per vraag print de runner `[OK]`/`[FAIL]` met route, duur in ms en aantal LLM-calls.

   **Snelle vergelijking** (bijv. v1 vs v2, #175) zonder de hele set te draaien —
   draai alleen een benoemde selectie, bv. `snel` (5 vragen met een stabiele
   doorlooptijd van circa 1-2 min, zie [eval-set reference](../reference/eval-set.md)):

   ```powershell
   .\.venv\Scripts\python eval/run_eval.py --selectie snel
   ```

   De gate-uitslag is bij een selectie informatief; de vergelijking zit in de
   duurkolommen (`duur_ms` per vraag, `per_route` in `last_run.json`).

   **v1 vs v2 vergelijken** (#175): draai de set (of een selectie) per flow:

   ```powershell
   .\.venv\Scripts\python eval/run_eval.py --flow v1
   .\.venv\Scripts\python eval/run_eval.py --flow v2
   ```

   Bij `--flow v2` spiegelt de runner de app-zijde v2-flow en worden de
   websearch-cases uitgesloten met toelichting (zie
   [eval-set reference](../reference/eval-set.md)). Elke run landt met `"flow"`
   in de summary van `last_run.json` én in het per-flow archief
   `last_run_v1.json` / `last_run_v2.json`; vergelijk score, `duur_ms`/`per_route`
   en `first_output_ms` (eerste zichtbare fase) tussen de twee runs.

3. **Lees het resultaat** in `eval/last_run.json` (volledig per-vraag resultaat inclusief
   het echte antwoord, handig voor review).

4. **Check de gate.** De runner exit-code is 0 als de gate gehaald is, anders 1. Gate:
   globaal ≥ 90% correct mét correcte bron, per categorie (knwu/regio/club) ≥ 90%, en
   alle `type: websearch`-cases 100%.

5. **Bij FAILs:** bekijk het antwoord in `last_run.json`, bepaal of het een
   prompt-/config-probleem is of een evalset-probleem, en leg het vast volgens
   [gebruik feedback om prompts te finetunen](gebruik-feedback-om-prompts-te-finetunen.md).

## Controle

- Exit-code 0 en de samenvatting in `last_run.json` halen de drempels.
- Voor v2 (ADR-0011): de runner heeft een flow-param (`--flow v1|v2`), zodat v1 en v2 op
  dezelfde set te vergelijken zijn; de latency-kolommen (`duur_ms`, `llm_calls`,
  `first_output_ms`) vormen de latency-gate (eerste fase < 3 s, p50 < 30 s, p90 < 60 s).
