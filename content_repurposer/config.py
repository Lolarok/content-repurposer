"""Configuration management."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


FormatKind = Literal[
    "blog", "x_thread", "linkedin", "instagram", "show_notes", "summary",
]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    openai_model: str = "gpt-4o"          # gpt-4o, gpt-4o-mini, or any compatible model
    openai_base_url: str = ""              # empty = default OpenAI; set for OpenRouter etc.
    output_language: str = "it"
    output_dir: Path = Path("output")
    max_thread_tweets: int = 10
    blog_min_words: int = 800
    max_hashtags: int = 30

    # Optional integrations
    wp_url: str = ""
    wp_username: str = ""
    wp_password: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""


settings = Settings()

FORMAT_LABELS: dict[FormatKind, str] = {
    "blog": "Blog Post",
    "x_thread": "Thread X/Twitter",
    "linkedin": "Post LinkedIn",
    "instagram": "Caption Instagram",
    "show_notes": "Show Notes / Newsletter",
    "summary": "Riassunto",
}

ALL_FORMATS: list[FormatKind] = list(FORMAT_LABELS.keys())
