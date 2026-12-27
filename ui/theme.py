"""Authorized NOIRÉ color palette + custom 3-font responsive typography system.

Color palette, sharp 0px geometry, hairlines, dark/light surfaces, and official
breakpoints are preserved verbatim from NOIRÉ (https://noirei.framer.website/
by Shohag Sorkar, Framer Marketplace: https://www.framer.com/marketplace/templates/noir-hotel/).

Locally bundled SIL OFL 1.1 webfonts (served via Streamlit static serving at
/app/static/fonts/, zero external CDN requests, real selectable/accessible text):
1. Style 1 (Monospace): IBM Plex Mono (400, 500, 600, 700)
   Navigation labels, AI model names, model identifiers, technical settings,
   numerical metrics, and evaluation details (17px mobile -> 20px desktop).
2. Style 2 (Sans-serif Italic + Regular Inter): Inter Variable + Inter Italic
   Italic for instructions, supporting descriptions, input placeholders,
   result explanations, and helper text (16px mobile -> 18px desktop).
   Regular Inter for long paragraphs, tables, and AI-generated answers.
3. Style 3 (Bold Italic Serif): Source Serif 4 Italic (weight 700)
   Application title, page headings, results headings, Best Model Recommendation,
   and important conclusions (26-32px mobile -> 34-42px desktop).
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

import streamlit as st

from config import DATA_DIR

_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", flags=re.DOTALL)


def _minify_css(css: str) -> str:
    """Remove comments and redundant whitespace while preserving calc()/media syntax."""
    no_comments = _CSS_COMMENT_RE.sub("", css)
    lines = [re.sub(r"\s+", " ", line).strip() for line in no_comments.splitlines()]
    compact = "".join(line for line in lines if line)
    compact = re.sub(r"\s*([{};,])\s*", r"\1", compact)
    compact = re.sub(r":\s+", ":", compact)
    return compact

FONT_PRESETS: list[tuple[str, int]] = [
    ("Small", 14),
    ("Normal", 17),
    ("Large", 20),
    ("Extra Large", 23),
]
DEFAULT_FONT_SIZE_PX = 17
_PREFS_PATH: Path = DATA_DIR / "ui_preferences.json"

FONT_BASE_URL = "/app/static/fonts"


def clamp_font_size(px: Any) -> int:
    try:
        val = int(round(float(px)))
    except (TypeError, ValueError):
        return DEFAULT_FONT_SIZE_PX
    return max(14, min(23, val))


def font_preset_name(px: int) -> str:
    for name, size in FONT_PRESETS:
        if int(px) == size:
            return name
    return f"Custom ({px}px)"


def _scale_clamp(mob_px: float, desk_px: float, scale: float, *, floor_px: float = 13.0) -> str:
    """Build a fluid CSS clamp() linearly interpolating between 390px and 1440px."""
    lo = max(floor_px, round(mob_px * scale, 1))
    hi = max(lo + 0.5, round(desk_px * scale, 1))
    vw_coef = round((hi - lo) / 10.5, 3)
    intercept = round(lo - (vw_coef * 3.9), 2)
    return f"clamp({lo}px, {vw_coef}vw + {intercept}px, {hi}px)"


def compute_font_scale(base_px: int = DEFAULT_FONT_SIZE_PX) -> dict[str, Any]:
    """Return proportional sizes for the 3-font system (Normal = 17px base, scale = 1.0)."""
    b = clamp_font_size(base_px)
    scale = b / float(DEFAULT_FONT_SIZE_PX)
    return {
        "scale": round(scale, 4),
        "base": b,
        "body": b,
        "brand": max(21, round(34 * scale)),
        "h1": max(28, round(42 * scale)),
        "h2": max(24, round(36 * scale)),
        "h3": max(22, round(34 * scale)),
        "model": max(18, round(24 * scale)),
        "mono": max(15, round(20 * scale)),
        "italic": max(14, round(18 * scale)),
        "nav": max(15, round(18 * scale)),
        "btn": max(15, round(18 * scale)),
        "input": max(15, round(18 * scale)),
        "table": max(14, round(17 * scale)),
        "caption": max(14, round(16 * scale)),
        "metric": max(28, round(38 * scale)),
        "answer_big": max(28, round(42 * scale)),
        "rec_title": max(26, round(38 * scale)),
        "conclusion": max(24, round(34 * scale)),
        "chart_title": max(19, round(23 * scale)),
        "chart_label": max(14, round(16 * scale)),
        "control_h": max(46, round(48 * max(0.95, scale))),
        # Style 1: IBM Plex Mono (17px mobile -> 20px desktop)
        "css_mono": _scale_clamp(17, 20, scale, floor_px=14),
        "css_nav": _scale_clamp(17, 19, scale, floor_px=14),
        "css_model": _scale_clamp(21, 24, scale, floor_px=17),
        "css_score": _scale_clamp(26, 38, scale, floor_px=22),
        # Style 2: Inter Italic (16px -> 18px) & Inter Regular (16-18px -> 17-19px)
        "css_italic": _scale_clamp(16, 18, scale, floor_px=14),
        "css_body": _scale_clamp(16, 18, scale, floor_px=14),
        "css_input": _scale_clamp(16, 18, scale, floor_px=14),
        "css_btn": _scale_clamp(16, 18, scale, floor_px=14),
        "css_table": _scale_clamp(15, 17, scale, floor_px=13),
        "css_caption": _scale_clamp(15, 17, scale, floor_px=13),
        # Style 3: Source Serif 4 Bold Italic (26-32px mobile -> 34-42px desktop)
        "css_brand": _scale_clamp(26, 34, scale, floor_px=21),
        "css_h1": _scale_clamp(32, 42, scale, floor_px=25),
        "css_h2": _scale_clamp(28, 36, scale, floor_px=22),
        "css_h3": _scale_clamp(26, 34, scale, floor_px=20),
        "css_rec": _scale_clamp(28, 38, scale, floor_px=22),
        "css_conclusion": _scale_clamp(26, 34, scale, floor_px=20),
    }


def load_ui_preferences(prefs_path: Path | None = None) -> dict[str, Any]:
    """Load persisted UI appearance preferences (theme + font_size_px)."""
    path = prefs_path or _PREFS_PATH
    defaults = {"theme": "light", "font_size_px": DEFAULT_FONT_SIZE_PX}
    try:
        if not path.exists():
            return defaults
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return defaults
        theme = str(data.get("theme") or "light").lower()
        if theme not in {"light", "dark"}:
            theme = "light"
        return {
            "theme": theme,
            "font_size_px": clamp_font_size(data.get("font_size_px", DEFAULT_FONT_SIZE_PX)),
        }
    except Exception:
        return defaults


def save_ui_preferences(*, theme: str, font_size_px: int, prefs_path: Path | None = None) -> None:
    """Persist UI appearance preferences cleanly across reloads and restarts."""
    path = prefs_path or _PREFS_PATH
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "theme": "dark" if (theme or "light").lower() == "dark" else "light",
            "font_size_px": clamp_font_size(font_size_px),
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except Exception:
        pass


# Exact authorized NOIRÉ color tokens from https://noirei.framer.website/
LIGHT_PALETTE = {
    "name": "light",
    "bg": "#f7f3ec",
    "surface": "#f2ede4",
    "elevated": "#eee8dd",
    "sidebar_bg": "#eee8dd",
    "sidebar_border": "rgba(26, 24, 19, 0.12)",
    "sidebar_text": "#1a1813",
    "sidebar_muted": "#6b655a",
    "sidebar_hover": "#f7f3ec",
    "sidebar_active": "#0d0c0a",
    "sidebar_active_fg": "#f2ede4",
    "text": "#1a1813",
    "muted": "#6b655a",
    "border": "rgba(26, 24, 19, 0.12)",
    "border_strong": "rgba(26, 24, 19, 0.24)",
    "accent": "#0d0c0a",
    "accent_deep": "#0d0c0a",
    "accent_secondary": "#a6835a",
    "accent_hover": "#221f19",
    "accent_fg": "#f2ede4",
    "accent_soft": "#eee8dd",
    "gold": "#b9966a",
    "gold_deep": "#a6835a",
    "stone": "#c9c0b2",
    "sage": "#6e8b6a",
    "terracotta": "#a65a4e",
    "ok_text": "#1a1813",
    "ok_bg": "rgba(110, 139, 106, 0.18)",
    "ok_border": "#6e8b6a",
    "warn_text": "#1a1813",
    "warn_bg": "rgba(185, 150, 106, 0.22)",
    "warn_border": "#a6835a",
    "err_text": "#1a1813",
    "err_bg": "rgba(166, 90, 78, 0.16)",
    "err_border": "#a65a4e",
    "focus": "#0d0c0a",
    "hero_bg": "#0d0c0a",
    "hero_border": "#b9966a",
    "hero_fg": "#f2ede4",
    "hero_muted": "#c9c0b2",
    "chart_primary": "#0d0c0a",
    "chart_secondary": "#a6835a",
    "chart_ok": "#6e8b6a",
    "chart_err": "#a65a4e",
    "chart_warn": "#b9966a",
    "chart_neutral": "#6b655a",
    "chart_grid": "rgba(26, 24, 19, 0.12)",
}

DARK_PALETTE = {
    "name": "dark",
    "bg": "#0d0c0a",
    "surface": "#16140f",
    "elevated": "#221f19",
    "sidebar_bg": "#16140f",
    "sidebar_border": "rgba(242, 237, 228, 0.12)",
    "sidebar_text": "#f2ede4",
    "sidebar_muted": "#a39c8f",
    "sidebar_hover": "#221f19",
    "sidebar_active": "#f2ede4",
    "sidebar_active_fg": "#0d0c0a",
    "text": "#f2ede4",
    "muted": "#a39c8f",
    "border": "rgba(242, 237, 228, 0.12)",
    "border_strong": "rgba(242, 237, 228, 0.24)",
    "accent": "#f2ede4",
    "accent_deep": "#b9966a",
    "accent_secondary": "#b9966a",
    "accent_hover": "#eee8dd",
    "accent_fg": "#0d0c0a",
    "accent_soft": "#221f19",
    "gold": "#b9966a",
    "gold_deep": "#a6835a",
    "stone": "#c9c0b2",
    "sage": "#6e8b6a",
    "terracotta": "#a65a4e",
    "ok_text": "#f2ede4",
    "ok_bg": "rgba(110, 139, 106, 0.22)",
    "ok_border": "#6e8b6a",
    "warn_text": "#f2ede4",
    "warn_bg": "rgba(185, 150, 106, 0.20)",
    "warn_border": "#b9966a",
    "err_text": "#f2ede4",
    "err_bg": "rgba(166, 90, 78, 0.26)",
    "err_border": "#a65a4e",
    "focus": "#b9966a",
    "hero_bg": "#16140f",
    "hero_border": "#b9966a",
    "hero_fg": "#f2ede4",
    "hero_muted": "#a39c8f",
    "chart_primary": "#b9966a",
    "chart_secondary": "#c9c0b2",
    "chart_ok": "#6e8b6a",
    "chart_err": "#a65a4e",
    "chart_warn": "#a6835a",
    "chart_neutral": "#a39c8f",
    "chart_grid": "rgba(242, 237, 228, 0.12)",
}


def get_palette(theme_name: str = "light") -> dict[str, str]:
    return DARK_PALETTE if (theme_name or "light").lower() == "dark" else LIGHT_PALETTE


@st.cache_data(show_spinner=False)
def _build_theme_css(theme_name: str, font_size_px: int) -> str:
    """Build and cache the NOIRÉ stylesheet string per `(theme, font_size_px)`."""
    p = get_palette(theme_name)
    f = compute_font_scale(font_size_px)
    return f"""
        <style>
            @font-face {{
                font-family: "IBM Plex Mono";
                src: url("{FONT_BASE_URL}/IBMPlexMono-Regular.woff2") format("woff2");
                font-weight: 400;
                font-style: normal;
                font-display: swap;
            }}
            @font-face {{
                font-family: "IBM Plex Mono";
                src: url("{FONT_BASE_URL}/IBMPlexMono-Medium.woff2") format("woff2");
                font-weight: 500;
                font-style: normal;
                font-display: swap;
            }}
            @font-face {{
                font-family: "IBM Plex Mono";
                src: url("{FONT_BASE_URL}/IBMPlexMono-SemiBold.woff2") format("woff2");
                font-weight: 600;
                font-style: normal;
                font-display: swap;
            }}
            @font-face {{
                font-family: "IBM Plex Mono";
                src: url("{FONT_BASE_URL}/IBMPlexMono-Bold.woff2") format("woff2");
                font-weight: 700;
                font-style: normal;
                font-display: swap;
            }}
            @font-face {{
                font-family: "Inter";
                src: url("{FONT_BASE_URL}/InterVariable.woff2") format("woff2");
                font-weight: 100 900;
                font-style: normal;
                font-display: swap;
            }}
            @font-face {{
                font-family: "Inter";
                src: url("{FONT_BASE_URL}/InterVariable-Italic.woff2") format("woff2");
                font-weight: 100 900;
                font-style: italic;
                font-display: swap;
            }}
            @font-face {{
                font-family: "Source Serif 4";
                src: url("{FONT_BASE_URL}/SourceSerif4.woff2") format("woff2");
                font-weight: 200 900;
                font-style: normal;
                font-display: swap;
            }}
            @font-face {{
                font-family: "Source Serif 4";
                src: url("{FONT_BASE_URL}/SourceSerif4-Italic.woff2") format("woff2");
                font-weight: 200 900;
                font-style: italic;
                font-display: swap;
            }}

            :root {{
                --bg: {p['bg']};
                --surface: {p['surface']};
                --elevated: {p['elevated']};
                --sidebar-bg: {p['sidebar_bg']};
                --sidebar-border: {p['sidebar_border']};
                --sidebar-text: {p['sidebar_text']};
                --sidebar-muted: {p['sidebar_muted']};
                --sidebar-hover: {p['sidebar_hover']};
                --sidebar-active: {p['sidebar_active']};
                --sidebar-active-fg: {p['sidebar_active_fg']};
                --text: {p['text']};
                --muted: {p['muted']};
                --border: {p['border']};
                --border-strong: {p['border_strong']};
                --accent: {p['accent']};
                --accent-deep: {p['accent_deep']};
                --accent-secondary: {p['accent_secondary']};
                --accent-hover: {p['accent_hover']};
                --accent-fg: {p['accent_fg']};
                --accent-soft: {p['accent_soft']};
                --gold: {p['gold']};
                --gold-deep: {p['gold_deep']};
                --stone: {p['stone']};
                --sage: {p['sage']};
                --terracotta: {p['terracotta']};
                --ok-text: {p['ok_text']};
                --ok-bg: {p['ok_bg']};
                --ok-border: {p['ok_border']};
                --warn-text: {p['warn_text']};
                --warn-bg: {p['warn_bg']};
                --warn-border: {p['warn_border']};
                --err-text: {p['err_text']};
                --err-bg: {p['err_bg']};
                --err-border: {p['err_border']};
                --hero-bg: {p['hero_bg']};
                --hero-border: {p['hero_border']};
                --hero-fg: {p['hero_fg']};
                --hero-muted: {p['hero_muted']};
                --focus: {p['focus']};
                --noire-ease: cubic-bezier(0.22, 1, 0.36, 1);
                --noire-t-micro: 0.22s;
                --noire-header: 60px;

                /* Three-font system */
                --font-mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
                --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
                --font-serif-display: "Source Serif 4", Georgia, "Times New Roman", serif;
                --font-heading: var(--font-serif-display);
                --font-body: var(--font-sans);

                --fs-mono: {f['css_mono']};
                --fs-nav: {f['css_nav']};
                --fs-model: {f['css_model']};
                --fs-italic: {f['css_italic']};
                --fs-body: {f['css_body']};
                --fs-input: {f['css_input']};
                --fs-btn: {f['css_btn']};
                --fs-table: {f['css_table']};
                --fs-caption: {f['css_caption']};
                --fs-brand: {f['css_brand']};
                --fs-h1: {f['css_h1']};
                --fs-h2: {f['css_h2']};
                --fs-h3: {f['css_h3']};
                --fs-rec: {f['css_rec']};
                --fs-conclusion: {f['css_conclusion']};
                --fs-metric: {f['css_score']};
                --fs-answer: {f['css_score']};
                --ctrl-h: {f['control_h']}px;
            }}

            *, *::before, *::after {{
                box-sizing: border-box;
            }}

            html, body {{
                overflow-x: hidden !important;
                max-width: 100vw !important;
                background-color: var(--bg) !important;
                color: var(--text) !important;
                font-family: var(--font-sans) !important;
                -webkit-font-smoothing: antialiased;
                -moz-osx-font-smoothing: grayscale;
            }}

            .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
                background-color: var(--bg) !important;
                color: var(--text) !important;
                font-family: var(--font-sans) !important;
                font-size: var(--fs-body) !important;
                line-height: 1.58 !important;
                overflow-x: hidden !important;
                max-width: 100% !important;
            }}

            /* Regular Inter for long paragraphs and AI-generated answers */
            .stApp p, .stApp li, .stApp label, .stMarkdown, .stMarkdown p {{
                font-family: var(--font-sans) !important;
                font-size: var(--fs-body) !important;
                font-weight: 400 !important;
                font-style: normal;
                line-height: 1.58 !important;
                color: var(--text) !important;
                overflow-wrap: anywhere !important;
                word-break: break-word !important;
            }}
            .stApp strong, .stMarkdown strong {{
                font-weight: 600 !important;
            }}

            /* Style 2: Inter Italic (16-18px): helper text, captions, descriptions */
            .stApp small,
            [data-testid="stCaptionContainer"],
            [data-testid="stCaptionContainer"] p {{
                font-family: var(--font-sans) !important;
                font-style: italic !important;
                font-size: var(--fs-italic) !important;
                font-weight: 400 !important;
                line-height: 1.5 !important;
                color: var(--muted) !important;
                overflow-wrap: anywhere !important;
            }}

            /* Style 1: IBM Plex Mono: code, model IDs, technical chips */
            .stMarkdown pre, .stMarkdown pre code, .stMarkdown code, p code, li code, span code {{
                font-family: var(--font-mono) !important;
                border-radius: 0px !important;
            }}
            .stMarkdown pre {{
                max-width: 100% !important;
                overflow-x: auto !important;
                background-color: var(--elevated) !important;
                border: 1px solid var(--border-strong) !important;
                padding: 0.9rem 1rem !important;
                font-size: var(--fs-table) !important;
            }}
            p code, li code, span code, .stMarkdown code {{
                background-color: var(--elevated) !important;
                color: var(--text) !important;
                border: 1px solid var(--border-strong) !important;
                padding: 0.08rem 0.35rem !important;
                font-size: 0.92em !important;
            }}

            /* Fluid workspace container with clearance below Streamlit top header */
            [data-testid="stMainBlockContainer"],
            .block-container {{
                width: 100% !important;
                max-width: 1520px !important;
                padding: calc(var(--noire-header) + 0.85rem) clamp(1rem, 3.2vw, 3.25rem) 3.5rem clamp(1rem, 3.2vw, 3.25rem) !important;
                margin-left: auto !important;
                margin-right: auto !important;
            }}

            /* Header bar & high-contrast 44px mobile drawer toggles */
            header[data-testid="stHeader"] {{
                background: var(--bg) !important;
                border-bottom: 1px solid var(--border) !important;
                height: var(--noire-header) !important;
                z-index: 999 !important;
            }}
            header[data-testid="stHeader"] button,
            [data-testid="stExpandSidebarButton"],
            [data-testid="stSidebarCollapsedControl"] button,
            [data-testid="stSidebarCollapseButton"] button,
            [data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"] {{
                color: var(--text) !important;
                background-color: var(--surface) !important;
                border: 1px solid var(--border-strong) !important;
                border-radius: 0px !important;
                min-width: 44px !important;
                min-height: 44px !important;
                box-shadow: none !important;
                opacity: 1 !important;
            }}
            header[data-testid="stHeader"] button svg,
            [data-testid="stExpandSidebarButton"] svg,
            [data-testid="stSidebarCollapsedControl"] svg,
            [data-testid="stSidebarCollapseButton"] svg,
            [data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"] svg,
            header[data-testid="stHeader"] [data-testid="stIconMaterial"],
            [data-testid="stSidebar"] [data-testid="stIconMaterial"] {{
                color: var(--text) !important;
                fill: var(--text) !important;
                opacity: 1 !important;
            }}
            [data-testid="stSidebarCollapseButton"] button,
            [data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"] {{
                color: var(--sidebar-text) !important;
                background-color: var(--sidebar-hover) !important;
                border-color: var(--sidebar-border) !important;
            }}
            [data-testid="stSidebarCollapseButton"] svg,
            [data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"] svg,
            [data-testid="stSidebar"] [data-testid="stIconMaterial"] {{
                color: var(--sidebar-text) !important;
                fill: var(--sidebar-text) !important;
            }}

            /* Always preserve Streamlit Material icon font (prevents _arrow_right text bug) */
            [data-testid="stIconMaterial"],
            span[data-testid="stIconMaterial"] {{
                font-family: "Material Symbols Rounded" !important;
                font-weight: 400 !important;
                font-style: normal !important;
                letter-spacing: normal !important;
                text-transform: none !important;
                color: inherit !important;
            }}

            /* NOIRÉ Sidebar: Source Serif 4 Bold Italic brand + IBM Plex Mono navigation */
            [data-testid="stSidebar"] {{
                background-color: var(--sidebar-bg) !important;
                border-right: 1px solid var(--sidebar-border) !important;
                min-width: 268px !important;
                max-width: 310px !important;
            }}
            [data-testid="stSidebar"] > div:first-child {{
                padding: 1rem 1rem 1.5rem 1rem !important;
                overflow-y: auto !important;
                max-height: 100vh !important;
            }}
            [data-testid="stSidebar"] p,
            [data-testid="stSidebar"] label,
            [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
                font-family: var(--font-sans) !important;
                font-style: italic !important;
                color: var(--sidebar-muted) !important;
                font-size: var(--fs-caption) !important;
            }}
            /* Style 3: Application Title (Source Serif 4 Bold Italic) */
            .ws-brand {{
                font-family: var(--font-serif-display) !important;
                font-size: var(--fs-brand) !important;
                font-weight: 700 !important;
                font-style: italic !important;
                letter-spacing: -0.015em !important;
                text-transform: none !important;
                color: var(--sidebar-text) !important;
                line-height: 1.12 !important;
                margin: 0 0 0.3rem 0 !important;
                overflow-wrap: anywhere !important;
            }}
            .ws-brand-sub {{
                font-family: var(--font-sans) !important;
                font-style: italic !important;
                font-size: var(--fs-italic) !important;
                font-weight: 400 !important;
                color: var(--sidebar-muted) !important;
                margin: 0 0 1rem 0 !important;
                padding-bottom: 0.85rem !important;
                border-bottom: 1px solid var(--sidebar-border) !important;
                line-height: 1.38 !important;
            }}

            /* Style 1: Navigation Labels (IBM Plex Mono, 17-19px) */
            [data-testid="stSidebar"] .stButton > button {{
                width: 100% !important;
                justify-content: flex-start !important;
                text-align: left !important;
                font-family: var(--font-mono) !important;
                font-style: normal !important;
                font-size: var(--fs-nav) !important;
                font-weight: 500 !important;
                letter-spacing: 0 !important;
                text-transform: none !important;
                min-height: 46px !important;
                padding: 0.5rem 0.9rem !important;
                border-radius: 0px !important;
                margin-bottom: 0.22rem !important;
                border: 1px solid transparent !important;
                border-left: 3px solid transparent !important;
                background-color: transparent !important;
                color: var(--sidebar-text) !important;
                box-shadow: none !important;
                transition: background-color var(--noire-t-micro) var(--noire-ease), color var(--noire-t-micro) var(--noire-ease), border-color var(--noire-t-micro) var(--noire-ease);
            }}
            [data-testid="stSidebar"] .stButton > button p {{
                font-family: var(--font-mono) !important;
                font-style: normal !important;
                font-size: var(--fs-nav) !important;
                font-weight: 500 !important;
                letter-spacing: 0 !important;
                text-transform: none !important;
                color: var(--sidebar-text) !important;
                margin: 0 !important;
            }}
            [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
                background-color: var(--sidebar-active) !important;
                border: 1px solid var(--sidebar-active) !important;
                border-left: 3px solid var(--gold) !important;
                color: var(--sidebar-active-fg) !important;
            }}
            [data-testid="stSidebar"] .stButton > button[kind="primary"] p {{
                color: var(--sidebar-active-fg) !important;
                font-weight: 700 !important;
            }}
            [data-testid="stSidebar"] hr {{
                border-color: var(--sidebar-border) !important;
            }}
            [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] {{
                flex-wrap: nowrap !important;
                gap: 0.4rem !important;
            }}
            [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] [data-testid="stColumn"] {{
                flex: 1 1 50% !important;
                min-width: 0 !important;
                width: 50% !important;
            }}
            [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] .stButton > button {{
                justify-content: center !important;
                text-align: center !important;
                padding: 0.45rem 0.5rem !important;
                border-color: var(--sidebar-border) !important;
            }}

            /* Style 3: Source Serif 4 Bold Italic Headings (26-32px mobile -> 34-42px desktop) */
            .ws-h1 {{
                font-family: var(--font-serif-display) !important;
                font-size: var(--fs-h1) !important;
                font-weight: 700 !important;
                font-style: italic !important;
                letter-spacing: -0.015em !important;
                text-transform: none !important;
                color: var(--text) !important;
                line-height: 1.12 !important;
                margin: 0 0 0.4rem 0 !important;
                overflow-wrap: anywhere !important;
            }}
            .ws-eyebrow {{
                font-family: var(--font-sans) !important;
                font-style: italic !important;
                font-size: var(--fs-italic) !important;
                font-weight: 400 !important;
                color: var(--muted) !important;
                margin: 0 0 0.3rem 0 !important;
                display: flex;
                align-items: center;
                gap: 0.55rem;
            }}
            .ws-eyebrow::before {{
                content: "";
                display: inline-block;
                width: 20px;
                height: 2px;
                background-color: var(--gold);
                flex-shrink: 0;
            }}
            /* Style 2: Instructions / Supporting descriptions (Inter Italic) */
            .ws-lead {{
                font-family: var(--font-sans) !important;
                font-style: italic !important;
                font-size: var(--fs-italic) !important;
                font-weight: 400 !important;
                color: var(--muted) !important;
                margin: 0 0 1.25rem 0 !important;
                max-width: 72ch !important;
                line-height: 1.55 !important;
            }}
            h2, .stMarkdown h2 {{
                font-family: var(--font-serif-display) !important;
                font-size: var(--fs-h2) !important;
                font-weight: 700 !important;
                font-style: italic !important;
                letter-spacing: -0.01em !important;
                text-transform: none !important;
                color: var(--text) !important;
                line-height: 1.18 !important;
                margin: 1.7rem 0 0.7rem 0 !important;
                padding-bottom: 0.4rem !important;
                border-bottom: 1px solid var(--border) !important;
                overflow-wrap: anywhere !important;
            }}
            h3, .stMarkdown h3 {{
                font-family: var(--font-serif-display) !important;
                font-size: var(--fs-h3) !important;
                font-weight: 700 !important;
                font-style: italic !important;
                letter-spacing: -0.01em !important;
                text-transform: none !important;
                color: var(--text) !important;
                line-height: 1.2 !important;
                margin: 1.1rem 0 0.5rem 0 !important;
                overflow-wrap: anywhere !important;
            }}

            .stApp a {{
                color: var(--text) !important;
                text-decoration: underline !important;
                text-decoration-color: var(--gold) !important;
                text-underline-offset: 3px !important;
            }}

            /* Action Buttons (sharp 0px NOIRÉ geometry, IBM Plex Mono labels, >=46px touch) */
            .stButton > button[kind="primary"],
            [data-testid="baseButton-primary"],
            .stFormSubmitButton > button {{
                background-color: var(--accent) !important;
                color: var(--accent-fg) !important;
                border: 1px solid var(--accent) !important;
                border-radius: 0px !important;
                min-height: var(--ctrl-h) !important;
                padding: 0.5rem 1.05rem !important;
                font-family: var(--font-mono) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 600 !important;
                letter-spacing: 0 !important;
                text-transform: none !important;
                box-shadow: none !important;
                white-space: normal !important;
                overflow: visible !important;
                text-overflow: clip !important;
                line-height: 1.25 !important;
                overflow-wrap: anywhere !important;
                transition: background-color var(--noire-t-micro) var(--noire-ease), color var(--noire-t-micro) var(--noire-ease), border-color var(--noire-t-micro) var(--noire-ease);
            }}
            .stButton > button[kind="primary"] p,
            .stButton > button[kind="primary"] span:not([data-testid="stIconMaterial"]),
            [data-testid="baseButton-primary"] p,
            .stFormSubmitButton > button p {{
                color: var(--accent-fg) !important;
                font-family: var(--font-mono) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 600 !important;
                letter-spacing: 0 !important;
                text-transform: none !important;
                white-space: normal !important;
                overflow: visible !important;
                text-overflow: clip !important;
                line-height: 1.25 !important;
                margin: 0 !important;
            }}

            .stButton > button[kind="secondary"],
            [data-testid="baseButton-secondary"],
            .stDownloadButton > button {{
                background-color: transparent !important;
                color: var(--text) !important;
                border: 1px solid var(--border-strong) !important;
                border-radius: 0px !important;
                min-height: var(--ctrl-h) !important;
                padding: 0.48rem 0.95rem !important;
                font-family: var(--font-mono) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 500 !important;
                letter-spacing: 0 !important;
                text-transform: none !important;
                box-shadow: none !important;
                white-space: normal !important;
                overflow: visible !important;
                text-overflow: clip !important;
                line-height: 1.25 !important;
                overflow-wrap: anywhere !important;
                transition: background-color var(--noire-t-micro) var(--noire-ease), border-color var(--noire-t-micro) var(--noire-ease);
            }}
            .stButton > button[kind="secondary"] p,
            .stButton > button[kind="secondary"] span:not([data-testid="stIconMaterial"]),
            [data-testid="baseButton-secondary"] p,
            .stDownloadButton > button p {{
                color: var(--text) !important;
                font-family: var(--font-mono) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 500 !important;
                letter-spacing: 0 !important;
                text-transform: none !important;
                white-space: normal !important;
                overflow: visible !important;
                text-overflow: clip !important;
                line-height: 1.25 !important;
                margin: 0 !important;
            }}
            .stButton > button:disabled,
            .stButton > button:disabled p {{
                opacity: 0.5 !important;
                cursor: not-allowed !important;
            }}

            @media (hover: hover) and (pointer: fine) {{
                [data-testid="stSidebar"] .stButton > button:hover {{
                    background-color: var(--sidebar-hover) !important;
                    border-color: var(--sidebar-border) !important;
                }}
                [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {{
                    background-color: var(--sidebar-active) !important;
                    border-color: var(--gold) !important;
                }}
                .stButton > button[kind="primary"]:hover,
                [data-testid="baseButton-primary"]:hover,
                .stFormSubmitButton > button:hover {{
                    background-color: var(--accent-hover) !important;
                    border-color: var(--gold) !important;
                }}
                .stButton > button[kind="secondary"]:hover,
                .stDownloadButton > button:hover {{
                    background-color: var(--elevated) !important;
                    border-color: var(--gold) !important;
                }}
                .ws-model-card:hover {{
                    border-color: var(--gold) !important;
                }}
            }}

            /* Inputs, Placeholders (Inter Italic!), Selects (Streamlit 1.69 react-aria) */
            [data-baseweb="input"],
            [data-baseweb="input"] > div,
            [data-baseweb="base-input"] {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border-radius: 0px !important;
            }}
            .stTextInput button,
            [data-baseweb="input"] button {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border: none !important;
                border-left: 1px solid var(--border) !important;
                border-radius: 0px !important;
                min-height: 44px !important;
            }}
            .stTextInput button svg,
            [data-baseweb="input"] button svg {{
                color: var(--text) !important;
                fill: var(--text) !important;
            }}
            .stTextInput input,
            .stTextArea textarea,
            .stNumberInput input {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                caret-color: var(--text) !important;
                border: 1px solid var(--border-strong) !important;
                border-radius: 0px !important;
                font-family: var(--font-sans) !important;
                font-style: normal !important;
                font-size: var(--fs-input) !important;
                font-weight: 400 !important;
                min-height: var(--ctrl-h) !important;
                box-shadow: none !important;
            }}
            .stTextInput input::placeholder,
            .stTextArea textarea::placeholder,
            .stNumberInput input::placeholder {{
                font-family: var(--font-sans) !important;
                font-style: italic !important;
                font-size: var(--fs-italic) !important;
                color: var(--muted) !important;
                opacity: 0.9 !important;
            }}
            [data-testid="stSelectbox"] [role="group"],
            [data-testid="stMultiSelect"] [role="group"],
            [data-testid="stSelectbox"] .react-aria-ComboBox > div,
            [data-testid="stMultiSelect"] .react-aria-ComboBox > div {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border: 1px solid var(--border-strong) !important;
                border-radius: 0px !important;
                min-height: var(--ctrl-h) !important;
                box-shadow: none !important;
            }}
            [data-testid="stSelectbox"] input,
            [data-testid="stMultiSelect"] input {{
                background-color: transparent !important;
                color: var(--text) !important;
                caret-color: var(--text) !important;
                font-family: var(--font-mono) !important;
                font-size: var(--fs-input) !important;
            }}
            [data-testid="stSelectbox"] input::placeholder,
            [data-testid="stMultiSelect"] input::placeholder {{
                font-family: var(--font-sans) !important;
                font-style: italic !important;
                color: var(--muted) !important;
            }}
            [data-testid="stSelectbox"] button[aria-haspopup="listbox"],
            [data-testid="stMultiSelect"] button[aria-haspopup="listbox"],
            [data-testid="stMultiSelect"] button {{
                background-color: transparent !important;
                color: var(--text) !important;
                border-radius: 0px !important;
            }}
            [data-testid="stSelectbox"] [role="group"] svg,
            [data-testid="stMultiSelect"] [role="group"] svg {{
                color: var(--text) !important;
                fill: var(--text) !important;
            }}
            [role="listbox"],
            .react-aria-ListBox {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border: 1px solid var(--border-strong) !important;
                border-radius: 0px !important;
            }}
            [role="option"] {{
                color: var(--text) !important;
                font-family: var(--font-mono) !important;
                font-size: var(--fs-input) !important;
                border-radius: 0px !important;
            }}
            [role="option"][data-focused="true"],
            [role="option"]:hover {{
                background-color: var(--elevated) !important;
                color: var(--text) !important;
            }}
            .stMultiSelect [data-baseweb="tag"] {{
                background-color: var(--accent) !important;
                color: var(--accent-fg) !important;
                border-radius: 0px !important;
                font-family: var(--font-mono) !important;
                font-size: var(--fs-caption) !important;
                font-weight: 500 !important;
            }}

            /* Radio & Checkbox touch targets (min 44px) */
            [data-testid="stRadio"] > div {{
                display: flex !important;
                flex-wrap: wrap !important;
                gap: 0.45rem 1.25rem !important;
            }}
            [data-testid="stRadio"] label,
            [data-testid="stCheckbox"] label {{
                min-height: 44px !important;
                display: flex !important;
                align-items: center !important;
                cursor: pointer !important;
            }}
            [data-testid="stCheckbox"] label p {{
                font-family: var(--font-mono) !important;
                font-size: var(--fs-body) !important;
                overflow-wrap: anywhere !important;
            }}
            [data-testid="stRadio"] label p {{
                font-family: var(--font-sans) !important;
                font-size: var(--fs-body) !important;
                overflow-wrap: anywhere !important;
            }}

            /* Visible accessible keyboard focus */
            .stButton > button:focus-visible,
            .stDownloadButton > button:focus-visible,
            .stTextInput input:focus-visible,
            .stTextArea textarea:focus-visible,
            [data-testid="stSelectbox"] [role="group"]:focus-within,
            [data-testid="stMultiSelect"] [role="group"]:focus-within,
            header[data-testid="stHeader"] button:focus-visible {{
                outline: 2px solid var(--focus) !important;
                outline-offset: 2px !important;
            }}

            /* Progress bar */
            .stProgress > div > div {{
                background-color: var(--elevated) !important;
                border-radius: 0px !important;
            }}
            .stProgress > div > div > div > div {{
                background-color: var(--gold) !important;
                border-radius: 0px !important;
            }}

            /* Technical Settings (Expanders, Sliders) -> IBM Plex Mono */
            [data-testid="stExpander"],
            [data-testid="stExpander"] details {{
                background-color: var(--surface) !important;
                border: 1px solid var(--border-strong) !important;
                border-radius: 0px !important;
            }}
            [data-testid="stExpander"] summary,
            [data-testid="stExpander"] summary:hover,
            [data-testid="stExpander"] summary:focus {{
                min-height: 46px !important;
                background-color: var(--elevated) !important;
                color: var(--text) !important;
                border-radius: 0px !important;
            }}
            [data-testid="stExpander"] summary,
            [data-testid="stExpander"] summary p,
            [data-testid="stExpander"] summary span:not([data-testid="stIconMaterial"]) {{
                font-family: var(--font-mono) !important;
                font-style: normal !important;
                font-size: var(--fs-nav) !important;
                font-weight: 500 !important;
                letter-spacing: 0 !important;
                text-transform: none !important;
                color: var(--text) !important;
            }}
            [data-testid="stExpander"] summary svg {{
                color: var(--text) !important;
                fill: var(--text) !important;
            }}
            [data-testid="stSlider"] [data-testid="stWidgetLabel"] p {{
                font-family: var(--font-mono) !important;
                font-size: var(--fs-caption) !important;
            }}

            /* Charts & Data Tables (Regular Inter for table readability!) */
            [data-testid="stPlotlyChart"],
            [data-testid="stPlotlyChart"] > div {{
                max-width: 100% !important;
                overflow-x: auto !important;
                border: 1px solid var(--border) !important;
                background-color: var(--surface) !important;
                padding: 0.35rem !important;
            }}
            [data-testid="stDataFrame"],
            [data-testid="stDataFrame"] * {{
                font-family: var(--font-sans) !important;
                font-size: var(--fs-table) !important;
                font-variant-numeric: tabular-nums !important;
            }}
            [data-testid="stDataFrame"] {{
                border: 1px solid var(--border) !important;
                border-radius: 0px !important;
                max-width: 100% !important;
                overflow-x: auto !important;
            }}

            /* Numerical Metrics -> IBM Plex Mono */
            [data-testid="stMetric"] {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 0px;
                padding: 1rem 1.15rem;
            }}
            [data-testid="stMetricLabel"] p {{
                font-family: var(--font-mono) !important;
                font-style: normal !important;
                font-size: var(--fs-caption) !important;
                color: var(--muted) !important;
                font-weight: 500 !important;
            }}
            [data-testid="stMetricValue"] {{
                font-family: var(--font-mono) !important;
                font-size: var(--fs-metric) !important;
                font-weight: 700 !important;
                font-variant-numeric: tabular-nums !important;
                color: var(--text) !important;
            }}
            [data-testid="stAlert"] {{
                background-color: var(--elevated) !important;
                color: var(--text) !important;
                border: 1px solid var(--border-strong) !important;
                border-left: 3px solid var(--gold) !important;
                border-radius: 0px !important;
                font-family: var(--font-sans) !important;
                font-style: italic !important;
                font-size: var(--fs-italic) !important;
            }}
            [data-testid="stFileUploader"] section {{
                background-color: var(--surface) !important;
                border: 1px dashed var(--border-strong) !important;
                border-radius: 0px !important;
                padding: 1rem !important;
                font-family: var(--font-sans) !important;
                font-size: var(--fs-body) !important;
            }}
            [data-testid="stFileUploader"] button {{
                min-height: 44px !important;
                border-radius: 0px !important;
                font-family: var(--font-mono) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 500 !important;
            }}

            /* Responsive Summary & Use-Case Grids (IBM Plex Mono metrics & details) */
            .noire-summary-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(min(100%, 175px), 1fr));
                gap: 0px;
                border: 1px solid var(--border);
                margin: 0.75rem 0 0.9rem 0;
                background-color: var(--surface);
            }}
            .noire-summary-cell {{
                padding: 1.05rem 1.15rem;
                border-right: 1px solid var(--border);
                border-bottom: 1px solid var(--border);
                min-width: 0;
            }}
            .noire-summary-label {{
                font-family: var(--font-mono);
                font-size: var(--fs-caption);
                font-weight: 500;
                color: var(--muted);
                margin-bottom: 0.35rem;
                overflow-wrap: anywhere;
            }}
            .noire-summary-value {{
                font-family: var(--font-mono);
                font-size: var(--fs-metric);
                font-weight: 700;
                font-variant-numeric: tabular-nums;
                color: var(--text);
                line-height: 1.08;
                letter-spacing: -0.02em;
                overflow-wrap: anywhere;
            }}
            .noire-usecase-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(min(100%, 230px), 1fr));
                gap: 0.8rem;
                margin: 0.65rem 0 0.85rem 0;
            }}
            .ws-usecase-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-top: 2px solid var(--gold);
                border-radius: 0px;
                padding: 1.05rem 1.15rem;
                height: 100%;
                min-width: 0;
                overflow-wrap: anywhere;
            }}
            .ws-usecase-label {{
                font-family: var(--font-sans);
                font-style: italic;
                font-size: var(--fs-italic);
                font-weight: 400;
                color: var(--muted);
                margin-bottom: 0.35rem;
            }}
            .ws-usecase-value {{
                font-family: var(--font-serif-display);
                font-size: var(--fs-model);
                font-weight: 700;
                font-style: normal;
                font-variant-numeric: tabular-nums;
                color: var(--text);
                line-height: 1.24;
                overflow-wrap: anywhere;
            }}

            /* Mobile stacked comparison cards (IBM Plex Mono evaluation details) */
            .noire-mobile-cards {{
                display: none;
                gap: 0.75rem;
                flex-direction: column;
                margin: 0.65rem 0;
            }}
            .noire-mobile-row-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-left: 3px solid var(--gold);
                padding: 1rem 1.1rem;
                overflow-wrap: anywhere;
            }}
            .noire-mobile-row-head {{
                font-family: var(--font-serif-display);
                font-size: var(--fs-model);
                font-weight: 700;
                font-style: normal;
                color: var(--text);
                margin-bottom: 0.6rem;
                padding-bottom: 0.4rem;
                border-bottom: 1px solid var(--border);
                overflow-wrap: anywhere;
            }}
            .noire-mobile-kv {{
                display: grid;
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 0.55rem 0.8rem;
                font-family: var(--font-mono);
                font-size: var(--fs-table);
                font-weight: 500;
                font-variant-numeric: tabular-nums;
                color: var(--text);
            }}
            .noire-mobile-kv span {{
                overflow-wrap: anywhere;
            }}
            .noire-mobile-kv strong {{
                color: var(--muted);
                font-family: var(--font-sans);
                font-style: italic;
                font-weight: 400;
                display: block;
                font-size: var(--fs-caption);
            }}

            /* NOIRÉ Signature Obsidian Best-Model Recommendation Hero Panel (Style 3!) */
            .ws-rec-hero {{
                background-color: var(--hero-bg);
                color: var(--hero-fg);
                border: 1px solid rgba(242, 237, 228, 0.14);
                border-top: 2px solid var(--hero-border);
                border-radius: 0px;
                padding: clamp(1.15rem, 2.6vw, 1.9rem);
                margin: 0.85rem 0 1.1rem 0;
                max-width: 100%;
                overflow-wrap: anywhere;
            }}
            .ws-rec-eyebrow {{
                font-family: var(--font-sans);
                font-style: italic;
                font-size: var(--fs-italic);
                font-weight: 400;
                color: var(--gold);
            }}
            .ws-rec-title {{
                font-family: var(--font-serif-display);
                font-size: var(--fs-model);
                font-weight: 700;
                font-style: normal;
                letter-spacing: -0.01em;
                color: var(--hero-fg);
                line-height: 1.22;
                margin: 0.35rem 0 0.55rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-rec-body {{
                font-family: var(--font-sans);
                font-style: italic;
                font-size: var(--fs-italic);
                font-weight: 400;
                color: var(--hero-fg);
                line-height: 1.55;
                overflow-wrap: anywhere;
            }}
            .ws-rec-meta {{
                display: flex;
                gap: 0.75rem 1.75rem;
                flex-wrap: wrap;
                margin-top: 1rem;
                padding-top: 0.85rem;
                border-top: 1px solid rgba(242, 237, 228, 0.16);
                font-family: var(--font-mono);
                font-size: var(--fs-caption);
                font-variant-numeric: tabular-nums;
                color: var(--hero-muted);
            }}
            .ws-rec-meta strong {{
                color: var(--hero-fg);
                font-weight: 600;
            }}

            /* Important Conclusions (Style 3: Source Serif 4 Bold Italic) */
            .ws-conclusion {{
                background-color: var(--elevated);
                border-left: 3px solid var(--gold);
                border-radius: 0px;
                padding: 1.1rem 1.3rem;
                margin: 0.75rem 0 1rem 0;
                font-family: var(--font-serif-display);
                font-style: italic;
                font-weight: 700;
                font-size: var(--fs-conclusion);
                line-height: 1.28;
                color: var(--text);
                overflow-wrap: anywhere;
            }}

            /* Model Selection Cards (Style 1: IBM Plex Mono names & IDs!) */
            .ws-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 0px;
                padding: 1.15rem 1.3rem;
                margin-bottom: 0.8rem;
                overflow-wrap: anywhere;
            }}
            .ws-model-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 0px;
                padding: 1.15rem 1.25rem;
                margin-bottom: 0.45rem;
                min-width: 0;
                overflow-wrap: anywhere;
                transition: border-color var(--noire-t-micro) var(--noire-ease);
            }}
            .ws-model-card-selected {{
                border: 1px solid var(--gold);
                border-left: 3px solid var(--gold);
                background-color: var(--elevated);
            }}
            .ws-model-name {{
                font-family: var(--font-serif-display);
                font-size: var(--fs-model);
                font-weight: 700;
                font-style: normal;
                letter-spacing: -0.01em;
                color: var(--text);
                line-height: 1.22;
                overflow-wrap: anywhere;
            }}
            .ws-model-id {{
                font-family: var(--font-mono);
                font-size: var(--fs-caption);
                font-weight: 400;
                color: var(--muted);
                margin: 0.25rem 0 0.65rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-verified-box {{
                background-color: var(--surface);
                border: 1px solid var(--border-strong);
                border-left: 3px solid var(--gold);
                border-radius: 0px;
                padding: 1.1rem 1.3rem;
                margin: 0.8rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-answer-big {{
                font-family: var(--font-mono);
                font-size: var(--fs-answer);
                font-weight: 700;
                font-variant-numeric: tabular-nums;
                letter-spacing: -0.02em;
                color: var(--text);
                line-height: 1.12;
                margin: 0.3rem 0 0.4rem 0;
                overflow-wrap: anywhere;
            }}
            /* Result Explanations -> Style 2 Inter Italic */
            .ws-explain {{
                background-color: var(--elevated);
                border-left: 2px solid var(--gold);
                border-radius: 0px;
                padding: 0.85rem 1.05rem;
                margin: 0.7rem 0;
                font-family: var(--font-sans);
                font-style: italic;
                font-size: var(--fs-italic);
                color: var(--text);
                overflow-wrap: anywhere;
            }}
            .ws-warn-box {{
                background-color: var(--warn-bg);
                border: 1px solid var(--warn-border);
                color: var(--warn-text);
                border-radius: 0px;
                padding: 0.9rem 1.05rem;
                margin: 0.65rem 0;
                font-family: var(--font-sans);
                font-style: italic;
                font-size: var(--fs-italic);
                line-height: 1.5;
                overflow-wrap: anywhere;
            }}
            .ws-ok-box {{
                background-color: var(--ok-bg);
                border: 1px solid var(--ok-border);
                color: var(--ok-text);
                border-radius: 0px;
                padding: 0.85rem 1.05rem;
                margin: 0.6rem 0;
                font-family: var(--font-sans);
                font-style: italic;
                font-size: var(--fs-italic);
                overflow-wrap: anywhere;
            }}
            .ws-err-box {{
                background-color: var(--err-bg);
                border: 1px solid var(--err-border);
                color: var(--err-text);
                border-radius: 0px;
                padding: 0.85rem 1.05rem;
                margin: 0.6rem 0;
                font-family: var(--font-sans);
                font-style: italic;
                font-size: var(--fs-italic);
                overflow-wrap: anywhere;
            }}
            /* Evaluation detail status tags -> IBM Plex Mono */
            .ws-status {{
                display: inline-block;
                padding: 0.25rem 0.6rem;
                border-radius: 0px;
                font-family: var(--font-mono);
                font-size: var(--fs-caption);
                font-weight: 500;
                margin: 0.15rem 0.3rem 0.15rem 0;
                max-width: 100%;
                overflow-wrap: anywhere;
            }}
            .ws-status-ok {{ background-color: var(--ok-bg); color: var(--ok-text); border: 1px solid var(--ok-border); }}
            .ws-status-warn {{ background-color: var(--warn-bg); color: var(--warn-text); border: 1px solid var(--warn-border); }}
            .ws-status-err {{ background-color: var(--err-bg); color: var(--err-text); border: 1px solid var(--err-border); }}
            .ws-status-neutral {{ background-color: var(--elevated); color: var(--muted); border: 1px solid var(--border); }}
            .ws-divider {{ border: 0; border-top: 1px solid var(--border); margin: 1.25rem 0; }}
            .ws-sidebar-hr {{ border: 0; border-top: 1px solid var(--sidebar-border); margin: 0.9rem 0; }}

            /* Tablet breakpoints (official NOIRÉ 810px - 1199.98px) */
            @media (max-width: 1199.98px) {{
                [data-testid="stMain"] [data-testid="stHorizontalBlock"] {{
                    flex-wrap: wrap !important;
                    gap: 0.75rem !important;
                }}
                [data-testid="stMain"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
                    flex: 1 1 calc(50% - 0.75rem) !important;
                    min-width: min(100%, 260px) !important;
                }}
            }}

            /* Mobile breakpoint (official NOIRÉ <=809.98px) */
            @media (max-width: 809.98px) {{
                [data-testid="stMainBlockContainer"],
                .block-container {{
                    padding: calc(var(--noire-header) + 0.9rem) 1rem 2.5rem 1rem !important;
                }}
                [data-testid="stMain"] [data-testid="stHorizontalBlock"] {{
                    flex-wrap: wrap !important;
                    gap: 0.65rem !important;
                }}
                [data-testid="stMain"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
                    flex: 1 1 100% !important;
                    min-width: 100% !important;
                    width: 100% !important;
                }}
                [data-testid="stMain"] .stButton > button,
                [data-testid="stMain"] .stDownloadButton > button {{
                    width: 100% !important;
                }}
                .ws-rec-meta {{
                    flex-direction: column !important;
                    gap: 0.45rem !important;
                }}
                .noire-mobile-cards {{
                    display: flex !important;
                }}
                [data-testid="stElementContainer"]:has(.noire-dt-marker) + [data-testid="stElementContainer"] {{
                    display: none !important;
                }}
                .noire-summary-grid {{
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                }}
                [data-testid="stSidebar"] {{
                    max-width: min(86vw, 310px) !important;
                }}
            }}

            /* Extra-small smartphones (320px - 390px) */
            @media (max-width: 390px) {{
                [data-testid="stMainBlockContainer"],
                .block-container {{
                    padding: calc(var(--noire-header) + 0.85rem) 0.75rem 2.2rem 0.75rem !important;
                }}
                .noire-summary-grid {{
                    grid-template-columns: 1fr;
                }}
                .noire-mobile-kv {{
                    grid-template-columns: 1fr;
                }}
            }}

            /* Reduced motion preference */
            @media (prefers-reduced-motion: reduce) {{
                *, *::before, *::after {{
                    transition-duration: 0.01ms !important;
                    animation-duration: 0.01ms !important;
                    scroll-behavior: auto !important;
                }}
            }}
        </style>
        """


@st.cache_data(show_spinner=False)
def _build_minified_theme_style(theme_name: str, font_size_px: int) -> str:
    raw = _build_theme_css(theme_name, font_size_px)
    inner = raw.replace("<style>", "").replace("</style>", "")
    return f"<style>{_minify_css(inner)}</style>"


def inject_theme(theme_name: str = "light", font_size_px: int = DEFAULT_FONT_SIZE_PX) -> None:
    """Inject cached, minified NOIRÉ palette with locally bundled WOFF2 3-font typography."""
    norm_theme = "dark" if (theme_name or "light").lower() == "dark" else "light"
    norm_px = clamp_font_size(font_size_px)
    st.markdown(_build_minified_theme_style(norm_theme, norm_px), unsafe_allow_html=True)


def render_page_title(title: str, subtitle: str = "", eyebrow: str = "") -> None:
    eyebrow_html = f'<div class="ws-eyebrow">{html.escape(eyebrow)}</div>' if eyebrow else ""
    sub = f'<p class="ws-lead">{html.escape(subtitle)}</p>' if subtitle else ""
    st.markdown(f'{eyebrow_html}<h1 class="ws-h1">{html.escape(title)}</h1>{sub}', unsafe_allow_html=True)


def status_pill_html(status: str) -> str:
    s = (status or "Unverified").strip()
    if s in {"Verified Correct", "Passed", "Evidence Supported", "Loaded", "Connected", "Completed Successfully", "Free tier", "Free plan", "Free / Local"}:
        cls = "ws-status-ok"
    elif s in {"Verified Incorrect", "Failed", "Evidence Conflict", "Request Failed", "Request failed", "Disconnected"}:
        cls = "ws-status-err"
    elif s in {
        "Partial Match", "Partial match", "Reference Mismatch", "Reference mismatch",
        "AI-Assessed", "Matches Provided Reference", "Reference Match",
        "Needs manual review", "Pending Review", "Interrupted",
        "Incomplete Generation", "Completed With Errors", "Paid API Locked",
    }:
        cls = "ws-status-warn"
    else:
        cls = "ws-status-neutral"
    return f'<span class="ws-status {cls}">{html.escape(s)}</span>'
