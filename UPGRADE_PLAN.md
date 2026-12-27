# AI Evaluation Pipeline — Major Product Upgrade Plan

**Date:** 2026-12-27  
**Mode:** FULL MODE · **Risk:** HIGH (providers, SQLite schema/recovery, verification engine, DOCX parser, multi-model execution, complete UI redesign)  
**Scope:** Reopened Phase 06 — Multi-Model AI Evaluation & Independent Answer Verification Workspace (Phases 08 and 09 remain paused)  
**Pre-Upgrade DB Backup:** `data/backups/ai_eval_backup_upgrade.db` (`126,976` bytes)

---

## 1. Audit Findings (Verified Against Live Repo, DB & Ollama)

1. **Dynamic Ollama models were hardcoded:** `config.py` listed `llama3.2:1b`, `qwen2.5:1.5b`, and `phi3:mini` — none of which are installed. Live probe against `http://127.0.0.1:11434` succeeded:
   - `GET /api/tags` → **4 installed models:**
     - `qwen2.5-coder:7b` (`4.68 GB`, `7.6B`, `Q4_K_M`, `completion, tools, insert`)
     - `qwen3:1.7b` (`1.36 GB`, `2.0B`, `Q4_K_M`, `completion, tools, thinking`)
     - `lfm2.5-thinking:1.2b` (`0.73 GB`, `1.2B`, `Q4_K_M`, `completion, tools, thinking`)
     - `nomic-embed-text:latest` (`0.27 GB`, `137M`, `F16`, **`embedding` only — must not be offered as chat/eval model**)
   - `GET /api/ps` → `200 {"models": []}` (server running, 0 models currently loaded).
2. **Demo/Mock mode was exposed in the user UI:** Mock models (`mock-alpha-v1`, etc.) and a demo toggle existed in `config.py` / `Settings` / `Results`, risking confusion with real evaluations. Internal mocked tests must stay; public UI must show **only Gemini + installed Ollama models** and archive existing mock `Run #2` separately.
3. **Single-model UX & mandatory expected answer:** `Evaluate` defaulted to one model and depended heavily on a user-supplied expected answer instead of offering **multi-model selection**, **optional expected answers**, **automatic independent verification** (math incl. percentages/fractions, document evidence, static programming checks, optional AI Judge, multi-model agreement analysis), and **Document Evaluation**.
4. **Interrupted `Run #5` stuck in `running`:** `evaluation_runs` lacked a `heartbeat_at` column and startup recovery logic to mark abandoned `running` runs as `interrupted` while preserving completed responses and enabling safe resume/retry without duplicates.
5. **No DOCX dataset/document parser:** `python-docx` is now installed (`1.2.0`, `lxml 6.2.1`) to parse DOCX Q&A tables, numbered questions, Q&A paragraphs, topic sections, and reference passages safely with ZIP/size/signature guards and prompt-injection separation.
6. **Visual theme & typography mismatch:** Previous neutral graphite theme had dark buttons that rendered poorly in screenshots and lacked the refined **burgundy & ivory** palette (`#722F37`, `#4A1724`, `#F7F4F2`, `#FFFFFF`, Dark `#161214`/`#211B1E`/`#D69AA7`), `Segoe UI` typography (`16–17px` body/inputs/buttons, `30–36px` headings), 6-section sidebar (`Evaluate`, `Results`, `Compare`, `Datasets`, `Models`, `Settings`), and evidence-first Results cards.

---

## 2. Target Architecture & Module Plan

