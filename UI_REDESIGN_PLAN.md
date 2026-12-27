# AI Evaluation Pipeline — UI & Product Redesign Plan

**Date:** 2026-12-27  
**Scope:** Reopened Phase 06 (Complete Product, UX, and UI Redesign)  
**Constraint:** Reuse existing Python/Streamlit/SQLite/Gemini backend. Do not delete existing records without approval. Zero Groq, zero paid services, zero blue/cyan/purple accents.

---

## 1. Audit of Existing Problems

1. **Wrong default entry point:** Previous layouts opened on a Home/Overview screen instead of putting the primary evaluation workflow in front of the user immediately.
2. **Multi-model bias:** Forms defaulted to multi-model selection even when a beginner only wants to test a single free-tier Gemini model (`gemini-3.5-flash-lite` or `gemini-3.1-flash-lite`).
3. **Weak result clarity:** Results lacked a single consistent status (`Passed`, `Partial match`, `Failed`, `Needs manual review`, `Request failed`, `Cancelled`) and lacked a deterministic, plain-English **"Why this score?"** explanation derived directly from evaluator output.
4. **Incomparable-run risk discovered in live SQLite audit:**
   - `Run #1` (`gemini-3.5-flash-lite`, live, 6 rows): `GK-001`, `INST-002`, `LOGIC-003`, `MATH-001`, `PROG-005`, `SUM-001` (avg `0.82`).
   - `Run #2` (`mock`, Colab CSV import, 24 rows, `export_id=null`): demo data (`is_mock=1`). `Run #3` is already absent from SQLite (deleted before this audit).
   - `Run #4` (`gemini-3.1-flash-lite`, live, 6 rows): `GK-001`..`GK-006` (avg `0.7842`). Shares **only `GK-001`** with `Run #1`! Comparing raw averages across disjoint question sets would be misleading.
   - `Run #5` (`gemini-3.1-flash-lite`, live, `status='running'`, `0` recorded successes, **`3` orphaned response rows**): interrupted benchmark left in `running` state. Preserved intact pending user decision.
5. **Theme & theme switching:** Previous warm-olive palette did not provide the requested neutral light (`#F7F7F5` / `#18181B`) + dark (`#111111` / `#F4F4F5`) developer-tool design system or a working Light/Dark toggle.
6. **Cross-format Colab duplicate detection:** CSV imports lack `export_id`, so content-hash normalization must match JSON and CSV exports reliably.

---

## 2. Proposed Navigation (5 Primary Sections, `Evaluate` Default)

1. **`Evaluate`** *(default landing page)* — Houses **Quick Test** (single-model default), **Dataset Evaluation** (single-model sequential benchmark), and links directly to **Model Comparison** (`Compare`).
2. **`Results`** — Saved evaluations history, search/source filters, individual run details, manual review, CSV/JSON export, Colab import, and safe run deletion (with confirmation). Live Gemini and Demo (mock) records stay clearly separated.
3. **`Compare`** — Enabled only when **2 or more compatible models/runs** are available. Aligns answers on **shared questions only**, highlights differences neutrally, shows tables first and restrained charts only when useful.
4. **`Datasets`** — Browse existing 36-question benchmark, preview, add/edit/delete questions (with confirmation), upload validated CSV/JSON, and download datasets.
5. **`Settings`** — Light/Dark theme selector (default Light), Gemini API status & connection test, verified free-tier models, optional Ollama toggle, explicit Demo mode (never silent fallback), database backup/restore, and technical error diagnostics.

---

## 3. Core User Journeys

1. **First-time single-model evaluation:** Open app → immediately see `Evaluate` (**Quick Test**) → one Gemini model preselected → enter question & expected answer (method auto-recommended) → click **Run evaluation** → read status, expected vs actual answer side by side, score, response time, token count, and **"Why this score?"** → optionally save.
2. **Dataset evaluation:** Switch mode on `Evaluate` to **Dataset Evaluation** → select one model + dataset + question count → review estimated API request count → run sequentially → review summary (strongest/weaker categories, attention items, limitations) + filterable results table.
3. **Compatible model comparison:** Open `Compare` → select 2+ live Gemini models or runs → view warning if question sets/versions/sources differ → inspect aligned table on **shared questions only**.
4. **History & Colab import:** Open `Results` → inspect `Run #1`, `Run #2`, `Run #4`, `Run #5` → export CSV/JSON → import Colab export with duplicate detection blocking re-imports.
5. **Safe failure handling:** Missing API key or exhausted quota clearly explains why live evaluation cannot proceed without silently switching to mock mode.

---

## 4. Design System (Neutral Developer Tool)

