"""Tests for universal optional providers & deterministic Model Recommendation Engine."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pandas as pd

from config import PROVIDER_REGISTRY
from evaluation.recommendation import compute_model_recommendations
from providers.anthropic_provider import AnthropicProvider
from providers.base import ErrorType
from providers.factory import create_provider
from providers.openai_compat_provider import DeepSeekProvider, GroqProvider, OpenAIProvider


# --- Universal Optional Providers (HTTP only, zero extra SDKs) ---

def test_provider_registry_enforces_zero_budget_metadata() -> None:
    assert PROVIDER_REGISTRY["gemini"]["has_free_tier"] is True
    assert PROVIDER_REGISTRY["ollama"]["has_free_tier"] is True
    assert PROVIDER_REGISTRY["groq"]["has_free_tier"] is True
    assert PROVIDER_REGISTRY["openai"]["has_free_tier"] is False
    assert PROVIDER_REGISTRY["anthropic"]["has_free_tier"] is False
    assert PROVIDER_REGISTRY["deepseek"]["has_free_tier"] is False
    assert "separate" in PROVIDER_REGISTRY["openai"]["consumer_note"].lower()
    assert "separate" in PROVIDER_REGISTRY["anthropic"]["consumer_note"].lower()


def test_factory_creates_all_optional_providers() -> None:
    assert isinstance(create_provider("groq", "openai/gpt-oss-20b"), GroqProvider)
    assert isinstance(create_provider("openai", "gpt-test"), OpenAIProvider)
    assert isinstance(create_provider("anthropic", "claude-test"), AnthropicProvider)
    assert isinstance(create_provider("deepseek", "deepseek-test"), DeepSeekProvider)


def test_optional_providers_missing_invalid_and_quota() -> None:
    # Missing keys
    for cls in (GroqProvider, OpenAIProvider, DeepSeekProvider, AnthropicProvider):
        inst = cls(api_key=None)
        res = inst.test_connection()
        assert res.ok is False and res.error_type == ErrorType.MISSING_KEY

    # Invalid key (401)
    bad = MagicMock(status_code=401)
    with patch("providers.openai_compat_provider.requests.get", return_value=bad):
        r = GroqProvider(api_key="invalid_key_1234").test_connection()
    assert r.ok is False and r.error_type == ErrorType.AUTH_ERROR

    with patch("providers.anthropic_provider.requests.get", return_value=bad):
        ra = AnthropicProvider(api_key="invalid_key_1234").test_connection()
    assert ra.ok is False and ra.error_type == ErrorType.AUTH_ERROR

    # Rate limit / quota hit (429) halts provider immediately
    lim = MagicMock(status_code=429)
    with patch("providers.openai_compat_provider.requests.post", return_value=lim):
        g = GroqProvider(api_key="valid_test_1234").generate("hi")
    assert g.success is False and g.error_type == ErrorType.QUOTA_EXCEEDED and g.should_halt_provider is True

    # Healthy mocked discovery + completion
    ok_models = MagicMock(status_code=200)
    ok_models.raise_for_status = MagicMock()
    ok_models.json.return_value = {"data": [{"id": "openai/gpt-oss-20b"}]}
    with patch("providers.openai_compat_provider.requests.get", return_value=ok_models):
        conn = GroqProvider(api_key="valid_test_1234").test_connection()
    assert conn.ok is True and "openai/gpt-oss-20b" in conn.available_models


def test_secret_redaction_on_optional_adapters() -> None:
    p = OpenAIProvider(api_key="sk-secret1234567890")
    redacted = p._sanitize_error("failed with Bearer sk-secret1234567890")
    assert "sk-secret1234567890" not in redacted


# --- Intelligent Model Recommendation Engine ---

def test_recommendation_sufficient_data_and_priorities() -> None:
    # Model A: 100% accurate (4/4), slower (4000ms), 100% reliable
    # Model B: 50% accurate (2/4), fast (1000ms), 100% reliable
    # Model Local: 75% accurate (3/4), medium (2500ms), 100% reliable
    rows = []
    for i in range(4):
        rows.append({"model_id": "model-a", "provider": "gemini", "question_id": f"Q{i}", "category": "Math", "ver_status": "Verified Correct", "success": 1, "latency_ms": 4000.0})
        rows.append({"model_id": "model-b", "provider": "groq", "question_id": f"Q{i}", "category": "Math", "ver_status": "Verified Correct" if i < 2 else "Verified Incorrect", "success": 1, "latency_ms": 1000.0})
        rows.append({"model_id": "qwen-local", "provider": "ollama", "question_id": f"Q{i}", "category": "Math", "ver_status": "Verified Correct" if i < 3 else "Verified Incorrect", "success": 1, "latency_ms": 2500.0})
    df = pd.DataFrame(rows)

    rec_acc = compute_model_recommendations(df, priority="Accuracy first")
    assert rec_acc.has_reliable_winner is True
    assert rec_acc.winner_label.startswith("model-a")
    assert "model-b" in rec_acc.fastest_label

    rec_spd = compute_model_recommendations(df, priority="Speed first")
    assert rec_spd.has_reliable_winner is True
    assert rec_spd.winner_label.startswith("model-b")

    rec_loc = compute_model_recommendations(df, priority="Local and private")
    assert rec_loc.has_reliable_winner is True
    assert rec_loc.winner_label.startswith("qwen-local")
    assert rec_loc.best_local_label.startswith("qwen-local")


def test_recommendation_no_winner_when_insufficient_verification() -> None:
    df = pd.DataFrame([
        {"model_id": "gemini-3.5-flash-lite", "provider": "gemini", "question_id": "Q1", "category": "GK", "ver_status": "Unverified", "success": 1, "latency_ms": 1400.0},
        {"model_id": "qwen3:1.7b", "provider": "ollama", "question_id": "Q1", "category": "GK", "ver_status": "Unverified", "success": 1, "latency_ms": 9500.0},
    ])
    rec = compute_model_recommendations(df, priority="Balanced")
    assert rec.has_reliable_winner is False
    assert "no reliable winner" in rec.winner_label.lower()
    assert rec.highest_accuracy_label == "Insufficient verified data"


def test_recommendation_displays_ties_and_handles_failed_provider() -> None:
    df = pd.DataFrame([
        {"model_id": "m1", "provider": "gemini", "question_id": "Q1", "category": "Math", "ver_status": "Verified Correct", "success": 1, "latency_ms": 1500.0},
        {"model_id": "m2", "provider": "groq", "question_id": "Q1", "category": "Math", "ver_status": "Verified Correct", "success": 1, "latency_ms": 1500.0},
        {"model_id": "m3", "provider": "ollama", "question_id": "Q1", "category": "Math", "ver_status": "Request Failed", "success": 0, "latency_ms": None},
    ])
    rec = compute_model_recommendations(df, priority="Balanced")
    assert rec.has_reliable_winner is True
    assert rec.winner_label.startswith("Tie:")
    assert "m1" in rec.winner_label and "m2" in rec.winner_label
