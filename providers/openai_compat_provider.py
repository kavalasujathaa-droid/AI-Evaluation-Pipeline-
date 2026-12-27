"""Lightweight OpenAI-compatible HTTP adapters (Groq, OpenAI, DeepSeek).

Uses `requests` only (zero extra SDKs, zero memory overhead when unused).
Never exposes API keys in logs or error messages, never falls back to mock
or paid models silently.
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


class OpenAICompatibleProvider(BaseProvider):
    """Shared REST adapter for OpenAI-compatible `/models` and `/chat/completions` APIs."""

    is_mock = False

    def __init__(
        self,
        *,
        provider_name: str,
        base_url: str,
        model_id: str,
        api_key: str | None = None,
        env_var_name: str = "API_KEY",
        timeout_seconds: float = 45.0,
        max_retries: int = 1,
    ) -> None:
        super().__init__(model_id=(model_id or "").strip(), timeout_seconds=timeout_seconds, max_retries=max_retries)
        self.provider_name = provider_name.strip().lower()
        self.base_url = base_url.rstrip("/")
        self._api_key = (api_key or "").strip() or None
        self.env_var_name = env_var_name

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    def list_available_models(self) -> list[str]:
        if not self._api_key:
            return []
        try:
            resp = requests.get(
                f"{self.base_url}/models",
                headers=self._headers(),
                timeout=min(8.0, self.timeout_seconds),
            )
            if resp.status_code != 200:
                return []
            payload = resp.json() or {}
            items = payload.get("data") or []
            return sorted({str(m.get("id") or "").strip() for m in items if m.get("id")})
        except Exception:
            return []

    def test_connection(self) -> ConnectionTestResult:
        if not self._api_key:
            return ConnectionTestResult(
                ok=False,
                provider=self.provider_name,
                model_id=self.model_id,
                message=f"Not Connected: {self.env_var_name} is missing.",
                error_type=ErrorType.MISSING_KEY,
            )
        start = time.perf_counter()
        try:
            resp = requests.get(
                f"{self.base_url}/models",
                headers=self._headers(),
                timeout=min(8.0, self.timeout_seconds),
            )
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if resp.status_code in {401, 403}:
                return ConnectionTestResult(
                    ok=False,
                    provider=self.provider_name,
                    model_id=self.model_id,
                    message=f"Authentication failed ({resp.status_code}): check {self.env_var_name}.",
                    latency_ms=round(elapsed_ms, 1),
                    error_type=ErrorType.AUTH_ERROR,
                )
            if resp.status_code == 429:
                return ConnectionTestResult(
                    ok=False,
                    provider=self.provider_name,
                    model_id=self.model_id,
                    message=f"{self.provider_name.title()} rate limit or quota reached (429).",
                    latency_ms=round(elapsed_ms, 1),
                    error_type=ErrorType.QUOTA_EXCEEDED,
                )
            resp.raise_for_status()
            models = sorted({str(m.get("id") or "").strip() for m in (resp.json() or {}).get("data", []) if m.get("id")})
            return ConnectionTestResult(
                ok=True,
                provider=self.provider_name,
                model_id=self.model_id,
                message=f"Connected to {self.provider_name.title()} ({len(models)} model(s) listed).",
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
                message=self._sanitize_error(f"Could not connect to {self.provider_name.title()}: {exc}"),
                latency_ms=round(elapsed_ms, 1),
                error_type=err_type,
            )

    def _single_call(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
        system_prompt: str | None,
    ) -> ProviderResponse:
        if not self._api_key:
            return ProviderResponse(
                provider=self.provider_name,
                model_id=self.model_id,
                success=False,
                is_mock=False,
                error_type=ErrorType.MISSING_KEY,
                error_message=f"{self.env_var_name} is missing. Connect {self.provider_name.title()} on the Models page.",
            )
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self.model_id,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        start = time.perf_counter()
        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
                timeout=self.timeout_seconds,
            )
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if resp.status_code in {401, 403}:
                return ProviderResponse(
                    provider=self.provider_name,
                    model_id=self.model_id,
                    latency_ms=round(elapsed_ms, 1),
                    success=False,
                    is_mock=False,
                    error_type=ErrorType.AUTH_ERROR,
                    error_message=f"{self.provider_name.title()} rejected the API key ({resp.status_code}).",
                )
            if resp.status_code == 429:
                return ProviderResponse(
                    provider=self.provider_name,
                    model_id=self.model_id,
                    latency_ms=round(elapsed_ms, 1),
                    success=False,
                    is_mock=False,
                    error_type=ErrorType.QUOTA_EXCEEDED,
                    error_message=f"{self.provider_name.title()} rate limit or quota reached (429). Requests halted.",
                    quota_exhausted=True,
                )
            if resp.status_code == 404:
                return ProviderResponse(
                    provider=self.provider_name,
                    model_id=self.model_id,
                    latency_ms=round(elapsed_ms, 1),
                    success=False,
                    is_mock=False,
                    error_type=ErrorType.MODEL_UNAVAILABLE,
                    error_message=f"Model '{self.model_id}' is unavailable on {self.provider_name.title()}.",
                )
            resp.raise_for_status()
            data = resp.json() or {}
            choices = data.get("choices") or []
            msg = (choices[0].get("message") or {}) if choices else {}
            text = str(msg.get("content") or "").strip()
            usage = data.get("usage") or {}
            finish_reason = str(choices[0].get("finish_reason") or "") if choices else ""
            raw_meta = {"finish_reason": finish_reason, "base_url": self.base_url}
            if finish_reason == "length" and not text:
                return ProviderResponse(
                    provider=self.provider_name,
                    model_id=self.model_id,
                    text="",
                    latency_ms=round(elapsed_ms, 1),
                    prompt_tokens=usage.get("prompt_tokens"),
                    completion_tokens=usage.get("completion_tokens"),
                    total_tokens=usage.get("total_tokens"),
                    success=False,
                    is_mock=False,
                    error_type=ErrorType.INCOMPLETE_GENERATION,
                    error_message=f"Incomplete generation: '{self.model_id}' reached max output tokens ({max_tokens}).",
                    raw_metadata=raw_meta,
                )
            return ProviderResponse(
                provider=self.provider_name,
                model_id=self.model_id,
                text=text,
                latency_ms=round(elapsed_ms, 1),
                prompt_tokens=usage.get("prompt_tokens"),
                completion_tokens=usage.get("completion_tokens"),
                total_tokens=usage.get("total_tokens"),
                success=True,
                is_mock=False,
                raw_metadata=raw_meta,
            )
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            err_type, quota_hit = classify_exception(exc)
            return ProviderResponse(
                provider=self.provider_name,
                model_id=self.model_id,
                latency_ms=round(elapsed_ms, 1),
                success=False,
                is_mock=False,
                error_type=err_type,
                error_message=self._sanitize_error(str(exc)),
                quota_exhausted=quota_hit,
            )

    def generate(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        system_prompt: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ProviderResponse:
        return self._run_with_retry(lambda: self._single_call(prompt, temperature, max_tokens, system_prompt))


class GroqProvider(OpenAICompatibleProvider):
    """Optional Groq API adapter (free plan available with rate caps)."""

    def __init__(self, model_id: str = "openai/gpt-oss-20b", api_key: str | None = None, timeout_seconds: float = 45.0, max_retries: int = 1) -> None:
        super().__init__(
            provider_name="groq",
            base_url="https://api.groq.com/openai/v1",
            model_id=model_id,
            api_key=api_key,
            env_var_name="GROQ_API_KEY",
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
        )


class OpenAIProvider(OpenAICompatibleProvider):
    """Optional OpenAI API adapter (paid API; locked under zero-budget mode)."""

    def __init__(self, model_id: str = "", api_key: str | None = None, timeout_seconds: float = 45.0, max_retries: int = 1) -> None:
        super().__init__(
            provider_name="openai",
            base_url="https://api.openai.com/v1",
            model_id=model_id,
            api_key=api_key,
            env_var_name="OPENAI_API_KEY",
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
        )


class DeepSeekProvider(OpenAICompatibleProvider):
    """Optional DeepSeek API adapter (paid API; locked under zero-budget mode)."""

    def __init__(self, model_id: str = "", api_key: str | None = None, timeout_seconds: float = 45.0, max_retries: int = 1) -> None:
        super().__init__(
            provider_name="deepseek",
            base_url="https://api.deepseek.com/v1",
            model_id=model_id,
            api_key=api_key,
            env_var_name="DEEPSEEK_API_KEY",
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
        )
