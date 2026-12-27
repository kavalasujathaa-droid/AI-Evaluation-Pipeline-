# AI Evaluation Pipeline — System Architecture

## 1. Architectural Principles

- **Local-First & Lightweight:** Pure Python 3.11 + Streamlit + SQLite. No background servers, brokers, containers, or heavy ML frameworks.
- **Zero-Budget Safety:** Providers are explicitly configured as free-tier/local/mock. Quota errors halt that provider rather than falling back to paid endpoints.
- **Single Source of Truth:** `config.py` owns default settings, env loading, model catalogs, and version tags. `database/repository.py` owns all SQLite access.
- **Clear Provenance:** Every evaluation run and response carries `is_mock`, `provider`, `model_id`, `evaluator_version`, `settings_json`, and UTC timestamps.

## 2. Directory Structure

```text
ai-evaluation-pipeline/
├── .streamlit/
│   └── config.toml            # Burgundy & Ivory light default theme
├── app.py                     # 6-section sidebar router (Evaluate, Results, Compare, Datasets, Models, Settings)
├── config.py                  # Settings, env loading, Gemini catalog (dynamic Ollama, internal-only mock)
├── requirements.txt           # Minimal pinned/bounded dependencies
├── .env.example               # Safe placeholder env vars only
├── .gitignore                 # Ignore venv, .env, DB, caches, reports temp
├── setup.bat                  # Windows venv + dependency installer
├── run.bat                    # Windows one-command launcher
├── PLAN.md
├── PROGRESS.md
├── REQUIREMENTS.md
├── ARCHITECTURE.md
├── TEST_REPORT.md
├── README.md
├── LICENSE
├── providers/
│   ├── __init__.py
│   ├── base.py                # ProviderResponse, ProviderError, BaseProvider
│   ├── mock_provider.py       # Deterministic clearly-labeled mock provider
│   ├── gemini_provider.py     # Google GenAI SDK (`google-genai`, primary cloud free tier)
│   ├── ollama_provider.py     # Dynamic local HTTP discovery & thinking-model handler
│   ├── openai_compat_provider.py # Optional lightweight REST: Groq, OpenAI, DeepSeek
│   ├── anthropic_provider.py  # Optional lightweight REST: Anthropic Claude
│   └── factory.py             # Provider registry & zero-budget safeguards
├── datasets/
│   ├── __init__.py
│   ├── manager.py             # Load, validate, CRUD, CSV/JSON/DOCX import/export
│   ├── docx_parser.py         # Safe local DOCX parser (size/ZIP/macro/encryption guards)
│   ├── sample_questions.json  # 30+ original questions (6 categories)
│   └── sample_questions.csv   # Mirror CSV sample for download
├── evaluation/
│   ├── __init__.py
│   ├── reference_validator.py # Safe AST math/percentage/fraction solver & mismatch detector
│   ├── verification.py        # Task-aware independent verification, AI Judge, agreement analysis
│   ├── explanations.py        # Deterministic plain-English explanations & Auto method resolver
│   ├── scorers.py             # Exact, numeric, keyword, similarity, PRF1
│   ├── runner.py              # Sequential multi-model runner with heartbeat, resume & quota halt
│   └── version.py             # Evaluator version (2.0.0) & honesty disclaimers
├── database/
│   ├── __init__.py
│   ├── schema.py              # 8-table SQLite schema v2 (adds documents, heartbeat, evidence, reviews)
│   └── repository.py          # Parameterized CRUD, interrupted recovery, re-scoring, exports
├── ui/
│   ├── __init__.py
│   ├── theme.py               # Burgundy & Ivory Light/Dark CSS (`Segoe UI`, 14–36px)
│   ├── charts.py              # Purposeful Plotly charts (no pie charts)
│   └── pages.py               # 6 workspace sections (Evaluate, Results, Compare, Datasets, Models, Settings)
├── notebooks/
│   └── AI_Evaluation_Pipeline.ipynb
├── tests/
│   ├── __init__.py
│   ├── test_providers.py
│   ├── test_datasets.py
│   ├── test_evaluation.py
│   ├── test_database.py
│   └── test_integration.py
├── reports/                   # Exported CSV/JSON/backups (gitignored data)
└── docs/                      # Additional docs & screenshot notes
```

## 3. High-Level Architecture Diagram

```mermaid
flowchart TD
    User["User (Browser / Windows 11)"] --> UI["Streamlit Dashboard (10 Pages)"]
    UI --> Config["config.py (.env / st.secrets)"]
    UI --> DS["Dataset Manager (CSV/JSON Validation)"]
    UI --> Runner["Sequential Evaluation Runner"]
    Runner --> Factory["Provider Factory"]
    Factory --> Gemini["Gemini Provider (google-genai)"]
    Factory --> Ollama["Ollama Provider (Optional HTTP)"]
    Factory --> Mock["Mock Provider (Clearly Labeled)"]
    Runner --> Scorer["Evaluation Engine (Task-Appropriate Metrics)"]
    Scorer --> DB["SQLite Repository (7 Tables, No API Keys)"]
    UI --> DB
    DB --> Charts["Plotly Visualizations & Leaderboard"]
    DB --> Export["CSV / JSON Export & Backup"]
    Colab["Google Colab Notebook"] -. "CSV / JSON Import/Export" .-> DS
    Colab -. "CSV / JSON Import/Export" .-> DB
```

