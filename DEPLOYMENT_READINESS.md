# AI Evaluation Pipeline — Deployment Readiness Assessment

**Date:** 2026-12-27  
**Branch:** `feat/noire-responsive-ui` (base `main` at `be52c66`, no remote configured, nothing pushed)  
**Evaluator Version:** `2.0.0` | **Schema Version:** `2`  
**Recommendation:** **GO** (Local Windows 11 & Private/Restricted Cloud with `CLOUD_MODE=true`) | **NO-GO** (Unauthenticated Public Cloud with Shared `GEMINI_API_KEY` or Shared Writable SQLite DB)

---

## 1. Decision Matrix

| Target Environment | Verdict | Rationale |
| :--- | :---: | :--- |
| **Local Windows 11 (Gemini + Optional Ollama)** | **GO** | `118/118` tests passing (`17.79s`), `pip check` clean, `64.8 MB` WS / `54.8 MB` Private idle RAM, DB `integrity=ok`, `0` secrets, live `Run #24` & `Run #25` verified. |
| **Private / Viewer-Restricted Streamlit Community Cloud (`CLOUD_MODE=true`, own key in Secrets)** | **GO (with caveats)** | `CLOUD_MODE=true` forces Gemini default, disables custom Ollama URL override and admin disk backups, handles missing Ollama cleanly (`31.7 ms`, `connected=False`), `.gitignore` excludes secrets & local DB. Must accept ephemeral SQLite storage and free-tier app sleep below. |
| **Unauthenticated Public Streamlit Community Cloud (shared `GEMINI_API_KEY` / shared DB)** | **NO-GO** | No built-in user login, multi-tenant DB isolation, or per-IP rate limiting exists. Anonymous visitors could exhaust the owner's free-tier quota or inspect/modify the shared SQLite evaluation history. |

---

## 2. Cloud Deployment Constraints (Honest Limits)

1. **No Built-in Authentication / Multi-Tenancy:** Every visitor on a single Streamlit instance shares one SQLite database and configured server secrets. Keep access restricted to authorized viewers, or require each user to bring their own session-only key without setting a shared `GEMINI_API_KEY`.
2. **Ephemeral SQLite Storage:** Streamlit Community Cloud containers wipe `data/ai_eval.db` on redeploy, restart, or hibernation recovery. Export CSV/JSON reports to preserve results.
3. **No Local Ollama on Cloud:** Cloud containers cannot reach `http://127.0.0.1:11434`. Setting `CLOUD_MODE=true` disables the custom Ollama URL input in `Settings` and defaults strictly to Gemini.
4. **Free-Tier App Sleep & Quotas:** Free Community Cloud apps hibernate after inactivity and take a few seconds to wake. Paid-only APIs (`OpenAI`, `Anthropic`, `DeepSeek`) remain locked in zero-budget mode.
5. **Accepted Dev/Transitive Advisories:** See [SECURITY_AUDIT.md](file:///d:/pojects/ai-evaluation-pipeline/SECURITY_AUDIT.md) (`pytest 8.4.2` dev-only MODERATE, `pillow 13.0.0` transitive unused `ImageMath` MODERATE).

---

## 3. Verified Readiness Checklist

- [x] **`118/118` automated tests passing** (`pytest -q -W default`, `17.79s`, `0` warnings)
- [x] **Security hardening H1–H6 implemented & tested** ([SECURITY_AUDIT.md](file:///d:/pojects/ai-evaluation-pipeline/SECURITY_AUDIT.md))
- [x] **Dependency check clean:** `pip check` → `No broken requirements found.`
- [x] **Zero-bloat stack:** 10 lightweight direct packages in [requirements.txt](file:///d:/pojects/ai-evaluation-pipeline/requirements.txt) (Playwright lives only in git-ignored `.venv-browser/`)
- [x] **Credential scans clean:** `0` secret hits in full Git history (6 commits), `git diff`, source files, and `data/ai_eval.db`
- [x] **`.gitignore` hardened:** Excludes `.env`, `.env.*` (except `.env.example`), `.streamlit/secrets.toml`, `data/`, `*.db`, `.venv/`, `.venv-browser/`, `reports/*`
- [x] **SQLite healthy & backed up:** `272.0 KB`, `integrity=ok`, `FK_CHECK=[]`; backups in `data/backups/`
- [x] **Mock records archived & excluded:** `Run #2` (`is_mock=1`) excluded from live UI/analytics/exports
- [x] **Live server healthy:** `http://127.0.0.1:8501` returning HTTP `200`, `64.8 MB` WS / `54.8 MB` Private idle RAM
- [x] **Post-hardening Chromium smoke check:** `0px` overflow and `0` `stException` across `1440×900` & `390×844` on `Evaluate`, `Results`, and `Settings`; upright `Source Serif 4 Bold 700` model names verified at `24px`/`21px`
- [ ] **Merge `feat/noire-responsive-ui` → `main`** *(blocked pending user approval)*
- [ ] **Create/push GitHub repo (`private` recommended)** *(blocked pending user approval)*
- [ ] **Rotate `GEMINI_API_KEY`** *(recommended if the earlier `.env.example` leak was ever shared outside this machine)*
- [ ] **Deploy to Streamlit Community Cloud (`CLOUD_MODE=true`)** *(NOT performed; awaiting user approval)*

---

## 4. Streamlit Community Cloud Deployment Steps (Only After User Approval)

1. Approve merging `feat/noire-responsive-ui` into `main`.
2. Rotate `GEMINI_API_KEY` in Google AI Studio if there is any chance the earlier key was exposed outside this machine.
3. Create a **private** GitHub repository and push `main` (confirm `.env`, `.streamlit/secrets.toml`, `data/`, `.venv/`, and `.venv-browser/` remain untracked).
4. In Streamlit Community Cloud, create the app pointing to `app.py` and configure **App Settings → Secrets**:
   ```toml
   CLOUD_MODE = "true"
   DEFAULT_PROVIDER = "gemini"
   # Only set GEMINI_API_KEY if app viewer access is strictly restricted to authorized users:
   GEMINI_API_KEY = "your_free_tier_key_here"
   ```
5. Restrict app access to authorized viewers (never leave an owner-keyed instance public).
6. After deploy, verify startup without Ollama, run 1 smoke math prompt (`23 + 65`), and confirm CSV/JSON exports download cleanly.

---

## 5. Section 16 Approval Stop Gate

**No merge to `main`, no GitHub remote/push, no secret configuration, and no cloud deployment have been executed.** Proceeding to Phase 09 requires explicit user approval after reviewing:
- [FINAL_TEST_REPORT.md](file:///d:/pojects/ai-evaluation-pipeline/FINAL_TEST_REPORT.md)
- [SECURITY_AUDIT.md](file:///d:/pojects/ai-evaluation-pipeline/SECURITY_AUDIT.md)
- [DEPLOYMENT_READINESS.md](file:///d:/pojects/ai-evaluation-pipeline/DEPLOYMENT_READINESS.md)