| Step | Component / Files | Planned Changes |
| :--- | :--- | :--- |
| 1 | `requirements.txt`, `config.py` | Pin `python-docx>=1.1.0,<2.0.0`. Remove hardcoded `ollama` catalog from `FREE_TIER_MODELS` and mark `mock` internal-only (`DEFAULT_PROVIDER = "gemini"`, `OLLAMA_BASE_URL = "http://127.0.0.1:11434"`). Add new `VERIFICATION_MODES` and `VERIFICATION_STATUSES`. |
| 2 | `providers/ollama_provider.py`, `providers/factory.py` | Add `discover_models()` (`GET /api/tags` + `GET /api/ps`, returns name, size, parameter size, capabilities, `is_embedding_only`, `is_loaded`), server reachability check, conservative `num_ctx=2048` / `num_predict` defaults for 8 GB RAM, and safe `unload_model()` (`keep_alive: 0` ONLY for models loaded by this app). Never run `ollama serve` or download models. Keep `MockProvider` internal-only (`factory` still allows explicit `force_mock=True` for automated tests, never silent fallback). |
| 3 | `evaluation/reference_validator.py` | Upgrade safe AST parser (no `eval`/`exec`) to handle arithmetic (`+`, `-`, `*`, `/`, `^`/`**` capped, parens), **percentages** (`20% of 150`, `15% + 10%`, `50 is what % of 200`), **fractions** (`1/2 + 1/3`, `3/4 * 8`), and simple standalone math without requiring an expected answer (`23 + 65` → `88`). |
| 4 | `evaluation/verification.py` *(new)* | Complete task-aware independent verification engine (`EVALUATOR_VERSION=2.0.0`): question classification, deterministic math verification, user-provided reference verification (conflict detection), document evidence retrieval & passage grounding (exact citation: filename, heading, paragraph/table row), static programming verification (Python `ast.parse` syntax + instruction checks; explicitly labels runtime correctness **Unverified** without sandbox), optional AI-as-a-Judge (different model preferred, anonymized `Response A/B`, structured JSON validation, self-judge disclosure), multi-model agreement analysis (explicitly separating agreement from factual correctness), consistent 10-status system, and contradiction-free plain-English `"Why this result?"` explanations. |
| 5 | `evaluation/version.py`, `evaluation/scorers.py`, `evaluation/explanations.py`, `evaluation/runner.py` | Bump `EVALUATOR_VERSION` to `2.0.0`. Integrate `verification.py`, make `expected_answer` optional, support multi-model sequential execution with heartbeat updates, `resume_run_id` / duplicate `(run_id, provider, model_id, question_id)` protection, optional Ollama unload-after-run, and optional AI Judge pass (only after showing estimated judge requests). |
| 6 | `datasets/docx_parser.py` *(new)*, `datasets/manager.py` | Safe local DOCX parser (magic-byte ZIP check, max file size `5 MB`, max decompressed size `25 MB`, max ZIP entries, rejects encrypted/malformed/macros/external refs). Supports Q&A tables, numbered questions, Q&A paragraphs, topic sections, and reference passages with source location & warnings. Extends `manager.py` to CSV/JSON/DOCX and distinguishes **Import as question dataset** vs **Import as reference document**. Treats all document content strictly as untrusted data. |
| 7 | `database/schema.py`, `database/repository.py` | Safe schema migration (`SCHEMA_VERSION = 2`): add `heartbeat_at` and `run_metadata_json` to `evaluation_runs`, `verification_status` / `evidence_json` / `review_updated_at` / `review_revision` to `evaluation_scores`, and `documents` table for stored reference documents (optional). Add `recover_interrupted_runs()` (marks abandoned `running` runs as `interrupted` without deleting rows), `get_completed_keys_for_run()`, `list_archived_mock_runs()`, and `save_manual_review_v2()` keeping automated scores separate from manual overrides. Archive historical mock `Run #2` out of default user analytics (never deleted). |
| 8 | `.streamlit/config.toml`, `assets/icon.svg`, `ui/theme.py`, `ui/charts.py` | Complete **Burgundy & Ivory** Light/Dark design system, `Segoe UI` typography (app `24–28px`, h1 `30–36px`, h2 `22–26px`, body/inputs/buttons `16–17px`, tables `15–16px`, captions `>=14px`, answers `32–40px`), accessible focus indicators, zero blue/cyan/purple, fixed readable button contrast, and purposeful burgundy/green/red/amber Plotly charts (no pie charts). |
| 9 | `app.py`, `ui/pages.py` | New 6-section sidebar navigation (**`Evaluate`**, **`Results`**, **`Compare`**, **`Datasets`**, **`Models`**, **`Settings`**). Searchable multi-select model picker grouped into **Cloud Models — Gemini** and **Local Models — Ollama** (zero Mock models in UI). Three Evaluate modes (**Quick Evaluation**, **Dataset Evaluation**, **Document Evaluation**). Evidence-first Results workspace with interrupted-run recovery (`Resume`, `Retry failed`, `View partial`, `Delete`). Multi-model Compare separating verified accuracy, reference agreement, judge/heuristic quality, speed, and reliability. Dedicated `Models` page with live refresh and loaded/installed/size badges. |
| 10 | `tests/test_upgrade_verification.py` *(new)* + existing tests | Cover all 30 mandatory functional & regression scenarios offline with deterministic fixtures, update existing tests that asserted removed UI mock mode/old version, run complete Pytest suite, execute small **real live Gemini + Ollama (`qwen2.5-coder:7b` or `qwen3:1.7b`)** smoke test, measure real OS RAM/CPU, and attempt browser verification at `1920x1080`, `1366x768`, `390x844` in Light & Dark modes. |
| 11 | Docs | Create `BUG_FIX_REPORT.md`, `VERIFICATION_ENGINE.md`, `UI_REDESIGN_REPORT.md`; update `PLAN.md`, `ARCHITECTURE.md`, `PROGRESS.md`, `TEST_REPORT.md`, `README.md`, and sync `notebooks/AI_Evaluation_Pipeline.ipynb` version/catalog notes. |

---

## 3. Non-Negotiable Constraints

- Zero Groq, zero paid APIs/billing, zero automatic model downloads, zero Docker/React/Node/heavy frameworks.
- Never execute arbitrary user or AI-generated code (`eval`/`exec`) on the host OS.
- Never expose or log real API keys.
- Never silently fall back to Mock/Demo responses.
- Never treat multi-model agreement as factual proof.
- Preserve existing `Run #1`, `Run #2` (archived mock), `Run #4`, `Run #5` (recovered to `interrupted` with 3 saved rows preserved), and 36-question benchmark dataset.
- Do not start Phase 08 or Phase 09.
