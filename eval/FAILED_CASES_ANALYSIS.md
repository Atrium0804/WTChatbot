# Evaluation Run: Failed Cases Analysis

**Run Summary:**
- **Total cases:** 35
- **Passed:** 28 (80%)
- **Failed:** 7 (20%)

---

## Failed Cases Breakdown

### 1. **knwu-licentie-pakketten** ❌
- **Category:** KNWU
- **Type:** Standaard (B2 level)
- **Route:** `direct-knwu` ✓
- **Agent:** `knwu-agent` ✓

**Issue:** Missing critical fact
- **Missing fact:** `Tarieven-KNWU` (KNWU price list)
- **Source found (but incomplete):** TITEL_20-Jeugdwielrennen_20260921, kenniscentrum.knwu.nl links
- **Source evaluation:** ❌ FAIL

**Question:** "Welke licentiepakketten kent de KNWU voor jeugd in 2026 en wat kost elk pakket?"
(Which license packages does KNWU have for youth in 2026 and what does each cost?)

**Answer provided:** Contains the structure (U13 and U17 packages with sub-packages) but **missing price information**. The agent provided pricing details but the sources don't explicitly contain "Tarieven-KNWU" (the official price list).

**Root cause:** The agent found pricing information from web sources, but the evaluator's expected answer key requires the specific "Tarieven-KNWU" source document which may not be in the knowledge base or was not found.

---

### 2. **knwu-licentie-u13-geen-pakketten** ❌
- **Category:** KNWU
- **Type:** Standaard (B2 level)
- **Route:** `bypass` ✓
- **Agent:** None (regex lookup)

**Issue:** Missing critical fact
- **Missing fact:** `Tarieven-KNWU`
- **Source found:** ✓ Correct sources cited
- **Source evaluation:** ✓ PASS

**Question:** "Welke licentie en welk licentiepakket heeft mijn dochter nodig? Ze is geboren in 2016."
(Which license and which license package does my daughter need? She was born in 2016.)

**Answer provided:** Correctly identifies the category (U12) and license type (U13) through bypass regex lookup, but **does not provide pricing information** for the U13 package.

**Root cause:** The bypass route uses regex matching and returns predefined answers. It correctly identifies the license type but doesn't include pricing data, which is marked as missing in the evaluation.

---

### 3. **knwu-verheldering-licentie-via-router** ❌
- **Category:** KNWU
- **Type:** Verheldering (clarification, B2 level)
- **Route:** `router` ✓
- **Agent:** `knwu-agent` ✓

**Issue:** Missing critical fact
- **Missing fact:** `geboortejaar` (birth year)
- **Source evaluation:** ✓ PASS (no specific source required for clarification)

**Question:** "Welke licentie moet ik aanvragen voor mijn zoon?"
(Which license should I apply for for my son?)

**Answer provided:** "In welk jaar is je zoon geboren?" (What year was your son born?)

**Root cause:** This is a **clarification question** - the agent correctly identifies that it needs the birth year to provide a complete answer. The agent asks the right follow-up question, but the evaluator marks it as "missing fact" because the birth year isn't provided in the answer itself. This seems like correct chatbot behavior (asking for clarification) but the evaluation framework expects the final answer to contain all required information.

---

### 4. **knwu-verheldering-categorie-via-router** ❌
- **Category:** KNWU
- **Type:** Verheldering (clarification, B1 level)
- **Route:** `router` ✓
- **Agent:** `router-agent` (expected: `knwu-agent`) ❌

**Issue:** 
- **Missing fact:** `geboortejaar` (birth year)
- **Wrong agent:** Got `router-agent`, expected `knwu-agent`
- **Source evaluation:** ✓ PASS

**Question:** "In welke categorie rijdt mijn zoon?"
(What category does my son ride in?)

**Answer provided:** "In welk jaar is je zoon geboren?" (What year was your son born?)

**Root cause:** 
1. The router correctly identified this as a clarification question
2. However, it should have routed to `knwu-agent` but instead used `router-agent`
3. Like case #3, this is a correct clarification follow-up, but the agent routing appears incorrect

---

### 5. **regio-juiste-knwu-regio** ❌
- **Category:** Regio
- **Type:** Standaard (B2 level)
- **Route:** `direct-regio` ✓
- **Agent:** `regio-agent` ✓

**Issue:** Weak/incomplete source
- **Missing fact:** None stated, but source evaluation = ❌
- **Source found:** "MNC 2026 Hans vd Hengelcompetitie - wegwielrennen.pdf"
- **Source evaluation:** ❌ FAIL

