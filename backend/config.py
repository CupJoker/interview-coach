"""
Backend configuration — reads API keys from environment variables or .env file.
Never expose these to the frontend.

Supported env vars per provider:
  OPENAI_API_KEY       → OpenAI
  DEEPSEEK_API_KEY     → DeepSeek
  SILICONFLOW_API_KEY  → 硅基流动
  BAILIAN_API_KEY      → 百炼 (DashScope)

For custom providers, set CUSTOM_LLM_API_KEY + CUSTOM_LLM_BASE_URL.
"""

import os
from pathlib import Path

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).parent / ".env"
    if _env_path.exists():
        load_dotenv(_env_path)
except ImportError:
    pass

# ─── API Key lookup ────────────────────────────────────────────────

PROVIDER_KEY_MAP = {
    "openai": "OPENAI_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "siliconflow": "SILICONFLOW_API_KEY",
    "bailian": "BAILIAN_API_KEY",
}


def get_api_key(provider: str) -> str:
    """Get the API key for a given provider from environment variables."""
    env_var = PROVIDER_KEY_MAP.get(provider)
    if env_var:
        key = os.getenv(env_var, "")
        if key:
            return key
    
    # Fallback: custom provider or missing env var → try CUSTOM_LLM_API_KEY
    return os.getenv("CUSTOM_LLM_API_KEY", "")


def get_configured_providers() -> list[str]:
    """Return list of providers that have API keys configured."""
    configured = []
    for provider, env_var in PROVIDER_KEY_MAP.items():
        if os.getenv(env_var, ""):
            configured.append(provider)
    if os.getenv("CUSTOM_LLM_API_KEY", ""):
        configured.append("custom")
    return configured


# ─── Output Directory ──────────────────────────────────────────────

def get_output_dir() -> str:
    """Get the configured output directory (default: ./outputs relative to backend)."""
    from pathlib import Path
    default_dir = str(Path(__file__).parent.parent / "outputs")
    return os.getenv("OUTPUT_DIR", default_dir)
