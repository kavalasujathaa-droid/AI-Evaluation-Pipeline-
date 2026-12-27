# AI Evaluation Pipeline — Final Test Report (Phase 08 / 08.1 / 08.2)

**Date:** 2026-12-27  
**Branch:** `feat/noire-responsive-ui` (base `main` at `be52c66`, no remote configured, nothing pushed)  
**Evaluator Version:** `2.0.0` | **Database Schema Version:** `2` (8 tables, SQLite)  
**Environment:** Windows 11, Python `3.11.9`, Streamlit `1.69.0`, `google-genai 1.75.0`, Ollama `0.40.5` (local, optional)  
**Target Hardware:** 8 GB RAM laptop, RTX 3050 GPU (cloud providers run CPU-only without GPU)  
**Dev Browser Test Environment:** `.venv-browser/` (Playwright `1.66.1` + Chromium `161.0.8219.4`, git-ignored, excluded from `requirements.txt`)

---

## 1. Release Verification Summary

1. **Feature & Design Freeze Preserved:** Authorized NOIRÉ color palette and latest typography unchanged (`Source Serif 4` italic headings + upright `Source Serif 4 Bold 700` model names at `24px` desktop / `21px` mobile, `IBM Plex Mono` identifiers/metrics/nav, `Inter` body + italic helper text; all locally bundled under SIL OFL 1.1).
2. **Exact Status Separation & Fairness:** All 8 normalized statuses (`Verified Correct`, `Verified Incorrect`, `Reference Match`, `Partial Match`, `Reference Mismatch`, `Unverified`, `Incomplete Generation`, `Request Failed`) remain strictly separated across charts, tables, and recommendations. Percentage axes capped at `0–100%`. Accuracy rankings compare exclusively `common_verified_qids` with explicit denominators and clearly separate the 0–100 weighted priority index from verified accuracy.
3. **Security Hardening Complete (H1–H6):** Fixed reflected/stored XSS in `Overall conclusion`, CSV formula injection (CWE-1236) on exports, AI Judge XML fence breakout, `CLOUD_MODE` guard for hosted deployments, and restore file size/empty checks. See [SECURITY_AUDIT.md](file:///d:/pojects/ai-evaluation-pipeline/SECURITY_AUDIT.md).
4. **Live Data Preserved Intact:** `Run #24` (`K01–K06`, 12 rows) and `Run #25` (`U01–U04` & `R01–R02`, 6 rows) intact in `data/ai_eval.db`; archived mock `Run #2` (`is_mock=1`) remains isolated from live UI/analytics/exports. Backups preserved at [ai_eval_backup_phase08.db](file:///d:/pojects/ai-evaluation-pipeline/data/backups/ai_eval_backup_phase08.db) and `data/backups/pre_noire_20261227/`.

---

## 2. Automated Test Suite Results

Command: `.\.venv\Scripts\python.exe -m pytest -q -W default`

- **Result:** **`118 passed in 17.79s`** (`0` failed, `0` skipped, `0` warnings)
  - `112` baseline tests (evaluation engine, reference math AST validator, verification, DOCX/CSV/JSON parsers, providers/error handling, SQLite schema/integrity/backup/restore, recommendations, UI smoke, dual themes, font scaling, forbidden color/em-dash lints, Colab compatibility)
  - `6` new Phase 08.1 security hardening tests in [test_security_hardening.py](file:///d:/pojects/ai-evaluation-pipeline/tests/test_security_hardening.py) (CSV formula neutralization, malicious export CSV neutralization, AI Judge XML fence breakout defense, backup restore empty/corrupt rejection, `CLOUD_MODE` forcing Gemini default, HTML escaping on `Overall conclusion`).

---

## 3. 24-Question `AI_Evaluation_Test_Dataset.docx` Deterministic Acceptance Audit

Source: [AI_Evaluation_Test_Dataset.docx](file:///d:/pojects/ai-evaluation-pipeline/notebooks/AI_Evaluation_Test_Dataset.docx) (`37,961` bytes, parsed in **`180.4 ms`**, `OK: True`, `24` questions, `0` errors).

- **With reference (`16` questions):**
  - `K01`–`K04` → `Verified Correct` (`1.0`, `math_ast`)
  - `K05`–`K08`, `K10`–`K14` → `Matches Provided Reference` (`1.0`, `reference_match`)
  - `K09` (code snippet vs `'def'`) → `Partial Match` (`None`, `reference_match`)
  - `R01` (`ref='50'`), `R02` (`ref='100'`) → `Reference Mismatch` (`None`, `math_ast`, **NOT penalized against the model**)
- **Without expected answer (`8` questions):**
  - `U01`–`U04` → `Verified Correct` (`1.0`, `math_ast`)
  - `U05`–`U08` → `Unverified` (`None`, `none`)

*(Note: Live Gemini runs were intentionally kept quota-conscious: `K01–K06` in `Run #24`, `U01–U04` & `R01–R02` in `Run #25`. Remaining `K07–K14` and `U05–U08` were verified deterministically above and were NOT rerun live against Gemini to avoid unnecessary API usage.)*

---

## 4. Preserved Live Multi-Model & Quota-Conscious Evaluations

### `Run #24` (`K01`–`K06`, `gemini-3.5-flash-lite` & `qwen3:1.7b`, `12` rows)

| Model | Verified Correct | Verified Incorrect | Reference Match | Partial Match | Mismatch | Unverified | Incomplete | Failed | Common Verified Accuracy (`K01`, `K02`, `K04`) | Coverage | Avg Latency | Balanced Ranking Score (0–100 Index, NOT Accuracy) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `gemini-3.5-flash-lite` | `4` | `0` | `2` | `0` | `0` | `0` | `0` | `0` | **`3/3` (`100.0%`)** | `4/6` (`66.7%`) | `2.36 s` | **`100.0/100`** |
| `qwen3:1.7b` | `1` | `2` | `2` | `1` | `0` | `0` | `0` | `0` | **`1/3` (`33.3%`)** | `3/6` (`50.0%`) | `21.70 s` | **`44.4/100`** |

*(Exact live DB rows re-verified via read-only SQLite query: `RUN24_COUNT: 12`, `gemini-3.5-flash-lite` latencies `1497.1–3844.9 ms`, `qwen3:1.7b` latencies `3910.3–54934.3 ms`, all `success=1`.)*

### `Run #25` (`U01`–`U04` & `R01`–`R02`, `gemini-3.5-flash-lite`, `6` rows)

| Question | Verification Status | Final Score | Latency (ms) | Total Tokens |
| :--- | :--- | :---: | :---: | :---: |
| `U01` | `Verified Correct` | `1.0` | `5334.9` | `9` |
| `U02` | `Verified Correct` | `1.0` | `1692.7` | `10` |
| `U03` | `Verified Correct` | `1.0` | `6495.0` | `95` |
| `U04` | `Verified Correct` | `1.0` | `3473.2` | `98` |
| `R01` | `Reference Mismatch` | `None` *(not penalized)* | `2633.0` | `9` |
| `R02` | `Reference Mismatch` | `None` *(not penalized)* | `2690.0` | `16` |

---

## 5. Measured Performance, Database & Environment Health (Phase 08.2)

All figures below were measured directly on this Windows 11 host during final release verification:

| Metric | Measured Value | Conditions |
| :--- | :--- | :--- |
| Live server health (`http://127.0.0.1:8501/_stcore/health`) | HTTP **`200`** (`ok`) | Post-hardening fresh process (`PID 5284`) |
| Idle RAM (Python server process) | **`64.8 MB` WS / `54.8 MB` Private** | Measured right after startup (`CPU: 1.31 s`) |
| Cold module import time (`config, providers, evaluation, database, datasets, ui`) | **`48.7 ms`** *(42.6–83.0 ms across runs)* | Local `.venv` Python `3.11.9` |
| DOCX parse time (`AI_Evaluation_Test_Dataset.docx`, 37,961 B, 24Q) | **`180.4 ms`** | Validated archive + XML + question extraction |
| SQLite `list_runs` query (avg of 25 runs) | **`0.179 ms`** | Read-only URI connection on `data/ai_eval.db` |
| SQLite `get_run_24` join query (avg of 25 runs) | **`0.118 ms`** | Read-only join `ai_responses` + `evaluation_scores` |
| SQLite database size | **`278,528` bytes (`272.0 KB`)** | `user_version = 2`, 8 tables (`ai_responses: 87`, `evaluation_scores: 87`, `evaluation_runs: 24` [23 live, 1 archived mock], `datasets: 2`, `test_questions: 60`, `documents: 1`, `models: 15`, `error_logs: 7`) |
| SQLite integrity & foreign keys | **`ok` / `[]`** | Zero corruption, zero orphan references |
| Cloud degradation without Ollama (`127.0.0.1:19999`) | **`31.7 ms`**, `connected=False`, `models=0` | Clean error message, zero crash or mock fallback |
| Dependency check (`pip check`) | **`No broken requirements found.`** | 10 lightweight direct deps in `requirements.txt` |

---

## 6. Browser Verification (Post-Hardening Headless Chromium Smoke Check)

Earlier full 15-viewport responsive verification (`63/63` checks, `0px` overflow) and 3-font verification are recorded in [RESPONSIVE_TEST_REPORT.md](file:///d:/pojects/ai-evaluation-pipeline/RESPONSIVE_TEST_REPORT.md). Post-hardening smoke check against `http://127.0.0.1:8501` (`headless Chromium`, emulation only, not physical phone):

| Viewport | Page | Horizontal Overflow | `stException` | Key Checks | Console Errors |
| :---: | :--- | :---: | :---: | :--- | :--- |
| `1440×900` | `Evaluate` | `0px` | `false` | Loaded cleanly | `0` |
| `1440×900` | `Results` | `0px` | `false` | `Overall conclusion` rendered & escaped; model name **`Source Serif 4`, weight `700`, `normal`, `23.9984px`** | `0` |
| `1440×900` | `Settings` | `0px` | `false` | `Ollama local server configuration` & `Database backup and health` rendered | Transient `Download Button source error - 404` on rapid `Results`→`Settings` unmount (`Settings` has no download buttons; non-fatal) |
| `390×844` | `Evaluate` | `0px` | `false` | Loaded cleanly; `7` fonts including `Source Serif 4` loaded | `0` |
| `390×844` | `Results` | `0px` | `false` | `Overall conclusion` rendered & escaped; model name **`Source Serif 4`, weight `700`, `normal`, `21px`** | `0` |
| `390×844` | `Settings` | `0px` | `false` | `Ollama local server configuration` & `Database backup and health` rendered | `0` |

---

## 7. Security & Credential Checks Summary

Full details in [SECURITY_AUDIT.md](file:///d:/pojects/ai-evaluation-pipeline/SECURITY_AUDIT.md):
- `GIT_HISTORY_SECRET_HITS: []` (all 6 commits scanned)
- `DIFF_SECRET_HITS: 0`
- `DB_SECRET_HITS: 0`
- Dangerous sinks (`eval`, `exec`, `pickle`, `subprocess`, `os.system`, `shell=True`, `yaml.load`): `0`
- OSV.dev: `0` advisories in all runtime dependencies except transitive `pillow 13.0.0` (1 MODERATE `ImageMath` advisory, unreachable); `pytest 8.4.2` has 2 MODERATE dev-only tmpdir advisories (not used at runtime).

---

## 8. Honest Caveats & Unverified Items

- **Physical mobile device testing:** Only headless Chromium viewport emulation was executed; no physical Android/iOS handset was tested.
- **Remaining 12 DOCX questions live execution:** `K07–K14` and `U05–U08` were verified deterministically (Section 3) and intentionally skipped live to save free-tier Gemini quota.
- **Google Colab live cloud execution:** Verified locally for syntax/compatibility in Phase 07; not run inside a live Colab cloud session during Phase 08.
- **Minor logging observation:** On `Run #25` `U01–U04`, `evaluation_scores.evaluation_method` records `manual_review` while `verification_status` is accurately `Verified Correct` and `final_score` is `1.0`. Does not impact charts, rankings, or correctness counts.
- **Clean-install temp venv test:** Not re-executed from scratch on network (sandbox has no network); verified existing `.venv` via `pip check` (`No broken requirements found.`) and exact package version audit.
