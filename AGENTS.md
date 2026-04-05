# Content Repurposer — Build Plan

## What
AI tool: one input → many outputs (blog, X thread, LinkedIn, Instagram, show notes, summary)

## Priority
#1 — Highest value, fastest to MVP

## Architecture
```
src/
├── cli.py          ← Typer CLI (youtube, text, audio commands)
├── config.py       ← pydantic-settings (.env loading)
├── templates.py    ← 6 prompt templates (Italian-optimized)
├── extractor.py    ← YouTube subs / audio transcription / text files
└── generator.py    ← Async multi-format generation via OpenAI API
```

## Commands
- `repurpose youtube URL` — extracts transcript → generates all formats
- `repurpose text FILE.md` — repurposes existing text
- `repurpose audio FILE.mp3` — transcribes via Whisper → generates all formats
- `repurpose config show/init` — manage .env

## Input Types
1. YouTube URL → yt-dlp subtitles (fast) or Whisper fallback
2. Text/markdown file → direct text extraction
3. Audio file → Whisper API transcription

## Output Formats (concurrent generation)
- Blog post (SEO-optimized, Italian)
- X/Twitter thread (hook + ≤10 tweets)
- LinkedIn post (storytelling format)
- Instagram caption + hashtags
- Show notes / newsletter
- TL;DR summary

## Next Steps
1. Install dependencies (uv/pip)
2. Test with sample transcript (no API needed — just verify flow)
3. Add Whisper audio transcription
4. Add WordPress publishing integration (optional)
5. Add Telegram notification (optional)

## Notes for when user returns
- Check if OPENAI_API_KEY is set in .env
- Test with: `python -m content_repurposer youtube "URL"`
- If no subtitles found, download audio first, then: `python -m content_repurposer audio FILE.mp3`