- **Light theme (default):** bg `#F7F7F5`, surface `#FFFFFF`, text `#18181B`, secondary `#52525B`, border `#E4E4E7`, primary button `#18181B` / `#FFFFFF`.
- **Dark theme:** bg `#111111`, surface `#1B1B1B`, text `#F4F4F5`, secondary `#A1A1AA`, border `#303030`, primary button `#F4F4F5` / `#18181B`.
- **Status accents only:** muted green (Passed), muted red (Failed / Request failed), restrained amber (Partial match / Needs manual review / Demo notice).
- **Strictly excluded:** blue, cyan, purple, neon, glow, glassmorphism, decorative metric cards, fake stats, emojis, marketing slogans, em dashes.

---

## 5. Evaluation Thresholds & Honesty Rules

| Method Type | Passed | Partial match | Failed |
| :--- | :--- | :--- | :--- |
| Deterministic (`exact_match`, `numeric`) | `1.0` | `0.5` *(earlier conflicting number)* | `0.0` |
| Heuristic (`keyword`, `similarity`) | `>= 0.80` *(no negation warning)* | `0.40 – 0.79` *(or negation warning)* | `< 0.40` *(note: paraphrase caveat shown)* |
| `manual_review` | Human scored `>= 0.80` | Human scored `0.40 – 0.79` | Human scored `< 0.40` *(until reviewed: `Needs manual review`)* |
| Request error / timeout / quota | — | — | Classified as **`Request failed`** (NOT an incorrect answer) |
| Cancelled | — | — | Classified as **`Cancelled`** |

---

## 6. Planned Code Changes

1. **`evaluation/explanations.py`** *(new)* — Deterministic status classifier, thresholds, plain-English `"Why this score?"` generator, and `recommend_evaluation_method()`.
2. **`database/repository.py`** — Normalize Colab fingerprint across CSV & JSON formats so cross-format duplicates are also rejected (zero schema change, zero data deletion).
3. **`.streamlit/config.toml`** — Neutral light defaults (`#F7F7F5`, `#FFFFFF`, `#18181B`).
4. **`ui/theme.py`** — Dual Light/Dark CSS system with working theme switcher, neutral borders, restrained radii, zero blue/cyan/purple, responsive layouts (`1920x1080`, `1366x768`, `390x844`).
5. **`ui/charts.py`** — Neutral monochrome/stone Plotly charts styled dynamically for Light/Dark themes (shown only when clearer than a table).
6. **`ui/pages.py` & `app.py`** — Complete 5-section UX: `Evaluate` (default), `Results`, `Compare`, `Datasets`, `Settings`.
7. **`tests/test_explanations.py` & `tests/test_ui_smoke.py`** — Comprehensive offline tests for explanations, thresholds, status honesty, dual-theme compliance, 5-section nav, shared-question comparison, and Colab cross-format dedup.

---

## 7. Acceptance Criteria

- Evaluate opens immediately with single-model Gemini Quick Test ready.
- Zero blue/cyan/purple colors, neon, glow, emojis, fake statistics, or unnecessary animations.
- Both Light and Dark themes render cleanly with readable contrast.
- Every result shows status → question → expected vs actual side by side → main metrics → deterministic `"Why this score?"` → expandable detailed analysis.
- Compare aligns strictly on shared questions and warns on mismatches.
- Existing `Run #1`, `Run #2`, `Run #4`, `Run #5`, 36-question dataset, and 10 models remain untouched.
- Full Pytest suite passes.
- Real browser check attempted and honestly reported (manual checklist provided if Chrome remote debugging remains blocked).

---

## 8. Urgent Bug-Fix & UI Repair Addendum (2026-12-27)

See **`BUG_FIX_REPORT.md`** for full root-cause details and verification evidence.

- **Evaluation method bug fixed:** Defaulted `qt_method` to **`auto`** (no longer stuck on `manual_review`), resolved dynamically via `resolve_evaluation_method()`, while preserving explicit user overrides.
- **Safe arithmetic reference validator added:** `evaluation/reference_validator.py` (AST allowlist, no `eval`/`exec`) flags mismatches like `25 + 45` vs `50` (`Reference Answer Mismatch`, excluded from model correctness) and offers one-click correction to `70`.
- **Evaluator bumped to `1.2.0`:** Added `accepted_answers`, contradiction `0.50` cap, clearer `exact_match`/`similarity` plain-English explanations, and zero-API-call `rescore_response()` with revision tracking.
- **Dataset upload restored at top of `Datasets`:** Accepts minimal `question` + `expected_answer` CSV/JSON with aliases, column mapping, preview, and **`Use this dataset`** jump directly into `Evaluate -> Dataset evaluation`.
- **Wide workspace & typography repaired:** `max-width: 100%`, persistent expanded compact sidebar, `h1=32px`, `h2=22px`, `body=16px`, `inputs=16px/44px`, `buttons=15px/44px`, `captions>=14px`, `metrics=34px`, neutral graphite `assets/icon.svg`.
- **Automated status:** `80 passed, 0 failed` (`pytest -q -W default`), deep `AppTest` Flows 1–6 PASS, live server `http://127.0.0.1:8501` (`69.4 MB` WS / `56.0 MB` Private idle). Browser visual check remains **BLOCKED** (`DevToolsActivePort` missing).
