# UI Redesign Report — NOIRÉ Palette + Custom 3-Font Typography

**Latest Update (2026-12-27 — Custom 3-Font System, Branch `feat/noire-responsive-ui`):**
- **NOIRÉ colors, backgrounds, borders, sharp `0px` corners, and responsive layout preserved verbatim.**
- **All three locally bundled SIL OFL 1.1 webfonts verified loaded (`document.fonts` at `1440×900`, zero external CDN, zero decorative Unicode text):**
  1. **Style 1 — `IBM Plex Mono` (`400`, `500`, `600`, `700`):** Navigation labels, AI model names, model identifiers, technical settings (expanders, sliders), numerical metrics, status tags, and evaluation details (`17px` mobile → `20px` desktop).
  2. **Style 2 — `Inter` Italic (`100 900 italic`) + Regular `Inter` (`100 900 normal`):** Italic for instructions, supporting descriptions, input placeholders, result explanations, and helper text (`16px` mobile → `18px` desktop). Regular Inter preserved for long paragraphs, tables, and AI-generated answers.
  3. **Style 3 — `Source Serif 4` Bold Italic (`200 900 italic`, weight `700`):** Application title (`26→34px`), page headings (`32→42px`), results/section headings (`28→36px` / `26→34px`), Best Model Recommendation (`28→38px`), and important conclusions (`26→34px`).
- **License files bundled alongside TTFs in `static/fonts/`:** `IBM_PLEX_MONO_OFL.txt`, `INTER_OFL_LICENSE.txt`, `SOURCE_SERIF_4_OFL.txt`.
- **Streamlit icon font preserved:** `Material Symbols Rounded` locked via `:not([data-testid="stIconMaterial"])` + explicit rule.

---

## Previous Inter-Only Typography Record

