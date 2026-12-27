"""Dynamic local Ollama provider over HTTP (`requests`).

Features:
- Discovers ONLY currently installed models from `GET /api/tags` and running/loaded
  models from `GET /api/ps`. Never runs `ollama serve`, never downloads models.
- Model-specific configuration for thinking models (e.g. `qwen3`, `lfm2.5-thinking`):
  default `num_predict=1024`, `num_ctx=2048`, `temperature=0.0`.
- Separates internal reasoning (`message.thinking` or `<think>...</think>`) from the
  final answer; NEVER returns internal thinking as the final answer.
- Exactly ONE bounded retry with an expanded token budget (up to 2048) when a model
  hits token exhaustion before emitting a complete final answer.
- Distinguishes `ErrorType.INCOMPLETE_GENERATION` from generic `Request Failed`.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

import requests

from providers.base import (
    BaseProvider,
    ConnectionTestResult,
    ErrorType,
    ProviderResponse,
    classify_exception,
)

_THINK_BLOCK_RE = re.compile(r"<think>(.*?)</think>", flags=re.DOTALL | re.IGNORECASE)
_UNCLOSED_THINK_RE = re.compile(r"<think>(.*)$", flags=re.DOTALL | re.IGNORECASE)


@dataclass(frozen=True)
class OllamaModelInfo:
    """Metadata for a locally installed Ollama model."""

    model_id: str
    size_bytes: int | None = None
    parameter_size: str = ""
    quantization: str = ""
    family: str = ""
    capabilities: tuple[str, ...] = field(default_factory=tuple)
    is_embedding_only: bool = False
    is_loaded: bool = False
    size_vram_bytes: int | None = None

    @property
    def is_thinking_model(self) -> bool:
        low = self.model_id.lower()
        return ("thinking" in self.capabilities) or ("thinking" in low) or low.startswith("qwen3")

    @property
    def size_gb_label(self) -> str:
        if self.size_bytes is None or self.size_bytes <= 0:
            return "Unknown size"
        gb = self.size_bytes / (1024 ** 3)
        if gb >= 1.0:
            return f"{gb:.2f} GB"
        return f"{self.size_bytes / (1024 ** 2):.0f} MB"

    @property
    def status_label(self) -> str:
        if self.is_loaded:
            return "Loaded"
        if self.is_embedding_only:
            return "Embedding only"
        if self.is_thinking_model:
            return "Installed (thinking)"
        return "Installed"


@dataclass(frozen=True)
class OllamaDiscoveryResult:
    """Snapshot of Ollama server connectivity, installed models, and loaded models."""

    connected: bool
    base_url: str
    models: list[OllamaModelInfo] = field(default_factory=list)
    loaded_model_ids: list[str] = field(default_factory=list)
    latency_ms: float | None = None
    error_message: str = ""

    @property
    def chat_models(self) -> list[OllamaModelInfo]:
        return [m for m in self.models if not m.is_embedding_only]


def _normalize_model_name(name: str) -> str:
    return (name or "").strip()


def is_likely_thinking_model(model_id: str, capabilities: tuple[str, ...] = ()) -> bool:
    low = (model_id or "").lower()
    return ("thinking" in capabilities) or ("thinking" in low) or low.startswith("qwen3") or "r1" in low


def _supports_think_false_flag(model_id: str) -> bool:
    """Verified against Ollama 0.40.5: qwen3 obeys `think: false`; lfm2.5-thinking still emits `<think>`."""
    low = (model_id or "").lower()
    return low.startswith("qwen3")


def separate_thinking_and_answer(raw_content: str, api_thinking: str = "") -> tuple[str, str, bool]:
    """Return `(final_answer, thinking_text, had_unclosed_think)` safely."""
    content = (raw_content or "").strip()
    thinking_parts: list[str] = []
    if api_thinking and api_thinking.strip():
        thinking_parts.append(api_thinking.strip())

    # Extract closed <think>...</think> blocks
    for m in _THINK_BLOCK_RE.finditer(content):
        if m.group(1).strip():
            thinking_parts.append(m.group(1).strip())
    cleaned = _THINK_BLOCK_RE.sub("", content).strip()

    # Detect unclosed <think>... (indicates truncated thinking inside content!)
    unclosed = False
    um = _UNCLOSED_THINK_RE.search(cleaned)
    if um:
        unclosed = True
        if um.group(1).strip():
            thinking_parts.append(um.group(1).strip())
        cleaned = _UNCLOSED_THINK_RE.sub("", cleaned).strip()

    return cleaned, "\n\n".join(thinking_parts), unclosed


def discover_ollama_models(
    base_url: str = "http://127.0.0.1:11434",
    timeout_seconds: float = 5.0,
) -> OllamaDiscoveryResult:
    """Inspect `GET /api/tags` and `GET /api/ps` without downloading or starting Ollama."""
    clean_url = (base_url or "http://127.0.0.1:11434").rstrip("/")
    start = time.perf_counter()
    try:
        tags_resp = requests.get(f"{clean_url}/api/tags", timeout=min(5.0, max(1.0, timeout_seconds)))
        tags_resp.raise_for_status()
        tags_payload = tags_resp.json() or {}
    except requests.exceptions.ConnectionError:
        return OllamaDiscoveryResult(
            connected=False,
            base_url=clean_url,
            latency_ms=round((time.perf_counter() - start) * 1000.0, 1),
            error_message=f"Ollama server is not reachable at {clean_url}.",
        )
    except Exception as exc:
        return OllamaDiscoveryResult(
            connected=False,
            base_url=clean_url,
            latency_ms=round((time.perf_counter() - start) * 1000.0, 1),
            error_message=f"Could not inspect Ollama at {clean_url}: {type(exc).__name__}.",
        )

    loaded_map: dict[str, int | None] = {}
    try:
        ps_resp = requests.get(f"{clean_url}/api/ps", timeout=min(4.0, max(1.0, timeout_seconds)))
        if ps_resp.status_code == 200:
            for item in (ps_resp.json() or {}).get("models", []):
                mname = _normalize_model_name(item.get("name") or item.get("model") or "")
                if mname:
                    vram = item.get("size_vram")
                    loaded_map[mname] = int(vram) if isinstance(vram, (int, float)) else None
    except Exception:
        loaded_map = {}

    infos: list[OllamaModelInfo] = []
    seen: set[str] = set()
    for raw in tags_payload.get("models", []) or []:
        name = _normalize_model_name(raw.get("name") or raw.get("model") or "")
        if not name or name in seen:
            continue
        seen.add(name)
        details = raw.get("details") or {}
        caps_raw = raw.get("capabilities") or []
        caps = tuple(str(c).lower() for c in caps_raw if c)
        is_embed = (
            ("embedding" in caps and "completion" not in caps and "chat" not in caps)
            or ("embed" in name.lower() and not caps)
        )
        raw_size = raw.get("size")
        infos.append(
            OllamaModelInfo(
                model_id=name,
                size_bytes=int(raw_size) if isinstance(raw_size, (int, float)) else None,
                parameter_size=str(details.get("parameter_size") or ""),
                quantization=str(details.get("quantization_level") or ""),
                family=str(details.get("family") or ""),
                capabilities=caps,
                is_embedding_only=is_embed,
                is_loaded=(name in loaded_map),
                size_vram_bytes=loaded_map.get(name),
            )
        )

    infos.sort(key=lambda m: (m.is_embedding_only, not m.is_loaded, m.model_id.lower()))
    return OllamaDiscoveryResult(
        connected=True,
        base_url=clean_url,
        models=infos,
        loaded_model_ids=sorted(loaded_map.keys()),
        latency_ms=round((time.perf_counter() - start) * 1000.0, 1),
    )


def get_loaded_ollama_models(
    base_url: str = "http://127.0.0.1:11434",
    timeout_seconds: float = 4.0,
) -> set[str]:
    clean_url = (base_url or "http://127.0.0.1:11434").rstrip("/")
    try:
        resp = requests.get(f"{clean_url}/api/ps", timeout=min(4.0, max(1.0, timeout_seconds)))
        if resp.status_code != 200:
            return set()
        return {
            _normalize_model_name(item.get("name") or item.get("model") or "")
            for item in (resp.json() or {}).get("models", [])
            if item.get("name") or item.get("model")
        }
    except Exception:
        return set()


def unload_ollama_model(
    model_id: str,
    base_url: str = "http://127.0.0.1:11434",
    timeout_seconds: float = 10.0,
) -> bool:
    clean_id = (model_id or "").strip()
    if not clean_id:
        return False
    clean_url = (base_url or "http://127.0.0.1:11434").rstrip("/")
    try:
        resp = requests.post(
            f"{clean_url}/api/generate",
            json={"model": clean_id, "keep_alive": 0},
            timeout=timeout_seconds,
        )
        return resp.status_code == 200
    except Exception:
        return False


class OllamaProvider(BaseProvider):
    """Lightweight HTTP client for an optional local Ollama daemon."""

    provider_name = "ollama"
    is_mock = False

    def __init__(
        self,
        model_id: str = "",
        base_url: str = "http://127.0.0.1:11434",
        timeout_seconds: float = 90.0,
        max_retries: int = 1,
        num_ctx: int = 2048,
        keep_alive: str | int | None = None,
        disable_thinking_if_supported: bool = False,
    ) -> None:
        super().__init__(model_id=(model_id or "").strip(), timeout_seconds=timeout_seconds, max_retries=max_retries)
        self.base_url = (base_url or "http://127.0.0.1:11434").rstrip("/")
        self.num_ctx = max(512, min(4096, int(num_ctx)))
        self.keep_alive = keep_alive
        self.disable_thinking_if_supported = bool(disable_thinking_if_supported)

    def _recommended_budget(self, requested_max_tokens: int) -> int:
        req = max(64, int(requested_max_tokens))
        if is_likely_thinking_model(self.model_id):
            return max(req, 1024)
        return req

    def list_available_models(self) -> list[str]:
        res = discover_ollama_models(self.base_url, timeout_seconds=min(5.0, self.timeout_seconds))
        return [m.model_id for m in res.chat_models]

    def _post_chat(
        self,
        prompt: str,
        temperature: float,
        num_predict: int,
        system_prompt: str | None,
        *,
        attempt: int,
        disable_thinking: bool,
    ) -> ProviderResponse:
        if not self.model_id:
            return ProviderResponse(
                provider=self.provider_name,
                model_id="",
                success=False,
                is_mock=False,
                error_type=ErrorType.MODEL_UNAVAILABLE,
                error_message="No installed Ollama model selected. Refresh local models on the Models page.",
                attempts=attempt,
            )

        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self.model_id,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": num_predict,
                "num_ctx": self.num_ctx,
            },
        }
        if disable_thinking and _supports_think_false_flag(self.model_id):
            payload["think"] = False
        if self.keep_alive is not None:
            payload["keep_alive"] = self.keep_alive

        start = time.perf_counter()
        try:
            resp = requests.post(f"{self.base_url}/api/chat", json=payload, timeout=self.timeout_seconds)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if resp.status_code == 404:
                return ProviderResponse(
                    provider=self.provider_name,
                    model_id=self.model_id,
                    latency_ms=round(elapsed_ms, 1),
                    success=False,
                    is_mock=False,
                    error_type=ErrorType.MODEL_UNAVAILABLE,
                    error_message=f"Ollama model '{self.model_id}' is not installed locally.",
                    attempts=attempt,
                )
            resp.raise_for_status()
            data = resp.json() or {}
            msg_obj = data.get("message") or {}
            raw_content = str(msg_obj.get("content") or "")
            raw_thinking = str(msg_obj.get("thinking") or "")
            final_text, thinking_text, unclosed_think = separate_thinking_and_answer(raw_content, raw_thinking)
            done_reason = str(data.get("done_reason") or "")
            prompt_tokens = data.get("prompt_eval_count")
            completion_tokens = data.get("eval_count")
            total_tokens = (
                (prompt_tokens or 0) + (completion_tokens or 0)
                if prompt_tokens is not None or completion_tokens is not None
                else None
            )
            raw_meta: dict[str, Any] = {
                "base_url": self.base_url,
                "num_ctx": self.num_ctx,
                "num_predict": num_predict,
                "done_reason": done_reason,
                "attempts": attempt,
                "think_disabled": bool(disable_thinking and _supports_think_false_flag(self.model_id)),
                "has_thinking": bool(thinking_text),
            }
            if thinking_text:
                raw_meta["thinking_length_chars"] = len(thinking_text)

            is_incomplete = (not final_text and bool(thinking_text)) or unclosed_think or (done_reason == "length" and not final_text)
            if is_incomplete:
                raw_meta["incomplete_generation"] = True
                return ProviderResponse(
                    provider=self.provider_name,
                    model_id=self.model_id,
                    text="",
                    latency_ms=round(elapsed_ms, 1),
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    success=False,
                    is_mock=False,
                    error_type=ErrorType.INCOMPLETE_GENERATION,
                    error_message=(
                        f"Incomplete generation: '{self.model_id}' used its output token limit "
                        f"({num_predict} tokens, done_reason={done_reason or 'length'}) inside internal reasoning "
                        "before writing a final answer."
                    ),
                    attempts=attempt,
                    raw_metadata=raw_meta,
                )

            if done_reason == "length" and final_text:
                raw_meta["truncated_answer"] = True

            return ProviderResponse(
                provider=self.provider_name,
                model_id=self.model_id,
                text=final_text,
                latency_ms=round(elapsed_ms, 1),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                success=True,
                is_mock=False,
                attempts=attempt,
                raw_metadata=raw_meta,
            )
        except requests.exceptions.ConnectionError:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return ProviderResponse(
                provider=self.provider_name,
                model_id=self.model_id,
                latency_ms=round(elapsed_ms, 1),
                success=False,
                is_mock=False,
                error_type=ErrorType.NETWORK_ERROR,
                error_message=(
                    f"Ollama server is not reachable at {self.base_url}. "
                    "Ollama is optional; start it locally or select a Gemini cloud model."
                ),
                attempts=attempt,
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
                attempts=attempt,
            )

    def _single_call(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
        system_prompt: str | None,
    ) -> ProviderResponse:
        budget = self._recommended_budget(max_tokens)
        first = self._post_chat(
            prompt,
            temperature,
            budget,
            system_prompt,
            attempt=1,
            disable_thinking=self.disable_thinking_if_supported,
        )
        # Exactly ONE bounded retry on Incomplete Generation with expanded token budget (max 2048 for 8 GB safety)
        if first.error_type == ErrorType.INCOMPLETE_GENERATION and budget < 2048:
            retry_budget = min(2048, budget * 2)
            second = self._post_chat(
                prompt,
                temperature,
                retry_budget,
                system_prompt,
                attempt=2,
                disable_thinking=self.disable_thinking_if_supported,
            )
            second.latency_ms = round(first.latency_ms + second.latency_ms, 1)
            second.attempts = 2
            second.raw_metadata["retried_from_budget"] = budget
            second.raw_metadata["retry_budget"] = retry_budget
            return second
        return first

    def generate(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        system_prompt: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ProviderResponse:
        return self._run_with_retry(
            lambda: self._single_call(prompt, temperature, max_tokens, system_prompt)
        )

    def test_connection(self) -> ConnectionTestResult:
        res = discover_ollama_models(self.base_url, timeout_seconds=min(5.0, self.timeout_seconds))
        if not res.connected:
            return ConnectionTestResult(
                ok=False,
                provider=self.provider_name,
                model_id=self.model_id,
                message=f"{res.error_message} Use Gemini cloud models or start Ollama locally.",
                latency_ms=res.latency_ms or 0.0,
                error_type=ErrorType.NETWORK_ERROR,
            )
        installed = [m.model_id for m in res.models]
        if not self.model_id:
            return ConnectionTestResult(
                ok=len(res.chat_models) > 0,
                provider=self.provider_name,
                model_id="",
                message=(
                    f"Ollama is connected ({len(res.chat_models)} chat model(s) installed, "
                    f"{len(res.loaded_model_ids)} loaded)."
                ),
                latency_ms=res.latency_ms or 0.0,
                available_models=installed,
            )
        if self.model_id in installed:
            state = "currently loaded" if self.model_id in res.loaded_model_ids else "installed"
            return ConnectionTestResult(
                ok=True,
                provider=self.provider_name,
                model_id=self.model_id,
                message=f"Ollama is running and '{self.model_id}' is {state}.",
                latency_ms=res.latency_ms or 0.0,
                available_models=installed,
            )
        return ConnectionTestResult(
            ok=False,
            provider=self.provider_name,
            model_id=self.model_id,
            message=(
                f"Ollama is running, but '{self.model_id}' is not installed locally. "
                f"Installed models: {', '.join(installed) if installed else 'none'}."
            ),
            latency_ms=res.latency_ms or 0.0,
            available_models=installed,
            error_type=ErrorType.MODEL_UNAVAILABLE,
        )
