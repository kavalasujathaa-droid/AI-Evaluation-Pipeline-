# AI Evaluation Pipeline

A lightweight, zero-budget Python & Streamlit workspace for evaluating **multiple real AI models** (Google Gemini free tier + dynamically discovered local Ollama models), independently verifying answers where possible, and comparing evidence-backed results.

Designed for **Windows 11**, **Python 3.11**, and **8 GB RAM** laptops. Never enables paid subscriptions, billing, or automatic model downloads. Public Mock/Demo mode has been removed from the UI (internal mock fixtures remain strictly for automated tests).

---

## Key Features

- **Universal Modular Provider Support (Strict Zero-Budget Mode):**
  - **Primary (Free/Local):** **Google Gemini API** (`google-genai`, free tier) and **Local Ollama** (dynamically detected via `GET /api/tags` + `GET /api/ps`)
  - **Optional Free Plan:** **Groq** (lightweight HTTP adapter; only selectable after connection test passes)
  - **Optional Paid-Only APIs (Locked Under Zero-Budget Mode):** **OpenAI API**, **Anthropic Claude**, **DeepSeek** (consumer web/Plus/Pro plans are separate from developer APIs)
  - **Zero extra SDKs:** Groq, OpenAI, DeepSeek, and Anthropic reuse `requests`.
- **Intelligent Model Recommendations:** Deterministic, zero-API-call recommendations on `Results` and `Compare` with priorities (`Balanced`, `Accuracy first`, `Speed first`, `Reliability first`, `Local and private`), customizable weights, transparent ranking formula, honest ties, and `"No reliable winner"` when verification coverage is insufficient.
- **Independent Verification Engine (`v2.0.0`, Expected Answer Optional):**
  - Safe AST **Math / Percentage / Fraction** solver (`23 + 65` -> `88` verified automatically)
  - **Document-Based Evidence Verification** (`.docx`, `.txt`, `.md` with exact cited passages)
  - **Static Python AST Syntax Check** (never executes AI-generated code on host OS)
  - **Optional Anonymized AI Judge** (`AI-Assessed`, clearly separated from verified facts)
  - **Multi-Model Agreement Analysis** (explicitly never treated as proof of truth)
- **CSV, JSON & DOCX Datasets:** Upload Q&A tables, numbered questions, Q&A paragraphs, or reference documents safely (`python-docx`, size/ZIP/macro/encryption guards), edit extracted questions, and jump straight to `Evaluate`.
- **SQLite History (`v2`, 8 Tables):** Stores models, datasets, questions, reference documents, runs with heartbeats, responses, verification evidence, manual review revisions, and redacted error logs. Automatically recovers abandoned `running` runs to `interrupted` with resume support. **API keys are never stored in SQLite.**
- **6-Section NOIRÉ Responsive Workspace (Light + Dark, Custom 3-Font System):**
  1. **Evaluate** (Quick, Dataset, and Document evaluation)
  2. **Results** (evidence-first cards + mobile stacked comparison cards + interrupted-run recovery)
  3. **Compare** (verified accuracy, reference agreement, latency, reliability)
  4. **Datasets** (CSV/JSON/DOCX upload + 36Q starter benchmark)
  5. **Models** (live Gemini status + dynamically discovered Ollama models + optional providers)
  6. **Settings** (Appearance → Typography `14–23px`, masked keys, Ollama URL [disabled in `CLOUD_MODE`], DB backup [disabled in `CLOUD_MODE`], archived mock records, Colab import)
