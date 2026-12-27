# NOIRÉ Responsive Frontend Test Report

**Latest Pass (2026-12-27 — Custom 3-Font System: IBM Plex Mono + Inter Italic + Source Serif 4 Bold Italic):**
- **Loaded fonts verified via `document.fonts` (`1440×900`):** `IBM Plex Mono` (`400/500/600/700`), `Inter` (`100 900 normal` & `100 900 italic`), `Source Serif 4` (`200 900 italic`), `Material Symbols Rounded` (`400 normal`).
- **Computed role verification (`Normal`, `17px` base):**
  - `390×844`: `h1` `Source Serif 4` `32.00px` `700 italic`, `h2` `28.00px` `700 italic`, `nav` `IBM Plex Mono` `16.00px`, `model` `IBM Plex Mono` `17.00px` `600`, `lead` `Inter` `16.00px` `italic`, `score` `IBM Plex Mono` `26.00px` `700`, `icon` `Material Symbols Rounded`.
  - `1440×900`: `h1` `Source Serif 4` `42.00px` `700 italic`, `h2` `36.00px` `700 italic`, `nav` `IBM Plex Mono` `18.00px`, `model` `IBM Plex Mono` `20.00px` `600`, `lead` `Inter` `18.00px` `italic`, `score` `IBM Plex Mono` `38.00px` `700`, `icon` `Material Symbols Rounded`.
