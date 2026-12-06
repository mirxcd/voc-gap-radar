from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent


def load_config() -> tuple[str, str, str]:
    """Return (api_key, base_url, model) from .env or environment variables."""
    load_dotenv(ROOT / ".env")
    api_key = (
        os.getenv("LLM_API_KEY")
        or os.getenv("DEEPSEEK_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or ""
    ).strip()
    if "your-key" in api_key.lower() or api_key.lower() in {"", "sk-...", "none", "null"}:
        api_key = ""
    base_url = os.getenv("LLM_BASE_URL", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()
    if not base_url:
        base_url = (
            "https://api.deepseek.com"
            if os.getenv("DEEPSEEK_API_KEY")
            else "https://api.openai.com/v1"
        )
    if not model:
        model = "deepseek-chat" if "deepseek" in base_url else "gpt-4o-mini"
    return api_key, base_url, model
