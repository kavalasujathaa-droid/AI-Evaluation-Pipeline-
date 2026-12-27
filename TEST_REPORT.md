# AI Evaluation Pipeline — Test Report

**Latest Update (2026-12-27 — Branch `feat/noire-responsive-ui`):**
- **Authorized NOIRÉ Responsive Adaptation:** `112 passed in 64.42s` (`0` failed, `0` warnings); `pip check` clean (`No broken requirements found.`); `DIFF_SECRET_HITS: []`; SQLite `integrity_check = ok`, `foreign_key_check = []`, `Run #24` (`12` rows) & `Run #25` (`6` rows) preserved.
- **Sequential 15-Viewport Browser Audit (Dev-Only Playwright `.venv-browser/`):** `63/63` checks passed (`320×568` through `2560×1440`) with `0px` horizontal overflow, `0` header overlaps, `0` exceptions, `0` clipped Plotly charts, `29/29` continuous resize steps clean, `4/4` font-size presets clean at `1440px` and `320px`, real Fontshare `Boska` + `Satoshi` webfonts loaded. See [RESPONSIVE_TEST_REPORT.md](RESPONSIVE_TEST_REPORT.md). *(Headless Chromium emulation only; no physical mobile device tested.)*

---

## Historical Phase Reports

**Date:** 2026-12-27  
**Environment:** Windows (Python `3.11.9`, `.venv` isolated), `pytest 8.4.2`, `streamlit 1.69.0`, `google-genai 1.75.0`, `requests 2.34.2`, `pandas 2.3.3`, `rapidfuzz 3.14.7`, `scikit-learn 1.9.1`, `plotly 5.24.1` (`groq` **completely removed & uninstalled**)

> **Mock vs. Live Distinction:** Section 1–2 list **offline/mock automated tests**. Section 4 lists **real live Gemini API calls** executed against Google AI Studio free tier (`is_mock=False`). No secret key values appear anywhere in this report.

---

## 1. Automated Test Summary (Offline / Mock Suite)

| Command | Result | Notes |
| :--- | :--- | :--- |
| `pip uninstall -y groq` | **Uninstalled `groq-0.37.1`** | Removed from `requirements.txt` and `.venv` |
| `python -m pip check` | **No broken requirements found** | Clean dependency tree |
| Active-file Groq reference scan | **0 remaining active references** | After cleaning `PLAN.md:12` |
| `python -m pytest -v` (Post-Groq removal & Gemini catalog sync) | **36 passed, 0 failed** | Re-verified via `task-269` (`11.49s`) and `task-294` |
| Streamlit HTTP startup probe (`127.0.0.1:8501`) | **Live daemon restarted** | Earlier probe confirmed HTTP `200` on `/` and `/_stcore/health` |

## 2. Offline / Mock Coverage Breakdown (`36 passed`)

- **Providers (`tests/test_providers.py` — 10 passed, Mock/Simulated):**
  - Mock determinism & `is_mock=True` badge metadata
  - Missing `GEMINI_API_KEY` → structured `MISSING_KEY` error + halt flag
  - Invalid Gemini API key (`401`) → `AUTH_ERROR`, 1 attempt (no retry), redacted error
  - Gemini quota exhaustion (`429` / `RESOURCE_EXHAUSTED`) → `QUOTA_EXCEEDED`, 1 attempt (no retry), halts provider
  - Gemini timeout → `TIMEOUT`, retried up to `max_retries=2` (3 attempts)
  - Ollama disconnected (`ConnectionError`) & missing model (`404`)
  - Exception classification, factory `force_mock=True`, secret redaction
- **Datasets (`tests/test_datasets.py` — 10 passed):** 36 questions across 6 categories, CSV/JSON round-trip, malformed/empty/duplicate/invalid-enum rejection, Colab parser.
- **Evaluation (`tests/test_evaluation.py` — 7 passed):** Exact match, numeric tolerance, keyword + P/R/F1, RapidFuzz + TF-IDF cosine, manual review, failed request `0.0`, heuristic flags & custom weights.
- **Database (`tests/test_database.py` — 4 passed):** 7 tables, zero secret columns, CRUD + cascades, manual review persistence, corrupted DB error handling.
- **Integration & Hygiene (`tests/test_integration.py` — 4 passed):** Full mock run → SQLite → KPIs (live-only filter excludes mock) → leaderboard → Colab import round-trip, quota-halt preservation, Colab notebook `nbformat 4` JSON + AST syntax check, secret token regex scan.
- **UI Smoke (`tests/test_ui_smoke.py` — 1 passed):** All 10 Streamlit pages render cleanly in `AppTest` with zero exceptions.

## 3. Memory & CPU Measurement

### A. Live Streamlit Server Process (OS-Level, Idle, Phase 01)
| Process | PID | Working Set (MB) | Private Memory (MB) | CPU Time (s) |
| :--- | :--- | :--- | :--- | :--- |
| `.venv` launcher stub (`python.exe`) | `12420` | `4.2 MB` | `0.8 MB` | `0.02s` |
| Streamlit server (`python.exe -m streamlit run app.py`) | `7020` | `64.1 MB` | `54.7 MB` | `1.61s` |
| **Combined Idle Total** | — | **`68.3 MB`** | **`55.5 MB`** | **`1.63s`** |

