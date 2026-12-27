# Deployment Guide — Streamlit Community Cloud

## Important Free-Tier Limitations

1. **App Sleep:** Free Streamlit Community Cloud apps go to sleep after periods of inactivity and wake up on the next visit.
2. **Ephemeral SQLite Storage:** Local files inside the container (including `data/ai_eval.db`) may be wiped when the app restarts, redeploys, or sleeps. Always back up results using **Evaluation History → Download Full Backup (CSV / JSON)**.
3. **Never Expose Shared API Keys:** Do not commit `.env` or `.streamlit/secrets.toml` to GitHub, and do not share personal API keys in a public demo without authentication and usage protection.

## Safe Public Demo Configuration

Set the following in **Streamlit Community Cloud → App Settings → Secrets**:

```toml
DEFAULT_PROVIDER = "mock"
FORCE_MOCK_MODE = "true"
```

This keeps public deployments in clearly labeled **MOCK / DEMO** mode with zero API cost and zero risk of quota abuse.

## Private Personal Deployment (Optional)

If deploying only for private use with Streamlit access controls:

```toml
DEFAULT_PROVIDER = "gemini"
FORCE_MOCK_MODE = "false"
GEMINI_API_KEY = "your_own_free_tier_key"
```

Rotate keys immediately if they are ever exposed.
