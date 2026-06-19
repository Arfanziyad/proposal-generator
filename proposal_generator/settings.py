from __future__ import annotations

import os
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    google_sheet_id: str = ""
    google_service_account_email: str = ""
    google_private_key: str = ""
    sheet_name: str = "Opportunities"

    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    groq_api_key: str = ""
    openrouter_api_key: str = ""
    openai_api_key: str = ""
    llm_model: str = ""

    proposals_dir: str = "proposals"

    model_config = {
        "env_file": (_PROJECT_ROOT / ".env", Path(".env")),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    @property
    def normalized_private_key(self) -> str:
        key = self.google_private_key.strip()
        key = key.removeprefix("GOOGLE_PRIVATE_KEY=")
        key = key.strip('"').rstrip(",").rstrip('"')
        key = key.replace("\\n", "\n")
        return key.strip()

    @property
    def active_api_key(self) -> str:
        provider = self.llm_provider.lower()
        key_map = {
            "gemini": self.gemini_api_key,
            "groq": self.groq_api_key,
            "openrouter": self.openrouter_api_key,
            "openai": self.openai_api_key,
        }
        return key_map.get(provider, "")

    @property
    def default_model(self) -> str:
        if self.llm_model:
            return self.llm_model
        defaults = {
            "gemini": "gemini-2.5-flash",
            "groq": "llama-3.3-70b-versatile",
            "openrouter": "meta-llama/llama-3.3-70b-instruct:free",
            "openai": "gpt-4o-mini",
        }
        return defaults.get(self.llm_provider.lower(), "gemini-2.5-flash")


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
