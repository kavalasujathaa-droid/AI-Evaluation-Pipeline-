# NOIRÉ Design Tokens (Extracted Directly from Official Preview)

**Source Template:** [NOIRÉ — Hotel](https://www.framer.com/marketplace/templates/noir-hotel/)  
**Official Live Preview:** `https://noirei.framer.website/` (verified HTTP `200`, Playwright headless Chromium)  
**Official Remix Link:** `https://framer.link/qhb8IdZ?duplicateType=siteTemplate`  
**Creator:** Shohag Sorkar (`@shohag-sorkar`)  
**Published / Updated:** Oct 11, 2026 / Dec 16, 2026  
**Template License:** Framer Free / Limited (no hotel photography, logos, or Framer-hosted template assets are copied or redistributed).  
**Extraction Evidence:** `reports/responsive/noire_ref/noire_tokens_1440.json`, `noire_tokens_390.json`, `noire_desktop_1440.png`, `noire_tablet_768.png`, `noire_mobile_390.png` (local git-ignored report artifacts).

---

## 1. Authorized Color Palette (Exact Framer `:root` CSS Variables)

| Token Name | Framer Variable | Exact Value | Usage in NOIRÉ Adaptation |
| :--- | :--- | :--- | :--- |
| Obsidian | `--token-332fb990-f25e-41e5-a301-aca512a4245a` | `#0d0c0a` | Dark mode app background; Light mode primary button bg & dark accents |
| Charcoal | `--token-76a6c447-608e-4240-a3bd-a2f9f305cd44` | `#16140f` | Dark mode surface / sidebar / panels / inputs |
| Espresso | `--token-1cbd1b37-5989-46bc-a103-d55b45df73b4` | `#221f19` | Dark mode elevated surface / hover / table header |
| Warm Parchment | `--token-61bed2d9-1cad-4823-8514-3fcd222d7d0a` | `#f7f3ec` | Light mode main workspace background |
| Cream | `--token-673379f2-a758-4ac1-9d29-e06325fbf7e2` | `#f2ede4` | Dark mode primary text; Dark mode primary button bg; Light mode surface |
| Linen | `--token-5a75e386-0b35-47b3-97ee-be063f1e4df1` | `#eee8dd` | Light mode sidebar / elevated secondary panels |
| Ink | `--token-a4675792-5f5d-4400-89aa-2ee01265bb66` | `#1a1813` | Light mode primary text |
| Umber | `--token-ef0fc521-b7e4-4a0a-af8a-db3b226d8a1b` | `#6b655a` | Light mode secondary/muted text |
| Ash | `--token-23dcefca-f55c-49ad-981d-d5ffcef4909d` | `#a39c8f` | Dark mode secondary/muted text |
| Stone | `--token-12a432d3-48ab-4240-a46c-ea4ceb4f8d2d` | `#c9c0b2` | Muted border/chart reference on dark; secondary light trim |
| Brushed Gold | `--token-7330e399-51c7-4b97-94a9-7c6803b87b06` | `#b9966a` | Signature NOIRÉ accent (focus highlights, active indicators, key rules) |
| Deep Gold | `--token-4c8a04eb-858e-4c45-a6f9-b2e20c4a0d19` | `#a6835a` | Hover/pressed gold accent |
| Sage | `--token-346cd1ac-ce1e-4ec4-bace-4df3672b1c30` | `#6e8b6a` | Semantic success / `Verified Correct` |
| Terracotta | `--token-bd2db267-ac47-49a6-93f9-5bafacd59c64` | `#a65a4e` | Semantic error / `Verified Incorrect` / `Request Failed` |
| Border (Dark) | `--token-897a2b34-3ae4-4f4c-88e8-4bf354b709bd` | `#f2ede41f` (`rgba(242,237,228,0.12)`) | 1px hairline border on dark surfaces |
| Border (Light) | `--token-81030a40-26f2-40d1-b0f8-c3951d285d41` | `#1a18131f` (`rgba(26,24,19,0.12)`) | 1px hairline border on light surfaces |
| Faint Hairline | `--token-71374866-0494-42bd-8731-16523e1dd232` | `#0d0c0a14` (`rgba(13,12,10,0.08)`) | Subtle light divider |
| Dark Scrim | `--token-ae506eca-b86d-4bad-9cac-5e480dd40a86` | `#0d0c0ae6` | Elevated translucent dark overlay |

*Note on WCAG AA Contrast for small semantic text/pills:* Where pure NOIRÉ `#6e8b6a` (sage), `#a65a4e` (terracotta), or `#b9966a` (gold) is used as **foreground text** on light `#f7f3ec` or dark `#16140f`, borders/fills use the exact NOIRÉ hex while text pairs with `#1a1813` / `#f2ede4` (high contrast >= 12:1) or `#0d0c0a` on solid light badges so readability stays AA-compliant everywhere without inventing unrelated brand hues.

---

## 2. Typography (Official Font Families, Weights & Hierarchy)

Both fonts are hosted on **Fontshare** under the **ITF Free Font License (FFL)** (free for personal and commercial use; font binaries are **NOT** copied or redistributed in this repository — loaded cleanly via the official Fontshare stylesheet with graceful local fallbacks).

- **Display / Brand / Headings:** `Boska` (Barbara Bigosińska) — loaded weights `300`, `400`, `500` (normal) and `300` (italic). Fallback: `Georgia, "Times New Roman", serif`.
- **Body / UI / Nav / Buttons / Eyebrows:** `Satoshi` (Deni Anggara) — loaded weights `400`, `500`, `700`. Fallback: `-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`.
- **Code / Identifiers:** System monospace (`ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`).

| Role | Font Family | Weight | Transform | Letter Spacing | Line Height | Reference Size (`1440px`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| Brand Wordmark | Boska | `500` | `uppercase` | `0.14em` (`3.08px` / `22px`) | `1.0` | `22px` desktop / `19px` mobile |
| Hero / Page H1 | Boska | `300` | `none` | `-0.01em` | `1.02` | `68px` hero (fluid `clamp` in app UI) |
| Section H2 | Boska | `300` | `none` | `-0.03em` | `1.05–1.12` | `64px` / `36px` editorial (scaled for app) |
| Card Heading H3 | Boska | `400` | `uppercase` | `0.06em` (`1.32px` / `22px`) | `1.15` | `22px` |
| Body Copy | Satoshi | `400` | `none` | `0` | `1.55` | User-adjustable `14 / 17 / 20 / 23px` |
| Navigation Links | Satoshi | `500` | `uppercase` | `0.12em` (`1.56px` / `13px`) | `1.0` | `13px` (scaled safely with font pref) |
| Eyebrow Labels | Satoshi | `500` | `uppercase` | `0.22em` (`2.64px` / `12px`) | `1.2` | `12px` |
| Primary/Secondary Buttons | Satoshi | `500` | `uppercase` | `0.16em–0.18em` | `1.0` | `12–13px`, min height `48px` |

---

## 3. Geometry, Spacing, Motion & Breakpoints

- **Corner Radius:** Sharp editorial **`0px`** on cards, buttons, panels, inputs, nav items, and tables (`50%` allowed only for small live status indicator dots).
- **Elevation / Shadows:** **`box-shadow: none`** throughout; hierarchy via tonal surface shifts (`#0d0c0a` ↔ `#16140f` ↔ `#221f19` or `#f7f3ec` ↔ `#eee8dd` ↔ `#f2ede4`) and `1px` hairline borders.
- **Header Height:** `--noire-header: 88px` (compact `64px` on mobile inside Streamlit's top chrome).
- **Motion Curves:**
  - `--noire-ease: cubic-bezier(0.22, 1, 0.36, 1)`
  - `--noire-t-micro: 0.22s` (hover/color transitions gated behind `@media (hover: hover) and (pointer: fine)`)
  - `--noire-t-reveal: 0.6s` (disabled cleanly under `@media (prefers-reduced-motion: reduce)`)
- **Responsive Breakpoints (Exact Framer `@media` queries):**
  - **Desktop:** `>= 1200px`
  - **Tablet:** `810px – 1199.98px` (with compact adjustment at `<= 1023.98px`)
  - **Mobile:** `<= 809.98px`

---

## 4. Documented Streamlit Platform Limitations

1. **Top Navigation / Drawer:** Streamlit renders its own fixed top toolbar (`[data-testid="stHeader"]`) and collapsible left sidebar (`[data-testid="stSidebar"]`). We style the sidebar and expand/collapse toggle in exact NOIRÉ aesthetic and add generous mobile top padding so the toolbar never overlaps the page heading (fixing the baseline `390×844` overlap bug!). Custom Framer full-screen scroll/overlay drawer choreography is not safely supported in Streamlit without replacing the shell.
2. **Column Breakpoints:** Streamlit's `st.columns` internally stacks at ~`640px`. We layer clean CSS `@media` rules (`<= 1199.98px`, `<= 1023.98px`, `<= 809.98px`, `<= 639px`) on `[data-testid="stHorizontalBlock"]` and custom CSS Grid containers (`.noire-grid`, `.noire-model-grid`, `.noire-metrics-grid`) so layouts adapt smoothly at tablet (`768px`, `820px`, `1024px`) and mobile (`320px–430px`) widths without horizontal overflow.
3. **Data Grids:** `st.dataframe` renders via HTML5 `<canvas>` (`glide-data-grid`), so it cannot reflow rows into cards natively. We contain tables cleanly inside scrollable wrappers AND provide mobile-friendly card/row layouts for key results and model comparisons so zero metrics disappear or force page-level horizontal scrolling.
4. **Offline Font Fallback:** If a user runs the app completely offline or behind a strict proxy blocking `api.fontshare.com`, Boska & Satoshi fall back gracefully to `Georgia, serif` and system sans-serif with identical sizing, spacing, and contrast.
