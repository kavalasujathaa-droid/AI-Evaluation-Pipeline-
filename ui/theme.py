"""Authorized NOIRÉ responsive design system (Light & Dark).

Tokens extracted verbatim from the official NOIRÉ template preview
(https://noirei.framer.website/ by Shohag Sorkar, Framer Marketplace:
https://www.framer.com/marketplace/templates/noir-hotel/).

Documented in docs/NOIRE_DESIGN_TOKENS.md:
- Display serif: Boska (300, 400, 500) via Fontshare (ITF Free Font License)
- Body & UI sans: Satoshi (400, 500, 700) via Fontshare (ITF Free Font License)
- Sharp editorial 0px corners, zero drop shadows, 1px hairline borders
- Official Framer breakpoints: >=1200px, 810px-1199.98px, <=1023.98px, <=809.98px
- Motion curve: cubic-bezier(0.22, 1, 0.36, 1) with prefers-reduced-motion support
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

import streamlit as st

from config import DATA_DIR

FONT_PRESETS: list[tuple[str, int]] = [
    ("Small", 14),
    ("Default", 17),
    ("Large", 20),
    ("Extra Large", 23),
]
DEFAULT_FONT_SIZE_PX = 17
_PREFS_PATH: Path = DATA_DIR / "ui_preferences.json"

FONTSHARE_CSS_URL = (
    "https://api.fontshare.com/v2/css"
    "?f[]=boska@300,400,500,301,401&f[]=satoshi@400,500,700&display=swap"
)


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


def compute_font_scale(base_px: int = DEFAULT_FONT_SIZE_PX) -> dict[str, int]:
    """Return proportionally scaled pixel sizes preserving NOIRÉ hierarchy."""
    b = clamp_font_size(base_px)
    return {
        "base": b,
        "brand": max(18, round(b * 1.32)),
        "h1": max(28, round(b * 2.24)),
        "h2": max(21, round(b * 1.56)),
        "h3": max(17, round(b * 1.18)),
        "body": b,
        "nav": max(12, min(16, b - 2)),
        "btn": max(12, min(15, b - 2)),
        "eyebrow": max(11, min(13, b - 4)),
        "input": b,
        "table": max(13, b - 2),
        "caption": max(12, b - 3),
        "metric": max(24, round(b * 1.88)),
        "answer_big": max(28, round(b * 2.24)),
        "rec_title": max(24, round(b * 2.0)),
        "chart_title": max(16, round(b * 1.18)),
        "chart_label": max(12, b - 3),
        "control_h": max(46, round(b * 2.7)),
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


# Exact NOIRÉ tokens from https://noirei.framer.website/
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


def inject_theme(theme_name: str = "light", font_size_px: int = DEFAULT_FONT_SIZE_PX) -> None:
    """Inject authorized NOIRÉ responsive CSS with Fontshare Boska + Satoshi."""
    p = get_palette(theme_name)
    f = compute_font_scale(font_size_px)
    st.markdown(
        f"""
        <style>
            @import url('{FONTSHARE_CSS_URL}');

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
                --noire-t-reveal: 0.6s;
                --noire-header: 60px;
                --font-heading: "Boska", Georgia, "Times New Roman", serif;
                --font-body: "Satoshi", -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif;
                --font-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
                --fs-body: {f['body']}px;
                --fs-nav: {f['nav']}px;
                --fs-btn: {f['btn']}px;
                --fs-eyebrow: {f['eyebrow']}px;
                --fs-input: {f['input']}px;
                --fs-table: {f['table']}px;
                --fs-caption: {f['caption']}px;
                --fs-h1: clamp(26px, 3.2vw + 12px, {f['h1']}px);
                --fs-h2: clamp(20px, 1.8vw + 12px, {f['h2']}px);
                --fs-h3: clamp(16px, 0.8vw + 13px, {f['h3']}px);
                --fs-brand: clamp(18px, 1.2vw + 12px, {f['brand']}px);
                --fs-metric: clamp(22px, 1.8vw + 14px, {f['metric']}px);
                --fs-answer: clamp(24px, 2.2vw + 14px, {f['answer_big']}px);
                --fs-rec: clamp(22px, 2.0vw + 14px, {f['rec_title']}px);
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
                font-family: var(--font-body) !important;
            }}

            .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
                background-color: var(--bg) !important;
                color: var(--text) !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-body) !important;
                line-height: 1.55 !important;
                overflow-x: hidden !important;
                max-width: 100% !important;
            }}

            .stApp p, .stApp li, .stApp label, .stMarkdown, .stMarkdown p {{
                font-family: var(--font-body) !important;
                font-size: var(--fs-body) !important;
                line-height: 1.55 !important;
                color: var(--text) !important;
                overflow-wrap: anywhere !important;
                word-break: break-word !important;
            }}

            .stApp small, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{
                font-family: var(--font-body) !important;
                font-size: var(--fs-caption) !important;
                line-height: 1.45 !important;
                color: var(--muted) !important;
                overflow-wrap: anywhere !important;
            }}

            .stMarkdown pre, .stMarkdown code {{
                font-family: var(--font-mono) !important;
                max-width: 100% !important;
                overflow-x: auto !important;
                border-radius: 0px !important;
            }}

            /* Fluid workspace container with clearance below Streamlit top header */
            [data-testid="stMainBlockContainer"],
            .block-container {{
                width: 100% !important;
                max-width: 1520px !important;
                padding: calc(var(--noire-header) + 0.75rem) clamp(1rem, 3.2vw, 3.25rem) 3.5rem clamp(1rem, 3.2vw, 3.25rem) !important;
                margin-left: auto !important;
                margin-right: auto !important;
            }}

            /* Header bar & high-contrast mobile drawer toggle */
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

            /* NOIRÉ editorial sidebar (sharp 0px geometry, hairline divider) */
            [data-testid="stSidebar"] {{
                background-color: var(--sidebar-bg) !important;
                border-right: 1px solid var(--sidebar-border) !important;
                min-width: 248px !important;
                max-width: 280px !important;
            }}
            [data-testid="stSidebar"] > div:first-child {{
                padding: 1rem 1rem 1.5rem 1rem !important;
                overflow-y: auto !important;
                max-height: 100vh !important;
            }}
            [data-testid="stSidebar"] p,
            [data-testid="stSidebar"] label,
            [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
                color: var(--sidebar-muted) !important;
                font-size: var(--fs-caption) !important;
            }}
            .ws-brand {{
                font-family: var(--font-heading) !important;
                font-size: var(--fs-brand) !important;
                font-weight: 500 !important;
                letter-spacing: 0.14em !important;
                text-transform: uppercase !important;
                color: var(--sidebar-text) !important;
                line-height: 1.15 !important;
                margin: 0 0 0.35rem 0 !important;
                overflow-wrap: anywhere !important;
            }}
            .ws-brand-sub {{
                font-family: var(--font-body) !important;
                font-size: var(--fs-eyebrow) !important;
                font-weight: 500 !important;
                letter-spacing: 0.16em !important;
                text-transform: uppercase !important;
                color: var(--sidebar-muted) !important;
                margin: 0 0 1.05rem 0 !important;
                padding-bottom: 0.85rem !important;
                border-bottom: 1px solid var(--sidebar-border) !important;
                line-height: 1.35 !important;
            }}

            [data-testid="stSidebar"] .stButton > button {{
                width: 100% !important;
                justify-content: flex-start !important;
                text-align: left !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-nav) !important;
                font-weight: 500 !important;
                letter-spacing: 0.12em !important;
                text-transform: uppercase !important;
                min-height: 46px !important;
                padding: 0.55rem 0.9rem !important;
                border-radius: 0px !important;
                margin-bottom: 0.22rem !important;
                border: 1px solid transparent !important;
                border-left: 2px solid transparent !important;
                background-color: transparent !important;
                color: var(--sidebar-text) !important;
                box-shadow: none !important;
                transition: background-color var(--noire-t-micro) var(--noire-ease), color var(--noire-t-micro) var(--noire-ease), border-color var(--noire-t-micro) var(--noire-ease);
            }}
            [data-testid="stSidebar"] .stButton > button p {{
                font-family: var(--font-body) !important;
                font-size: var(--fs-nav) !important;
                font-weight: 500 !important;
                letter-spacing: 0.12em !important;
                text-transform: uppercase !important;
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
            /* Keep Light/Dark sidebar pair compact side-by-side even on small phones */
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

            /* Editorial Boska Headings */
            .ws-h1 {{
                font-family: var(--font-heading) !important;
                font-size: var(--fs-h1) !important;
                font-weight: 300 !important;
                letter-spacing: -0.015em !important;
                color: var(--text) !important;
                line-height: 1.06 !important;
                margin: 0 0 0.4rem 0 !important;
                overflow-wrap: anywhere !important;
            }}
            .ws-eyebrow {{
                font-family: var(--font-body) !important;
                font-size: var(--fs-eyebrow) !important;
                font-weight: 500 !important;
                letter-spacing: 0.22em !important;
                text-transform: uppercase !important;
                color: var(--muted) !important;
                margin: 0 0 0.35rem 0 !important;
                display: flex;
                align-items: center;
                gap: 0.6rem;
            }}
            .ws-eyebrow::before {{
                content: "";
                display: inline-block;
                width: 24px;
                height: 1px;
                background-color: var(--gold);
                flex-shrink: 0;
            }}
            .ws-lead {{
                font-family: var(--font-body) !important;
                font-size: var(--fs-body) !important;
                color: var(--muted) !important;
                margin: 0 0 1.25rem 0 !important;
                max-width: 72ch !important;
                line-height: 1.55 !important;
            }}
            h2, .stMarkdown h2 {{
                font-family: var(--font-heading) !important;
                font-size: var(--fs-h2) !important;
                font-weight: 300 !important;
                letter-spacing: -0.02em !important;
                color: var(--text) !important;
                line-height: 1.12 !important;
                margin: 1.6rem 0 0.65rem 0 !important;
                padding-bottom: 0.35rem !important;
                border-bottom: 1px solid var(--border) !important;
                overflow-wrap: anywhere !important;
            }}
            h3, .stMarkdown h3 {{
                font-family: var(--font-heading) !important;
                font-size: var(--fs-h3) !important;
                font-weight: 400 !important;
                letter-spacing: 0.05em !important;
                text-transform: uppercase !important;
                color: var(--text) !important;
                line-height: 1.2 !important;
                margin: 1rem 0 0.45rem 0 !important;
                overflow-wrap: anywhere !important;
            }}

            .stApp a {{
                color: var(--text) !important;
                text-decoration: underline !important;
                text-decoration-color: var(--gold) !important;
                text-underline-offset: 3px !important;
            }}

            /* Sharp NOIRÉ Buttons (46-48px+ touch target, 0px radius, zero ellipsis clipping) */
            .stButton > button[kind="primary"],
            [data-testid="baseButton-primary"],
            .stFormSubmitButton > button {{
                background-color: var(--accent) !important;
                color: var(--accent-fg) !important;
                border: 1px solid var(--accent) !important;
                border-radius: 0px !important;
                min-height: var(--ctrl-h) !important;
                padding: 0.48rem 0.85rem !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 500 !important;
                letter-spacing: 0.08em !important;
                text-transform: uppercase !important;
                box-shadow: none !important;
                white-space: normal !important;
                overflow: visible !important;
                text-overflow: clip !important;
                line-height: 1.25 !important;
                overflow-wrap: anywhere !important;
                transition: background-color var(--noire-t-micro) var(--noire-ease), color var(--noire-t-micro) var(--noire-ease), border-color var(--noire-t-micro) var(--noire-ease);
            }}
            .stButton > button[kind="primary"] p,
            .stButton > button[kind="primary"] span,
            [data-testid="baseButton-primary"] p,
            .stFormSubmitButton > button p {{
                color: var(--accent-fg) !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 500 !important;
                letter-spacing: 0.08em !important;
                text-transform: uppercase !important;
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
                padding: 0.48rem 0.78rem !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 500 !important;
                letter-spacing: 0.08em !important;
                text-transform: uppercase !important;
                box-shadow: none !important;
                white-space: normal !important;
                overflow: visible !important;
                text-overflow: clip !important;
                line-height: 1.25 !important;
                overflow-wrap: anywhere !important;
                transition: background-color var(--noire-t-micro) var(--noire-ease), border-color var(--noire-t-micro) var(--noire-ease);
            }}
            .stButton > button[kind="secondary"] p,
            .stButton > button[kind="secondary"] span,
            [data-testid="baseButton-secondary"] p,
            .stDownloadButton > button p {{
                color: var(--text) !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 500 !important;
                letter-spacing: 0.08em !important;
                text-transform: uppercase !important;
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

            /* Gate hover inversions cleanly for pointer devices only */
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

            /* Inputs, Textareas, Selects, Placeholders, Inline Code (high contrast in Light & Dark) */
            p code, li code, span code, .stMarkdown code {{
                background-color: var(--elevated) !important;
                color: var(--text) !important;
                border: 1px solid var(--border-strong) !important;
                border-radius: 0px !important;
                padding: 0.08rem 0.35rem !important;
            }}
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
                font-family: var(--font-body) !important;
                font-size: var(--fs-input) !important;
                min-height: var(--ctrl-h) !important;
                box-shadow: none !important;
            }}
            .stTextInput input::placeholder,
            .stTextArea textarea::placeholder,
            .stNumberInput input::placeholder {{
                color: var(--muted) !important;
                opacity: 0.9 !important;
            }}
            .stSelectbox [data-baseweb="select"],
            .stSelectbox [data-baseweb="select"] > div,
            .stSelectbox [data-baseweb="select"] > div > div,
            .stSelectbox [data-baseweb="select"] input,
            .stMultiSelect [data-baseweb="select"],
            .stMultiSelect [data-baseweb="select"] > div,
            .stMultiSelect [data-baseweb="select"] > div > div,
            .stMultiSelect [data-baseweb="select"] input {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border-color: var(--border-strong) !important;
                border-radius: 0px !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-input) !important;
                box-shadow: none !important;
            }}
            .stSelectbox [data-baseweb="select"] > div,
            .stMultiSelect [data-baseweb="select"] > div {{
                border: 1px solid var(--border-strong) !important;
                min-height: var(--ctrl-h) !important;
            }}
            .stSelectbox [data-baseweb="select"] div,
            .stSelectbox [data-baseweb="select"] span,
            .stMultiSelect [data-baseweb="select"] div {{
                color: var(--text) !important;
            }}
            .stSelectbox svg, .stMultiSelect svg {{
                color: var(--text) !important;
                fill: var(--text) !important;
            }}
            /* Streamlit 1.69+ react-aria ComboBox / Select / MultiSelect */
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
                font-family: var(--font-body) !important;
                font-size: var(--fs-input) !important;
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
                font-family: var(--font-body) !important;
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
                font-size: var(--fs-caption) !important;
                font-weight: 500 !important;
            }}
            .stMultiSelect [data-baseweb="tag"] span,
            .stMultiSelect [data-baseweb="tag"] svg {{
                color: var(--accent-fg) !important;
                fill: var(--accent-fg) !important;
            }}
            [data-baseweb="popover"] ul,
            [data-baseweb="menu"] {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border: 1px solid var(--border-strong) !important;
                border-radius: 0px !important;
            }}
            [data-baseweb="menu"] li {{
                font-size: var(--fs-input) !important;
                color: var(--text) !important;
            }}

            /* Radio & Checkbox touch targets (min 44px height) */
            [data-testid="stRadio"] > div {{
                display: flex !important;
                flex-wrap: wrap !important;
                gap: 0.5rem 1.25rem !important;
            }}
            [data-testid="stRadio"] label,
            [data-testid="stCheckbox"] label {{
                min-height: 44px !important;
                display: flex !important;
                align-items: center !important;
                cursor: pointer !important;
            }}
            [data-testid="stCheckbox"] label p,
            [data-testid="stRadio"] label p {{
                overflow-wrap: anywhere !important;
            }}

            /* Visible accessible keyboard focus */
            .stButton > button:focus-visible,
            .stDownloadButton > button:focus-visible,
            .stTextInput input:focus-visible,
            .stTextArea textarea:focus-visible,
            [data-baseweb="select"] > div:focus-within,
            header[data-testid="stHeader"] button:focus-visible {{
                outline: 2px solid var(--focus) !important;
                outline-offset: 2px !important;
            }}

            /* Progress bar in NOIRÉ brushed gold */
            .stProgress > div > div {{
                background-color: var(--elevated) !important;
                border-radius: 0px !important;
            }}
            .stProgress > div > div > div > div {{
                background-color: var(--gold) !important;
                border-radius: 0px !important;
            }}

            /* Tables, Charts, Expanders, Metrics, Alerts, Uploader */
            [data-testid="stPlotlyChart"],
            [data-testid="stPlotlyChart"] > div {{
                max-width: 100% !important;
                overflow-x: auto !important;
                border: 1px solid var(--border) !important;
                background-color: var(--surface) !important;
                padding: 0.25rem !important;
            }}
            [data-testid="stDataFrame"],
            [data-testid="stDataFrame"] * {{
                font-size: var(--fs-table) !important;
            }}
            [data-testid="stDataFrame"] {{
                border: 1px solid var(--border) !important;
                border-radius: 0px !important;
                max-width: 100% !important;
                overflow-x: auto !important;
            }}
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
            [data-testid="stExpander"] summary span {{
                font-size: var(--fs-nav) !important;
                font-weight: 500 !important;
                letter-spacing: 0.06em !important;
                color: var(--text) !important;
            }}
            [data-testid="stExpander"] summary svg {{
                color: var(--text) !important;
                fill: var(--text) !important;
            }}
            [data-testid="stMetric"] {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 0px;
                padding: 0.9rem 1rem;
            }}
            [data-testid="stMetricLabel"] p {{
                font-size: var(--fs-eyebrow) !important;
                letter-spacing: 0.12em !important;
                text-transform: uppercase !important;
                color: var(--muted) !important;
                font-weight: 500 !important;
            }}
            [data-testid="stMetricValue"] {{
                font-family: var(--font-heading) !important;
                font-size: var(--fs-metric) !important;
                font-weight: 400 !important;
                color: var(--text) !important;
            }}
            [data-testid="stAlert"] {{
                background-color: var(--elevated) !important;
                color: var(--text) !important;
                border: 1px solid var(--border-strong) !important;
                border-left: 3px solid var(--gold) !important;
                border-radius: 0px !important;
                font-size: var(--fs-body) !important;
            }}
            [data-testid="stFileUploader"] section {{
                background-color: var(--surface) !important;
                border: 1px dashed var(--border-strong) !important;
                border-radius: 0px !important;
                padding: 1rem !important;
            }}
            [data-testid="stFileUploader"] button {{
                min-height: 44px !important;
                border-radius: 0px !important;
            }}

            /* Responsive CSS Grids for Summary & Use-Case Cards (zero fixed px overflow) */
            .noire-summary-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(min(100%, 170px), 1fr));
                gap: 0px;
                border: 1px solid var(--border);
                margin: 0.75rem 0 0.9rem 0;
                background-color: var(--surface);
            }}
            .noire-summary-cell {{
                padding: 1rem 1.1rem;
                border-right: 1px solid var(--border);
                border-bottom: 1px solid var(--border);
                min-width: 0;
            }}
            .noire-summary-label {{
                font-family: var(--font-body);
                font-size: var(--fs-eyebrow);
                font-weight: 500;
                letter-spacing: 0.14em;
                text-transform: uppercase;
                color: var(--muted);
                margin-bottom: 0.35rem;
                overflow-wrap: anywhere;
            }}
            .noire-summary-value {{
                font-family: var(--font-heading);
                font-size: var(--fs-metric);
                font-weight: 400;
                color: var(--text);
                line-height: 1.1;
                overflow-wrap: anywhere;
            }}
            .noire-usecase-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
                gap: 0.75rem;
                margin: 0.6rem 0 0.75rem 0;
            }}
            .ws-usecase-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-top: 2px solid var(--gold);
                border-radius: 0px;
                padding: 1rem 1.1rem;
                height: 100%;
                min-width: 0;
                overflow-wrap: anywhere;
            }}
            .ws-usecase-label {{
                font-family: var(--font-body);
                font-size: var(--fs-eyebrow);
                font-weight: 500;
                letter-spacing: 0.14em;
                text-transform: uppercase;
                color: var(--muted);
                margin-bottom: 0.35rem;
            }}
            .ws-usecase-value {{
                font-family: var(--font-heading);
                font-size: var(--fs-h3);
                font-weight: 400;
                color: var(--text);
                line-height: 1.25;
                overflow-wrap: anywhere;
            }}

            /* Mobile-friendly stacked comparison cards (shown <=809.98px alongside table) */
            .noire-mobile-cards {{
                display: none;
                gap: 0.75rem;
                flex-direction: column;
                margin: 0.6rem 0;
            }}
            .noire-mobile-row-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-left: 3px solid var(--gold);
                padding: 0.9rem 1rem;
                overflow-wrap: anywhere;
            }}
            .noire-mobile-row-head {{
                font-family: var(--font-heading);
                font-size: var(--fs-h3);
                font-weight: 400;
                color: var(--text);
                margin-bottom: 0.5rem;
                padding-bottom: 0.35rem;
                border-bottom: 1px solid var(--border);
                overflow-wrap: anywhere;
            }}
            .noire-mobile-kv {{
                display: grid;
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 0.45rem 0.75rem;
                font-size: var(--fs-caption);
                color: var(--text);
            }}
            .noire-mobile-kv span {{
                overflow-wrap: anywhere;
            }}
            .noire-mobile-kv strong {{
                color: var(--muted);
                font-weight: 500;
                display: block;
                font-size: var(--fs-eyebrow);
                letter-spacing: 0.08em;
                text-transform: uppercase;
            }}

            /* NOIRÉ Signature Obsidian Best-Model Recommendation Hero Panel */
            .ws-rec-hero {{
                background-color: var(--hero-bg);
                color: var(--hero-fg);
                border: 1px solid rgba(242, 237, 228, 0.14);
                border-top: 2px solid var(--hero-border);
                border-radius: 0px;
                padding: clamp(1.1rem, 2.6vw, 1.85rem);
                margin: 0.85rem 0 1.1rem 0;
                max-width: 100%;
                overflow-wrap: anywhere;
            }}
            .ws-rec-eyebrow {{
                font-family: var(--font-body);
                font-size: var(--fs-eyebrow);
                font-weight: 500;
                letter-spacing: 0.2em;
                text-transform: uppercase;
                color: var(--gold);
            }}
            .ws-rec-title {{
                font-family: var(--font-heading);
                font-size: var(--fs-rec);
                font-weight: 300;
                color: var(--hero-fg);
                line-height: 1.12;
                margin: 0.35rem 0 0.55rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-rec-body {{
                font-family: var(--font-body);
                font-size: var(--fs-body);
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
                font-size: var(--fs-caption);
                color: var(--hero-muted);
            }}
            .ws-rec-meta strong {{
                color: var(--hero-fg);
                font-weight: 500;
            }}

            /* Editorial Panels & Model Cards */
            .ws-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 0px;
                padding: 1.1rem 1.25rem;
                margin-bottom: 0.75rem;
                overflow-wrap: anywhere;
            }}
            .ws-model-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 0px;
                padding: 0.95rem 1.05rem;
                margin-bottom: 0.35rem;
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
                font-family: var(--font-heading);
                font-size: var(--fs-h3);
                font-weight: 400;
                color: var(--text);
                line-height: 1.2;
                overflow-wrap: anywhere;
            }}
            .ws-model-id {{
                font-family: var(--font-mono);
                font-size: var(--fs-caption);
                color: var(--muted);
                margin: 0.2rem 0 0.5rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-verified-box {{
                background-color: var(--surface);
                border: 1px solid var(--border-strong);
                border-left: 3px solid var(--gold);
                border-radius: 0px;
                padding: 1rem 1.25rem;
                margin: 0.75rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-answer-big {{
                font-family: var(--font-heading);
                font-size: var(--fs-answer);
                font-weight: 300;
                color: var(--text);
                line-height: 1.15;
                margin: 0.25rem 0 0.35rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-explain {{
                background-color: var(--elevated);
                border-left: 2px solid var(--gold);
                border-radius: 0px;
                padding: 0.75rem 1rem;
                margin: 0.65rem 0;
                font-size: var(--fs-caption);
                color: var(--text);
                overflow-wrap: anywhere;
            }}
            .ws-warn-box {{
                background-color: var(--warn-bg);
                border: 1px solid var(--warn-border);
                color: var(--warn-text);
                border-radius: 0px;
                padding: 0.85rem 1rem;
                margin: 0.65rem 0;
                font-size: var(--fs-body);
                line-height: 1.5;
                overflow-wrap: anywhere;
            }}
            .ws-ok-box {{
                background-color: var(--ok-bg);
                border: 1px solid var(--ok-border);
                color: var(--ok-text);
                border-radius: 0px;
                padding: 0.75rem 1rem;
                margin: 0.6rem 0;
                font-size: var(--fs-body);
                overflow-wrap: anywhere;
            }}
            .ws-err-box {{
                background-color: var(--err-bg);
                border: 1px solid var(--err-border);
                color: var(--err-text);
                border-radius: 0px;
                padding: 0.75rem 1rem;
                margin: 0.6rem 0;
                font-size: var(--fs-body);
                overflow-wrap: anywhere;
            }}
            .ws-status {{
                display: inline-block;
                padding: 0.2rem 0.55rem;
                border-radius: 0px;
                font-family: var(--font-body);
                font-size: var(--fs-eyebrow);
                font-weight: 500;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                margin: 0.1rem 0.25rem 0.1rem 0;
                max-width: 100%;
                overflow-wrap: anywhere;
            }}
            .ws-status-ok {{ background-color: var(--ok-bg); color: var(--ok-text); border: 1px solid var(--ok-border); }}
            .ws-status-warn {{ background-color: var(--warn-bg); color: var(--warn-text); border: 1px solid var(--warn-border); }}
            .ws-status-err {{ background-color: var(--err-bg); color: var(--err-text); border: 1px solid var(--err-border); }}
            .ws-status-neutral {{ background-color: var(--elevated); color: var(--muted); border: 1px solid var(--border); }}
            .ws-divider {{ border: 0; border-top: 1px solid var(--border); margin: 1.25rem 0; }}
            .ws-sidebar-hr {{ border: 0; border-top: 1px solid var(--sidebar-border); margin: 0.9rem 0; }}

            /* Tablet breakpoints (official NOIRÉ 810px - 1199.98px & <=1023.98px) */
            @media (max-width: 1199.98px) {{
                [data-testid="stMain"] [data-testid="stHorizontalBlock"] {{
                    flex-wrap: wrap !important;
                    gap: 0.75rem !important;
                }}
                [data-testid="stMain"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
                    flex: 1 1 calc(50% - 0.75rem) !important;
                    min-width: min(100%, 240px) !important;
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
                    max-width: min(86vw, 300px) !important;
                }}
            }}

            /* Extra-small smartphone (320px - 375px) */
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

            /* Reduced motion preference (official NOIRÉ media rule) */
            @media (prefers-reduced-motion: reduce) {{
                *, *::before, *::after {{
                    transition-duration: 0.01ms !important;
                    animation-duration: 0.01ms !important;
                    scroll-behavior: auto !important;
                }}
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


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
