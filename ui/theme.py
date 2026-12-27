"""Premium Deep Burgundy & Warm Ivory Light/Dark design system.

- Light: deep burgundy sidebar (`#4C0B20`) with crisp ivory text (`#FAF7F2`),
  strong burgundy primary (`#800020`), warm ivory workspace (`#FAF7F2`),
  crisp white content panels (`#FFFFFF`).
- Dark: `#171013` background, `#25191E` surface, `#322027` elevated,
  `#B85B76` burgundy accent, `#F9F4F5` text.
- Typography: Manrope (headings) & Inter (body) with local system sans-serif fallbacks
  (zero external font requests).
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
    """Return proportionally scaled pixel sizes preserving visual hierarchy."""
    b = clamp_font_size(base_px)
    return {
        "base": b,
        "brand": max(18, round(b * 1.41)),
        "h1": max(26, round(b * 2.12)),
        "h2": max(20, round(b * 1.53)),
        "h3": max(17, round(b * 1.24)),
        "body": b,
        "nav": max(13, b - 1),
        "btn": max(13, b - 1),
        "input": b,
        "table": max(13, b - 2),
        "caption": max(12, b - 3),
        "metric": max(24, round(b * 1.88)),
        "answer_big": max(28, round(b * 2.24)),
        "rec_title": max(24, round(b * 2.0)),
        "chart_title": max(16, round(b * 1.18)),
        "chart_label": max(12, b - 3),
        "control_h": max(40, round(b * 2.6)),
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

LIGHT_PALETTE = {
    "name": "light",
    "bg": "#FAF7F2",
    "surface": "#FFFFFF",
    "elevated": "#F2ECE8",
    "sidebar_bg": "#4C0B20",
    "sidebar_border": "#3A0717",
    "sidebar_text": "#FAF7F2",
    "sidebar_muted": "#DFC9CE",
    "sidebar_hover": "#651329",
    "sidebar_active": "#800020",
    "text": "#211A1C",
    "muted": "#4F4347",
    "border": "#E1D7D9",
    "accent": "#800020",
    "accent_deep": "#4C0B20",
    "accent_secondary": "#651329",
    "accent_hover": "#680019",
    "accent_fg": "#FFFFFF",
    "accent_soft": "#F6F0F1",
    "ok_text": "#175935",
    "ok_bg": "#EDF7F1",
    "ok_border": "#B8DFC6",
    "warn_text": "#7A4B00",
    "warn_bg": "#FEF7E6",
    "warn_border": "#E8CC89",
    "err_text": "#8B1E24",
    "err_bg": "#FDF1F1",
    "err_border": "#E8BFC1",
    "focus": "#800020",
    "chart_primary": "#800020",
    "chart_secondary": "#651329",
    "chart_ok": "#1F7347",
    "chart_err": "#A62626",
    "chart_warn": "#B57B12",
    "chart_neutral": "#7F7478",
    "chart_grid": "#EAE2E4",
}

DARK_PALETTE = {
    "name": "dark",
    "bg": "#171013",
    "surface": "#25191E",
    "elevated": "#322027",
    "sidebar_bg": "#1E0C12",
    "sidebar_border": "#381D27",
    "sidebar_text": "#F9F4F5",
    "sidebar_muted": "#C9B3BA",
    "sidebar_hover": "#321620",
    "sidebar_active": "#800020",
    "text": "#F9F4F5",
    "muted": "#DACAD0",
    "border": "#422C34",
    "accent": "#800020",
    "accent_deep": "#F3D9E1",
    "accent_secondary": "#B85B76",
    "accent_hover": "#9E1938",
    "accent_fg": "#FFFFFF",
    "accent_soft": "#2F1B22",
    "ok_text": "#8AD6A9",
    "ok_bg": "#18281F",
    "ok_border": "#2C4F3B",
    "warn_text": "#F0CA7A",
    "warn_bg": "#2B2214",
    "warn_border": "#574323",
    "err_text": "#F2A2A2",
    "err_bg": "#2D1819",
    "err_border": "#5B2D30",
    "focus": "#B85B76",
    "chart_primary": "#B85B76",
    "chart_secondary": "#8F4359",
    "chart_ok": "#6CC08E",
    "chart_err": "#E07D7D",
    "chart_warn": "#E0B25A",
    "chart_neutral": "#9A8990",
    "chart_grid": "#38262D",
}


def get_palette(theme_name: str = "light") -> dict[str, str]:
    return DARK_PALETTE if (theme_name or "light").lower() == "dark" else LIGHT_PALETTE


def inject_theme(theme_name: str = "light", font_size_px: int = DEFAULT_FONT_SIZE_PX) -> None:
    """Inject premium deep burgundy styling with dynamically scaled typography."""
    p = get_palette(theme_name)
    f = compute_font_scale(font_size_px)
    st.markdown(
        f"""
        <style>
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
                --text: {p['text']};
                --muted: {p['muted']};
                --border: {p['border']};
                --accent: {p['accent']};
                --accent-deep: {p['accent_deep']};
                --accent-secondary: {p['accent_secondary']};
                --accent-hover: {p['accent_hover']};
                --accent-fg: {p['accent_fg']};
                --accent-soft: {p['accent_soft']};
                --ok-text: {p['ok_text']};
                --ok-bg: {p['ok_bg']};
                --ok-border: {p['ok_border']};
                --warn-text: {p['warn_text']};
                --warn-bg: {p['warn_bg']};
                --warn-border: {p['warn_border']};
                --err-text: {p['err_text']};
                --err-bg: {p['err_bg']};
                --err-border: {p['err_border']};
                --font-heading: "Manrope", "Segoe UI", system-ui, -apple-system, Arial, sans-serif;
                --font-body: "Inter", "Segoe UI", system-ui, -apple-system, Arial, sans-serif;
                --fs-body: {f['body']}px;
                --fs-nav: {f['nav']}px;
                --fs-btn: {f['btn']}px;
                --fs-input: {f['input']}px;
                --fs-table: {f['table']}px;
                --fs-caption: {f['caption']}px;
                --fs-h1: {f['h1']}px;
                --fs-h2: {f['h2']}px;
                --fs-h3: {f['h3']}px;
                --fs-brand: {f['brand']}px;
                --fs-metric: {f['metric']}px;
                --fs-answer: {f['answer_big']}px;
                --fs-rec: {f['rec_title']}px;
                --ctrl-h: {f['control_h']}px;
            }}

            .stApp, [data-testid="stAppViewContainer"] {{
                background-color: var(--bg) !important;
                color: var(--text) !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-body) !important;
                line-height: 1.55 !important;
                overflow-x: hidden !important;
            }}

            .stApp p, .stApp li, .stApp label, .stMarkdown, .stMarkdown p {{
                font-family: var(--font-body) !important;
                font-size: var(--fs-body) !important;
                line-height: 1.55 !important;
                color: var(--text) !important;
                overflow-wrap: anywhere !important;
            }}

            .stApp small, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{
                font-family: var(--font-body) !important;
                font-size: var(--fs-caption) !important;
                line-height: 1.45 !important;
                color: var(--muted) !important;
            }}

            .block-container {{
                max-width: 1480px !important;
                padding: 1.4rem 2.2rem 3.2rem 2.2rem !important;
            }}

            header[data-testid="stHeader"] {{
                background: var(--bg) !important;
                border-bottom: 1px solid var(--border) !important;
                height: 2.75rem !important;
            }}

            /* Deep Burgundy Sidebar with crisp Ivory labels */
            [data-testid="stSidebar"] {{
                background-color: var(--sidebar-bg) !important;
                border-right: 1px solid var(--sidebar-border) !important;
                min-width: 250px !important;
                max-width: 275px !important;
            }}
            [data-testid="stSidebar"] > div:first-child {{
                padding: 1.25rem 1rem 1.5rem 1rem !important;
            }}
            [data-testid="stSidebar"] p,
            [data-testid="stSidebar"] label,
            [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
                color: var(--sidebar-muted) !important;
                font-size: var(--fs-caption) !important;
            }}
            .ws-brand {{
                font-family: var(--font-heading);
                font-size: var(--fs-brand);
                font-weight: 800;
                letter-spacing: -0.02em;
                color: #FAF7F2 !important;
                line-height: 1.18;
                margin: 0 0 0.2rem 0;
            }}
            .ws-brand-sub {{
                font-family: var(--font-body);
                font-size: var(--fs-caption);
                color: var(--sidebar-muted) !important;
                margin: 0 0 1.2rem 0;
                padding-bottom: 0.9rem;
                border-bottom: 1px solid rgba(250, 247, 242, 0.16);
            }}

            [data-testid="stSidebar"] .stButton > button {{
                width: 100% !important;
                justify-content: flex-start !important;
                text-align: left !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-nav) !important;
                font-weight: 500 !important;
                min-height: var(--ctrl-h) !important;
                padding: 0.55rem 0.95rem !important;
                border-radius: 8px !important;
                margin-bottom: 0.18rem !important;
                border: 1px solid transparent !important;
                background-color: transparent !important;
                color: #FAF7F2 !important;
                box-shadow: none !important;
            }}
            [data-testid="stSidebar"] .stButton > button p {{
                font-size: var(--fs-nav) !important;
                color: #FAF7F2 !important;
                margin: 0 !important;
            }}
            [data-testid="stSidebar"] .stButton > button:hover {{
                background-color: var(--sidebar-hover) !important;
                border-color: rgba(250, 247, 242, 0.22) !important;
            }}
            [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
                background-color: var(--sidebar-active) !important;
                border: 1px solid rgba(250, 247, 242, 0.35) !important;
                color: #FFFFFF !important;
                font-weight: 700 !important;
            }}
            [data-testid="stSidebar"] .stButton > button[kind="primary"] p {{
                color: #FFFFFF !important;
                font-weight: 700 !important;
            }}
            [data-testid="stSidebar"] hr {{
                border-color: rgba(250, 247, 242, 0.16) !important;
            }}

            /* Headings */
            .ws-h1 {{
                font-family: var(--font-heading);
                font-size: var(--fs-h1);
                font-weight: 800;
                letter-spacing: -0.025em;
                color: var(--text);
                line-height: 1.18;
                margin: 0 0 0.3rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-lead {{
                font-family: var(--font-body);
                font-size: var(--fs-body);
                color: var(--muted);
                margin: 0 0 1.2rem 0;
                max-width: 920px;
            }}
            h2, .stMarkdown h2 {{
                font-family: var(--font-heading) !important;
                font-size: var(--fs-h2) !important;
                font-weight: 700 !important;
                color: var(--text) !important;
                margin: 1.1rem 0 0.5rem 0 !important;
            }}
            h3, .stMarkdown h3 {{
                font-family: var(--font-heading) !important;
                font-size: var(--fs-h3) !important;
                font-weight: 700 !important;
                color: var(--text) !important;
                margin: 0.8rem 0 0.4rem 0 !important;
            }}

            .stApp a {{
                color: var(--accent) !important;
                text-decoration: underline !important;
                text-underline-offset: 2px !important;
            }}

            /* Main buttons */
            .stButton > button[kind="primary"],
            [data-testid="baseButton-primary"] {{
                background-color: var(--accent) !important;
                color: var(--accent-fg) !important;
                border: 1px solid var(--accent) !important;
                border-radius: 8px !important;
                min-height: var(--ctrl-h) !important;
                padding: 0.55rem 1.25rem !important;
                font-size: var(--fs-btn) !important;
                font-weight: 600 !important;
            }}
            .stButton > button[kind="primary"] p,
            [data-testid="baseButton-primary"] p {{
                color: var(--accent-fg) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 600 !important;
                margin: 0 !important;
            }}
            .stButton > button[kind="primary"]:hover,
            [data-testid="baseButton-primary"]:hover {{
                background-color: var(--accent-hover) !important;
                border-color: var(--accent-hover) !important;
            }}

            .stButton > button[kind="secondary"],
            [data-testid="baseButton-secondary"],
            .stDownloadButton > button {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border: 1px solid var(--border) !important;
                border-radius: 8px !important;
                min-height: var(--ctrl-h) !important;
                padding: 0.5rem 1.1rem !important;
                font-size: var(--fs-btn) !important;
                font-weight: 500 !important;
            }}
            .stButton > button[kind="secondary"] p,
            [data-testid="baseButton-secondary"] p,
            .stDownloadButton > button p {{
                color: var(--text) !important;
                font-size: var(--fs-btn) !important;
                font-weight: 500 !important;
                margin: 0 !important;
            }}
            .stButton > button[kind="secondary"]:hover,
            .stDownloadButton > button:hover {{
                background-color: var(--elevated) !important;
                border-color: var(--accent) !important;
            }}
            .stButton > button:disabled,
            .stButton > button:disabled p {{
                opacity: 0.55 !important;
                cursor: not-allowed !important;
            }}

            /* Inputs & Selects */
            .stTextInput input,
            .stTextArea textarea,
            .stNumberInput input {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border: 1px solid var(--border) !important;
                border-radius: 8px !important;
                font-family: var(--font-body) !important;
                font-size: var(--fs-input) !important;
                min-height: var(--ctrl-h) !important;
            }}
            .stSelectbox [data-baseweb="select"] > div,
            .stMultiSelect [data-baseweb="select"] > div {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border: 1px solid var(--border) !important;
                border-radius: 8px !important;
                font-size: var(--fs-input) !important;
                min-height: var(--ctrl-h) !important;
            }}
            .stMultiSelect [data-baseweb="tag"] {{
                background-color: var(--accent) !important;
                color: #FFFFFF !important;
                border-radius: 6px !important;
                font-size: 14px !important;
                font-weight: 600 !important;
            }}
            .stMultiSelect [data-baseweb="tag"] span,
            .stMultiSelect [data-baseweb="tag"] svg {{
                color: #FFFFFF !important;
                fill: #FFFFFF !important;
            }}
            [data-baseweb="popover"] ul,
            [data-baseweb="menu"] {{
                background-color: var(--surface) !important;
                color: var(--text) !important;
                border: 1px solid var(--border) !important;
            }}
            [data-baseweb="menu"] li {{
                font-size: var(--fs-input) !important;
                color: var(--text) !important;
            }}

            /* Accessible focus */
            .stButton > button:focus-visible,
            .stDownloadButton > button:focus-visible,
            .stTextInput input:focus-visible,
            .stTextArea textarea:focus-visible,
            [data-baseweb="select"] > div:focus-within {{
                outline: 2px solid {p['focus']} !important;
                outline-offset: 2px !important;
            }}

            /* Progress bar uses authentic burgundy */
            .stProgress > div > div > div > div {{
                background-color: var(--accent) !important;
            }}

            /* Tables, Expanders, Metrics */
            [data-testid="stDataFrame"],
            [data-testid="stDataFrame"] * {{
                font-size: var(--fs-table) !important;
            }}
            [data-testid="stDataFrame"] {{
                border: 1px solid var(--border) !important;
                border-radius: 8px !important;
            }}
            .ws-usecase-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 10px;
                padding: 0.9rem 1.05rem;
                height: 100%;
                overflow-wrap: anywhere;
            }}
            .ws-usecase-label {{
                font-size: var(--fs-caption);
                font-weight: 600;
                color: var(--muted);
                margin-bottom: 0.25rem;
            }}
            .ws-usecase-value {{
                font-family: var(--font-heading);
                font-size: var(--fs-h3);
                font-weight: 700;
                color: var(--text);
                line-height: 1.25;
                overflow-wrap: anywhere;
            }}
            [data-testid="stExpander"] {{
                background-color: var(--surface) !important;
                border: 1px solid var(--border) !important;
                border-radius: 8px !important;
            }}
            [data-testid="stExpander"] summary,
            [data-testid="stExpander"] summary p {{
                font-size: var(--fs-nav) !important;
                font-weight: 600 !important;
                color: var(--text) !important;
            }}
            [data-testid="stMetric"] {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 10px;
                padding: 0.9rem 1.05rem;
            }}
            [data-testid="stMetricLabel"] p {{
                font-size: var(--fs-caption) !important;
                color: var(--muted) !important;
                font-weight: 500 !important;
            }}
            [data-testid="stMetricValue"] {{
                font-family: var(--font-heading) !important;
                font-size: var(--fs-metric) !important;
                font-weight: 800 !important;
                color: var(--text) !important;
            }}
            [data-testid="stAlert"] {{
                background-color: var(--elevated) !important;
                color: var(--text) !important;
                border: 1px solid var(--border) !important;
                border-radius: 8px !important;
                font-size: var(--fs-body) !important;
            }}
            [data-testid="stFileUploader"] section {{
                background-color: var(--surface) !important;
                border: 1.5px dashed var(--border) !important;
                border-radius: 10px !important;
            }}

            /* Prominent Deep Burgundy Best-Model Recommendation Hero Panel */
            .ws-rec-hero {{
                background-color: #4C0B20;
                color: #FAF7F2;
                border: 1px solid #651329;
                border-radius: 12px;
                padding: 1.35rem 1.5rem;
                margin: 0.8rem 0 1rem 0;
            }}
            .ws-rec-eyebrow {{
                font-size: 14px;
                font-weight: 700;
                letter-spacing: 0.06em;
                text-transform: uppercase;
                color: #DFC9CE;
            }}
            .ws-rec-title {{
                font-family: var(--font-heading);
                font-size: var(--fs-rec);
                font-weight: 800;
                color: #FFFFFF;
                line-height: 1.18;
                margin: 0.25rem 0 0.45rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-rec-body {{
                font-size: var(--fs-body);
                color: #FAF7F2;
                line-height: 1.55;
            }}
            .ws-rec-meta {{
                display: flex;
                gap: 1.6rem;
                flex-wrap: wrap;
                margin-top: 0.85rem;
                padding-top: 0.75rem;
                border-top: 1px solid rgba(250, 247, 242, 0.2);
                font-size: 15px;
                color: #FAF7F2;
            }}

            /* Workspace panels & status chips */
            .ws-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 10px;
                padding: 1.1rem 1.25rem;
                margin-bottom: 0.75rem;
            }}
            .ws-model-card {{
                background-color: var(--surface);
                border: 1px solid var(--border);
                border-radius: 10px;
                padding: 0.9rem 1rem;
                margin-bottom: 0.35rem;
            }}
            .ws-model-card-selected {{
                border: 2px solid var(--accent);
                background-color: var(--surface);
            }}
            .ws-verified-box {{
                background-color: var(--surface);
                border: 1.5px solid var(--accent);
                border-left: 5px solid var(--accent);
                border-radius: 10px;
                padding: 1rem 1.25rem;
                margin: 0.75rem 0;
            }}
            .ws-answer-big {{
                font-family: var(--font-heading);
                font-size: var(--fs-answer);
                font-weight: 800;
                color: var(--accent-deep);
                line-height: 1.15;
                margin: 0.2rem 0 0.3rem 0;
                overflow-wrap: anywhere;
            }}
            .ws-explain {{
                background-color: var(--elevated);
                border-left: 3px solid var(--accent);
                border-radius: 4px;
                padding: 0.75rem 1rem;
                margin: 0.65rem 0;
                font-size: var(--fs-nav);
                color: var(--text);
                overflow-wrap: anywhere;
            }}
            .ws-warn-box {{
                background-color: var(--warn-bg);
                border: 1px solid var(--warn-border);
                color: var(--warn-text);
                border-radius: 8px;
                padding: 0.8rem 1rem;
                margin: 0.65rem 0;
                font-size: 16px;
                line-height: 1.5;
            }}
            .ws-ok-box {{
                background-color: var(--ok-bg);
                border: 1px solid var(--ok-border);
                color: var(--ok-text);
                border-radius: 8px;
                padding: 0.75rem 1rem;
                margin: 0.6rem 0;
                font-size: 16px;
            }}
            .ws-err-box {{
                background-color: var(--err-bg);
                border: 1px solid var(--err-border);
                color: var(--err-text);
                border-radius: 8px;
                padding: 0.75rem 1rem;
                margin: 0.6rem 0;
                font-size: 16px;
            }}
            .ws-status {{
                display: inline-block;
                padding: 0.16rem 0.58rem;
                border-radius: 6px;
                font-size: var(--fs-caption);
                font-weight: 600;
                white-space: nowrap;
            }}
            .ws-status-ok {{ background-color: var(--ok-bg); color: var(--ok-text); border: 1px solid var(--ok-border); }}
            .ws-status-warn {{ background-color: var(--warn-bg); color: var(--warn-text); border: 1px solid var(--warn-border); }}
            .ws-status-err {{ background-color: var(--err-bg); color: var(--err-text); border: 1px solid var(--err-border); }}
            .ws-status-neutral {{ background-color: var(--elevated); color: var(--muted); border: 1px solid var(--border); }}
            .ws-divider {{ border: 0; border-top: 1px solid var(--border); margin: 1.1rem 0; }}
            .ws-sidebar-hr {{ border: 0; border-top: 1px solid rgba(250, 247, 242, 0.18); margin: 0.9rem 0; }}

            @media (max-width: 768px) {{
                .block-container {{ padding: 0.85rem 0.9rem 2rem 0.9rem !important; }}
                .ws-h1 {{ font-size: 28px; }}
                .ws-rec-title {{ font-size: 26px; }}
                .ws-answer-big {{ font-size: 28px; }}
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_title(title: str, subtitle: str = "") -> None:
    sub = f'<p class="ws-lead">{html.escape(subtitle)}</p>' if subtitle else ""
    st.markdown(f'<h1 class="ws-h1">{html.escape(title)}</h1>{sub}', unsafe_allow_html=True)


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
