"""Base abstractions and shared error handling for AI providers."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class ErrorType(str, Enum):
    """Normalized provider error categories."""

    MISSING_KEY = "missing_key"
    AUTH_ERROR = "auth_error"
    QUOTA_EXCEEDED = "quota_exceeded"
    RATE_LIMITED = "rate_limited"
    TIMEOUT = "timeout"
    NETWORK_ERROR = "network_error"
    MODEL_UNAVAILABLE = "model_unavailable"
    BAD_REQUEST = "bad_request"
    INCOMPLETE_GENERATION = "incomplete_generation"
    PROVIDER_ERROR = "provider_error"
    UNKNOWN = "unknown"


# Errors that must stop immediately and never be retried
NON_RETRYABLE_ERRORS = {
    ErrorType.MISSING_KEY,
    ErrorType.AUTH_ERROR,
    ErrorType.QUOTA_EXCEEDED,
    ErrorType.MODEL_UNAVAILABLE,
    ErrorType.BAD_REQUEST,
    ErrorType.INCOMPLETE_GENERATION,
}

# Errors that signal the runner should halt sending further requests to that provider
PROVIDER_STOP_ERRORS = {
    ErrorType.MISSING_KEY,
    ErrorType.AUTH_ERROR,
    ErrorType.QUOTA_EXCEEDED,
}


@dataclass
class ProviderResponse:
    """Normalized response returned by every provider call."""

    provider: str
    model_id: str
    text: str = ""
    latency_ms: float = 0.0
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    success: bool = False
    is_mock: bool = False
    error_type: ErrorType | None = None
    error_message: str | None = None
    quota_exhausted: bool = False
    attempts: int = 1
    raw_metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def should_halt_provider(self) -> bool:
        """True when remaining requests for this provider should be halted."""
        return self.quota_exhausted or (
            self.error_type in PROVIDER_STOP_ERRORS if self.error_type else False
        )


@dataclass
class ConnectionTestResult:
    """Result of testing connectivity for a provider/model."""

    ok: bool
    provider: str
    model_id: str
    message: str
    latency_ms: float = 0.0
    is_mock: bool = False
    available_models: list[str] = field(default_factory=list)
    error_type: ErrorType | None = None


def classify_exception(exc: Exception) -> tuple[ErrorType, bool]:
    """Classify a provider SDK/HTTP exception into (ErrorType, quota_exhausted)."""
    name = type(exc).__name__.lower()
    msg = str(exc).lower()

    if "timeout" in name or "timed out" in msg or "deadline" in msg:
        return ErrorType.TIMEOUT, False

    if any(k in msg for k in ("401", "invalid api key", "api key not valid", "unauthorized", "permission denied", "403", "authentication")):
        return ErrorType.AUTH_ERROR, False

    # Distinguish hard quota exhaustion / rate limits
    if any(k in msg for k in ("quota", "resource_exhausted", "billing", "insufficient_quota", "exceeded your current", "daily limit", "rpd", "tpd")):
        return ErrorType.QUOTA_EXCEEDED, True

    if any(k in msg for k in ("429", "rate limit", "rate_limit", "too many requests", "rpm", "tpm")):
        return ErrorType.QUOTA_EXCEEDED, True

    if any(k in msg for k in ("404", "not found", "model not found", "does not exist", "decommissioned", "unavailable model")):
        return ErrorType.MODEL_UNAVAILABLE, False

    if any(k in name for k in ("connectionerror", "connecttimeout", "apiconnectionerror")) or any(
        k in msg for k in ("connection refused", "failed to establish", "name resolution", "network", "unreachable", "dns")
    ):
        return ErrorType.NETWORK_ERROR, False

    if any(k in msg for k in ("400", "bad request", "invalid argument")):
        return ErrorType.BAD_REQUEST, False

    return ErrorType.PROVIDER_ERROR, False


class BaseProvider(ABC):
    """Abstract base class implemented by all AI providers."""

    provider_name: str = "base"
    is_mock: bool = False

    def __init__(
        self,
        model_id: str,
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
    ) -> None:
        self.model_id = model_id.strip()
        self.timeout_seconds = max(1.0, float(timeout_seconds))
        self.max_retries = max(0, int(max_retries))

    @abstractmethod
    def generate(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 512,
        system_prompt: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ProviderResponse:
        """Send a single prompt and return a normalized ProviderResponse."""

    @abstractmethod
    def test_connection(self) -> ConnectionTestResult:
        """Run a lightweight connectivity check without consuming heavy quota."""

    def list_available_models(self) -> list[str]:
        """Return dynamically discovered models if supported, else empty list."""
        return []

    def _run_with_retry(
        self,
        call: Callable[[], ProviderResponse],
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> ProviderResponse:
        """Execute a provider call with bounded exponential backoff on transient errors."""
        attempts = 0
        last_response: ProviderResponse | None = None

        for attempt in range(self.max_retries + 1):
            attempts = attempt + 1
            try:
                response = call()
                response.attempts = attempts
                if response.success:
                    return response
                last_response = response
                if response.error_type in NON_RETRYABLE_ERRORS or response.quota_exhausted:
                    return response
            except Exception as exc:  # pragma: no cover - defensive fallback
                err_type, quota_hit = classify_exception(exc)
                last_response = ProviderResponse(
                    provider=self.provider_name,
                    model_id=self.model_id,
                    success=False,
                    is_mock=self.is_mock,
                    error_type=err_type,
                    error_message=self._sanitize_error(str(exc)),
                    quota_exhausted=quota_hit,
                    attempts=attempts,
                )
                if err_type in NON_RETRYABLE_ERRORS or quota_hit:
                    return last_response

            if attempt < self.max_retries:
                delay = min(4.0, 0.75 * (2**attempt))
                sleep_fn(delay)

        assert last_response is not None
        last_response.attempts = attempts
        return last_response

    @staticmethod
    def _sanitize_error(message: str) -> str:
        """Redact potential key fragments and cap error length."""
        text = (message or "Unknown error").strip()
        for marker in ("key=", "api_key=", "bearer ", "sk-", "aiza"):
            lowered = text.lower()
            idx = lowered.find(marker)
            if idx != -1:
                prefix = text[: idx + len(marker)]
                text = f"{prefix}[REDACTED]"
        return text[:400]