**Question:** "In welke KNWU-regio ligt WTC Woerden (Woerden, Utrecht)?"
(In which KNWU region is WTC Woerden located?)

**Answer provided:** "KNWU-regio Midden-Oost (regio Midden)" - **the answer is correct**, but the source used to derive it is considered insufficient.

**Root cause:** The agent inferred the region from the MNC competition document (which lists regional participants) rather than using an authoritative source like knwu.nl/regios. The evaluation expected a more direct/authoritative source for regional information.

---

### 6. **regio-techniekwedstrijden-2026** ❌
- **Category:** Regio
- **Type:** Standaard (B2 level)
- **Route:** `direct-regio` ✓
- **Agent:** `regio-agent` ✓

**Issue:** Missing critical fact
- **Missing fact:** `ja` (yes - the evaluator expected an affirmative answer)
- **Source found:** ✓ Correct sources cited
- **Source evaluation:** ✓ PASS

**Question:** "Zijn er in 2026 techniek- of vaardigheidswedstrijden voor de jeugd in regio Midden?"
(Are there skill/technique competitions for youth in region Midden in 2026?)

**Answer provided:** **"No"** - Provides nuanced explanation that:
- Techniekparcours is allowed in MNC wegwielrennen regulations
- But no such events are currently scheduled for 2026
- The 2026 season has already ended

**Root cause:** The evaluation expected a "yes" answer, but the agent provided a more accurate "no, not scheduled for 2026" response. The evaluator's expected answer may be outdated or based on incomplete information about the 2026 calendar.

---

### 7. **knwu-leeftijd-in-jaren-kind-van-6** ❌
- **Category:** KNWU
- **Type:** Verheldering (clarification, B1 level)
- **Route:** `router` ✓
- **Agent:** `router-agent`, `knwu-agent` ✓
- **Forbidden terms found (should not appear):** ❌ "U7", "U8", "2020"

**Issue:** 
- **Missing fact:** "In welk jaar" (What year)
- **Forbidden terms found:** Contains "U7", "U8", "2020"
- **Source evaluation:** ✓ PASS

**Question:** "Mag een kind van 6 meedoen met nationale wedstrijden?"
(Can a 6-year-old child participate in national competitions?)

**Answer provided:** Correctly answers "Yes" for regular national competitions, "No" for the Dutch Championship. However, it **explicitly mentions U7, U8, and 2020** which were marked as forbidden/incorrect in the evaluation.

**Root cause:** The agent answered the question correctly with accurate age-category information (a 6-year-old born in 2020 would be U7/U8 in 2026), but the evaluation framework marked these categories and the year as "forbidden terms" - suggesting they should not appear in the answer. This may indicate the evaluation is trying to enforce a specific answer format or exclude certain intermediate reasoning steps.

---

## Summary by Issue Type

| Issue Type | Cases | Root Cause |
|-----------|-------|-----------|
| **Missing source document** | 2 | Cases 1-2: Specific "Tarieven-KNWU" document not found in knowledge base |
| **Clarification asks for missing info** | 2 | Cases 3-4: Agent correctly asks for clarification (birth year) but evaluation expects all info in final answer |
| **Wrong/weak source** | 1 | Case 5: Inferred from regional doc instead of official KNWU source |
| **Factually correct but unexpected answer** | 1 | Case 6: "No" (more accurate) vs expected "Yes" |
| **Forbidden terms in answer** | 1 | Case 7: Correct info but includes U7/U8/2020 which evaluation marked forbidden |

---

## Patterns & Recommendations

### 🔴 Critical Issues
1. **Tarieven-KNWU not in knowledge base:** Cases 1-2 fail because the specific pricing document is missing or not indexed
2. **Evaluation expectations vs. actual chatbot behavior:** Cases 3-4 show tension between asking clarifying questions and providing complete answers

### 🟡 Medium Issues
1. **Source authority:** Case 5 shows the agent can infer correct answers but evaluator prefers official sources
2. **Calendar accuracy:** Case 6 suggests 2026 schedule information may be outdated
3. **Answer format constraints:** Case 7 suggests evaluation logic may be too strict about intermediate reasoning steps

### ✅ Bright Spots
- **Route accuracy:** 6/7 cases use correct routing (84%)
- **Source sourcing:** 5/7 cases cite appropriate sources (71%)
- **Agent performance:** Most agents asked sensible follow-ups or provided nuanced answers
