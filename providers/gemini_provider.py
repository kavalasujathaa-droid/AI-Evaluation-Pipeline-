"""Google Gemini API provider using the official `google-genai` SDK.

Strictly intended for free-tier models configured by the user.
Never falls back to paid services or models.
"""

from __future__ import annotations

import time
from typing import Any

from providers.base import (
    BaseProvider,
    ConnectionTestResult,
    ErrorType,
    ProviderResponse,
    classify_exception,
)


class GeminiProvider(BaseProvider):
    """Gemini API adapter powered by `google-genai`."""

    provider_name = "gemini"
    is_mock = False

    def __init__(
        self,
        model_id: str = "gemini-3.5-flash-lite",
        api_key: str | None = None,
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
    ) -> None:
        super().__init__(model_id=model_id, timeout_seconds=timeout_seconds, max_retries=max_retries)
        self._api_key = api_key

    def _build_client(self) -> Any:
        from google import genai

        return genai.Client(api_key=self._api_key)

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
                error_message="GEMINI_API_KEY is missing. Add a free-tier key in .env or API Settings.",
                quota_exhausted=False,
            )

        start = time.perf_counter()
        try:
            from google.genai import types

            client = self._build_client()
            config_kwargs: dict[str, Any] = {
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }
            if system_prompt:
                config_kwargs["system_instruction"] = system_prompt

            # Pass per-request HTTP timeout when supported by SDK version
            try:
                config_kwargs["http_options"] = types.HttpOptions(
                    timeout=int(self.timeout_seconds * 1000)
                )
            except Exception:
                pass

            config = types.GenerateContentConfig(**config_kwargs)
            response = client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=config,
            )
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            text = (getattr(response, "text", None) or "").strip()

            usage = getattr(response, "usage_metadata", None)
            prompt_tokens = getattr(usage, "prompt_token_count", None) if usage else None
            completion_tokens = getattr(usage, "candidates_token_count", None) if usage else None
            total_tokens = getattr(usage, "total_token_count", None) if usage else None

            return ProviderResponse(
                provider=self.provider_name,
                model_id=self.model_id,
                text=text,
                latency_ms=round(elapsed_ms, 1),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                success=True,
                is_mock=False,
                raw_metadata={"sdk": "google-genai"},
            )
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            err_type, quota_hit = classify_exception(exc)
            message = self._sanitize_error(str(exc))
            if quota_hit:
                message = (
                    "Gemini free-tier quota or rate limit reached. Requests to Gemini "
                    f"have been halted to protect your quota. Details: {message}"
                )
            return ProviderResponse(
                provider=self.provider_name,
                model_id=self.model_id,
                latency_ms=round(elapsed_ms, 1),
                success=False,
                is_mock=False,
                error_type=err_type,
                error_message=message,
                quota_exhausted=quota_hit,
            )

    def generate(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 512,
        system_prompt: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ProviderResponse:
        return self._run_with_retry(
            lambda: self._single_call(prompt, temperature, max_tokens, system_prompt)
        )

    def list_available_models(self) -> list[str]:
        if not self._api_key:
            return []
        try:
            client = self._build_client()
            models: list[str] = []
            for model in client.models.list():
                name = getattr(model, "name", "")
                if name.startswith("models/"):
                    name = name[len("models/") :]
                if name and "gemini" in name.lower():
                    models.append(name)
            return sorted(set(models))
        except Exception:
            return []

    def test_connection(self) -> ConnectionTestResult:
        if not self._api_key:
            return ConnectionTestResult(
                ok=False,
                provider=self.provider_name,
                model_id=self.model_id,
                message="GEMINI_API_KEY is not configured.",
                error_type=ErrorType.MISSING_KEY,
            )

        res = self._single_call("Reply with exactly: OK", temperature=0.0, max_tokens=8, system_prompt=None)
        if res.success:
            return ConnectionTestResult(
                ok=True,
                provider=self.provider_name,
                model_id=self.model_id,
                message=f"Connected to Gemini ({self.model_id}).",
                latency_ms=res.latency_ms,
                is_mock=False,
            )
        return ConnectionTestResult(
            ok=False,
            provider=self.provider_name,
            model_id=self.model_id,
            message=res.error_message or "Gemini connection failed.",
            latency_ms=res.latency_ms,
            error_type=res.error_type,
        )
