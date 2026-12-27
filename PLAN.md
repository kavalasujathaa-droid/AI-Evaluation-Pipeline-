# AI Evaluation Pipeline — Project Plan

**Mode:** FULL MODE  
**Risk Rating:** MEDIUM (local zero-budget Python app with optional external free-tier AI APIs, SQLite storage, and no automated paid usage or public deployment)  
**Repository:** `ai-evaluation-pipeline`  
**Target Environment:** Windows 11, Python 3.11, 8 GB RAM, RTX 3050 GPU (GPU not required for cloud APIs or mock mode)

---

## 1. Problem Statement

Choosing between free-tier AI models (Gemini models, optional local Ollama) is often based on guesswork rather than repeatable measurements. Beginners and small teams on modest hardware (8 GB RAM) need a lightweight, zero-budget tool that runs standardized prompts against multiple models, scores outputs with transparent task-appropriate metrics, records latency and errors, stores run history locally, and makes mock/demo runs unmistakably separate from live API evaluations.

## 2. Project Objectives

1. Provide a zero-budget, local-first AI evaluation workbench built with lightweight Python libraries.
2. Support sequential evaluation of Gemini (free tier), optional local Ollama, and a clearly labeled Mock provider.
3. Ship at least 30 original, multi-category test questions with CSV/JSON import, validation, editing, and export.
4. Score responses with modular, reproducible, task-appropriate metrics (exact match, numeric tolerance, keyword matching, RapidFuzz/token similarity, Precision/Recall/F1, manual review for open-ended tasks) alongside latency, success/failure rates, and token usage when reported.
5. Persist runs, datasets, models, responses, scores, and errors in SQLite without ever storing API keys.
6. Present results in a refined **Burgundy & Ivory** Light/Dark Streamlit workspace (`Segoe UI`, `14–36px`) with 6 sidebar sections (`Evaluate`, `Results`, `Compare`, `Datasets`, `Models`, `Settings`), zero fake statistics, and zero public Mock/Demo mode.
7. Include a standalone Google Colab notebook (`notebooks/AI_Evaluation_Pipeline.ipynb`) compatible with main-app CSV/JSON export and import.
8. Verify behavior with automated Pytest suites, security checks, and an honest `TEST_REPORT.md` distinguishing mock tests from live API tests.
9. Prepare GitHub documentation and Streamlit Community Cloud configuration without publishing or pushing until approved.

## 3. Explicit Exclusions

- No paid subscriptions, billing, or paid-only API models.
- No Docker, Kubernetes, LangChain, React, Node.js, PyTorch, or TensorFlow.
- No automatic downloading of large local AI models.
- No automatic switching from an exhausted free provider to another paid/unapproved service.
- No automatic push to GitHub or deployment without explicit user approval.

## 4. Technology Stack

| Layer | Choice | Purpose |
| :--- | :--- | :--- |
| Language | Python 3.11 (`3.11.9` verified locally) | Runtime |
| Frontend | Streamlit | Multi-page dark-theme dashboard |
| Cloud Provider | `google-genai` (Gemini API) | Primary free-tier cloud inference |
| Local Provider | Ollama HTTP API via `requests` (optional) | Optional offline inference |
| Data & Metrics | `pandas`, `rapidfuzz`, `scikit-learn` (lightweight metrics/TF-IDF cosine only) | Datasets & scoring |
| Charts | `plotly` | Interactive bar, line, category, and scatter charts |
| Storage | `sqlite3` (Python stdlib) | Local persistent history |
| Config & Secrets | `python-dotenv`, Streamlit Secrets | Env-based key loading |
| Testing | `pytest` | Automated unit/integration tests |
| Notebooks | Google Colab (`.ipynb`) | Independent cloud notebook |
| Hosting Prep | Git/GitHub, Streamlit Community Cloud | Docs & cloud config |

## 5. Free API Policy & Verified Model Candidates

Verified via official documentation search on `2026-12-27`. Exact free-tier eligibility and RPM/RPD/TPM/TPD limits can change per account, so the UI lets users verify connectivity and enter custom free-tier model IDs.

- **Gemini (`google-genai` SDK):** `gemini-3.5-flash-lite` (live-verified default), `gemini-3.1-flash-lite` (live-verified comparison model), `gemini-3.8-flash`, `gemini-flash-latest`. Free tier uses rate caps (RPM/RPD) with no billing required; prompts sent on the free tier may be used to improve Google products. (`gemini-2.5-flash` removed after returning `404` for new accounts.) Do not configure paid-only flagship models.
- **Ollama (Dynamic Local Discovery):** Installed local chat models discovered dynamically from `http://127.0.0.1:11434/api/tags` and `GET /api/ps` (never hardcoded, never auto-downloaded).
- **Internal Mock Provider:** Retained strictly for automated offline unit/regression tests; removed from the public user interface and excluded from live analytics.