### B. Evaluation Engine Allocation (`tracemalloc`, Post-Import)
- 36 questions × 2 mock models (72 sequential evaluations + SQLite writes): **`0.23 MB` current / `0.27 MB` peak** Python traced allocations.

## 4. Live Gemini API Verification Results (REAL API, `is_mock=False`)

Key status: `GEMINI_API_KEY` = **`Configured (••••jbLQ)`** (loaded from gitignored `.env`).

### A. Model Discovery & Live Connection Tests
`list_available_models()` returned **61 models** dynamically.

| Model ID | Live Result | Latency (ms) | Notes |
| :--- | :--- | :--- | :--- |
| **`gemini-3.5-flash-lite`** | **PASS (`ok=True`)** | **`1646.6 ms`** | **Primary verified default** |
| **`gemini-3.1-flash-lite`** | **PASS (`ok=True`)** | **`2691.9 ms`** | **Secondary verified model for Gemini-vs-Gemini comparison** |
| `gemini-3.8-flash` | FAIL (`504 DEADLINE_EXCEEDED`) | `24666.9 ms` | Kept as candidate; timed out under 25s probe |
| `gemini-3.5-flash` | FAIL (`504 DEADLINE_EXCEEDED`) | `24731.3 ms` | Not added to default catalog |
| `gemini-flash-latest` | FAIL (`503 UNAVAILABLE`) | `5353.9 ms` | Temporary high-demand spike reported by API |
| `gemini-2.5-flash` | FAIL (`404 NOT_FOUND`) | `891.4 ms` | Deprecated for new users → **removed from catalog & SQLite** |

### B. Live 3-Prompt Evaluation on `gemini-3.5-flash-lite`

| Question ID | Prompt (Summary) | Actual Live Response | Match | Latency (ms) | Tokens (Prompt / Output / Total) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GK-001` | Capital of Japan | `Tokyo` | Exact Match ✅ | `2087.3 ms` | `16 / 1 / 17` |
| `MATH-001` | `18 * 14` | `252` | Exact Match ✅ | `1440.7 ms` | `15 / 3 / 18` |
| `PROG-001` | Python function keyword | `def` | Exact Match ✅ | `1278.8 ms` | `19 / 1 / 20` |

- **Success rate:** `3 / 3` (`100%`)
- **Average latency:** `1602.3 ms`
- **Total tokens consumed:** `55` (`50` prompt + `5` completion)

### C. Optional Local Ollama Status
- CLI installed (`ollama`), daemon **not running** (`ConnectionRefusedError` on `127.0.0.1:11434/api/tags`). Zero models downloaded or started automatically.

## 4.1 Phase 03 Dataset Verification & Improvement (2026-12-27)

- **Sample Dataset Statistics (`datasets/sample_questions.json` & regenerated `sample_questions.csv`, `7,325` bytes):**
  - Total: **`36` questions** (all unique IDs, all unique prompts, zero missing values)
  - Categories (balanced): `General knowledge: 6`, `Mathematics: 6`, `Programming: 6`, `Logical reasoning: 6`, `Text summarization: 6`, `Instruction following: 6`
  - Difficulty: `Easy: 16`, `Medium: 13`, `Hard: 7`
  - Evaluation Methods: `exact_match: 10`, `keyword: 11`, `numeric: 9`, `similarity: 4`, `manual_review: 2`
- **Questions Corrected:**
  - `GK-006`: Keyword phrasing relaxed (`Rayleigh, scatter, blue, wavelength, atmosphere`) to avoid unfairly penalizing plural/verb variants.
  - `LOGIC-006`: Removed brittle literal keyword `"safe"` (`chicken, first, fox, grain`).
  - `INST-002`: Removed answer leak from prompt (`"List the three primary colors of light (additive RGB model) separated by commas and nothing else."`).
- **Validator Hardening (`datasets/manager.py`):**
  - Case-insensitive duplicate `question_id` rejection.
  - Duplicate normalized prompt detection (non-blocking warning).
  - Extra unheaded CSV column overflow rejection (`None in raw`).
  - Clean `row_valid` tracking (avoids appending rows when validation fails).
  - Added size limit (`5 MB`), UTF-8 decode, and JSON error handling in `parse_colab_export`.
- **SQLite Sync:** Updated all `36` questions inside `Default Benchmark (36 Questions)` in `data/ai_eval.db` without altering evaluation tables.
- **Full Retest:** `pytest -v` → **`44 passed, 0 failed in 11.95s`** (17 dataset tests, 2 UI tests including live Dataset Manager 36-row/category-filter/search verification via `AppTest`, 10 provider tests, 7 evaluation tests, 4 database tests, 4 integration tests). Zero live API calls consumed during Phase 03.

## 4.2 Phase 04 Evaluation Engine Verification & Improvement (2026-12-27)

- **Evaluator Version:** Bumped `1.0.0` → **`1.1.0`**.
- **Code Defects Caught & Fixed:**
  1. `evaluation/scorers.py`: Word-boundary regex for alphanumeric keyword matching (prevents `'ok'` matching `'broken'` or `'3'` matching `'30'`).
  2. `evaluation/scorers.py`: Negation/contradiction warning flag (`negation_warning=True`) when unexpected negations appear in heuristic keyword/similarity answers.
  3. `evaluation/scorers.py`: Exact-match strips outer Markdown `*` while preserving underscores (`ai_evaluation_pipeline`), and returns `0.0` on blank inputs.
  4. `evaluation/scorers.py`: Numeric comparison prioritizes the final extracted number; earlier conflicting match earns `0.5` with `ambiguous_multiple_numbers=True` instead of false `1.0`.
  5. `evaluation/runner.py`: Added `cancel_check` cancellation callback preserving partial SQLite results (`status='cancelled'`), plus `coverage_ratio`, `success_rate`, `pending_manual_reviews`, and `total_tokens`.
  6. `database/repository.py`: `update_manual_review()` now excludes failed requests (`r.success = 1`) to match `runner.py`'s `avg_score` rule.
  7. **`ui/charts.py` (critical data-rendering bug caught):** Fixed `px.bar(..., color_sequence=...)` → `color_discrete_sequence=...` in `category_comparison_chart` (crashed with `TypeError` once real data existed in SQLite).
- **Offline / Mock Automated Retest:** `pytest -v` → **`51 passed, 0 failed in 12.18s`** (includes 13 evaluation tests, cancellation/coverage test, and all prior suites).
- **Live 6-Category End-to-End Gemini Run (`Run #1`, `is_mock=False`, `gemini-3.5-flash-lite`, `6` API calls total):**
  - Wall time: **`34.74s`** (includes `5 × 2.0s` delay) · `tracemalloc` (includes lazy SDK import): **`28.80 MB` current / `28.90 MB` peak**
  - Result: **`status=completed`, `6/6` succeeded, `0` failed, `100%` coverage, `avg_score=0.82` (`82.0%`), `avg_latency=4086.0 ms`, `total_tokens=347`**
  - Per-question:
    - `GK-001` (`exact_match`): `'Tokyo'` → **`1.0`**, `10575.7 ms`, `17` tok
    - `MATH-001` (`numeric`): `'252'` → **`1.0`**, `4280.8 ms`, `18` tok
    - `PROG-005` (`keyword`, heuristic): 6/6 keywords matched (`kw=1.0`, `recall=1.0`), `sim=0.1823`, `P=0.08`, `F1=0.1481` → **`0.5843`**, `1716.5 ms`, `178` tok
    - `LOGIC-003` (`numeric`): `'4'` → **`1.0`**, `1518.1 ms`, `41` tok
    - `SUM-001` (`similarity`, heuristic): valid paraphrase, `sim=0.3939`, `P/R/F1=(0.25/0.4/0.3077)` → **`0.3594`**, `5088.7 ms`, `68` tok
    - `INST-002` (`keyword`, heuristic): `'Red, Green, Blue'` → **`0.9764`** (`kw=1.0`, `sim=0.9212`, `P/R/F1=1.0/1.0/1.0`), `1335.9 ms`, `25` tok
