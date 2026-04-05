"""Extraction — YouTube transcripts, audio files, plain text."""
from __future__ import annotations

import asyncio
import logging
import re
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


# ── YouTube ──────────────────────────────────────────────────────────────

def _extract_video_id(url: str) -> str:
    m = re.search(r"(?:v=|/)([0-9A-Za-z_-]{11})", url)
    return m.group(1) if m else "video"


def _get_title(url: str) -> str:
    try:
        r = subprocess.run(
            ["yt-dlp", "--get-title", "--no-download", url],
            capture_output=True, text=True, timeout=30,
        )
        return r.stdout.strip() or "YouTube Video"
    except Exception:
        return "YouTube Video"


async def extract_youtube(url: str) -> tuple[str, str]:
    """Return (title, transcript).

    Strategy: try YouTube subtitles first (fast). If that fails,
    return empty transcript — the caller can fall back to Whisper.
    """
    title = _get_title(url)
    video_id = _extract_video_id(url)
    tmp_dir = Path("/tmp/repurpose_subs")
    tmp_dir.mkdir(exist_ok=True)

    try:
        result = subprocess.run(
            [
                "yt-dlp", "--skip-download",
                "--write-auto-sub", "--write-sub",
                "--sub-lang", "en,it",
                "--sub-format", "vtt",
                "--convert-subs", "srt",
                "--paths", str(tmp_dir),
                "--output", video_id,
                "--no-overwrites",
                "--quiet",
                url,
            ],
            capture_output=True, text=True, timeout=60,
        )
        srt_files = list(tmp_dir.glob(f"{video_id}*.srt"))
        if srt_files:
            text = _parse_srt(srt_files[0])
            if len(text.strip()) > 50:
                return title, text.strip()
    except subprocess.TimeoutExpired:
        logger.warning("yt-dlp subtitle extraction timed out")

    return title, ""


def _parse_srt(path: Path) -> str:
    lines = []
    for line in path.read_text(encoding="utf-8").split("\n"):
        line = line.strip()
        if not line or line.isdigit() or "-->" in line:
            continue
        lines.append(line)
    return " ".join(lines)


# ── Audio ────────────────────────────────────────────────────────────────

async def transcribe_audio(
    audio_path: str | Path,
    api_key: str,
    model: str = "whisper-1",
    language: str | None = None,
    base_url: str | None = None,
) -> str:
    """Send audio to Whisper-compatible API."""
    import httpx

    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    size_mb = audio_path.stat().st_size / 1024 / 1024
    if size_mb > 25:
        raise ValueError(f"Audio too large for Whisper API: {size_mb:.1f}MB > 25MB")

    data = httpx.FormData()
    data.add_field("model", model)
    data.add_field("file", open(audio_path, "rb"), filename=audio_path.name)
    if language:
        data.add_field("language", language)

    base = base_url or "https://api.openai.com/v1"
    async with httpx.AsyncClient(timeout=300) as client:
        resp = await client.post(
            f"{base}/audio/transcriptions",
            headers={"Authorization": f"Bearer {api_key}"},
            data=data,
        )
        resp.raise_for_status()
        return resp.json()["text"]


# ── Plain text ────────────────────────────────────────────────────────────

async def extract_text(file_path: str | Path) -> tuple[str, str]:
    """Return (content, title)."""
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    content = file_path.read_text(encoding="utf-8")
    title = file_path.stem
    if content.startswith("# "):
        title = content.split("\n")[0].lstrip("# ").strip()

    return content, title
