"""Central configuration for AI Evaluation Pipeline.

Single source of truth for environment loading, free-tier model catalogs,
safe defaults, and runtime paths. Never logs or persists API keys.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
DATASETS_DIR = BASE_DIR / "datasets"
DOCS_DIR = BASE_DIR / "docs"

# Load local .env if present (never overrides explicit environment variables)
load_dotenv(BASE_DIR / ".env", override=False)

APP_NAME = "AI Evaluation Pipeline"
APP_VERSION = "2.0.0"
EVALUATOR_VERSION = "2.0.0"

# Cloud free-tier models ONLY. Ollama models are discovered dynamically via GET /api/tags.
# Checked against official docs on 2026-12-27; live availability may vary per account.
FREE_TIER_MODELS: dict[str, list[dict[str, str]]] = {
    "gemini": [
        {
            "model_id": "gemini-3.5-flash-lite",
            "display_name": "Gemini 3.5 Flash-Lite",
            "notes": "Primary fast default. Live-verified on free tier (2026-12-27).",
        },
        {
            "model_id": "gemini-3.1-flash-lite",
            "display_name": "Gemini 3.1 Flash-Lite",
            "notes": "Secondary comparison model. Live-verified on free tier (2026-12-27).",
        },
        {
            "model_id": "gemini-3.8-flash",
            "display_name": "Gemini 3.8 Flash",
            "notes": "Higher-capacity candidate; timed out during 25s probe.",
        },
        {
            "model_id": "gemini-flash-latest",
            "display_name": "Gemini Flash Latest",
            "notes": "Dynamic alias; may return temporary 503 during peak demand.",
        },
    ],
    "groq": [
        {
            "model_id": "openai/gpt-oss-20b",
            "display_name": "Groq GPT-OSS 20B (Free Plan)",
            "notes": "Optional Groq free plan (~10 RPM, 100 RPD, 8K TPM, 200K TPD).",
        },
        {
            "model_id": "openai/gpt-oss-120b",
            "display_name": "Groq GPT-OSS 120B (Free Plan)",
            "notes": "Optional Groq free plan; organization-wide rate caps apply.",
        },
        {
            "model_id": "qwen/qwen3.8-27b",
            "display_name": "Groq Qwen 3.8 27B (Preview Free)",
            "notes": "Optional preview model on Groq free plan.",
        },
    ],
}

# Verified provider metadata & strict zero-budget eligibility (checked 2026-12-27)
PROVIDER_REGISTRY: dict[str, dict[str, Any]] = {
    "gemini": {
        "name": "Google Gemini",
        "kind": "Cloud",
        "env_var": "GEMINI_API_KEY",
        "has_free_tier": True,
        "pricing_note": "Free tier available (no billing required; RPM/RPD caps apply). Prompts on free tier may improve Google products.",
        "consumer_note": "Separate from consumer Gemini Advanced subscriptions.",
        "console_url": "https://aistudio.google.com/",
        "optional": False,
    },
    "ollama": {
        "name": "Local Ollama",
        "kind": "Local",
        "env_var": "",
        "has_free_tier": True,
        "pricing_note": "Free and private local execution on your laptop (no API key or billing).",
        "consumer_note": "Only currently installed models from /api/tags are offered.",
        "console_url": "https://ollama.com/",
        "optional": False,
    },
    "groq": {
        "name": "Groq (Optional)",
        "kind": "Cloud",
        "env_var": "GROQ_API_KEY",
        "has_free_tier": True,
        "pricing_note": "Free plan available (no card required; org-wide caps ~10 RPM / 100 RPD / 8K TPM / 200K TPD).",
        "consumer_note": "Uses Groq developer API key; never enables paid billing automatically.",
        "console_url": "https://console.groq.com/",
        "optional": True,
    },
    "openai": {
        "name": "OpenAI API (ChatGPT family)",
        "kind": "Cloud",
        "env_var": "OPENAI_API_KEY",
        "has_free_tier": False,
        "pricing_note": "Paid API only (no permanent free tier; requires prepaid balance, min ~$5). Locked under zero-budget mode.",
        "consumer_note": "Personal ChatGPT web/Plus sessions are separate from developer API access.",
        "console_url": "https://platform.openai.com/",
        "optional": True,
    },
    "anthropic": {
        "name": "Anthropic Claude",
        "kind": "Cloud",
        "env_var": "ANTHROPIC_API_KEY",
        "has_free_tier": False,
        "pricing_note": "Paid API only (no permanent free tier; prepaid min $5 credit purchase). Locked under zero-budget mode.",
        "consumer_note": "Claude web / Pro subscriptions are separate from developer API access.",
        "console_url": "https://console.anthropic.com/",
        "optional": True,
    },
    "deepseek": {
        "name": "DeepSeek",
        "kind": "Cloud",
        "env_var": "DEEPSEEK_API_KEY",
        "has_free_tier": False,
        "pricing_note": "Paid API only (no permanent free tier; pay-as-you-go per token). Locked under zero-budget mode.",
        "consumer_note": "DeepSeek web chat is separate from developer API access.",
        "console_url": "https://platform.deepseek.com/",
        "optional": True,
    },
}

# Internal-only mock models retained strictly for automated unit/regression tests.
# Never displayed in the user-facing model selector or public analytics.
INTERNAL_MOCK_MODELS: list[dict[str, str]] = [
    {"model_id": "mock-alpha-v1", "display_name": "Mock Alpha (TEST ONLY)"},
    {"model_id": "mock-beta-v1", "display_name": "Mock Beta (TEST ONLY)"},
    {"model_id": "mock-gamma-v1", "display_name": "Mock Gamma (TEST ONLY)"},
]

VERIFICATION_MODES = [
    "auto",
    "reference",
    "evidence_judge",
]

VERIFICATION_STATUSES = [
    "Verified Correct",
    "Verified Incorrect",
    "Partial Match",
    "Matches Provided Reference",
    "Reference Mismatch",
    "Evidence Supported",
    "Evidence Conflict",
    "AI-Assessed",
    "Unverified",
    "Request Failed",
]

CATEGORIES = [
    "General knowledge",
    "Mathematics",
    "Programming",
    "Logical reasoning",
    "Text summarization",
    "Instruction following",
]

EVALUATION_METHODS = [
    "auto",
    "exact_match",
    "numeric",
    "keyword",
    "similarity",
    "manual_review",
]

DIFFICULTY_LEVELS = ["Easy", "Medium", "Hard"]

DEFAULT_SCORING_WEIGHTS: dict[str, float] = {
    "exact_match": 1.0,
    "numeric": 1.0,
    "keyword": 0.5,
    "similarity": 0.3,
    "f1": 0.2,
}

# Placeholder strings rejected as real API keys
PLACEHOLDER_TOKENS = (
    "your_",
    "replace_me",
    "placeholder",
    "example_key",
    "xxx",
)


_SECRETS_FILE_EXISTS: bool | None = None


def _has_secrets_file() -> bool:
    global _SECRETS_FILE_EXISTS
    if _SECRETS_FILE_EXISTS is None:
        candidates = (
            BASE_DIR / ".streamlit" / "secrets.toml",
            Path.home() / ".streamlit" / "secrets.toml",
        )
        _SECRETS_FILE_EXISTS = any(p.exists() for p in candidates)
    return _SECRETS_FILE_EXISTS


def _read_streamlit_secret(name: str) -> str | None:
    """Safely read a key from Streamlit secrets without repeated file-missing exceptions."""
    if not _has_secrets_file():
        return None
    try:
        import streamlit as st

        if name in st.secrets:
            val = st.secrets[name]
            return str(val).strip() if val is not None else None
    except Exception:
        return None
    return None


def get_setting(name: str, default: str = "") -> str:
    """Read a non-secret setting from env, falling back to Streamlit secrets."""
    env_val = os.getenv(name)
    if env_val is not None and env_val.strip() != "":
        return env_val.strip()
    secret_val = _read_streamlit_secret(name)
    if secret_val:
        return secret_val
    return default


def is_placeholder_key(value: str | None) -> bool:
    """Return True if value is missing or obviously a template placeholder."""
    if not value:
        return True
    lowered = value.strip().lower()
    if len(lowered) < 8:
        return True
    return any(tok in lowered for tok in PLACEHOLDER_TOKENS)


def get_api_key(provider: str, session_override: str | None = None) -> str | None:
    """Resolve an API key in memory only. Never persists or logs the value.

    Priority: in-memory session override -> environment variable -> st.secrets.
    """
    if session_override and not is_placeholder_key(session_override):
        return session_override.strip()

    key_map = {
        "gemini": "GEMINI_API_KEY",
        "groq": "GROQ_API_KEY",
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "deepseek": "DEEPSEEK_API_KEY",
    }
    env_name = key_map.get(provider.lower())
    if not env_name:
        return None

    candidate = get_setting(env_name, "")
    if is_placeholder_key(candidate):
        return None
    return candidate


def mask_key(value: str | None) -> str:
    """Return a safe masked indicator without exposing key characters."""
    if is_placeholder_key(value):
        return "Not configured"
    assert value is not None
    if len(value) <= 8:
        return "Configured (****)"
    return f"Configured (••••{value[-4:]})"


@dataclass(frozen=True)
class AppSettings:
    """Validated runtime settings."""

    default_provider: str
    ollama_base_url: str
    request_timeout_seconds: float
    max_retries: int
    sequential_delay_seconds: float
    database_path: Path
    force_mock_mode: bool
    cloud_mode: bool = False

    def to_safe_dict(self) -> dict[str, Any]:
        """Serializable settings dictionary guaranteed free of secrets."""
        return {
            "app_version": APP_VERSION,
            "evaluator_version": EVALUATOR_VERSION,
            "default_provider": self.default_provider,
            "ollama_base_url": self.ollama_base_url,
            "request_timeout_seconds": self.request_timeout_seconds,
            "max_retries": self.max_retries,
            "sequential_delay_seconds": self.sequential_delay_seconds,
            "database_path": str(self.database_path),
            "force_mock_mode": self.force_mock_mode,
            "cloud_mode": self.cloud_mode,
        }


def _parse_float(value: str, fallback: float, min_val: float, max_val: float) -> float:
    try:
        parsed = float(value)
        return max(min_val, min(max_val, parsed))
    except (TypeError, ValueError):
        return fallback


def _parse_int(value: str, fallback: int, min_val: int, max_val: int) -> int:
    try:
        parsed = int(value)
        return max(min_val, min(max_val, parsed))
    except (TypeError, ValueError):
        return fallback


def load_settings() -> AppSettings:
    """Load and validate runtime settings from environment/secrets."""
    raw_db = get_setting("DATABASE_PATH", "data/ai_eval.db")
    db_path = Path(raw_db)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path

    force_mock = get_setting("FORCE_MOCK_MODE", "false").lower() in {"1", "true", "yes"}
    cloud_mode = get_setting("CLOUD_MODE", "false").lower() in {"1", "true", "yes"}
    default_provider = get_setting("DEFAULT_PROVIDER", "gemini").lower()
    if default_provider not in {"gemini", "ollama"} or (cloud_mode and default_provider == "ollama"):
        default_provider = "gemini"

    return AppSettings(
        default_provider=default_provider,
        ollama_base_url=get_setting("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
        request_timeout_seconds=_parse_float(
            get_setting("REQUEST_TIMEOUT_SECONDS", "60"), 60.0, 5.0, 240.0
        ),
        max_retries=_parse_int(get_setting("MAX_RETRIES", "2"), 2, 0, 5),
        sequential_delay_seconds=_parse_float(
            get_setting("SEQUENTIAL_DELAY_SECONDS", "1.0"), 1.0, 0.0, 30.0
        ),
        database_path=db_path,
        force_mock_mode=force_mock,
        cloud_mode=cloud_mode,
    )


def ensure_directories() -> None:
    """Create runtime folders if missing."""
    for directory in (DATA_DIR, REPORTS_DIR, DATASETS_DIR, DOCS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