**Date:** 2026-12-27  
**Branch:** `feat/noire-responsive-ui` (baseline `be52c66` preserved on `main`; NO merge, push, or deploy)  
**Color Palette:** Authorized NOIRÉ tokens preserved verbatim ([NOIRE_DESIGN_TOKENS.md](file:///d:/pojects/ai-evaluation-pipeline/docs/NOIRE_DESIGN_TOKENS.md))  
**Typography:** Locally bundled **Inter Variable** (`static/fonts/InterVariable.ttf`, `876,576` bytes, SIL OFL 1.1 in `static/fonts/INTER_OFL_LICENSE.txt`), served locally via `enableStaticServing = true` (`/app/static/fonts/InterVariable.ttf`, zero external CDN requests) with system sans-serif fallbacks. Monospace (`ui-monospace`) reserved strictly for code blocks and exact model identifiers.  
**Responsive Test Evidence:** [RESPONSIVE_TEST_REPORT.md](file:///d:/pojects/ai-evaluation-pipeline/RESPONSIVE_TEST_REPORT.md)  
**Live URL:** `http://127.0.0.1:8501` (`/_stcore/health` HTTP `200`)

## 1. Inter Fluid Typography Scale (Verified at `Normal`, `scale = 1.0`)

| Element | Weight | Case | Mobile (`390px`) | Desktop (`1440px+`) | Verified in Chromium |
| :--- | :---: | :--- | :---: | :---: | :---: |
| Application title | `700` | Sentence | `26px` | `32px` | `Inter` |
| Main headings (`H1`) | `700` | Sentence | `30px` | `40px` | `30.00px` / `40.00px` |
| Section headings (`H2`) | `600` | Sentence | `24px` | `28px` | `Inter` |
| Subheadings (`H3`) | `600` | Sentence | `22px` | `24px` | `Inter` |
| Model names | `600` | Sentence | `20px` | `22px` | `Inter` |
| Body text | `400` | Sentence | `17px` | `19px` | `17.00px` / `19.00px` |
| Navigation & buttons | `600` | Sentence | `17px` | `18px` | `Inter` |
| Input fields | `400` | Sentence | `17px` | `18px` | `Inter` |
| Tables | `400` | Sentence (`tabular-nums`) | `15px` | `17px` | `Inter` |
| Graph titles | `600` | Sentence | `20px` | `23px` | `Inter` (`<b>`) |
| Graph labels | `400` | Sentence | `14px` | `16px` | `Inter` |
| Captions (min) | `400` | Sentence | `14px` | `15px` | `Inter` |
| Key result scores | `700` | `tabular-nums` | `36px` | `44px` | `Inter` |

Adjustable presets preserved (`Small 14px`, `Normal 17px`, `Large 20px`, `Extra Large 23px`, `− Decrease`, `+ Increase`, `Reset to default`) scaling every `clamp()` proportionally with zero API calls.

## 2. Historical Color & Architecture Context

---

## Original NOIRÉ Adaptation Record

**Date:** 2026-12-27  
**Branch:** `feat/noire-responsive-ui` (baseline `be52c66` preserved on `main`; backup in `data/backups/pre_noire_20261227/`)  
**Reference Template:** [NOIRÉ — Hotel](https://www.framer.com/marketplace/templates/noir-hotel/) (`https://noirei.framer.website/`) by Shohag Sorkar (`@shohag-sorkar`), Framer Free / Limited license  
**Extracted Token Spec:** [NOIRE_DESIGN_TOKENS.md](file:///d:/pojects/ai-evaluation-pipeline/docs/NOIRE_DESIGN_TOKENS.md)  
**Responsive Test Evidence:** [RESPONSIVE_TEST_REPORT.md](file:///d:/pojects/ai-evaluation-pipeline/RESPONSIVE_TEST_REPORT.md)  
**Live URL:** `http://127.0.0.1:8501` (`/_stcore/health` HTTP `200`)

---

## 1. Design System Change (Burgundy Replaced by Official NOIRÉ)

The previous custom Burgundy & Ivory theme was replaced with the **exact authorized NOIRÉ design tokens** extracted directly from `https://noirei.framer.website/`:

- **Dark Mode:** Obsidian `#0d0c0a`, Charcoal `#16140f`, Espresso `#221f19`, Cream `#f2ede4`, Ash `#a39c8f`, Brushed Gold `#b9966a`, Deep Gold `#a6835a`, Sage `#6e8b6a`, Terracotta `#a65a4e`
- **Light Mode:** Warm Parchment `#f7f3ec`, Cream `#f2ede4`, Linen `#eee8dd`, Ink `#1a1813`, Umber `#6b655a`, Obsidian CTA `#0d0c0a`, Brushed Gold `#b9966a`, Sage `#6e8b6a`, Terracotta `#a65a4e`
- **Typography:** `Boska` (`300`, `400`, `500` display serif) and `Satoshi` (`400`, `500`, `700` UI/body sans) loaded from Fontshare under the **ITF Free Font License (FFL)** (no font binaries redistributed in the repository; graceful `Georgia, serif` / system sans-serif offline fallbacks).
- **Geometry & Motion:** Sharp `0px` corners, `box-shadow: none`, `1px` hairline borders, `cubic-bezier(0.22, 1, 0.36, 1)` micro-transitions gated behind `@media (hover: hover) and (pointer: fine)`, full `@media (prefers-reduced-motion: reduce)` support.
- **Official Breakpoints:** `>= 1200px` (desktop), `810px – 1199.98px` (tablet), `<= 809.98px` (mobile), plus `<= 390px` compact smartphone tuning.

## 2. Measured WCAG Contrast Ratios

| Pairing | Ratio | Status |
| :--- | :---: | :---: |
| Dark Cream `#f2ede4` on Obsidian `#0d0c0a` | `16.77:1` | PASS AAA |
| Dark Cream `#f2ede4` on Charcoal `#16140f` | `15.78:1` | PASS AAA |
| Dark Ash `#a39c8f` on Charcoal `#16140f` | `6.76:1` | PASS AA+ |
| Dark Gold `#b9966a` on Obsidian `#0d0c0a` | `7.11:1` | PASS AAA |
| Light Ink `#1a1813` on Parchment `#f7f3ec` | `16.04:1` | PASS AAA |
| Light Umber `#6b655a` on Parchment `#f7f3ec` | `5.22:1` | PASS AA |
| Light Umber `#6b655a` on Linen `#eee8dd` | `4.74:1` | PASS AA |
| Primary Button `#0d0c0a` ↔ `#f2ede4` (both modes) | `16.77:1` | PASS AAA |

*(Semantic Sage/Gold/Terracotta pills pair exact NOIRÉ borders/tints with high-contrast `#1a1813` or `#f2ede4` foreground text so labels stay AA/AAA without inventing unrelated hues.)*

## 3. Files Modified & Preserved

- **Modified (UI/config only):** `.streamlit/config.toml`, `app.py`, `ui/theme.py`, `ui/charts.py`, `ui/pages.py`
- **Added:** `docs/NOIRE_DESIGN_TOKENS.md`, `RESPONSIVE_TEST_REPORT.md`
- **Untouched:** All backend modules (`providers/`, `evaluation/`, `datasets/`, `database/`, `config.py`), `requirements.txt`, `notebooks/`, and all `tests/` (`112/112` passing).
- **No Restricted Assets:** Zero hotel images, logos, or Framer-hosted binaries copied.

## 4. Streamlit Platform Adaptations & Limitations

1. Streamlit's fixed top chrome and collapsible sidebar drawer are styled in NOIRÉ aesthetics with high-contrast `44×44px` toggles and top clearance to prevent mobile heading overlap.
2. `st.dataframe` renders via `<canvas>` (`glide-data-grid`); `Results` and `Compare` therefore switch cleanly to stacked HTML `.noire-mobile-row-card` panels at `<= 809.98px`.
3. Exact Framer scroll choreography and custom full-screen overlay drawers are not safely replicable inside Streamlit without an approved frontend migration.

## 5. Approval Gate

Changes remain strictly on local branch `feat/noire-responsive-ui`. Nothing has been merged to `main`, pushed to GitHub, or deployed.
