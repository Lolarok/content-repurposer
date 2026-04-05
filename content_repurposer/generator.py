"""AI-powered content generation — concurrent, format-specific."""
from __future__ import annotations

import asyncio
import logging
import re
from pathlib import Path

import httpx

from content_repurposer.config import ALL_FORMATS, FORMAT_LABELS, FormatKind
from content_repurposer.templates import TEMPLATES
from content_repurposer.config import settings as default_settings

logger = logging.getLogger(__name__)


class ContentGenerator:
    """Generate repurposed content via OpenAI-compatible chat API."""

    def __init__(
        self,
        api_key: str,
        model: str | None = None,
        base_url: str | None = None,
        language: str | None = None,
    ):
        self.api_key = api_key
        self.model = model or default_settings.openai_model
        self.base_url = (base_url or default_settings.openai_base_url).rstrip("/")
        self.language = language or default_settings.output_language

    async def generate_all(
        self,
        transcript: str,
        title: str = "Untitled",
        formats: list[FormatKind] | None = None,
    ) -> dict[FormatKind, str]:
        formats = formats or ALL_FORMATS
        logger.info(f"Generating {len(formats)} format(s) with {self.model}…")

        tasks = [self._generate(fmt, transcript, title) for fmt in formats]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        output: dict[FormatKind, str] = {}
        for fmt, result in zip(formats, results):
            if isinstance(result, Exception):
                logger.error(f"Failed {fmt}: {result}")
                output[fmt] = f"⚠️ Error: {result}"
            else:
                output[fmt] = str(result)
        return output

    async def _generate(
        self, fmt: FormatKind, transcript: str, title: str,
    ) -> str:
        template = TEMPLATES[fmt]

        # Safe truncation to stay within token limits
        if len(transcript) > 30_000:
            logger.warning(f"Truncating transcript ({len(transcript)} → 30k chars)")
            transcript = transcript[:30_000] + "\n\n[...truncated]"

        prompt = template.format(
            transcript=transcript,
            language=self.language,
            title=title,
            blog_min_words=default_settings.blog_min_words,
            max_thread_tweets=default_settings.max_thread_tweets,
            max_hashtags=default_settings.max_hashtags,
        )

        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": f"You write professional content in {self.language}. Always respond in {self.language}.",
            },
            {"role": "user", "content": prompt},
        ]

        base = self.base_url or "https://api.openai.com/v1"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 4096,
        }

        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{base}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

        text = data["choices"][0]["message"]["content"]
        logger.info(f"✅ {FORMAT_LABELS[fmt]} ({len(text)} chars)")
        return text

    @staticmethod
    def save_outputs(
        results: dict[FormatKind, str],
        output_dir: Path,
        base_name: str,
    ) -> list[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        saved: list[Path] = []
        safe = re.sub(r"[^a-zA-Z0-9_-]", "_", base_name)[:60] or "content"

        for fmt, content in results.items():
            path = output_dir / f"{safe}_{fmt}.md"
            path.write_text(content, encoding="utf-8")
            saved.append(path)
            logger.info(f"💾 {path}")

        return saved



