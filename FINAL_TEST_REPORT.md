# AI Evaluation Pipeline — Final Test Report (Phase 08)

**Date:** 2026-12-27  
**Evaluator Version:** `2.0.0`  
**Database Schema Version:** `2` (8 tables, SQLite)  
**Environment:** Windows 11, Python `3.11.9`, Streamlit `1.69.0`, `google-genai 1.75.0`, Ollama `0.40.5` (local, optional)  
**Target Hardware:** 8 GB RAM laptop, RTX 3050 GPU (cloud providers run CPU-only with no GPU required)

---

## 1. Summary of Phase 08 Acceptance Fixes

All 12 Phase 08 acceptance criteria were addressed without adding new features, redesigning the UI, or deploying:

1. **Exact Status Separation Everywhere:** Added `CANONICAL_STATUSES` and `normalize_status_label()` in [charts.py](file:///d:/pojects/ai-evaluation-pipeline/ui/charts.py). Legacy `"Matches Provided Reference"` maps consistently to `"Reference Match"`. `model_correctness_chart()` and `compute_coverage_rows()` strictly separate all 8 buckets:
   - `Verified Correct`
   - `Verified Incorrect`
   - `Reference Match` (grouped with `Evidence Supported`)
   - `Partial Match`
   - `Reference Mismatch` (grouped with `Evidence Conflict`)
   - `Unverified` (grouped with `AI-Assessed`, `Pending Review`)
   - `Incomplete Generation`
   - `Request Failed`
2. **Single Source of Truth Across UI, Charts, Tables & Recommendations:** `_derive_verification_status()` in [pages.py](file:///d:/pojects/ai-evaluation-pipeline/ui/pages.py), Section D `Simple Model Comparison`, all Plotly charts, and [recommendation.py](file:///d:/pojects/ai-evaluation-pipeline/evaluation/recommendation.py) all consume the exact same normalized statuses.
3. **Fair Common-Question Accuracy Rankings:** `compute_model_recommendations()` ranks accuracy exclusively over `common_verified_qids` (the intersection of independently verified questions across compared models), displaying explicit denominators and verification coverage.
4. **Weighted Ranking Score ≠ Verified Accuracy:** Hero recommendation panels, formulas, and explanations explicitly label the 0–100 weighted ranking score as `"priority index, NOT overall model accuracy"`, separated from actual verified accuracy (%).
5. **Percentage Chart Axes Strictly Capped at 0–100%:** `verified_accuracy_chart()`, `completion_rate_chart()`, `category_performance_chart()`, and `historical_performance_chart()` enforce `range=[0, 100]` (`dtick=25`, `cliponaxis=False`, right margin `118` where labels sit outside).
6. **Readability, Contrast & Truncation Fixes:** Sharpened secondary text contrast in [theme.py](file:///d:/pojects/ai-evaluation-pipeline/ui/theme.py) (`#4F4347` light, `#DACAD0` dark), applied font scaling to `[data-testid="stDataFrame"] *`, and replaced truncating `st.metric(..., [:24])` use-case cards in Section C with full-wrapping `.ws-usecase-card` containers (`overflow-wrap: anywhere`).
7. **Preserved Existing Evaluation:** Database backed up before verification to [ai_eval_backup_phase08.db](file:///d:/pojects/ai-evaluation-pipeline/data/backups/ai_eval_backup_phase08.db) (`258,048` bytes). `Run #24` (`K01`–`K06`, 12 rows) preserved completely intact.
8. **Docstring & Test Hygiene:** Fixed an em dash in `ui/charts.py` docstring, updated two stale test assertions (`test_critical_repair.py:254`, `test_phase08_acceptance.py:78`), and isolated `test_ui_smoke.py` from persisted user UI preferences (`data/ui_preferences.json`, currently `{"theme": "dark", "font_size_px": 20}`) and from multi-dataset default selection order.

---

## 2. Automated Test Suite Results

Command: `.\.venv\Scripts\python.exe -m pytest -q -W default`

- **Result:** **`112 passed in 41.01s`** (`0` failed, `0` skipped, `0` warnings)
- Includes new Phase 08 acceptance tests in [test_phase08_acceptance.py](file:///d:/pojects/ai-evaluation-pipeline/tests/test_phase08_acceptance.py):
  - All 8 exact statuses separated in stacked distribution chart & coverage rows
  - Fair common-question accuracy ranking (`common_verified_qids`) and explicit priority-index vs accuracy wording
  - All percentage chart axes strictly capped at `[0, 100]`
  - Existing UI smoke, dual-theme, font-size persistence, zero forbidden colors/em-dashes, provider error handling, reference math validation, DOCX parsing, database integrity, backup/restore, and Colab compatibility tests.

---

## 3. Preserved Live Multi-Model Evaluation (`Run #24`)

- **Run ID:** `24` (`AI_Evaluation_Test_Dataset (2026-12-27 19:10)`)
- **Dataset:** `Dataset #2` (`AI_Evaluation_Test_Dataset`, `24` questions imported from `AI_Evaluation_Test_Dataset.docx`)
- **Questions Evaluated:** `K01`–`K06` (`6` questions × `2` models = **`12` rows preserved**)
- **Models:** `gemini-3.5-flash-lite` (cloud, free tier) & `qwen3:1.7b` (local Ollama)
- **Requests:** `12` completed, `0` failed

### Exact Per-Status Counts & Fair Comparison (`Run #24`)

| Model | Verified Correct | Verified Incorrect | Reference Match | Partial Match | Mismatch | Unverified | Incomplete | Failed | Common Verified Accuracy (`K01`, `K02`, `K04`) | Coverage | Completion | Avg Latency | Ranking Score (0–100 Priority Index, NOT Accuracy) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `gemini-3.5-flash-lite` | `4` | `0` | `2` | `0` | `0` | `0` | `0` | `0` | **`3/3` (`100.0%`)** | `4/6` (`66.7%`) | `6/6` (`100.0%`) | `2.36 s` | **`100.0/100`** |
| `qwen3:1.7b` | `1` | `2` | `2` | `1` | `0` | `0` | `0` | `0` | **`1/3` (`33.3%`)** | `3/6` (`50.0%`) | `6/6` (`100.0%`) | `21.70 s` | **`44.4/100`** |

- **Common verified questions:** `['K01', 'K02', 'K04']` (`K03` excluded from common accuracy denominator because `qwen3:1.7b` scored `Partial Match`; `K05` and `K06` are `Reference Match`, not independently verified).
- **Balanced Ranking Formula:** `ranking_score = 100 * (0.50 * common_verified_accuracy + 0.25 * speed_norm + 0.25 * completion_rate)`.
- **Category Winner:** `Mathematics` → `gemini-3.5-flash-lite (100.0%)`.
- **Reliability:** `Tie: gemini-3.5-flash-lite, qwen3:1.7b (100.0%)`.

---

## 4. Quota-Conscious Live Gemini Batch (`Run #25`: `U01–U04` & `R01–R02`)

Executed against live free-tier `gemini-3.5-flash-lite` (`6` requests, `0` failures, avg latency `3.72 s`). Completed cases `K01`–`K06` were NOT rerun.

| Question | Reference Provided | Model Response (prefix) | Verification Status | Final Score | Latency (ms) | Total Tokens |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| `U01` (`23 + 65`) | *(none)* | `88` | **`Verified Correct`** | `1.0` | `5334.9` | `9` |
| `U02` (`144 / 12`) | *(none)* | `12` | **`Verified Correct`** | `1.0` | `1692.7` | `10` |
| `U03` (`3 * (17 - 5)`) | *(none)* | `To solve this expression...` (final: `36`) | **`Verified Correct`** | `1.0` | `6495.0` | `95` |
| `U04` (`(48 + 12) / 5`) | *(none)* | `To solve this expression...` (final: `12`) | **`Verified Correct`** | `1.0` | `3473.2` | `98` |
| `R01` (`25 + 45`) | `50` *(intentionally wrong)* | `70` | **`Reference Mismatch`** | `None` *(not penalized)* | `2633.0` | `9` |
| `R02` (`12 * 9`) | `100` *(intentionally wrong)* | `12 * 9 = 108` | **`Reference Mismatch`** | `None` *(not penalized)* | `2690.0` | `16` |

- **Known Minor Logging Observation:** On `U01`–`U04`, `evaluation_scores.evaluation_method` records `manual_review` while `verification_status` is accurately `Verified Correct` and `final_score` is `1.0` (`auto_score=None`). This does not affect scoring, charts, or recommendations, and is logged honestly as a future minor cleanup item.

### Remaining `AI_Evaluation_Test_Dataset.docx` Questions (NOT Rerun Live in Phase 08)

To conserve free-tier Gemini quota, the following `12` questions from `Dataset #2` were **not executed live** during Phase 08 and remain pending for a future user-triggered run:

- **`K07`–`K14` (8 questions):** `K07` (Knowledge), `K08` (Knowledge), `K09` (Programming), `K10` (Programming), `K11` (Programming), `K12` (Reasoning), `K13` (Reasoning), `K14` (Instructions).
- **`U05`–`U08` (4 questions):** `U05` (Knowledge, no ref), `U06` (Programming, no ref), `U07` (Reasoning, no ref), `U08` (Open-ended, no ref).

No live results are claimed for these 12 items.

---

## 5. Dependency, Security, Database & Cloud Checks

| Check | Result | Evidence |
| :--- | :--- | :--- |
| Dependency health (`pip check`) | **PASS** | `No broken requirements found.` |
| Minimal dependency footprint | **PASS** | [requirements.txt](file:///d:/pojects/ai-evaluation-pipeline/requirements.txt): 10 lightweight packages (`streamlit`, `google-genai`, `requests`, `pandas`, `rapidfuzz`, `scikit-learn`, `plotly`, `python-dotenv`, `python-docx`, `pytest`) |
| Credential exposure scan (source & docs, excluding `.env` & `data/`) | **PASS** | `0` matches for `AIza...`, `sk-...`, `gsk_...` |
| `.env.example` check | **PASS** | Placeholder only (`your_gemini_free_tier_api_key_here`), optional keys blank |
| `.gitignore` check | **PASS** | Ignores `.venv/`, `.env`, `.env.*` (`!.env.example`), `.streamlit/secrets.toml`, `data/`, `*.db`, `reports/*` |
| SQLite integrity & FK check | **PASS** | `data/ai_eval.db` (`274,432` bytes), `integrity_check = ok`, `foreign_key_check = []`, `user_version = 2` |
| SQLite secrets scan | **PASS** | `DB_SECRET_HITS = 0` |
| Mock archive isolation | **PASS** | `22` live runs, `1` archived mock run (`is_mock=1`, `Run #2`), excluded from live UI/analytics/exports (`85` total response rows) |
| Cloud behavior without local Ollama | **PASS** | Unreachable `http://127.0.0.1:19999` returns `connected=False, models=[]` cleanly with no crash or fallback |
| Live server health & memory (`127.0.0.1:8501`) | **PASS** | HTTP `200` on `/_stcore/health`; **`68.8 MB` WS / `55.4 MB` Private** combined (Python `PID 5276`: `64.6 MB` WS / `54.7 MB` Private / `5.17 s` CPU + launcher `PID 17568`: `4.2 MB` WS / `0.7 MB` Private) |

---

## 6. Verification Caveats & Honest Unverified Items

- **Automated browser visual check:** Remote Chrome debugging (`DevToolsActivePort`) was unavailable during this run; visual confirmation of layout relies on the **user-provided browser screenshots** referenced in the Phase 08 brief plus Streamlit `AppTest` verification across all 6 sections.
- **Git history / remote repo:** `d:\pojects\ai-evaluation-pipeline` is currently **not a Git repository** (`NOT_A_GIT_REPO`), so no commit/push history scan could be run.
- **Key rotation advisory:** If the Gemini API key accidentally placed in `.env.example` earlier in the project lifecycle was ever shared or committed outside this local machine, rotate it in Google AI Studio before publishing anywhere.
- **Remaining 12 DOCX questions:** `K07`–`K14` and `U05`–`U08` were intentionally skipped live to protect free-tier quota.
- **Google Colab cloud execution:** Notebook syntax/schema checked locally in Phase 07, not executed inside a live Google Colab cloud session in Phase 08.
