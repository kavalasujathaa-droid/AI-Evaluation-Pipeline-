"""UI, Burgundy & Ivory dual-theme, 6-section sidebar, and zero-mock smoke tests."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from config import BASE_DIR
from database.repository import EvalRepository
from providers.ollama_provider import OllamaDiscoveryResult, OllamaModelInfo

SECTIONS = ["Evaluate", "Results", "Compare", "Datasets", "Models", "Settings"]

FORBIDDEN_HEX = (
    "#3b82f6",
    "#22d3ee",
    "#8b5cf6",
    "#6366f1",
    "#a855f7",
    "#14b8a6",
    "#60a5fa",
    "#a78bfa",
)


def _fake_discovery() -> OllamaDiscoveryResult:
    return OllamaDiscoveryResult(
        connected=True,
        base_url="http://127.0.0.1:11434",
        models=[
            OllamaModelInfo(
                model_id="qwen2.5-coder:7b",
                size_bytes=4683087561,
                parameter_size="7.6B",
                quantization="Q4_K_M",
                capabilities=("completion", "tools"),
                is_embedding_only=False,
                is_loaded=False,
            )
        ],
        loaded_model_ids=[],
        latency_ms=12.0,
    )


def test_default_page_is_evaluate_and_all_6_sections_render() -> None:
    with (
        patch("ui.theme.load_ui_preferences", return_value={"theme": "light", "font_size_px": 17}),
        patch("ui.pages.discover_ollama_models", return_value=_fake_discovery()),
    ):
        at = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=25)
        at.run()
        assert not at.exception, f"Initial Evaluate load failed: {at.exception}"
        assert at.session_state["active_section"] == "Evaluate"
        assert at.session_state["ui_theme"] == "light"

        for sec in SECTIONS:
            at.sidebar.button(key=f"nav_btn_{sec.lower()}").click()
            at.run()
            assert not at.exception, f"Section '{sec}' raised exception: {at.exception}"
            assert at.session_state["active_section"] == sec


def test_theme_switcher_toggles_light_and_dark() -> None:
    with patch("ui.pages.discover_ollama_models", return_value=_fake_discovery()):
        at = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=25)
        at.run()
        at.sidebar.button(key="theme_btn_dark").click()
        at.run()
        assert not at.exception
        assert at.session_state["ui_theme"] == "dark"


def test_quick_eval_verifies_math_without_expected_and_flags_mismatch() -> None:
    with patch("ui.pages.discover_ollama_models", return_value=_fake_discovery()):
        at = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=25)
        at.run()
        at.text_area(key="qe_question").set_value("23 + 65")
        at.run()
        assert not at.exception
        captions = " ".join(c.value for c in at.caption)
        assert "88" in captions

        # Now supply conflicting reference -> Reference Answer Mismatch banner
        at.text_area(key="qe_expected").set_value("90")
        at.run()
        md_all = " ".join(m.value for m in at.markdown)
        assert "Reference Answer Mismatch" in md_all


def test_no_mock_models_in_user_selector_and_dynamic_ollama_only() -> None:
    with patch("ui.pages.discover_ollama_models", return_value=_fake_discovery()):
        at = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=25)
        at.run()
        assert not at.exception
        cb_labels = " ".join(c.label for c in at.checkbox).lower()
        assert "mock" not in cb_labels
        assert "llama3.2" not in cb_labels
        assert "qwen2.5-coder:7b" in cb_labels
        assert "gemini-3.5-flash-lite" in cb_labels


def test_results_sections_a_to_g_render_with_real_data() -> None:
    with patch("ui.pages.discover_ollama_models", return_value=_fake_discovery()):
        at = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=25)
        at.run()
        at.sidebar.button(key="nav_btn_results").click()
        at.run()
        assert not at.exception
        md_all = " ".join(m.value for m in at.markdown)
        for section_title in (
            "Evaluation Summary",
            "Best Model Recommendation",
            "Recommendations by Use Case",
            "Simple Model Comparison",
            "Graphical Performance Analysis",
            "Question-Level Answer Analysis",
            "Final Evaluation Conclusion",
        ):
            assert section_title in md_all, f"Missing Results section: {section_title}"


def test_datasets_page_preserves_36_questions_and_has_docx_upload() -> None:
    with patch("ui.pages.discover_ollama_models", return_value=_fake_discovery()):
        at = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=25)
        at.run()
        at.sidebar.button(key="nav_btn_datasets").click()
        at.run()
        assert not at.exception
        assert len(at.file_uploader) >= 1
        pick = at.selectbox(key="ds_list_pick")
        default_opt = next((opt for opt in pick.options if "(36 questions)" in opt), None)
        assert default_opt is not None, f"36Q default dataset missing from {pick.options}"
        pick.select(default_opt).run()
        assert not at.exception
        assert any(len(df.value) == 36 for df in at.dataframe)


def test_no_forbidden_colors_or_em_dashes_in_ui() -> None:
    ui_files = [
        BASE_DIR / ".streamlit" / "config.toml",
        BASE_DIR / "app.py",
        BASE_DIR / "ui" / "theme.py",
        BASE_DIR / "ui" / "charts.py",
        BASE_DIR / "ui" / "pages.py",
        BASE_DIR / "evaluation" / "explanations.py",
    ]
    for path in ui_files:
        text = path.read_text(encoding="utf-8")
        lowered = text.lower()
        for bad in FORBIDDEN_HEX:
            assert bad not in lowered, f"Forbidden accent color '{bad}' found in {path.name}"
        if path.suffix == ".py":
            assert "\u2014" not in text, f"Em dash found in {path.name}"


def test_typography_font_size_controls_and_persistence(tmp_path: Path) -> None:
    from ui.theme import compute_font_scale, load_ui_preferences, save_ui_preferences

    prefs_file = tmp_path / "ui_prefs.json"
    save_ui_preferences(theme="dark", font_size_px=20, prefs_path=prefs_file)
    loaded = load_ui_preferences(prefs_file)
    assert loaded == {"theme": "dark", "font_size_px": 20}

    s14, s17, s20, s23 = (compute_font_scale(px) for px in (14, 17, 20, 23))
    assert s14["h1"] < s17["h1"] < s20["h1"] < s23["h1"]
    assert s14["body"] == 14 and s17["body"] == 17 and s20["body"] == 20 and s23["body"] == 23
    assert s23["chart_title"] > s17["chart_title"] > s14["chart_title"]

    with patch("ui.pages.discover_ollama_models", return_value=_fake_discovery()), \
         patch("ui.pages.save_ui_preferences") as mock_save:
        at = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=25)
        at.run()
        at.sidebar.button(key="nav_btn_settings").click()
        at.run()
        assert not at.exception
        at.button(key="fs_preset_23").click()
        at.run()
        assert at.session_state["ui_font_size_px"] == 23
        at.button(key="fs_dec").click()
        at.run()
        assert at.session_state["ui_font_size_px"] == 20
        at.button(key="fs_inc").click()
        at.run()
        assert at.session_state["ui_font_size_px"] == 23
        at.button(key="fs_reset").click()
        at.run()
        assert at.session_state["ui_font_size_px"] == 17
        assert mock_save.call_count >= 4


def test_cross_format_colab_duplicate_detection(tmp_path: Path) -> None:
    repo = EvalRepository(tmp_path / "dedup.db")
    payload_a = {
        "run_name": "Colab Run A",
        "dataset_name": "Set A",
        "is_mock": True,
        "responses": [
            {
                "provider": "mock",
                "model_id": "mock-alpha-v1",
                "question_id": "GK-001",
                "category": "General knowledge",
                "prompt": "Capital?",
                "expected_answer": "Tokyo",
                "response_text": "Tokyo",
                "latency_ms": 120.0,
                "final_score": 1.0,
                "evaluation_method": "exact_match",
                "success": True,
                "is_mock": True,
            }
        ],
    }
    payload_b = {
        "run_name": "Colab Imported Run",
        "dataset_name": "Colab Imported Dataset",
        "is_mock": True,
        "responses": [
            {
                "provider": "mock",
                "model_id": "mock-alpha-v1",
                "question_id": "GK-001",
                "category": "General knowledge",
                "prompt": "Capital?",
                "expected_answer": "Tokyo",
                "response_text": "Tokyo",
                "latency_ms": "120.00",
                "final_score": "1",
                "evaluation_method": "exact_match",
                "success": "True",
                "is_mock": "True",
            }
        ],
    }
    repo.import_colab_run(payload_a)
    with pytest.raises(ValueError, match="Duplicate Colab export"):
        repo.import_colab_run(payload_b)
