# AI Evaluation Pipeline — Security Audit Report (Phase 08.1)

**Date:** 2026-12-27  
**Branch:** `feat/noire-responsive-ui` (base `main` at `be52c66`, no remote configured, nothing pushed)  
**Evaluator Version:** `2.0.0` | **Schema Version:** `2`  
**Audit Scope:** Application code, H1–H6 hardening fixes, file uploads, SSRF protections, XSS/CSV/prompt-injection defenses, credential hygiene, full Git history scan, SQLite text scan, and live OSV.dev dependency advisories.

---

## 1. Hardening Fixes Applied (H1–H6)

All 6 fixes are covered by automated regression tests in [test_security_hardening.py](file:///d:/pojects/ai-evaluation-pipeline/tests/test_security_hardening.py) (`118 passed in 17.79s`).

| ID | Issue | Risk | Fix | File | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **H1** | Unescaped `Overall conclusion` text inside `st.markdown(..., unsafe_allow_html=True)` | Medium (reflected/stored XSS if model name or text contained HTML) | Wrapped joined conclusion text with `html.escape(" ".join(parts))` | [pages.py](file:///d:/pojects/ai-evaluation-pipeline/ui/pages.py#L792) | **FIXED & VERIFIED** |
| **H2** | CSV formula injection (CWE-1236) on dataset and evaluation exports | Medium (arbitrary formula execution when opened in Excel/Sheets) | Added `sanitize_csv_cell()` prefixing leading `=`, `+`, `@`, `\t`, `\r`, or non-numeric `-` with `'`; preserved legitimate negative numbers (`-42`, `-3.14`). Wired into `records_to_csv_bytes()` and `export_run_csv()`. | [manager.py](file:///d:/pojects/ai-evaluation-pipeline/datasets/manager.py#L316-L335), [repository.py](file:///d:/pojects/ai-evaluation-pipeline/database/repository.py#L1110-L1115) | **FIXED & VERIFIED** |
| **H3** | AI Judge XML fence breakout (`</answer_data>`, `</evidence_data>`, `</question_data>`) | Medium (prompt injection inside anonymized judge prompt) | Added `_defuse_fence_tags()` (case-insensitive tag neutralization) and applied to question, candidate answers, and supplied evidence inside `run_ai_judge()`. | [verification.py](file:///d:/pojects/ai-evaluation-pipeline/evaluation/verification.py#L693-L737) | **FIXED & VERIFIED** |
| **H4** | Missing cloud-mode guard for shared/hosted deployments | High (custom Ollama URL override / SSRF target or admin disk backups exposed on hosted Streamlit) | Added `CLOUD_MODE` (`cloud_mode: bool = False`) in `AppSettings`; forces `default_provider = "gemini"` when enabled and disables custom Ollama URL override and admin disk backups in `Settings`. | [config.py](file:///d:/pojects/ai-evaluation-pipeline/config.py#L282-L341), [pages.py](file:///d:/pojects/ai-evaluation-pipeline/ui/pages.py#L1939-L1957) | **FIXED & VERIFIED** |
| **H5** | Missing backup file size/empty check before `sqlite3.connect()` during restore | Low-Medium (DoS via oversized or empty file restore) | `restore_database()` rejects empty (`<= 0`) or oversized (`> 50 MB`) files prior to opening SQLite, then verifies `PRAGMA integrity_check` and required tables before atomic backup copy. | [repository.py](file:///d:/pojects/ai-evaluation-pipeline/database/repository.py#L1035-L1039) | **FIXED & VERIFIED** |
| **H6** | `.env.example` lacked cloud-mode documentation placeholder | Low (config drift) | Added `# CLOUD_MODE=false` placeholder comment (no secrets). | [.env.example](file:///d:/pojects/ai-evaluation-pipeline/.env.example#L25-L26) | **FIXED & VERIFIED** |

---

## 2. Existing Controls Verified

- **Dangerous code sinks scan** (`*.py`, excluding tests/venvs): Zero occurrences of `eval()`, `exec()`, `pickle`, `subprocess`, `os.system`, `shell=True`, or `yaml.load`. SQL f-strings in [schema.py](file:///d:/pojects/ai-evaluation-pipeline/database/schema.py) use hardcoded internal migration constants only (zero user input).
- **Safe arithmetic verification:** AST parser with explicit operator allowlist, expression length/magnitude limits, zero code execution.
- **DOCX/CSV/JSON upload hardening:**
  - [docx_parser.py](file:///d:/pojects/ai-evaluation-pipeline/datasets/docx_parser.py): ZIP magic-byte verification, `5 MB` compressed / `25 MB` uncompressed / `500` archive entry limits, rejects `.docm`, `vbaProject.bin`, and encrypted documents.
  - [manager.py](file:///d:/pojects/ai-evaluation-pipeline/datasets/manager.py): `5 MB` upload limit, `1000` row cap, strict schema normalization and validation.
- **SSRF protection:** [evidence_fetcher.py](file:///d:/pojects/ai-evaluation-pipeline/evaluation/evidence_fetcher.py) enforces HTTP/HTTPS only, pre-flight DNS resolution checking `ip.is_global`, redirects disabled, `512 KB` body cap, `8 s` timeout, strips `script`/`style`/`svg`.
- **Credential storage & redaction:**
  - `config.py` rejects placeholder values and provides `mask_key()`.
  - SQLite secret scan across all 8 tables in `data/ai_eval.db`: **`DB_SECRET_HITS: 0`**.
  - `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `.streamlit/secrets.toml`, `data/`, `*.db`, `.venv/`, `.venv-browser/`, and `reports/*`.
  - Git diff secret scan (post-H1–H6): **`DIFF_SECRET_HITS: 0`**.
  - Full Git history scan across all 6 commits (`1,051,179` bytes): **`GIT_HISTORY_SECRET_HITS: []`** (`86` tracked files; only `.env.example` placeholder file present).
- **Key rotation advisory:** If the Gemini API key previously placed in `.env.example` earlier in the project lifecycle (before Git initialization) was ever shared outside this local machine, rotate it in Google AI Studio prior to publishing any repository or deploying.

---

## 3. Dependency Vulnerability Audit (Live OSV.dev Query)

Checked installed versions directly against OSV.dev advisories during release verification:

| Package | Installed Version | Runtime vs Dev | OSV.dev Status | Assessment |
| :--- | :---: | :---: | :--- | :--- |
| `streamlit` | `1.69.0` | Runtime | `0` advisories | Clean |
| `google-genai` | `1.75.0` | Runtime | `0` advisories | Clean |
| `requests` | `2.34.2` | Runtime | `0` advisories | Clean |
| `pandas` | `2.3.3` | Runtime | `0` advisories | Clean |
| `rapidfuzz` | `3.14.7` | Runtime | `0` advisories | Clean |
| `scikit-learn` | `1.9.1` | Runtime | `0` advisories | Clean |
| `plotly` | `5.24.1` | Runtime | `0` advisories | Clean |
| `python-dotenv` | `1.2.5` | Runtime | `0` advisories | Clean |
| `python-docx` | `1.2.0` | Runtime | `0` advisories | Clean |
| `urllib3` | `2.8.1` | Transitive | `0` advisories | Clean |
| `cryptography` | `51.0.1` | Transitive | `0` advisories | Clean |
| `jinja2` | `3.1.6` | Transitive | `0` advisories | Clean |
| `protobuf` | `7.37.1` | Transitive | `0` advisories | Clean |
| **`pytest`** | `8.4.2` | **Dev / test only** | **2 MODERATE** (`GHSA-6w46-j5rx-g56g`, `PYSEC-2026-1845`; tmpdir handling, fixed in `9.0.3`) | **Accepted (low runtime impact):** Never imported by the deployed Streamlit app. Upgrade separately when relaxing `requirements.txt` `<9.0.0` pin or moving test deps to `requirements-dev.txt`. |
| **`pillow`** | `13.0.0` | Transitive (`streamlit`) | **1 MODERATE** (`GHSA-rr9w-vmjp-9cg9`; `ImageMath` div/mod hardware exception, `last_affected: 13.0.0`, no patched release listed on OSV) | **Accepted (not reachable):** This application never calls `PIL.ImageMath` and never parses uploaded image files. Monitor upstream Streamlit/Pillow updates. |

---

## 4. Public Multi-User Security Limitation (Deployment Blocker for Anonymous Access)

This application currently has **no built-in user authentication, session-isolated SQLite database, or per-IP rate limiting**. Therefore:

- **Safe:** Local Windows 11 desktop use, and **private / viewer-restricted** Streamlit Community Cloud deployment with `CLOUD_MODE=true`.
- **Unsafe (NO-GO):** Exposing an unauthenticated public URL backed by the owner's `GEMINI_API_KEY` or a shared writable SQLite database.
- **Note:** The app supports bringing a user key only in session memory (`Settings`); it does not persist user-supplied keys to disk or SQLite.

---

## 5. Font & Template Licensing Hygiene

- All bundled typography files in [static/fonts/](file:///d:/pojects/ai-evaluation-pipeline/static/fonts) are **SIL Open Font License 1.1** with license texts included:
  - `IBMPlexMono-{Regular,Medium,SemiBold,Bold}.ttf` + `IBM_PLEX_MONO_OFL.txt`
  - `InterVariable.ttf`, `InterVariable-Italic.ttf` + `INTER_OFL_LICENSE.txt`
  - `SourceSerif4.ttf`, `SourceSerif4-Italic.ttf` + `SOURCE_SERIF_4_OFL.txt`
- Zero Framer hotel imagery or restricted template assets are redistributed.