- **Responsive & overflow checks:** `320×568`, `390×844`, `768×1024`, `1024×768`, `1440×900`, `1920×1080`, `2560×1440` → `0px` horizontal overflow, `0` header overlaps, `0` runtime exceptions. *(Note: `1920×1080` and `2560×1440` ran after the preset loop set `Extra Large 23px`, confirming `0px` overflow even at maximum scale; user's original `data/ui_preferences.json` was restored cleanly.)*
- **All 4 font presets (`Small`, `Normal`, `Large`, `Extra Large`):** `0px` overflow at both `1440×900` and `320×568`.
- **Regression, DB & Security:** `pytest -q -W default` → **`112 passed in 16.14s`** (after removing `11` em dashes in `ui/theme.py` comments); `pip check` clean; `DIFF_SECRET_HITS: []`.
- **Screenshots:** `reports/responsive/three_font_final/` (git-ignored). *(Headless Chromium emulation only; no physical smartphone or tablet tested.)*

---

## Previous Inter-Only Typography Pass

**Latest Pass (2026-12-27 — Locally Bundled Inter Variable Typography Pass):**
- **Loaded font verified via `document.fonts`:** `Inter:100 900` (from local `static/fonts/InterVariable.ttf`, `HTTP 200`, `876,576` bytes, SIL OFL 1.1; thin serif `Boska` & `Satoshi` completely removed; `Material Symbols Rounded` preserved for Streamlit expander icons after fixing a `span` override).
- **Computed sizes at `Normal` (`17px` mobile base / `19px` desktop base):** `390×844` → `h1=30.00px (700, tt: none)`, `body=17.00px (400)`; `1440×900` → `h1=40.00px (700, tt: none)`, `body=19.00px (400)`; `1920×1080` & `2560×1440` → `h1=40px`, `body=19px`.
- **All 11 required viewports passed** (`320×568`, `360×800`, `390×844`, `430×932`, `768×1024`, `1024×768`, `1280×720`, `1366×768`, `1440×900`, `1920×1080`, `2560×1440`): `0px` horizontal overflow, `0` header overlaps, `0` runtime exceptions, `0` clipped buttons, `0` clipped Plotly charts.
- **Continuous resize sweep (`320→1440px`, step `40px`):** `bad=[]`.
- **Browser zoom checks:** `100%` (`1440×900`), `150%` (`960×600`), `200%` (`720×450`) → `0px` overflow at all three.
- **All 4 font-size presets (`Small`, `Normal`, `Large`, `Extra Large`):** `0px` overflow at both `1440×900` and `320×568`.
- **Regression, DB & Security:** `pytest -q -W default` → **`112 passed in 17.32s`**; `pip check` clean; `DB_INTEGRITY: ok`, `DB_FK: []`, `Run #24` (`12` rows) & `Run #25` (`6` rows) intact; `DIFF_SECRET_HITS: []`.
- **Screenshots:** `reports/responsive/inter_final/` (git-ignored). *(Headless Chromium emulation only; no physical smartphone/tablet tested.)*
- **Fixed during visual review:** Expander `_arrow_right` ligature overlap caused by `summary span` font override — fixed with `:not([data-testid="stIconMaterial"])` + explicit `font-family: "Material Symbols Rounded" !important;` (verified `ICON_FONT: "Material Symbols Rounded"` and visually clean `⌄` icon in `models_1440x900_dark_iconfix.png`).

---

## Previous 15-Viewport NOIRÉ Baseline Pass

**Date:** 2026-12-27  
**Branch:** `feat/noire-responsive-ui` (branched from verified baseline commit `be52c66` on `main`)  
**Authorized Template:** [NOIRÉ — Hotel](https://www.framer.com/marketplace/templates/noir-hotel/) (`https://noirei.framer.website/`, by Shohag Sorkar / `@shohag-sorkar`, Framer Free / Limited license)  
**Design Tokens Spec:** [NOIRE_DESIGN_TOKENS.md](file:///d:/pojects/ai-evaluation-pipeline/docs/NOIRE_DESIGN_TOKENS.md)  
**Testing Tooling:** Dev-only Playwright `1.66.1` + Chromium `161.0.8219.4` inside isolated `.venv-browser/` (git-ignored, NOT in `requirements.txt`)  
**Live Server:** `http://127.0.0.1:8501` (`/_stcore/health` HTTP `200`, latest process `PID 23304`: `78.4 MB` WS / `60.2 MB` Private)

> **Physical Device Disclaimer:** All responsive tests below were executed via **headless Chromium viewport emulation only**. No physical smartphone or tablet was connected or tested in this session.

---

## 1. Authorized Fonts & Theme Verification

- **Loaded webfonts verified via `document.fonts`:**
  - Display / headings / brand: **`Boska`** (`300`, `400`, `500`), fallback `Georgia, "Times New Roman", serif`
  - Body / UI / nav / buttons: **`Satoshi`** (`400`, `500`, `700`), fallback `-apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif`
  - License: **ITF Free Font License (FFL)** via official Fontshare stylesheet (zero font files copied/redistributed in the repo; zero Framer hotel images or restricted assets redistributed).
- **Exact NOIRÉ color tokens verified in DOM:**
  - Dark mode background: `rgb(13, 12, 10)` (`#0d0c0a` Obsidian)
  - Dark mode surface: `#16140f` (Charcoal), elevated `#221f19` (Espresso)
  - Dark mode text: `#f2ede4` (Cream), muted `#a39c8f` (Ash), accent `#b9966a` (Brushed Gold)
  - Light mode background: `#f7f3ec` (Warm Parchment), surface `#f2ede4` (Cream), sidebar/elevated `#eee8dd` (Linen), ink `#1a1813`, muted `#6b655a` (Umber)
  - Zero burgundy remnants across active UI CSS/charts; zero forbidden blue/cyan/purple accents; zero em dashes in UI `.py` files.

---

## 2. Sequential 15-Viewport Matrix Results

Run sequentially (one Chromium context at a time) to minimize RAM on an 8 GB laptop.

| Category | Viewport | Pages Audited | Navigation | Overflow (`px`) | Header / H1 Overlap | Exceptions | Mobile Cards | Clipped Plotly Charts |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Mobile | **`320 × 568`** | All 6 pages | PASS | **`0`** | False | `0` | Visible (`Results`) | `0 / 6` |
| Mobile | **`360 × 800`** | Evaluate, Results, Compare | PASS | **`0`** | False | `0` | Visible (`Results`) | `0 / 4` |
| Mobile | **`375 × 812`** | Evaluate, Results, Compare | PASS | **`0`** | False | `0` | Visible (`Results`) | `0 / 4` |
| Mobile | **`390 × 844`** | All 6 pages | PASS | **`0`** | False | `0` | Visible (`Results`) | `0 / 6` |
| Mobile | **`412 × 915`** | Evaluate, Results, Compare | PASS | **`0`** | False | `0` | Visible (`Results`) | `0 / 4` |
| Mobile | **`430 × 932`** | Evaluate, Results, Compare | PASS | **`0`** | False | `0` | Visible (`Results`) | `0 / 4` |
| Tablet | **`768 × 1024`** | All 6 pages | PASS | **`0`** | False | `0` | Visible (`Results`) | `0 / 6` |
| Tablet | **`820 × 1180`** | Evaluate, Results, Compare | PASS | **`0`** | False | `0` | Hidden (table) | `0 / 6` |
| Tablet | **`1024 × 768`** | All 6 pages | PASS | **`0`** | False | `0` | Hidden (table) | `0 / 6` |
| Laptop | **`1280 × 720`** | Evaluate, Results, Compare | PASS | **`0`** | False | `0` | Hidden (table) | `0 / 6` |
| Laptop | **`1366 × 768`** | Evaluate, Results, Compare | PASS | **`0`** | False | `0` | Hidden (table) | `0 / 6` |
| Laptop | **`1440 × 900`** | All 6 pages (Dark + Light) | PASS | **`0`** | False | `0` | Hidden (table) | `0` |
| Laptop | **`1536 × 864`** | Evaluate, Results, Compare | PASS | **`0`** | False | `0` | Hidden (table) | `0 / 6` |
| Desktop | **`1920 × 1080`** | Evaluate, Results, Compare | PASS | **`0`** | False | `0` | Hidden (table) | `0 / 6` |
| Desktop | **`2560 × 1440`** | All 6 pages | PASS | **`0`** | False | `0` | Hidden (table) | `0 / 4` |

- **Total viewport-page audits:** `63 / 63` passed (`0px` overflow, `0` header overlaps, `0` runtime exceptions, `0` clipped charts).
- **Continuous resize sweep (`320px` → `1440px`, step `40px`):** `29` steps, **`bad=[]`** (`0px` overflow at every intermediate width).
- **Touch targets:** All primary app buttons, nav buttons, theme toggles, and drawer toggles render at `>= 44–46px` height. (Internal icon-only glyphs such as password eye / select caret / Plotly modebar icons measure `16–38px` and are labeled empty-text icons inside framework widgets.)

---

## 3. Adjustable Font-Size Checks (`Settings → Appearance → Typography`)

| Preset | `1440 × 900` Overflow | `320 × 568` Overflow | Status |
| :--- | :---: | :---: | :---: |
| Small (`14px`) | `0px` | `0px` | PASS |
| Default (`17px`) | `0px` | `0px` | PASS |
| Large (`20px`) | `0px` | `0px` | PASS |
| Extra Large (`23px`) | `0px` | `0px` | PASS |

User's original `data/ui_preferences.json` was restored cleanly after automated checks.

---

## 4. Visual Issues Caught & Fixed During Screenshot Inspection

1. **Baseline `390×844` header overlap & faint drawer icon:** Fixed via top clearance `calc(var(--noire-header) + 0.75–0.9rem)` and explicit high-contrast `44×44px` bordered expand/collapse toggle icons (`<<` / `>>`).
2. **Dark-mode button label ellipsis (`SELECT ALL AVAILA...`, `CLEAR SELECTI...`):** Fixed via `overflow: visible; text-overflow: clip; white-space: normal; letter-spacing: 0.08em;` — re-verified `clippedButtons: []` on all pages.
3. **Dark-mode white expander headers (`models_1440x900_dark.png`):** Fixed via explicit `[data-testid="stExpander"] summary` styling → verified `rgb(34, 31, 25)` (`#221f19`) bg and `rgb(242, 237, 228)` (`#f2ede4`) fg.
4. **Dark-mode password eye button & inline code chips:** Styled cleanly in Charcoal `#16140f` / Espresso `#221f19` with `0px` corners.
5. **Streamlit `1.69.0` `react-aria` dropdowns flashing white in dark mode:** Inspected exact DOM (`[data-testid="stSelectbox"] [role="group"]`, `[data-testid="stMultiSelect"] [role="group"]`, `[role="listbox"]`, `[role="option"]`) and applied Charcoal `#16140f` / `0px` styling — visually confirmed dark crisp dropdowns in `results_390x844_dark_v3.png` and `compare_390x844_dark_v3.png`.
6. **Chart label contrast on dark NOIRÉ series:** Updated `insidetextfont` colors in [charts.py](file:///d:/pojects/ai-evaluation-pipeline/ui/charts.py) so cream/stone/gold bars use dark `#0d0c0a` ink instead of invisible `#FFFFFF`.
7. **`Compare` mobile card `KeyError` caught before release:** Updated `render_compare` in [pages.py](file:///d:/pojects/ai-evaluation-pipeline/ui/pages.py) to share the exact unified `compute_coverage_rows` status columns.
8. **Split unclosed `<div>` around `st.dataframe`:** Replaced with clean `.noire-dt-marker` CSS `:has()` sibling rule so DOM stays valid and `st.dataframe` swaps cleanly to mobile stacked cards at `<= 809.98px`.

---

## 5. Functional & Security Regression Summary

- **Automated tests:** `pytest -q -W default` → **`112 passed in 64.42s`** (`0` failed, `0` warnings)
- **Dependency check:** `pip check` → `No broken requirements found.` (`requirements.txt` unchanged; Playwright kept isolated in `.venv-browser/`)
- **Live math journey (zero API calls):** Typing `23 + 65` on `Evaluate` displays independent answer **`88`** (`math_auto_88: True`).
- **Database integrity:** `integrity_check = ok`, `foreign_key_check = []`, `Run #24` (`12` rows) & `Run #25` (`6` rows) intact. Pre-NOIRÉ backup preserved at `data/backups/pre_noire_20261227/`.
- **Git diff secret scan:** `0` secret hits (`DIFF_SECRET_HITS: []`).
- **Modified tracked files:** `.streamlit/config.toml`, `app.py`, `ui/charts.py`, `ui/pages.py`, `ui/theme.py` (+ new `docs/NOIRE_DESIGN_TOKENS.md`).

---

## 6. Screenshot Evidence Locations (Git-Ignored Local Folder)

All captured screenshots live under `reports/responsive/` (excluded from Git via `.gitignore`):
- Official template reference: `reports/responsive/noire_ref/` (`noire_desktop_1440.png`, `noire_tablet_768.png`, `noire_mobile_390.png`, `noire_tokens_1440.json`, `noire_tokens_390.json`)
- Baseline before upgrade: `reports/responsive/baseline/` (`evaluate_1440x900.png` .. `settings_1440x900.png`, `evaluate_390x844.png`)
- Post-NOIRÉ results: `reports/responsive/noire_after/` (Dark & Light captures across `320×568`, `390×844`, `768×1024`, `1024×768`, `1280×720`, `1440×900`, `1920×1080`, `2560×1440`, plus `v2`/`v3` dark-polish verifications and `responsive_results.json`)

---

## 7. Remaining Honest Limitations

- **No physical mobile device test:** Verification used headless Chromium emulation only.
- **Unchanged Streamlit shell constraints:** Framework toolbar (`Deploy` / `⋮`), `<canvas>` `glide-data-grid` dataframes, and `st.columns` internal rules are Streamlit platform traits documented in [NOIRE_DESIGN_TOKENS.md](file:///d:/pojects/ai-evaluation-pipeline/docs/NOIRE_DESIGN_TOKENS.md).
- **Offline font fallback:** `Boska` and `Satoshi` load via Fontshare CDN when online and fall back cleanly to `Georgia, serif` / system sans-serif offline.
- **Earlier orphaned local processes:** Three earlier Python Streamlit processes (`PID 22832`, `18320`, `23412` — `23412` using `204.7 MB` WS) were visible in `Win32_Process`; restarting Windows or stopping old unused Streamlit terminals frees that memory (new daemon `PID 23304` uses `78.4 MB` WS).
- **Live user-journey steps NOT re-executed with paid/quota API calls:** Multi-model provider execution, DOCX upload flow, and report download were preserved verbatim and covered by the `112/112` offline/AppTest regression suite without spending live Gemini quota.
- **No merge, push, or deploy performed:** Branch `feat/noire-responsive-ui` awaits user review and approval.
