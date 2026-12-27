"""Deterministic, clearly labeled Mock Provider for zero-key development and demos.

Never represents real AI model quality or performance. Every response carries
`is_mock = True` and a `[MOCK DEMO]` marker in raw_metadata.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

from providers.base import BaseProvider, ConnectionTestResult, ProviderResponse

# Profile behavior differences strictly for exercising charts & comparisons in demo mode
_PROFILES: dict[str, dict[str, float]] = {
    "mock-alpha-v1": {"accuracy": 0.90, "base_latency": 210.0, "jitter": 55.0},
    "mock-beta-v1": {"accuracy": 0.72, "base_latency": 165.0, "jitter": 45.0},
    "mock-gamma-v1": {"accuracy": 0.55, "base_latency": 95.0, "jitter": 30.0},
}


class MockProvider(BaseProvider):
    """Offline mock provider used when API keys are missing or demo mode is enabled."""

    provider_name = "mock"
    is_mock = True

    def __init__(
        self,
        model_id: str = "mock-alpha-v1",
        timeout_seconds: float = 15.0,
        max_retries: int = 0,
    ) -> None:
        super().__init__(model_id=model_id, timeout_seconds=timeout_seconds, max_retries=max_retries)

    def _profile(self) -> dict[str, float]:
        return _PROFILES.get(
            self.model_id,
            {"accuracy": 0.70, "base_latency": 150.0, "jitter": 40.0},
        )

    @staticmethod
    def _deterministic_unit(seed_text: str) -> float:
        digest = hashlib.sha256(seed_text.encode("utf-8")).digest()
        return int.from_bytes(digest[:4], "big") / 0xFFFFFFFF

    def _synthesize_response(
        self,
        prompt: str,
        metadata: dict[str, Any] | None,
    ) -> str:
        meta = metadata or {}
        expected = str(meta.get("expected_answer", "")).strip()
        method = str(meta.get("evaluation_method", "similarity")).strip()
        question_id = str(meta.get("question_id", prompt[:40]))

        roll = self._deterministic_unit(f"{self.model_id}:{question_id}:{prompt[:60]}")
        profile = self._profile()
        hit = roll <= profile["accuracy"]

        if expected:
            if hit:
                if method == "exact_match":
                    return expected
                if method == "numeric":
                    return f"The answer is {expected}."
                if method == "keyword":
                    return f"Summary of key facts: {expected}. [Simulated mock response]"
                if method == "manual_review":
                    return (
                        f"Demo response addressing the prompt: {expected} "
                        "(Simulated output for UI review testing only.)"
                    )
                return f"{expected} (Simulated mock output)"

            # Intentional deterministic imperfect answers so comparison charts are meaningful
            if method == "numeric":
                num_match = re.search(r"-?\d+(?:\.\d+)?", expected)
                if num_match:
                    wrong = float(num_match.group(0)) + (3 if roll > 0.85 else 1)
                    return f"After estimating, the result is approximately {wrong:g}."
            if method == "exact_match":
                return "Unable to determine exact value in mock simulation."
            if method == "keyword":
                words = [w.strip() for w in expected.replace(";", ",").split(",") if w.strip()]
                partial = ", ".join(words[: max(1, len(words) // 2)]) if words else "partial concept"
                return f"This relates loosely to {partial}, though some details are omitted."
            return "Simulated approximate answer missing several details from the reference."

        return (
            f"[MOCK DEMO RESPONSE — {self.model_id}] Received prompt "
            f"({len(prompt)} chars). Configure a free Gemini API key "
            "in API Settings for real model inference."
        )

    def generate(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 512,
        system_prompt: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ProviderResponse:
        profile = self._profile()
        unit = self._deterministic_unit(f"lat:{self.model_id}:{prompt[:80]}")
        latency_ms = round(profile["base_latency"] + unit * profile["jitter"], 1)
        text = self._synthesize_response(prompt, metadata)

        # Approximate token counts labeled as simulated in raw_metadata
        prompt_tokens = max(4, len(prompt.split()) * 2)
        completion_tokens = max(3, len(text.split()) * 2)

        return ProviderResponse(
            provider=self.provider_name,
            model_id=self.model_id,
            text=text,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            success=True,
            is_mock=True,
            attempts=1,
            raw_metadata={
                "demo_only": True,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "note": "Deterministic mock response. Not produced by a real AI model.",
            },
        )

    def test_connection(self) -> ConnectionTestResult:
        return ConnectionTestResult(
            ok=True,
            provider=self.provider_name,
            model_id=self.model_id,
            message="Mock provider ready (DEMO MODE — no API calls made).",
            latency_ms=1.0,
            is_mock=True,
            available_models=list(_PROFILES.keys()),
        )

    def list_available_models(self) -> list[str]:
        return list(_PROFILES.keys())
