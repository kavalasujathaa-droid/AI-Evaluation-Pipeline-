# AI Evaluation Pipeline: Critical Functional Repair & Visualization Redesign (v2.1)

**Date:** 2026-12-27  
**Pre-Repair Backup:** `data/backups/ai_eval_backup_repair.db` (`159,744` bytes)  
**Ollama Version Verified:** `0.40.5` (`http://127.0.0.1:11434`)  
**Live Server:** `http://127.0.0.1:8501` (`/_stcore/health` HTTP `200`)  
**Full Test Suite:** **`99 passed, 0 failed in 14.80s`**

---

## 1. Root Causes Found & Fixed

| Issue | Root Cause | Fix Implemented | Verification |
| :--- | :--- | :--- | :--- |
| **Ollama thinking models exhausting token limits (`qwen3:1.7b`, `lfm2.5-thinking:1.2b`)** | Default `num_predict` was `128–512` (too small for thinking models), and `lfm2.5-thinking` emitted `<think>...</think>` inside `message.content` even with `think: false`. | `providers/ollama_provider.py`: model-specific default **`num_predict=1024`**, `num_ctx=2048`, `temperature=0.0`; `separate_thinking_and_answer()` strips `<think>` blocks; **1 bounded retry** up to `2048` tokens; distinct **`ErrorType.INCOMPLETE_GENERATION`** status (never scored as incorrect). | Live `40 + 56`: **`3/3 completed, 0 failures`** (`lfm2.5-thinking:1.2b` → `'96'` **Verified Correct**; `qwen3:1.7b` finished cleanly in `929` tokens and was caught as **Verified Incorrect**). Both unloaded cleanly (`LOADED_AFTER: []`). |
| **Generic `Request Failed` / wrong `0.0` penalty for truncated runs** | Historical runs `#7, #8, #10, #12` stored token exhaustion as `Request Failed` / `0.0`, and runs `#6–9, #11` remained stuck in `running`. | Recovered stale runs `[6, 7, 8, 9, 11]` → `interrupted`. Non-destructively relabeled **`4`** historical token-exhaustion rows → **`Incomplete Generation`** (`final_score = NULL`). | Verified directly in `data/ai_eval.db` & `tests/test_critical_repair.py`. |
| **Misleading `"Completed and saved"` banner on partial failures** | `Quick evaluation` showed `st.success` even when one model failed or hit token limits. | Added `_render_run_status_banner()` with accurate statuses (**Completed Successfully**, **Completed With Errors**, **Interrupted**, **Cancelled**, **Failed**) + **`Retry unsuccessful models only`** button that skips already-successful Gemini/Ollama calls and deletes prior failed row on retry. | `test_retry_unsuccessful_model_does_not_repeat_gemini`: Gemini called `1×`, Ollama retried once, zero duplicate rows. |
| **DOCX `question_id` column collision** | In `datasets/docx_parser.py`, `"question" in "question_id"` matched column 0 (`question_id`) instead of column 2 (`question`). | Exact `id_col` matching first, excluding `*_id` from `q_col`, preserving explicit IDs, allowing empty `expected_answer`, and flagging intentionally wrong math refs without rejecting import. | Exact 24-question DOCX fixture (`14` correct refs, `8` empty, `2` wrong math refs) imports all `24` rows once (`REF-01`, `BAD-01`) with `8` empty + `2` mismatch warnings. *(Note: `AI_Evaluation_Test_Dataset.docx` itself was not found in `d:\pojects` or `C:\Users\kaval\Downloads`.)* |
| **General knowledge verification & SSRF risk** | Unverifiable GK had generic text and no safe URL evidence option or saved-response re-verification. | Created `evaluation/evidence_fetcher.py` (blocks `localhost`, `127.0.0.1`, `::1`, private RFC1918, link-local, non-HTTP(S), redirects; `512 KB` / `8s` cap). Exact required message: *"Independent evidence is unavailable. The correctness of this answer has not been established."* Flags ambiguous acronyms (`VVIT`/`VVITU`). Added **`Re-verify saved response`** (`0` model calls). | `test_evidence_supported_unverified_and_ssrf_guard` PASS. |
| **Broken Markdown / visible asterisks / missing Copy Answer** | Model answers were wrapped in raw `html.escape()` `<div>` instead of safe Markdown. | `_render_model_answer_body()` uses safe `st.markdown()`, detects truncated/unclosed code fences, expands long answers (`> 900` chars), and provides a native copyable **`Copy answer`** box (`st.code`). | Verified via `ui/pages.py` & `99/99` suite. |
| **Unclear Compare charts, giant grey coverage block, overlapping legends** | Previous charts lacked explicit margins/sizes (`<20px` titles, overlapping legends) and grouped failed responses with unverified. | Rebuilt **`ui/charts.py`** with Burgundy & Ivory palette, `Segoe UI`, **titles `>=20px`, labels `>=14px`**, horizontal stacked **Model Correctness Comparison**, **Response Speed Comparison** (values beside bars), **separate per-model `0–100%` Verification Coverage progress bars**, **Question-Level Performance Heatmap**, **Reliability Comparison**, conditional **Category Performance** and **Historical Trend**. Every graph includes a concise data-derived conclusion. | `test_redesigned_charts_and_coverage_separation` PASS. |
| **Confusing run IDs/timestamps in selectors** | Selectors showed raw `#ID RunName` strings. | `_format_run_label()` displays `"<dataset/question> | <models> | <date> | <status>"`. `Compare` defaults to the most recent suitable multi-model run. | Verified in `ui/pages.py`. |

