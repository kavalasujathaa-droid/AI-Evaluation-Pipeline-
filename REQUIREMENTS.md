# AI Evaluation Pipeline — Requirements Specification

## 1. Functional Requirements

| ID | Requirement | Priority | Phase |
| :--- | :--- | :--- | :--- |
| REQ-001 | Modular project layout with `app.py`, `config.py`, `providers/`, `evaluation/`, `datasets/`, `database/`, `tests/`, `notebooks/`, `reports/`, `docs/` | HIGH | 01 |
| REQ-002 | Windows 11 setup (`setup.bat`) and single-command startup (`run.bat`) scripts plus virtual environment setup | HIGH | 01 |
| REQ-003 | Config loading from `.env` and Streamlit Secrets with `.env.example` placeholders only | CRITICAL | 01 |
| REQ-004 | Separate provider modules: Gemini (`google-genai`), optional Ollama (HTTP), and Mock | HIGH | 02 |
| REQ-005 | API connection testing, configurable model selection, prompt submission, response text capture | HIGH | 02 |
| REQ-006 | Response latency measurement (ms) and token usage tracking when reported by provider | HIGH | 02 |
| REQ-007 | Error handling for missing/invalid keys, timeout, rate limit/quota exhaustion, network errors, unavailable model | CRITICAL | 02 |
| REQ-008 | Limited retry with backoff for transient errors; immediate stop on quota exhaustion preserving completed results | CRITICAL | 02 |
| REQ-009 | Sequential request execution by default; Ollama strictly optional | HIGH | 02 |
| REQ-010 | Clearly labeled Mock mode when API keys are missing; never present mock results as real AI results | CRITICAL | 02, 06 |
| REQ-011 | Sample dataset with at least 30 original questions covering all 6 required categories | HIGH | 03 |
| REQ-012 | Each question stores `question_id`, `category`, `prompt`, `expected_answer`, `evaluation_method`, `difficulty` | HIGH | 03 |
| REQ-013 | CSV/JSON upload with strict validation, clear rejection errors, preview, add/edit questions, and downloadable samples | HIGH | 03 |
| REQ-014 | Modular evaluation engine supporting exact match, numeric tolerance, keyword matching, text similarity (RapidFuzz & lightweight TF-IDF cosine), Precision/Recall/F1 | HIGH | 04 |
| REQ-015 | Task-appropriate scoring, explicit heuristic disclaimer, never claim similarity measures factual correctness/intelligence | CRITICAL | 04, 06 |
| REQ-016 | Manual review scoring for open-ended responses, persisted to SQLite | NORMAL | 04, 05, 06 |
| REQ-017 | Configurable scoring weights and reproducibility metadata (model ID, timestamp, settings, evaluation method version) | HIGH | 04, 05 |
| REQ-018 | SQLite schema with 7 tables: `models`, `datasets`, `test_questions`, `evaluation_runs`, `ai_responses`, `evaluation_scores`, `error_logs` | HIGH | 05 |
| REQ-019 | Save, retrieve, compare historical runs, delete selected runs, export CSV/JSON; never store API keys in DB | CRITICAL | 05 |
| REQ-020 | Modern dark-theme Streamlit UI with restrained blue/purple accents and all 10 required pages | HIGH | 06 |
| REQ-021 | Dashboard KPIs (runs, questions tested, avg score, avg latency, successes, failures) with zero fake stats | HIGH | 06 |
| REQ-022 | Charts (bar, line, category comparison, response comparison, score vs latency), progress indicators, search/filters, CSV/JSON export | HIGH | 06 |
| REQ-023 | Every visible button performs its real action | HIGH | 06 |
| REQ-024 | Standalone Google Colab notebook (`notebooks/AI_Evaluation_Pipeline.ipynb`) using Colab Secrets, independent of local server, with export compatible with main app import | HIGH | 07 |
| REQ-025 | Automated test suite covering unit, integration, black-box, white-box, API errors, invalid datasets, DB errors, and UI smoke checks | CRITICAL | 08 |
| REQ-026 | Secret exposure scan, dependency check, and measured memory usage (when environment supports) | CRITICAL | 08 |
| REQ-027 | `TEST_REPORT.md` documenting executed, passed, failed, unresolved tests, differentiating mock vs live API tests | HIGH | 08 |
| REQ-028 | Complete `README.md`, `LICENSE`, architecture doc, screenshots/status note, API setup, testing guide, known limitations | HIGH | 09 |
| REQ-029 | Streamlit Community Cloud deployment config defaulting to Mock mode with documented sleep/SQLite caveats and backup/export instructions | HIGH | 09 |
| REQ-030 | No push to GitHub, billing enablement, or deployment without explicit user approval | CRITICAL | 09 |

## 2. Non-Functional Requirements

| ID | Category | Requirement |
| :--- | :--- | :--- |
| NFR-001 | Zero Budget | Strictly free/open-source libraries and free-tier APIs only; never auto-switch to paid tiers |
| NFR-002 | Lightweight | Must run smoothly on Windows 11 with 8 GB RAM; exclude Docker, K8s, LangChain, React, Node, PyTorch, TensorFlow |
| NFR-003 | GPU-Optional | Cloud API and mock evaluation must work without a dedicated GPU |
| NFR-004 | Security | API keys stay strictly in env vars / Streamlit secrets; never printed in logs, DB, UI, notebooks, or Git |
| NFR-005 | Reliability | Graceful failure on missing keys, network loss, 429 quota limits, timeouts, malformed files, DB errors |
| NFR-006 | Reproducibility | Every evaluation records dataset snapshot/name, model ID, provider, parameters, UTC timestamp, and evaluator version |
| NFR-007 | Usability | Clear plain-English copy, responsive layout, beginner-friendly setup and empty states |
| NFR-008 | Transparency | Mock/demo outputs carry visible tags everywhere in UI, DB, and exported files |

## 3. Final Acceptance Criteria (Definition of Done)

1. Runs locally with one simple startup command (`run.bat` or `streamlit run app.py`).
2. Works on an 8 GB RAM Windows 11 laptop without heavy libraries or automatic model downloads.
3. Operates strictly without paid API services or billing.
4. Supports free-tier Gemini models, optional local Ollama, and clearly labeled Mock mode.
5. Evaluates 30+ questions across 6 categories using task-appropriate scoring methods.
6. Compares model scores, category breakdowns, and response latency with Plotly charts.
7. Persists evaluation history, manual reviews, and error logs locally in SQLite.
8. Generates downloadable CSV and JSON reports and supports re-importing Colab results.
9. Includes a standalone, valid Google Colab notebook.
10. Passes automated Pytest tests with honest documentation in `TEST_REPORT.md`.
11. Ships professional GitHub documentation and Streamlit Community Cloud configuration (mock-first).
12. Clearly distinguishes actual live AI results from mock/demo results everywhere.
