"""Provider factory supporting Gemini, Ollama, optional Groq/OpenAI/Anthropic/DeepSeek.

Enforces zero-budget safeguards: never silently falls back to mock or paid APIs.
"""

from __future__ import annotations

from config import get_api_key, load_settings
from providers.anthropic_provider import AnthropicProvider
from providers.base import BaseProvider
from providers.gemini_provider import GeminiProvider
from providers.mock_provider import MockProvider
from providers.ollama_provider import OllamaProvider
from providers.openai_compat_provider import DeepSeekProvider, GroqProvider, OpenAIProvider

USER_PROVIDERS = ("gemini", "ollama", "groq", "openai", "anthropic", "deepseek")
SUPPORTED_PROVIDERS = ("gemini", "ollama", "groq", "openai", "anthropic", "deepseek", "mock")


def create_provider(
    provider: str,
    model_id: str,
    *,
    api_key: str | None = None,
    ollama_base_url: str | None = None,
    timeout_seconds: float | None = None,
    max_retries: int | None = None,
    force_mock: bool = False,
    num_ctx: int = 2048,
    disable_thinking_if_supported: bool = False,
) -> BaseProvider:
    """Instantiate the requested provider adapter without silent fallback."""
    settings = load_settings()
    name = (provider or "gemini").strip().lower()
    timeout = settings.request_timeout_seconds if timeout_seconds is None else timeout_seconds
    retries = settings.max_retries if max_retries is None else max_retries

    if force_mock or name == "mock":
        return MockProvider(model_id=model_id or "mock-alpha-v1", timeout_seconds=timeout, max_retries=0)

    if name == "gemini":
        return GeminiProvider(
            model_id=model_id or "gemini-3.5-flash-lite",
            api_key=get_api_key("gemini", session_override=api_key),
            timeout_seconds=timeout,
            max_retries=retries,
        )

    if name == "ollama":
        return OllamaProvider(
            model_id=(model_id or "").strip(),
            base_url=ollama_base_url or settings.ollama_base_url,
            timeout_seconds=max(timeout, 90.0),
            max_retries=min(1, retries),
            num_ctx=num_ctx,
            disable_thinking_if_supported=disable_thinking_if_supported,
        )

    if name == "groq":
        return GroqProvider(
            model_id=model_id or "openai/gpt-oss-20b",
            api_key=get_api_key("groq", session_override=api_key),
            timeout_seconds=timeout,
            max_retries=min(1, retries),
        )

    if name == "openai":
        return OpenAIProvider(
            model_id=model_id,
            api_key=get_api_key("openai", session_override=api_key),
            timeout_seconds=timeout,
            max_retries=min(1, retries),
        )

    if name == "anthropic":
        return AnthropicProvider(
            model_id=model_id,
            api_key=get_api_key("anthropic", session_override=api_key),
            timeout_seconds=timeout,
            max_retries=min(1, retries),
        )

    if name == "deepseek":
        return DeepSeekProvider(
            model_id=model_id,
            api_key=get_api_key("deepseek", session_override=api_key),
            timeout_seconds=timeout,
            max_retries=min(1, retries),
        )

    raise ValueError(f"Unsupported provider '{provider}'. Choose from: {', '.join(USER_PROVIDERS)}.")