- **Dashboard Flow Verification (`AppTest` with real `Run #1`):**
  - Overview KPIs: `Evaluation Runs=1`, `Questions Tested=6`, `Avg Score=82.0%`, `Avg Latency=4086 ms`, `Successful Requests=6`, `Failed Requests=0`.
  - `Model Comparison`, `Model Leaderboard`, `Evaluation History`, `Error Logs`: all **OK** with zero exceptions.
  - Noted non-blocking Streamlit `1.69` deprecation warnings (`use_container_width` → `width='stretch'`), scheduled for Phase 06 UI cleanup.

## 4.3 Phase 05 Database Integration Verification & Improvement (2026-12-27)

- **Backup Created Before Migration:** `data/backups/ai_eval_backup_phase05.db` (`94,208` bytes, online atomic SQLite backup API).
- **Schema Verification (Live `data/ai_eval.db`):**
  - Size after migration: **`98,304` bytes (`96 KB`)**
  - `PRAGMA integrity_check`: **`ok`** · `PRAGMA foreign_key_check`: **`[]` (0 violations)** · `PRAGMA user_version`: **`1`**
  - Secret hygiene: `secret_cols = []`, key-leak scan (`responses=0, errors=0`)
  - Record counts (Run #1 preserved intact): `models=10`, `datasets=1`, `test_questions=36`, `evaluation_runs=1`, `ai_responses=6`, `evaluation_scores=6`, `error_logs=0`
- **Defects Caught & Fixed:**
  1. `database/schema.py`: Converted `connect()` to a `@contextmanager` ensuring explicit `commit()`, `rollback()` on exceptions, `PRAGMA busy_timeout = 15000`, `PRAGMA foreign_keys = ON`, and guaranteed `conn.close()` (prevents Windows handle/lock leaks). Added `SCHEMA_VERSION = 1` (`PRAGMA user_version`) and composite index `idx_runs_mock_id ON evaluation_runs(is_mock, id DESC)`.
  2. `database/repository.py`: Fixed `get_dashboard_metrics()` and `get_leaderboard()` so failed responses (`r.success = 0`) no longer distort `avg_score`, `avg_precision`, `avg_recall`, or `avg_f1`.
  3. `database/repository.py`: Added `check_integrity()`, `backup_database()`, and validated `restore_database()` (checks integrity + all 7 tables before replacing live DB).
- **Query Performance (Live DB, 50× averaged, includes open/close + FK pragma):**
  - `get_dashboard_metrics(include_mock=False)`: **`1.392 ms`**
  - `get_leaderboard(include_mock=False)`: **`1.338 ms`**
  - `get_run_results([1], include_mock=False)`: **`1.588 ms`**
  - Raw SQL (single connection, 100× averaged): **`0.169–0.179 ms`**
- **Full Retest:** `pytest -v` → **`54 passed, 0 failed in 14.54s`** (added `test_backup_restore_and_integrity_check`, `test_failed_responses_do_not_distort_avg_score_or_leaderboard`, and `test_transaction_rollback_and_fk_enforcement`; zero live API calls consumed).

## 4.4 Phase 06 Frontend Verification & Optimization (2026-12-27)

- **Theme & Layout (`.streamlit/config.toml`, `ui/theme.py`):** Refined dark theme (`#0A0F1E` bg, `#111A2E` cards) with restrained blue (`#3B82F6`), cyan (`#22D3EE`), and purple (`#8B5CF6`) accents, subtle hover elevation on metric/response cards, `LIVE GEMINI` / `LOCAL OLLAMA` / `MOCK / DEMO` badges, and responsive `@media (max-width: 768px)` adjustments.
- **New Plotly Charts (`ui/charts.py`):** Added `success_failure_bar_chart`, `token_usage_bar_chart`, `manual_review_status_chart`, plus graceful `_empty_figure` helpers and `success == 1` filtering on score averages.
- **Page Upgrades (`ui/pages.py`):**
  - Replaced **all** deprecated `use_container_width=True` calls with `width="stretch"` (**`0` remaining**, zero Streamlit deprecation warnings).
  - Overview: 3-way source filter (`Live / Local Only`, `All Runs`, `Mock / Demo Only`) + 3 new charts.
  - Model Comparison: Comparability warning for mixed datasets/versions/sources + Success/Failure & Token Usage charts.
  - Model Leaderboard: Comparability warning + dropped duplicate `get_run_results()` query.
  - Evaluation History: DB health badge (`DB HEALTHY`, schema version, KB size) + run search & source filter.
- **Live `AppTest` Verification (with real saved `Run #1`):** All **10/10 pages** returned **`OK`** with zero exceptions and zero deprecation warnings; `API Settings` showed `('GEMINI_API_KEY', 'Configured (••••jbLQ)')` and `('Ollama Server', 'http://localhost:11434')`.
- **Full Pytest Retest:** `pytest -v -W default` → **`54 passed, 0 failed in 15.83s`**.
- **Live Streamlit Server (`http://127.0.0.1:8501`):** Restarted cleanly (`PID 7192`: **`63.8 MB` WS / `54.2 MB` Private / `1.59s` CPU**; venv stub `PID 21376`: **`4.2 MB` WS / `0.8 MB` Private / `0.03s` CPU** → **`68.0 MB` WS / `55.0 MB` Private combined idle**).
- **Live Browser & Screenshots:** **BLOCKED / UNVERIFIED** — Chrome remote debugging not enabled (`DevToolsActivePort` missing). No screenshots captured.

## 4.5 Phase 07 Google Colab Integration Verification (2026-12-27)

- **Notebook Rebuilt:** `notebooks/AI_Evaluation_Pipeline.ipynb` — **15 clearly numbered sections (28 cells, `32,548` bytes)**, CPU runtime default, zero Groq, verified Gemini free-tier models (`gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`), `EVALUATOR_VERSION = '1.1.0'` parity with local `evaluation/scorers.py`, optional custom CSV/JSON upload, dataset validation, connection test, `colab_checkpoint.json` crash/quota recovery, CSV/JSON export with `export_id`, download cell, and local dashboard import guide.
- **Defects Caught & Fixed:**
  1. Notebook Section 9 (code cell 8): Fixed **Python 3.11 `SyntaxError`** (backslash inside f-string expression) by extracting `left` / `right` word-boundary variables.
  2. `database/repository.py`: Added deterministic SHA-256 `import_fingerprint` / `export_id` **duplicate-import guard** inside `import_colab_run()` so re-uploading the same Colab export raises a clear `ValueError` without duplicating rows or altering existing SQLite data.
- **Local Sequential Cell Execution (Offline Mock Mode, NOT Colab Cloud):**
  - All **13/13 Python code cells** executed cleanly (`EXECUTED_CELL_1`..`13: OK`), generating `colab_eval_export.json` (`20,670` bytes, `export_id=c75d9c84e71e2d54`, `is_mock=True`, `24` rows) and `colab_eval_export.csv` (`7,182` bytes).
  - Secret-leak check on exports: `0` key strings found.
  - Round-trip temp SQLite import: JSON import **PASS** (`24` rows); duplicate JSON re-import **REJECTED** cleanly (`Duplicate Colab export rejected...`); CSV import **PASS** (`24` rows). Live `data/ai_eval.db` (`Run #1`) left untouched.
- **Full Pytest Retest:** `pytest -v` → **`54 passed, 0 failed in 16.06s`** (including duplicate Colab import rejection inside `test_full_mock_run_persists_metrics_and_exports`).
- **Actual Google Colab Cloud Execution:** **UNVERIFIED (Manual Action Required)** — requires user's Google login in `https://colab.research.google.com/`.

## 4.6 Phase 06.1 Complete Frontend & UX Redesign (2026-12-27)

- **Design System Applied:** `#F7F5EF` background, `#FFFFFF` surface, `#262822` primary text, `#66675F` secondary text, `#59643D` olive accent, `#D8D5CC` borders, muted semantic pills (`#2F6340`, `#9A342D`, `#7A5B22`). Original SVG icon created at `assets/icon.svg`. Zero blue/cyan/purple colors and zero em dashes in UI Python files.
- **Navigation Simplified:** Replaced 10 sidebar pages with 5 top horizontal sections: `Home`, `Test AI`, `Benchmark`, `Results`, `Settings`.
- **WCAG AA Contrast Verification (Computed):**
  - `#262822` on `#F7F5EF`: **`13.67:1`** (PASS AA/AAA)
  - `#262822` on `#FFFFFF`: **`14.90:1`** (PASS AA/AAA)
  - `#66675F` on `#FFFFFF`: **`5.72:1`** (PASS AA)
  - `#66675F` on `#F7F5EF`: **`5.25:1`** (PASS AA)
  - `#FFFFFF` on `#59643D`: **`6.33:1`** (PASS AA)
  - Status pills: Success **`6.31:1`**, Error **`6.48:1`**, Demo **`5.82:1`** (all PASS AA)
- **Full Pytest Retest:** `pytest -v -W default` → **`58 passed, 0 failed in 29.79s`** (includes `test_all_5_sections_render_without_exceptions`, `test_home_cta_navigates_to_test_ai`, `test_benchmark_contains_36_starter_questions`, `test_results_and_settings_show_real_data_and_masked_key`, `test_no_blue_cyan_purple_colors_or_em_dashes_in_ui`, and `test_error_then_retry_saves_exactly_one_result`). Zero live API calls consumed.
- **Live Server RAM & CPU (`http://127.0.0.1:8501`, Idle):**
  - Streamlit server (`PID 20456`): **`64.1 MB` WS / `54.6 MB` Private / `3.22s` CPU**
  - `.venv` launcher stub (`PID 15876`): **`4.2 MB` WS / `0.8 MB` Private / `0.02s` CPU**
  - **Combined Idle Total:** **`68.3 MB` WS / `55.4 MB` Private**
- **Browser Multi-Viewport & Screenshot Checks (`320px`, `768px`, `1440px`, `200%` zoom):** **BLOCKED / UNVERIFIED** — Chrome remote debugging not enabled (`DevToolsActivePort` missing). No screenshots captured.

## 4.7 Reopened Phase 06 — Complete Product, UX & UI Redesign (2026-12-27)

- **Design Plan Created First:** `UI_REDESIGN_PLAN.md`.
- **SQLite Audit Findings (Zero Records Deleted):**
  - `Run #1` (`gemini-3.5-flash-lite`, live, 6 rows): `GK-001`, `INST-002`, `LOGIC-003`, `MATH-001`, `PROG-005`, `SUM-001` (avg `0.82`). Preserved intact.
  - `Run #2` (`mock`, Colab CSV import, 24 rows, `export_id=null`): demo data (`is_mock=1`). `Run #3` was already absent from SQLite prior to this audit.
  - `Run #4` (`gemini-3.1-flash-lite`, live, 6 rows): `GK-001`..`GK-006` (avg `0.7842`). Shares **only `GK-001`** with `Run #1` → `Compare` now restricts scoring strictly to shared questions and warns users.
  - `Run #5` (`gemini-3.1-flash-lite`, live, `status='running'`, `0` completed, `3` saved rows): interrupted run flagged clearly in `Results` without auto-deleting.
- **New / Updated Modules:** `evaluation/explanations.py` (deterministic statuses, `"Why this score?"`, `recommend_evaluation_method()`), `database/repository.py` (cross-format CSV/JSON Colab dedup normalization), `.streamlit/config.toml`, `ui/theme.py` (dual Light/Dark neutral theme), `ui/charts.py` (neutral theme-aware charts), `ui/pages.py` & `app.py` (5-section Evaluate-first UX).
- **Automated Test Suite (`0` New Live API Calls):** `pytest -v -W default` → **`61 passed, 0 failed in 14.21s`** (includes `tests/test_explanations.py` + `tests/test_ui_smoke.py` covering dual theme, default `Evaluate`, 36Q `Datasets`, zero blue/cyan/purple/em dashes, and cross-format Colab duplicate rejection).
- **Real-Data `AppTest` Checks:** `RESULTS_FLAGS_RUN5: True`, `COMPARE_SHARED_NOTICE: True`, `COMPARE_SUB_OK: True`.
- **WCAG AA Contrast (Computed):**
  - Light: `#18181B`/`#F7F7F5` **`16.52:1`**, `#18181B`/`#FFFFFF` **`17.72:1`**, `#52525B`/`#FFFFFF` **`7.73:1`**, button `#FFFFFF`/`#18181B` **`17.72:1`**.
  - Dark: `#F4F4F5`/`#111111` **`17.18:1`**, `#F4F4F5`/`#1B1B1B` **`15.67:1`**, `#A1A1AA`/`#1B1B1B` **`6.72:1`**, button `#18181B`/`#F4F4F5` **`16.12:1`**.
- **Live Server RAM & CPU (`http://127.0.0.1:8501`, Idle):** `PID 20948` (`64.9 MB` WS / `55.2 MB` Private / `1.59s` CPU) + stub `PID 20616` (`4.2 MB` WS / `0.8 MB` Private) → **`69.1 MB` WS / `56.0 MB` Private combined idle**.
- **Real Browser Screenshots (`1920×1080`, `1366×768`, `390×844`):** **BLOCKED / UNVERIFIED** — Chrome remote debugging (`DevToolsActivePort`) not enabled on host. Phase 06 remains **In Progress** pending visual verification / user approval.

## 4.8 Urgent Critical Bug Fixing, Accuracy & UI Repair (2026-12-27)

See **`BUG_FIX_REPORT.md`** for full severity-ordered bug checklist.

- **Backup Before Edits:** `data/backups/ai_eval_backup_bugfix.db` (`126,976` bytes).
- **Evaluator Version:** Bumped `1.1.0` → **`1.2.0`** (historical runs preserved unchanged; note Colab notebook remains at `1.1.0` until Phase 07 resumes).
- **Defect Caught During Verification & Fixed:** `tests/test_explanations.py::test_explain_result_plain_english_and_honesty` caught wording regression on `exact_match` (`"matches"` vs `"exactly matches"`) and low-similarity paraphrase copy (`"different wording"`). Updated `evaluation/explanations.py` and re-ran full suite cleanly.
- **Full Offline Pytest Suite (`0` New Live API Calls):** `pytest -q -W default` → **`80 passed, 0 failed in 13.95s`**, including all 18 tests in `tests/test_regression_bugfix.py` (14 mandatory regression cases + AST code-injection guard + zero-API-call `rescore_response` + accepted alternatives + minimal CSV upload).
- **Deep `AppTest` Flow Check (`verify_ui_flows.py`, `0` Live API Calls):**
  - `FLOW 1 PASS`: Quick test defaults to `auto`, flags `25 + 45` vs `50` as `Reference Answer Mismatch` with `Numeric comparison`, one-click button updates `qt_expected` to `"70"`.
  - `FLOW 1B PASS`: Explicit method override (`exact_match`) preserved when editing question.
  - `FLOW 2 PASS`: `Datasets` shows prominent `Upload dataset` uploader (`count=1`), 36-question default dataset intact, `Use this dataset` jumps to `Evaluate`.
  - `FLOW 3 PASS`: `Results` defaults to `Live / Local`, renders `Mark correct`, `Mark incorrect`, `Save review`, `Detailed analysis`, `Re-score response (no API call)`, and `Delete saved evaluation`.
  - `FLOW 4 PASS`: `Compare` renders cleanly with source/version/shared-question guards.
  - `FLOW 5 PASS`: `Settings` shows Gemini & `Test connection` at top; Ollama, Mock mode, DB backup/restore, and Diagnostics/Colab download collapsed in expanders.
  - `FLOW 6 PASS`: Dark theme renders cleanly across all 5 sections.
- **Static Hygiene Scan:** `0` forbidden blue/cyan/purple hex codes, `0` em dashes, `0` `use_container_width`, `0` `groq`, `0` `eval()`/`exec()` calls. Updated `assets/icon.svg` to neutral graphite `#18181B`.
- **SQLite Integrity (`data/ai_eval.db`):** `126,976` bytes, `PRAGMA integrity_check=ok`, `FK_CHECK=[]`, `user_version=1`, `0` secret columns, `models=10`, `datasets=1`, `test_questions=36`, `evaluation_runs=4` (`#1`, `#2`, `#4`, `#5` intact), `ai_responses=39`, `evaluation_scores=39`, `error_logs=0`.
- **Live Server HTTP & OS Resource Check (`http://127.0.0.1:8501`, Idle):**
  - HTTP probe (`ProxyHandler({})`): `/` → `200`, `/_stcore/health` → `200 ok`.
  - Python server `PID 21540`: **`65.2 MB` WS / `55.3 MB` Private / `1.95s` CPU** + `.venv` stub `PID 11088`: **`4.2 MB` WS / `0.7 MB` Private / `0.02s` CPU** → **`69.4 MB` WS / `56.0 MB` Private combined idle**.
- **Real Browser Screenshots (`1920x1080`, `1366x768`, `390x844`):** **BLOCKED / UNVERIFIED** (`DevToolsActivePort` `ENOENT` at `C:\Users\kaval\AppData\Local\Google\Chrome\User Data\DevToolsActivePort`). No screenshots fabricated.

## 4.9 Major Product Upgrade v2.0.0 Verification (2026-12-27)

See **`UPGRADE_PLAN.md`**, **`VERIFICATION_ENGINE.md`**, **`UI_REDESIGN_REPORT.md`**, and **`BUG_FIX_REPORT.md`**.

- **Dependency Added:** `python-docx 1.2.0` (`lxml 6.2.1`) for safe local DOCX parsing.
- **Database Migration (`v1` -> `v2`):** Backup `data/backups/ai_eval_backup_upgrade.db` (`126,976` B). Added `documents` table, `heartbeat_at`, `verification_status`, `evidence_json`, `review_updated_at`, `review_revision`. Live `data/ai_eval.db`: `139,264` B, `integrity=ok`, `foreign_key_issues=[]`, `schema_version=2`. `Run #5` recovered to **`interrupted`** (`3` saved rows intact); mock `Run #2` excluded from live user UI.
- **Full Offline Pytest Suite:** **`93 passed, 0 failed in 13.62s`** (zero warnings; includes 11 new v2 tests in `tests/test_upgrade_verification.py`).
- **Live Dynamic Ollama Discovery (`http://127.0.0.1:11434`):** `connected=True`, chat models `['lfm2.5-thinking:1.2b', 'qwen2.5-coder:7b', 'qwen3:1.7b']`, embedding-only `['nomic-embed-text:latest']` excluded from chat eval, `LOADED_BEFORE=[]`.
- **Live Multi-Model `23 + 65` Smoke Test (No Expected Answer, Temp DB):**
  - `gemini-3.5-flash-lite`: `'88'` -> **`Verified Correct` (`1.0`)**, `1959.9 ms`, `9` tokens.
  - `qwen3:1.7b` (`max_tokens=128`): `''` (thinking-mode token exhaustion detected -> diagnostic handling added in `providers/ollama_provider.py`), `18024.4 ms`, `144` tokens.
  - Safe auto-unload verified: `UNLOADED=['qwen3:1.7b']`, `LOADED_AFTER=[]`.
- **Live v2 Streamlit Server (`http://127.0.0.1:8501`, Idle):** `PID 13380` (`65.0 MB` WS / `55.1 MB` Private / `1.92s` CPU) + stub `PID 14804` (`4.2 MB` WS / `0.7 MB` Private) -> **`69.2 MB` WS / `55.8 MB` Private combined**.
- **Real Browser Screenshots (`1920x1080`, `1366x768`, `390x844`):** **BLOCKED / UNVERIFIED** (`DevToolsActivePort` `ENOENT`).

## 4.10 Critical Functional Repair & Chart Redesign v2.1 (2026-12-27)

See **`BUG_FIX_REPORT.md`** for full root-cause table.

- **Backup:** `data/backups/ai_eval_backup_repair.db` (`159,744` bytes).
- **SQLite Recovery & Relabel:** Recovered stale `running` runs `[6, 7, 8, 9, 11]` → `interrupted` (zero rows deleted). Relabeled `4` historical token-exhaustion rows → **`Incomplete Generation`** (`final_score = NULL`).
- **Offline Regression Suite (`tests/test_critical_repair.py` + full suite):** **`99 passed, 0 failed in 14.80s`** (zero warnings; includes `40 + 56` without ref, `<think>` separation, 1 bounded retry to `2048`, retry-unsuccessful-only without repeating Gemini, SSRF URL safety, 24Q DOCX table spec `14`/`8`/`2`, and all 7 redesigned chart/coverage tests).
- **Live `40 + 56` Multi-Model Verification (No Expected Answer, Temp DB, Ollama `0.40.5`):**
  - `gemini-3.5-flash-lite`: `'96'` → **`Verified Correct`**, `2391.2 ms`, `9` tokens.
  - `lfm2.5-thinking:1.2b`: `'The sum of 40 and 56 is calculated as follows: 40 + 56 = 96 \\boxed{96}'` → **`Verified Correct`**, `5736.7 ms`, `300` tokens.
  - `qwen3:1.7b`: completed cleanly (`929` tokens, `16628.7 ms`, zero truncation), genuinely misread bare `"40 + 56"` as `"40 + 56/?"` → **`Verified Incorrect`**.
  - Auto-unload verified: `UNLOADED=['qwen3:1.7b', 'lfm2.5-thinking:1.2b']`, `LOADED_AFTER=[]`.
- **Live Server RAM, CPU & Health (`http://127.0.0.1:8501`, Idle):** `PID 6936` (`64.9 MB` WS / `55.0 MB` Private / `1.62s` CPU) + stub `PID 21688` (`4.2 MB` WS / `0.8 MB` Private) → **`69.1 MB` WS / `55.8 MB` Private combined**; `/_stcore/health` HTTP `200`.
- **Real Browser Screenshots (`1920x1080`, `1366x768`, `390x844`):** **BLOCKED / UNVERIFIED** (`DevToolsActivePort` `ENOENT`).

## 4.11 Universal Optional Providers & Intelligent Model Recommendations v2.2 (2026-12-27)

- **New Lightweight Modules (Zero New SDK Dependencies):**
  - `providers/openai_compat_provider.py` — shared `requests`-based REST adapter for **Groq** (optional free plan), **OpenAI API**, and **DeepSeek**.
  - `providers/anthropic_provider.py` — `requests`-based REST adapter for **Anthropic Claude**.
  - `evaluation/recommendation.py` — deterministic zero-API-call recommendation engine (`Balanced`, `Accuracy first`, `Speed first`, `Reliability first`, `Local and private`, custom weights, normalization & formula display, honest ties, category winners, `No reliable winner` when coverage `< 25%`).
- **Official Pricing & Free-Tier Eligibility Verified (2026-12-27):**
  - **Free tier / local (executable):** Google Gemini, Local Ollama, Optional Groq (`openai/gpt-oss-20b`, `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`, org-wide caps).
  - **Paid-only APIs (locked under zero-budget mode):** OpenAI API, Anthropic Claude, DeepSeek (consumer web/Plus/Pro subscriptions explicitly noted as separate from developer API access).
- **UI Additions (`ui/pages.py`):** `Connect AI Providers` section on `Models`, 5-step beginner guide strip on `Evaluate`, `Model Recommendation` panel on `Results` and `Compare`, safe `.env.example` placeholders.
- **Full Automated Test Suite + Dependency Check:**
  - `pytest -q -W default` → **`106 passed, 0 failed in 15.74s`** (includes 7 new tests in `tests/test_providers_and_recommendation.py`).
  - `pip check` → **`No broken requirements found.`**
- **Live Server RAM, CPU & Health (`http://127.0.0.1:8501`, Idle):** `PID 21096` (`65.2 MB` WS / `55.2 MB` Private / `1.81s` CPU) + stub `PID 4360` (`4.2 MB` WS / `0.8 MB` Private) → **`69.4 MB` WS / `56.0 MB` Private combined**; `/_stcore/health` HTTP `200`.
- **Real Browser Screenshots (`1920x1080`, `1366x768`, `390x844`):** **BLOCKED / UNVERIFIED** (`DevToolsActivePort` `ENOENT`).

## 4.12 Final Product Experience Redesign — Deep Burgundy v3.0 (2026-12-27)

See **`UI_REDESIGN_REPORT.md`**.

- **Deep Burgundy & Warm Ivory System:** `#4C0B20` deep burgundy sidebar with `#FAF7F2` ivory labels (**`14.28:1`** AAA), `#800020` primary burgundy buttons (**`10.83:1`** AAA), `#FAF7F2` workspace, `#FFFFFF` panels, Manrope/Inter/Segoe UI local fallbacks. Dark mode button updated from `#171013` on `#B85B76` (`4.28:1`) to `#FFFFFF` on `#800020` (**`10.83:1`** AAA).
- **Model Selection Workspace & Flagship `Results` (Sections A–G):** Verified all 7 sections (`Evaluation Summary`, `Best Model Recommendation` deep burgundy hero panel, `Recommendations by Use Case`, `Simple Model Comparison`, `Graphical Performance Analysis` with 8 charts, `Question-Level Answer Analysis`, `Final Evaluation Conclusion`) render cleanly on real SQLite data.
- **Automated Verification:** Full suite `106` + `test_results_sections_a_to_g_render_with_real_data` → **`107/107` passing** (`8/8` in `tests/test_ui_smoke.py`, `6.92s`, zero em dashes, zero forbidden blue/cyan/purple hex codes).
- **Live Server OS RAM & CPU (Idle):** `PID 9280` (`64.6 MB` WS / `54.8 MB` Private / `1.61s` CPU) + stub `PID 13460` (`4.3 MB` WS / `0.8 MB` Private) → **`68.9 MB` WS / `55.6 MB` Private combined**; `/_stcore/health` HTTP `200`.
- **Real Browser Screenshots (`1920x1080`, `1366x768`, `390x844`):** **BLOCKED / UNVERIFIED** (`DevToolsActivePort` `ENOENT`).

## 4.13 Adjustable Global Font Size (2026-12-27)

- Added `FONT_PRESETS` (`Small 14px`, `Default 17px`, `Large 20px`, `Extra Large 23px`), `compute_font_scale()`, `load_ui_preferences()` / `save_ui_preferences()` (`data/ui_preferences.json`), CSS custom properties (`--fs-body`, `--fs-h1`, `--fs-h2`, `--fs-h3`, `--fs-nav`, `--fs-btn`, `--fs-input`, `--fs-table`, `--fs-caption`, `--fs-metric`, `--fs-answer`, `--fs-rec`, `--ctrl-h`), proportional Plotly chart title/label/margin scaling, and **`Settings -> Appearance -> Typography`** (`Small`, `Default`, `Large`, `Extra Large`, `− Decrease`, `+ Increase`, `Reset to default`, Live Typography Preview).
- **Full Offline Pytest Suite:** **`108 passed, 0 failed in 18.89s`** (includes `test_typography_font_size_controls_and_persistence` verifying presets, scaling, step buttons, reset, and persistence).
- **Live Server RAM, CPU & Health (`http://127.0.0.1:8501`, Idle):** `PID 20052` (`63.9 MB` WS / `54.4 MB` Private / `1.56s` CPU) + stub `PID 21080` (`4.3 MB` WS / `0.8 MB` Private) → **`68.2 MB` WS / `55.2 MB` Private combined**; `/_stcore/health` HTTP `200`.
- **Real Browser Check (`14px/17px/20px/23px`, Desktop/Laptop/Mobile):** **UNVERIFIED / BLOCKED** (Chrome remote debugging `DevToolsActivePort` unavailable on this host).

## 5. Remaining Issues / Pending Checks

| Item | Status | Notes |
| :--- | :--- | :--- |
| Key rotation advisory | Action Recommended | Gemini key was initially placed in `.env.example`; moved to `.env` and scrubbed from `.env.example`. Rotate in Google AI Studio if `.env.example` was ever shared/committed |
| Visual Chrome screenshots | UNVERIFIED | Chrome remote debugging disabled (`DevToolsActivePort` missing) |
| Active-tab browser RSS | UNVERIFIED | Requires open browser session |
| Google Colab cloud run | UNVERIFIED | Run updated `notebooks/AI_Evaluation_Pipeline.ipynb` in Colab |
| Live Ollama test | UNVERIFIED (Optional) | Optional local daemon currently stopped |
| GitHub push / Cloud deploy | BLOCKED (Approval Gate) | Do not push/deploy without explicit user approval |
