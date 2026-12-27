"""Phase 08 acceptance regression tests."""

from __future__ import annotations

from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from config import BASE_DIR
from evaluation.recommendation import compute_model_recommendations
from providers.ollama_provider import OllamaDiscoveryResult
from ui.charts import (
    category_performance_chart,
    completion_rate_chart,
    compute_coverage_rows,
    historical_performance_chart,
    model_correctness_chart,
    normalize_status_label,
    verified_accuracy_chart,
)


def test_unified_status_separation_and_alias_normalization() -> None:
    assert normalize_status_label("Matches Provided Reference") == "Reference Match"
    assert normalize_status_label("Needs manual review") == "Pending Review"
    assert normalize_status_label("Passed") == "Verified Correct"

    df = pd.DataFrame([
        {"model_id": "m1", "provider": "gemini", "question_id": "Q1", "category": "Math", "ver_status": "Verified Correct", "success": 1, "latency_ms": 1000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q2", "category": "Math", "ver_status": "Verified Incorrect", "success": 1, "latency_ms": 1000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q3", "category": "GK", "ver_status": "Matches Provided Reference", "success": 1, "latency_ms": 1000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q4", "category": "Math", "ver_status": "Partial Match", "success": 1, "latency_ms": 1000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q5", "category": "Math", "ver_status": "Reference Mismatch", "success": 1, "latency_ms": 1000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q6", "category": "GK", "ver_status": "Unverified", "success": 1, "latency_ms": 1000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q7", "category": "GK", "ver_status": "Incomplete Generation", "success": 0, "latency_ms": 1000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q8", "category": "GK", "ver_status": "Request Failed", "success": 0, "latency_ms": 1000.0},
    ])
    cov = compute_coverage_rows(df)[0]
    assert cov["correct"] == 1
    assert cov["incorrect"] == 1
    assert cov["ref_match"] == 1
    assert cov["partial"] == 1
    assert cov["mismatch"] == 1
    assert cov["unverified"] == 1
    assert cov["incomplete"] == 1
    assert cov["failed"] == 1
    assert cov["verified"] == 2  # ONLY Verified Correct + Verified Incorrect!
    assert cov["coverage_pct"] == 25.0

    fig, _ = model_correctness_chart(df, "light")
    trace_names = {t.name for t in fig.data}
    assert {
        "Verified Correct",
        "Verified Incorrect",
        "Reference Match",
        "Partial Match",
        "Reference Mismatch",
        "Unverified",
        "Incomplete Generation",
        "Request Failed",
    }.issubset(trace_names)


def test_fair_common_question_ranking_and_score_distinction() -> None:
    # m1 verified on Q1, Q2, Q3 (Q3 easy win only m1 attempted); on common (Q1, Q2) both are 50% (1/2)
    df = pd.DataFrame([
        {"model_id": "m1", "provider": "gemini", "question_id": "Q1", "category": "Math", "ver_status": "Verified Correct", "success": 1, "latency_ms": 2000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q2", "category": "Math", "ver_status": "Verified Incorrect", "success": 1, "latency_ms": 2000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q3", "category": "Math", "ver_status": "Verified Correct", "success": 1, "latency_ms": 2000.0},
        {"model_id": "m2", "provider": "ollama", "question_id": "Q1", "category": "Math", "ver_status": "Verified Correct", "success": 1, "latency_ms": 2000.0},
        {"model_id": "m2", "provider": "ollama", "question_id": "Q2", "category": "Math", "ver_status": "Verified Incorrect", "success": 1, "latency_ms": 2000.0},
    ])
    rec = compute_model_recommendations(df, priority="Balanced")
    assert rec.common_verified_qids == ["Q1", "Q2"]
    assert "Tie:" in rec.highest_accuracy_label
    assert "50.0%" in rec.highest_accuracy_label
    assert "not overall model accuracy" in rec.summary_explanation.lower()


def test_all_percentage_chart_axes_capped_at_0_100() -> None:
    df = pd.DataFrame([
        {"model_id": "m1", "provider": "gemini", "question_id": "Q1", "category": "Math", "ver_status": "Verified Correct", "success": 1, "latency_ms": 1000.0},
        {"model_id": "m1", "provider": "gemini", "question_id": "Q2", "category": "GK", "ver_status": "Verified Correct", "success": 1, "latency_ms": 1000.0},
    ])
    f_acc, _ = verified_accuracy_chart(df, "light")
    assert list(f_acc.layout.xaxis.range) == [0, 100]
    f_comp, _ = completion_rate_chart(df, "light")
    assert list(f_comp.layout.xaxis.range) == [0, 100]
    f_cat, _ = category_performance_chart(df, "light")
    assert list(f_cat.layout.yaxis.range) == [0, 100]
    runs_df = pd.DataFrame([{"id": 1, "run_name": "R1", "avg_score": 0.8}, {"id": 2, "run_name": "R2", "avg_score": 0.9}])
    f_hist, _ = historical_performance_chart(runs_df, "light")
    assert list(f_hist.layout.yaxis.range) == [0, 100]


def test_cloud_deployment_without_local_ollama() -> None:
    offline = OllamaDiscoveryResult(connected=False, base_url="http://127.0.0.1:19999", models=[], error_message="Connection refused")
    with patch("ui.pages.discover_ollama_models", return_value=offline):
        at = AppTest.from_file(str(BASE_DIR / "app.py"), default_timeout=25)
        at.run()
        assert not at.exception
        for sec in ("Evaluate", "Results", "Compare", "Datasets", "Models", "Settings"):
            at.sidebar.button(key=f"nav_btn_{sec.lower()}").click()
            at.run()
            assert not at.exception, f"Cloud mode (Ollama offline) crashed on {sec}: {at.exception}"
