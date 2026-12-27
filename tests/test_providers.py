"""Unit tests for providers, error classification, quota halt, and secret redaction."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import requests

from providers.base import (
    BaseProvider,
    ConnectionTestResult,
    ErrorType,
    ProviderResponse,
    classify_exception,
)
from providers.factory import create_provider
from providers.gemini_provider import GeminiProvider
from providers.mock_provider import MockProvider
from providers.ollama_provider import OllamaProvider


def test_mock_provider_deterministic_and_labeled() -> None:
    p = MockProvider("mock-alpha-v1")
    r1 = p.generate("Capital?", metadata={"question_id": "GK-1", "expected_answer": "Tokyo", "evaluation_method": "exact_match"})
    r2 = p.generate("Capital?", metadata={"question_id": "GK-1", "expected_answer": "Tokyo", "evaluation_method": "exact_match"})
    assert r1.success is True
    assert r1.is_mock is True
    assert r1.text == r2.text
    assert r1.raw_metadata["demo_only"] is True
    conn = p.test_connection()
    assert conn.ok is True and conn.is_mock is True


def test_gemini_missing_key_returns_structured_error() -> None:
    p = GeminiProvider(model_id="gemini-3.8-flash", api_key=None)
    res = p.generate("Hello")
    assert res.success is False
    assert res.error_type == ErrorType.MISSING_KEY
    assert res.should_halt_provider is True


def test_gemini_invalid_api_key_stops_without_retry() -> None:
    p = GeminiProvider(model_id="gemini-3.8-flash", api_key="fake-test-key", max_retries=2)
    fake_client = MagicMock()
    fake_client.models.generate_content.side_effect = RuntimeError("401 API key not valid: key=AIzaSECRET123")
    with patch.object(p, "_build_client", return_value=fake_client):
        res = p.generate("Hello")
    assert res.success is False
    assert res.error_type == ErrorType.AUTH_ERROR
    assert res.attempts == 1
    assert res.should_halt_provider is True
    assert "AIzaSECRET123" not in (res.error_message or "")


def test_gemini_quota_exhausted_halts_immediately() -> None:
    p = GeminiProvider(model_id="gemini-3.8-flash", api_key="fake-gemini-key", max_retries=2)
    fake_client = MagicMock()
    fake_client.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED: Quota exceeded")
    with patch.object(p, "_build_client", return_value=fake_client):
        res = p.generate("Hello")
    assert res.success is False
    assert res.error_type == ErrorType.QUOTA_EXCEEDED
    assert res.quota_exhausted is True
    assert res.attempts == 1
    assert res.should_halt_provider is True


def test_gemini_timeout_retries_then_fails_cleanly() -> None:
    p = GeminiProvider(model_id="gemini-3.8-flash", api_key="fake-key", max_retries=2)
    fake_client = MagicMock()
    fake_client.models.generate_content.side_effect = TimeoutError("Request timed out")
    with patch.object(p, "_build_client", return_value=fake_client), patch("time.sleep"):
        res = p.generate("Hello")
    assert res.success is False
    assert res.error_type == ErrorType.TIMEOUT
    assert res.attempts == 3
    assert res.quota_exhausted is False


def test_ollama_disconnected_network_error() -> None:
    p = OllamaProvider(model_id="llama3.2:1b", base_url="http://127.0.0.1:11434", max_retries=0)
    with patch("providers.ollama_provider.requests.post", side_effect=requests.exceptions.ConnectionError("refused")):
        res = p.generate("Hi")
    assert res.success is False
    assert res.error_type == ErrorType.NETWORK_ERROR
    assert "optional" in (res.error_message or "").lower()


def test_ollama_model_unavailable_404() -> None:
    p = OllamaProvider(model_id="missing-model:latest", max_retries=0)
    mock_resp = MagicMock()
    mock_resp.status_code = 404
    with patch("providers.ollama_provider.requests.post", return_value=mock_resp):
        res = p.generate("Hi")
    assert res.success is False
    assert res.error_type == ErrorType.MODEL_UNAVAILABLE


def test_classify_exception_variants() -> None:
    assert classify_exception(RuntimeError("RESOURCE_EXHAUSTED quota exceeded")) == (ErrorType.QUOTA_EXCEEDED, True)
    assert classify_exception(RuntimeError("404 model not found")) == (ErrorType.MODEL_UNAVAILABLE, False)
    assert classify_exception(ConnectionError("Network unreachable")) == (ErrorType.NETWORK_ERROR, False)


def test_factory_force_mock_overrides_cloud_provider() -> None:
    adapter = create_provider("gemini", "gemini-3.8-flash", force_mock=True)
    assert adapter.is_mock is True
    assert adapter.provider_name == "mock"


def test_sanitize_error_redacts_secrets() -> None:
    raw = "Auth failed for sk-abcdef1234567890"
    cleaned = BaseProvider._sanitize_error(raw)
    assert "abcdef1234567890" not in cleaned
    assert "[REDACTED]" in cleaned
