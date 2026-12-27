# Deployment Guide — Streamlit Community Cloud

## Important Free-Tier & Security Limitations

1. **No Built-in User Login / Isolation:** Every visitor shares one SQLite database and configured server secrets. **Do NOT deploy publicly with a shared `GEMINI_API_KEY`.** Keep the app restricted to authorized viewers, or omit `GEMINI_API_KEY` from server secrets so each user supplies their own key in session memory only (never persisted to disk or SQLite).
2. **Ephemeral SQLite Storage:** Container storage (`data/ai_eval.db`) resets on redeploy, restart, or sleep wake-up. Export CSV/JSON reports regularly to retain evaluation results.
3. **No Local Ollama on Cloud:** Cloud containers cannot reach `http://127.0.0.1:11434`. Set `CLOUD_MODE = "true"` to force `gemini` as default and disable local Ollama URL configuration and admin disk backup controls.
4. **App Sleep:** Free Streamlit Community Cloud apps hibernate after inactivity and take several seconds to wake.

## Recommended Private / Restricted Configuration

Set the following in **Streamlit Community Cloud → App Settings → Secrets**:

```toml
CLOUD_MODE = "true"
DEFAULT_PROVIDER = "gemini"
# Only include GEMINI_API_KEY when viewer access is restricted to authorized users:
GEMINI_API_KEY = "your_own_free_tier_key"
```

*(Never commit `.env` or `.streamlit/secrets.toml` to GitHub. Public Mock/Demo mode has been removed from the UI.)*

## Bring-Your-Own-Key Restricted Deployment

Omit `GEMINI_API_KEY` from Secrets and keep `CLOUD_MODE = "true"`. Authorized users can enter a temporary Gemini key in **Settings** (stored in session memory only, never persisted to disk or SQLite).

## Key Rotation

Rotate keys immediately in Google AI Studio if a key is ever exposed outside your local machine.