### Quota Exhaustion Contract
When a provider returns quota/rate-limit exhaustion:
1. Immediately stop sending remaining requests to that provider in the current run.
2. Record the error in SQLite `error_logs` and display a clear quota-exceeded banner.
3. Preserve all already-completed responses and scores.
4. Let the user resume later or manually choose another available free provider.

## 6. Phase-Wise Timeline & Workflow

Every phase follows: `PLAN → IMPLEMENT → RUN → TEST → FIX → VERIFY → DOCUMENT`.

| Phase | Name | Primary Deliverables | Exit Gate |
| :--- | :--- | :--- | :--- |
| 00 | Planning and Architecture | `PLAN.md`, `PROGRESS.md`, `REQUIREMENTS.md`, `ARCHITECTURE.md` | All docs written and consistent |
| 01 | Project Setup | Directory layout, `requirements.txt`, `.env.example`, `.gitignore`, `config.py`, `app.py`, `setup.bat`, `run.bat`, venv | Venv created, deps installed, Streamlit starts cleanly |
| 02 | AI Model Integration | `providers/` (base, gemini, ollama, mock, factory) | Provider unit tests pass; connection tests & error mapping verified |
| 03 | Dataset Management | `datasets/sample_questions.json` & `.csv` (30+ items), `datasets/manager.py` | Validation rejects malformed files; CRUD & export verified |
| 04 | Evaluation Engine | `evaluation/` (scorers, metrics, engine, weights) | Scorers & weighted aggregation pass unit/boundary tests |
| 05 | Database Integration | `database/schema.py`, `database/repository.py` | All 7 tables, CRUD, comparison, delete, export verified; no keys stored |
| 06 | Professional Frontend | 10-page initial UI verification | Completed (superseded by Phase 06.1) |
| 06.1 | Complete Frontend & UX Redesign | Warm-paper (`#F7F5EF`) & olive (`#59643D`) 5-section redesign (`Home`, `Test AI`, `Benchmark`, `Results`, `Settings`), `assets/icon.svg`, plain-English copy | Wait for user visual approval before resuming Phase 07 |
| 07 | Google Colab Integration | `notebooks/AI_Evaluation_Pipeline.ipynb` | Paused until Phase 06.1 visual approval |
| 08 | Testing, Security & Optimization | `tests/` suite, `TEST_REPORT.md`, secret scan, memory check | All tests executed & documented; mock vs live distinguished |
| 09 | GitHub and Deployment | `README.md`, `LICENSE`, `docs/`, Streamlit Cloud notes & safe defaults | Ready for review; no push/deploy without approval |

## 7. Dependencies & Constraints

- Minimum Python: 3.11 (local machine verified: `Python 3.11.9`).
- Hardware budget: 8 GB RAM, Windows 11. Sequential API requests by default, small lightweight dependencies, bounded DB/UI queries, Streamlit caching (`st.cache_data` / `st.cache_resource`).
- No automatic GitHub push, secret creation, or cloud deployment without explicit approval.
- Live API tests depend on user-supplied `GEMINI_API_KEY` in `.env` (never committed).

## 8. Risks and Limitations

| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| Free-tier quota changes or 429 exhaustion | Interrupted evaluation runs | Stop provider immediately, persist completed rows, show resume guidance |
| Model deprecation on Gemini free tier | Connection errors | Allow custom model IDs in UI & validate via connection test |
| Heuristic text similarity mistaken for factuality | Misleading conclusions | Explicit UI disclaimers, label heuristic scores, provide manual review |
| Free-tier API data privacy | Prompts may be logged/used by providers | Warn users on API Settings page; avoid sensitive prompts |
| Streamlit Community Cloud ephemeral disk | Local SQLite resets on sleep/reboot | Document clearly; provide CSV/JSON export & backup/restore |
| Mock data mistaken for real model quality | Invalid benchmarking | Persistent `DEMO / MOCK` badge in UI, DB column `is_mock`, CSV/JSON metadata |
| Low RAM (8 GB) with heavy libraries | Sluggish UI or crashes | Exclude PyTorch/TF/LangChain; run requests sequentially |

## 9. Requirement Mapping to Plan

All requirement IDs in `REQUIREMENTS.md` (`REQ-001` to `REQ-030` and `NFR-001` to `NFR-008`) map directly to Phases 01–09 as tracked in `PROGRESS.md`.

## 10. Deployment Strategy

- **Local (Primary):** One-command startup on Windows (`run.bat` or `streamlit run app.py`) using a local `.venv` and SQLite file (`data/ai_eval.db`).
- **Google Colab (Secondary):** Standalone notebook loading keys from Colab Secrets, running evaluations, exporting CSV/JSON compatible with the main app's importer.
- **Streamlit Community Cloud (Prepared, not auto-deployed):** Default to Mock mode unless the owner configures Streamlit Secrets and access protection. Document sleep behavior, ephemeral SQLite storage, and JSON/CSV backup workflow.