- **Design Attribution & Licensing:** Visual palette, layout proportions, and sharp `0px` geometry adapted from the official free [NOIRÉ — Hotel](https://www.framer.com/marketplace/templates/noir-hotel/) template by Shohag Sorkar (`@shohag-sorkar`, Framer Limited license; no hotel imagery or restricted template assets redistributed). Typography is bundled locally under **SIL Open Font License 1.1** in `static/fonts/`: `Source Serif 4` (italic display headings and upright bold `700` AI model names), `IBM Plex Mono` (navigation, technical IDs, metrics), and `Inter` / `Inter Italic` (body text, tables, helper copy). See [NOIRE_DESIGN_TOKENS.md](docs/NOIRE_DESIGN_TOKENS.md).
- **Standalone Google Colab Notebook:** `notebooks/AI_Evaluation_Pipeline.ipynb` runs independently using Colab Secrets and exports CSV/JSON files directly importable into the main app.

## Architecture

```mermaid
flowchart LR
    UI["Streamlit Workspace (6 Sections)"] --> Runner["Sequential Multi-Model Runner"]
    Runner --> Providers["Gemini (Cloud) / Ollama (Dynamic Local)"]
    Runner --> Verifier["Independent Verification Engine (v2.0.0)"]
    Verifier --> DB["SQLite v2 (8 Tables, No API Keys)"]
    DB --> Charts["Purposeful Plotly Charts & Export"]
    Colab["Google Colab Notebook"] -. "CSV / JSON" .-> DB
```

Full details live in [ARCHITECTURE.md](ARCHITECTURE.md), [PLAN.md](PLAN.md), [REQUIREMENTS.md](REQUIREMENTS.md), and [PROGRESS.md](PROGRESS.md).

## Technology Stack

Python 3.11 · Streamlit · `google-genai` · `requests` · Pandas · RapidFuzz · Scikit-learn · Plotly · SQLite · `python-dotenv` · Pytest · Google Colab

*(No Docker, Kubernetes, LangChain, React, Node.js, PyTorch, or TensorFlow.)*

## Quick Start (Windows 11)

1. Open a terminal inside `ai-evaluation-pipeline/`.
2. Run setup once to create `.venv`, install lightweight dependencies, and copy `.env.example` → `.env`:
   ```bat
   setup.bat
   ```
3. *(Optional)* Open `.env` and paste your own free-tier `GEMINI_API_KEY`. Public demo/mock mode is disabled in the UI; if neither Gemini nor Ollama is configured, the workspace reports an honest connection error.
4. Launch the dashboard with one command:
   ```bat
   run.bat
   ```

Manual alternative:
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## API Setup (Free Tier Only)

- **Gemini API:** Create a free key in [Google AI Studio](https://aistudio.google.com/). Note that Google free-tier prompts may be used to improve Google products — avoid sending sensitive data.
- **Ollama (Optional):** Install Ollama manually only if you want local offline models (`OLLAMA_BASE_URL=http://localhost:11434`). This app never downloads models automatically.

## Testing

Run the automated suite inside `.venv`:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

See [FINAL_TEST_REPORT.md](FINAL_TEST_REPORT.md) (`118/118` tests passing), [SECURITY_AUDIT.md](SECURITY_AUDIT.md), [RESPONSIVE_TEST_REPORT.md](RESPONSIVE_TEST_REPORT.md), and [DEPLOYMENT_READINESS.md](DEPLOYMENT_READINESS.md).

## Google Colab Notebook

Open `notebooks/AI_Evaluation_Pipeline.ipynb` in Google Colab:
1. Add `GEMINI_API_KEY` via Colab **Secrets** (optional; falls back to Mock mode).
2. Run cells sequentially to evaluate, plot charts, and download `colab_eval_export.json` / `.csv`.
3. Import into the local dashboard via **Evaluation History → Import Results from Google Colab**.

## Streamlit Community Cloud Notes

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) and [DEPLOYMENT_READINESS.md](DEPLOYMENT_READINESS.md). Free Streamlit Community Cloud instances sleep after inactivity and local SQLite files reset on restart. Set `CLOUD_MODE = "true"` in Secrets, restrict app access to authorized viewers, and never expose a shared `GEMINI_API_KEY` on an unauthenticated public URL.

## Known Limitations

- Heuristic metrics (keyword overlap, RapidFuzz, TF-IDF cosine, token F1) measure lexical overlap only — they do not establish factual correctness or intelligence.
- Free-tier API catalogs and rate limits change periodically; custom model IDs can be added in **Model Configuration**.
- Screenshots of the live UI are pending manual browser capture after local startup (see `PROGRESS.md`).
- Local SQLite data is ephemeral on free cloud hosts; export CSV/JSON backups regularly.

## License

MIT License — see [LICENSE](LICENSE).