## 2. Actual Live `40 + 56` Multi-Model Verification (No Expected Answer, Temp DB)

| Provider | Model | Status | Actual Answer | Latency | Tokens |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Gemini | `gemini-3.5-flash-lite` | **Verified Correct** | `'96'` | `2391.2 ms` | `9` |
| Ollama | `lfm2.5-thinking:1.2b` | **Verified Correct** | `'The sum of 40 and 56 is calculated as follows: 40 + 56 = 96 \\boxed{96}'` | `5736.7 ms` | `300` |
| Ollama | `qwen3:1.7b` | **Verified Incorrect** *(completed cleanly)* | `'To evaluate the expression $ 40 + \\frac{56}{\\text{?}} $, ...'` | `16628.7 ms` | `929` |

- `SUMMARY: completed OK: 3 FAIL: 0` · `UNLOADED: ['qwen3:1.7b', 'lfm2.5-thinking:1.2b']` · `LOADED_AFTER: []`.

## 3. Resource & Health Metrics

- **Live Streamlit Server (`http://127.0.0.1:8501`, Idle):** `PID 6936` (`64.9 MB` WS / `55.0 MB` Private / `1.62s` CPU) + venv stub `PID 21688` (`4.2 MB` WS / `0.8 MB` Private) → **`69.1 MB` WS / `55.8 MB` Private combined**.
- **Health endpoint:** `/_stcore/health` → HTTP **`200`**.
- **Automated tests:** **`99 passed, 0 failed in 14.80s`**.

## 4. Browser Verification Status & Remaining Limitations

- **BLOCKED / UNVERIFIED:** Real browser inspection and before/after screenshots could not execute because Chrome remote debugging is disabled (`DevToolsActivePort` `ENOENT` at `C:\Users\kaval\AppData\Local\Google\Chrome\User Data\DevToolsActivePort`).
- **Missing supplied file:** `AI_Evaluation_Test_Dataset.docx` was not present inside `d:\pojects` or `C:\Users\kaval\Downloads`; tested against an exact 24-question synthetic `.docx` table matching the specification (`14` correct, `8` empty, `2` wrong math refs). Upload the actual file on **Datasets** to verify your exact copy interactively.
- **Note on `qwen3:1.7b`:** Bare arithmetic like `"40 + 56"` without wording can still be misread by `qwen3:1.7b` as an incomplete fraction — that is a genuine model reasoning issue accurately caught by our independent verifier, not a token truncation failure.
- **v3.0 Contrast & Hygiene Fixes:** Caught and replaced 7 em dashes inside section comments in `ui/pages.py` (so `test_no_forbidden_colors_or_em_dashes_in_ui` passes with 0 matches), and upgraded dark-mode primary button colors from `#171013` on `#B85B76` (`4.28:1`, below AA) to `#FFFFFF` on `#800020` (**`10.83:1`**, AAA).
