"""Optional Anthropic Claude REST API adapter (`requests` only, zero extra SDK).

NOTE: Anthropic Claude API has NO permanent free tier (paid API only; separate
from consumer Claude web/Pro subscriptions). Locked under zero-budget mode.
"""

from __future__ import annotations

import time
from typing import Any

import requests

from providers.base import (
    BaseProvider,
    ConnectionTestResult,
    ErrorType,
    ProviderResponse,
    classify_exception,
)


class AnthropicProvider(BaseProvider):
    """Lightweight REST client for Anthropic's Messages API."""

    provider_name = "anthropic"
    is_mock = False
    base_url = "https://api.anthropic.com/v1"
    api_version = "2023-06-01"

    def __init__(
        self,
        model_id: str = "",
        api_key: str | None = None,
        timeout_seconds: float = 45.0,
        max_retries: int = 1,
    ) -> None:
        super().__init__(model_id=(model_id or "").strip(), timeout_seconds=timeout_seconds, max_retries=max_retries)
        self._api_key = (api_key or "").strip() or None

    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self._api_key or "",
            "anthropic-version": self.api_version,
            "Content-Type": "application/json",
        }

    def list_available_models(self) -> list[str]:
        if not self._api_key:
            return []
        try:
            resp = requests.get(f"{self.base_url}/models", headers=self._headers(), timeout=min(8.0, self.timeout_seconds))
            if resp.status_code != 200:
                return []
            return sorted({str(m.get("id") or "").strip() for m in (resp.json() or {}).get("data", []) if m.get("id")})
        except Exception:
            return []

    def test_connection(self) -> ConnectionTestResult:
        if not self._api_key:
            return ConnectionTestResult(
                ok=False,
                provider=self.provider_name,
                model_id=self.model_id,
                message="Not Connected: ANTHROPIC_API_KEY is missing.",
                error_type=ErrorType.MISSING_KEY,
            )
        start = time.perf_counter()
        try:
            resp = requests.get(f"{self.base_url}/models", headers=self._headers(), timeout=min(8.0, self.timeout_seconds))
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if resp.status_code in {401, 403}:
                return ConnectionTestResult(
                    ok=False,
                    provider=self.provider_name,
                    model_id=self.model_id,
                    message=f"Authentication failed ({resp.status_code}): check ANTHROPIC_API_KEY.",
                    latency_ms=round(elapsed_ms, 1),
                    error_type=ErrorType.AUTH_ERROR,
                )
            if resp.status_code == 429:
                return ConnectionTestResult(
                    ok=False,
                    provider=self.provider_name,
                    model_id=self.model_id,
                    message="Anthropic rate limit or quota reached (429).",
                    latency_ms=round(elapsed_ms, 1),
                    error_type=ErrorType.QUOTA_EXCEEDED,
                )
            resp.raise_for_status()
            models = sorted({str(m.get("id") or "").strip() for m in (resp.json() or {}).get("data", []) if m.get("id")})
            return ConnectionTestResult(
                ok=True,
                provider=self.provider_name,
                model_id=self.model_id,
                message=f"Connected to Anthropic ({len(models)} model(s) listed; paid API — locked under zero-budget mode).",
                latency_ms=round(elapsed_ms, 1),
                available_models=models,
            )
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            err_type, _ = classify_exception(exc)
            return ConnectionTestResult(
                ok=False,
                provider=self.provider_name,
                model_id=self.model_id,
                message=self._sanitize_error(f"Could not connect to Anthropic: {exc}"),
                latency_ms=round(elapsed_ms, 1),
                error_type=err_type,
            )

    def _single_call(self, prompt: str, temperature: float, max_tokens: int, system_prompt: str | None) -> ProviderResponse:
        if not self._api_key:
            return ProviderResponse(
                provider=self.provider_name,
                model_id=self.model_id,
                success=False,
                is_mock=False,
                error_type=ErrorType.MISSING_KEY,
                error_message="ANTHROPIC_API_KEY is missing.",
            )
        payload: dict[str, Any] = {
            "model": self.model_id,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            payload["system"] = system_prompt

        start = time.perf_counter()
        try:
            resp = requests.post(f"{self.base_url}/messages", headers=self._headers(), json=payload, timeout=self.timeout_seconds)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if resp.status_code in {401, 403}:
                return ProviderResponse(
                    provider=self.provider_name, model_id=self.model_id, latency_ms=round(elapsed_ms, 1),
                    success=False, error_type=ErrorType.AUTH_ERROR, error_message="Anthropic rejected the API key.",
                )
            if resp.status_code == 429:
                return ProviderResponse(
                    provider=self.provider_name, model_id=self.model_id, latency_ms=round(elapsed_ms, 1),
                    success=False, error_type=ErrorType.QUOTA_EXCEEDED, error_message="Anthropic quota/rate limit hit (429).", quota_exhausted=True,
                )
            resp.raise_for_status()
            data = resp.json() or {}
            blocks = data.get("content") or []
            text = "\n".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict) and b.get("type") == "text").strip()
            usage = data.get("usage") or {}
            p_tok = usage.get("input_tokens")
            c_tok = usage.get("output_tokens")
            t_tok = (p_tok or 0) + (c_tok or 0) if (p_tok is not None or c_tok is not None) else None
            return ProviderResponse(
                provider=self.provider_name, model_id=self.model_id, text=text,
                latency_ms=round(elapsed_ms, 1), prompt_tokens=p_tok, completion_tokens=c_tok, total_tokens=t_tok,
                success=True, raw_metadata={"stop_reason": data.get("stop_reason")},
            )
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            err_type, quota_hit = classify_exception(exc)
            return ProviderResponse(
                provider=self.provider_name, model_id=self.model_id, latency_ms=round(elapsed_ms, 1),
                success=False, error_type=err_type, error_message=self._sanitize_error(str(exc)), quota_exhausted=quota_hit,
            )

    def generate(self, prompt: str, temperature: float = 0.0, max_tokens: int = 1024, system_prompt: str | None = None, metadata: dict[str, Any] | None = None) -> ProviderResponse:
        return self._run_with_retry(lambda: self._single_call(prompt, temperature, max_tokens, system_prompt))
