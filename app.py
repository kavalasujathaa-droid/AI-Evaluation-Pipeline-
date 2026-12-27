"""AI Evaluation Pipeline: Multi-Model Evaluation & Independent Answer Verification Workspace."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from config import APP_NAME, BASE_DIR, ensure_directories, load_settings
from database.repository import EvalRepository
from ui.theme import DEFAULT_FONT_SIZE_PX, inject_theme, load_ui_preferences, save_ui_preferences

NAV_SECTIONS = [
    "Evaluate",
    "Results",
    "Compare",
    "Datasets",
    "Models",
    "Settings",
]

ICON_PATH = BASE_DIR / "assets" / "icon.svg"


@st.cache_resource(show_spinner=False)
def _get_repo(db_path: str) -> EvalRepository:
    ensure_directories()
    repo = EvalRepository(db_path=load_settings().database_path if not db_path else Path(db_path))
    repo.seed_defaults()
    repo.recover_interrupted_runs(stale_after_seconds=120)
    return repo


def main() -> None:
    settings = load_settings()
    st.set_page_config(
        page_title=APP_NAME,
        page_icon=str(ICON_PATH) if ICON_PATH.exists() else None,
        layout="wide",
        initial_sidebar_state="expanded",
    )

    if "ui_theme" not in st.session_state or "ui_font_size_px" not in st.session_state:
        prefs = load_ui_preferences()
        st.session_state.setdefault("ui_theme", prefs["theme"])
        st.session_state.setdefault("ui_font_size_px", prefs["font_size_px"])
    if "active_section" not in st.session_state:
        st.session_state["active_section"] = "Evaluate"

    pending_nav = st.session_state.pop("nav_target", None)
    if pending_nav in NAV_SECTIONS:
        st.session_state["active_section"] = pending_nav

    theme_name = st.session_state["ui_theme"]
    font_size_px = int(st.session_state.get("ui_font_size_px", DEFAULT_FONT_SIZE_PX))
    inject_theme(theme_name, font_size_px)

    repo = _get_repo(str(settings.database_path))

    with st.sidebar:
        st.markdown(f'<div class="ws-brand">{APP_NAME}</div>', unsafe_allow_html=True)
        st.markdown('<div class="ws-brand-sub">Multi-model testing &amp; verification</div>', unsafe_allow_html=True)

        current_section = st.session_state["active_section"]
        for sec in NAV_SECTIONS:
            is_active = (sec == current_section)
            if st.button(
                sec,
                key=f"nav_btn_{sec.lower()}",
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                if not is_active:
                    st.session_state["active_section"] = sec
                    st.rerun()

        st.markdown('<hr class="ws-sidebar-hr">', unsafe_allow_html=True)
        st.caption("Appearance")
        t1, t2 = st.columns(2)
        if t1.button(
            "Light",
            key="theme_btn_light",
            type="primary" if theme_name == "light" else "secondary",
            width="stretch",
        ):
            if theme_name != "light":
                st.session_state["ui_theme"] = "light"
                save_ui_preferences(theme="light", font_size_px=font_size_px)
                st.rerun()
        if t2.button(
            "Dark",
            key="theme_btn_dark",
            type="primary" if theme_name == "dark" else "secondary",
            width="stretch",
        ):
            if theme_name != "dark":
                st.session_state["ui_theme"] = "dark"
                save_ui_preferences(theme="dark", font_size_px=font_size_px)
                st.rerun()

        st.caption(f"Text size: {font_size_px}px (change in Settings)")
        st.markdown('<hr class="ws-sidebar-hr">', unsafe_allow_html=True)
        st.caption("Cloud: Gemini free tier")
        st.caption("Local: Ollama (dynamic)")
        st.caption("Design: NOIRÉ adaptation")

    # Import and render only the currently selected page
    active = st.session_state["active_section"]
    if active == "Evaluate":
        from ui.pages import render_evaluate

        render_evaluate(repo, settings, theme_name)
    elif active == "Results":
        from ui.pages import render_results

        render_results(repo, settings, theme_name)
    elif active == "Compare":
        from ui.pages import render_compare

        render_compare(repo, theme_name)
    elif active == "Datasets":
        from ui.pages import render_datasets

        render_datasets(repo)
    elif active == "Models":
        from ui.pages import render_models

        render_models(repo, settings)
    elif active == "Settings":
        from ui.pages import render_settings

        render_settings(repo, settings)


if __name__ == "__main__":
    main()