## 4. Data Flow

1. **Configuration:** On startup, `config.py` loads `.env` (if present) and optional Streamlit Secrets into memory without printing or saving keys to SQLite.
2. **Dataset Prep:** Users load the bundled 30+ question sample, upload CSV/JSON, or add/edit rows. `datasets/manager.py` validates required fields, categories, evaluation methods, difficulty levels, and non-empty prompts/answers.
3. **Evaluation Execution:** The user picks one or more provider/model configs and scoring weights. `evaluation/runner.py` iterates sequentially (`question → model` or `model → question`) with configurable delay to respect free-tier rate limits.
4. **Provider Call & Error Handling:** Each provider returns a `ProviderResponse` (text, latency_ms, token counts, raw model ID, `is_mock`, error status/type). Transient errors (network blip, 5xx) use limited retry with backoff. Quota/429 exhaustion immediately sets a stop flag for that provider, logs the error, preserves completed rows, and surfaces a clear message.
5. **Scoring:** `evaluation/scorers.py` routes each response to its declared task-appropriate scorer (exact match, numeric with tolerance, keyword matching, RapidFuzz + lightweight token similarity, or manual-review placeholder for open-ended tasks). Weighted composite scores are computed and labeled heuristic where applicable.
6. **Persistence & Review:** Results, scores, run metadata, and errors are written immediately per question to SQLite via parameterized queries so partial runs survive crashes or quota halts.
7. **Visualization & Export:** Dashboard pages query SQLite for real metrics, render Plotly charts, allow manual review score updates, and export CSV/JSON bundles compatible with Google Colab.

## 5. SQLite Database Schema (7 Tables)

No table ever stores API keys, tokens, or secrets.

1. **`models`** — `id`, `provider`, `model_id`, `display_name`, `is_free_tier`, `is_mock`, `default_temperature`, `default_max_tokens`, `notes`, `created_at`
2. **`datasets`** — `id`, `name`, `description`, `source_type` (`sample`/`upload`/`colab`/`custom`), `question_count`, `created_at`
3. **`test_questions`** — `id`, `dataset_id` (FK), `question_id`, `category`, `prompt`, `expected_answer`, `evaluation_method`, `difficulty`, `metadata_json`, `created_at`, `updated_at`
4. **`evaluation_runs`** — `id`, `run_name`, `dataset_id` (FK), `dataset_name`, `status` (`running`/`completed`/`partial_quota`/`failed`), `is_mock`, `evaluator_version`, `settings_json`, `weights_json`, `total_questions`, `completed_requests`, `failed_requests`, `avg_score`, `avg_latency_ms`, `started_at`, `finished_at`
5. **`ai_responses`** — `id`, `run_id` (FK), `model_db_id` (FK), `provider`, `model_id`, `question_id`, `category`, `prompt`, `expected_answer`, `response_text`, `latency_ms`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `success`, `is_mock`, `error_type`, `error_message`, `created_at`
6. **`evaluation_scores`** — `id`, `response_id` (FK), `run_id` (FK), `evaluation_method`, `is_heuristic`, `exact_match_score`, `numeric_score`, `keyword_score`, `similarity_score`, `precision_score`, `recall_score`, `f1_score`, `auto_score`, `manual_score`, `manual_notes`, `final_score`, `details_json`, `evaluator_version`, `scored_at`
7. **`error_logs`** — `id`, `run_id` (FK nullable), `provider`, `model_id`, `question_id`, `error_type`, `message`, `created_at`

Foreign keys are enabled (`PRAGMA foreign_keys = ON`) with `ON DELETE CASCADE` for deleting selected evaluation runs cleanly.

## 6. Security & Trust Boundaries

- **Secrets:** Kept strictly in `.env` (gitignored) or Streamlit Secrets. Masked in UI inputs (`type="password"`). Never persisted to SQLite, logs, or exported CSV/JSON.
- **SQL Injection:** All SQLite statements use parameterized `?` placeholders.
- **File Uploads:** CSV/JSON parsing catches decode/schema errors and enforces row/size safety limits before insertion.
- **CSV Formula Injection:** Note/sanitize risk awareness on export; raw data preserved in JSON.
- **External Network:** Only user-initiated calls to official Gemini endpoints or local Ollama (`localhost:11434` by default). Bounded timeouts on every HTTP/SDK call.
- **Public Cloud Safety:** Streamlit Community Cloud config defaults to Mock mode with zero embedded keys.
