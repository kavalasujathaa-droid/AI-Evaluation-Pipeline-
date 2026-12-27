"""Regression tests for startup lazy-loading, WOFF2 fonts, DB init cache, and cloud Ollama guard."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from config import AppSettings, BASE_DIR
from database.schema import _INITIALIZED_DB_KEYS, clear_init_cache, init_database
from ui.pages import _get_ollama_discovery
from ui.theme import _build_theme_css

EXPECTED_WOFF2 = (
    "IBMPlexMono-Regular.woff2",
    "IBMPlexMono-Medium.woff2",
    "IBMPlexMono-SemiBold.woff2",
    "IBMPlexMono-Bold.woff2",
    "InterVariable.woff2",
    "InterVariable-Italic.woff2",
    "SourceSerif4.woff2",
    "SourceSerif4-Italic.woff2",
)


def test_heavy_libraries_are_not_imported_eagerly() -> None:
    # Note: Streamlit 1.69 itself pulls in `plotly` internally, so verify our own
    # non-UI modules stay completely free of pandas/plotly/sklearn/rapidfuzz/docx/genai,
    # and ui.pages/ui.charts never import pandas/sklearn/rapidfuzz/docx/genai eagerly.
    code_core = (
        "import sys; "
        "import config, database.repository, datasets.manager, evaluation.scorers; "
        "bad = [m for m in ('pandas','plotly','sklearn','rapidfuzz','docx','google.genai') if m in sys.modules]; "
        "print(','.join(bad))"
    )
    out_core = subprocess.check_output([sys.executable, "-c", code_core], cwd=str(BASE_DIR), text=True).strip()
    assert out_core == "", f"Core modules unexpectedly imported heavy libs at startup: {out_core}"

    code_ui = (
        "import sys; "
        "import evaluation.recommendation, ui.charts, ui.pages; "
        "bad = [m for m in ('pandas','sklearn','rapidfuzz','docx','google.genai') if m in sys.modules]; "
        "print(','.join(bad))"
    )
    out_ui = subprocess.check_output([sys.executable, "-c", code_ui], cwd=str(BASE_DIR), text=True).strip()
    assert out_ui == "", f"UI modules unexpectedly imported heavy libs at startup: {out_ui}"

    import ast

    for rel in ("ui/charts.py", "ui/pages.py", "evaluation/scorers.py", "datasets/manager.py", "evaluation/recommendation.py"):
        tree = ast.parse((BASE_DIR / rel).read_text(encoding="utf-8"))
        top_imports = {
            (n.module or "") if isinstance(n, ast.ImportFrom) else a.name
            for n in tree.body
            if isinstance(n, (ast.Import, ast.ImportFrom))
            for a in (n.names if isinstance(n, ast.Import) else [None])
        }
        for forbidden in ("pandas", "plotly", "plotly.graph_objects", "sklearn", "rapidfuzz", "docx", "google.genai"):
            assert not any(t == forbidden or t.startswith(forbidden + ".") for t in top_imports), (
                f"{rel} eagerly imports {forbidden} at module top level"
            )


def test_woff2_fonts_bundled_and_referenced_with_licenses() -> None:
    fdir = BASE_DIR / "static" / "fonts"
    for fname in EXPECTED_WOFF2:
        p = fdir / fname
        assert p.exists() and p.stat().st_size > 10_000, f"Missing or empty WOFF2 font: {fname}"
    for lic in ("IBM_PLEX_MONO_OFL.txt", "INTER_OFL_LICENSE.txt", "SOURCE_SERIF_4_OFL.txt"):
        assert (fdir / lic).exists(), f"Missing license file: {lic}"
    theme_src = (BASE_DIR / "ui" / "theme.py").read_text(encoding="utf-8")
    assert ".ttf" not in theme_src
    assert 'format("woff2")' in theme_src


def test_theme_css_cache_returns_identical_stylesheet() -> None:
    css1 = _build_theme_css("light", 17)
    css2 = _build_theme_css("light", 17)
    assert css1 is css2 or css1 == css2
    assert "SourceSerif4.woff2" in css1


def test_init_database_skips_redundant_reinit_and_clears_cache(tmp_path: Path) -> None:
    db_path = tmp_path / "perf.db"
    clear_init_cache(db_path)
    init_database(db_path)
    resolved = str(db_path.resolve())
    assert resolved in _INITIALIZED_DB_KEYS
    with patch("database.schema.connect") as mock_connect:
        init_database(db_path)
        mock_connect.assert_not_called()
    clear_init_cache(db_path)
    assert resolved not in _INITIALIZED_DB_KEYS


def test_ollama_discovery_skipped_in_cloud_mode_and_render_loopback(monkeypatch: pytest.MonkeyPatch) -> None:
    settings_cloud = AppSettings(
        default_provider="gemini",
        ollama_base_url="http://127.0.0.1:11434",
        request_timeout_seconds=30.0,
        max_retries=1,
        sequential_delay_seconds=1.0,
        database_path=BASE_DIR / "data" / "ai_eval.db",
        force_mock_mode=False,
        cloud_mode=True,
    )
    with patch("ui.pages.discover_ollama_models") as mock_disc:
        res = _get_ollama_discovery(settings_cloud)
        mock_disc.assert_not_called()
        assert res.connected is False

    monkeypatch.setenv("RENDER", "true")
    settings_render = AppSettings(
        default_provider="gemini",
        ollama_base_url="http://127.0.0.1:11434",
        request_timeout_seconds=30.0,
        max_retries=1,
        sequential_delay_seconds=1.0,
        database_path=BASE_DIR / "data" / "ai_eval.db",
        force_mock_mode=False,
        cloud_mode=False,
    )
    with patch("ui.pages.discover_ollama_models") as mock_disc:
        res2 = _get_ollama_discovery(settings_render)
        mock_disc.assert_not_called()
        assert res2.connected is False
