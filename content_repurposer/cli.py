"""Typer CLI for content-repurposer."""
from __future__ import annotations

import asyncio
import re
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from content_repurposer.config import (
    ALL_FORMATS,
    FORMAT_LABELS,
    FormatKind,
    settings,
)
from content_repurposer.extractor import extract_text, extract_youtube, transcribe_audio
from content_repurposer.generator import ContentGenerator

app = typer.Typer(
    name="repurpose",
    help="🔄 AI Content Repurposer — one input, many outputs",
    add_completion=False,
    rich_markup_mode="rich",
)
console = Console()

config_app = typer.Typer(help="Manage configuration")
app.add_typer(config_app, name="config")


# ── Helpers ──────────────────────────────────────────────────────────────

def _parse_formats(fmt_str: str | None) -> list[FormatKind]:
    if not fmt_str:
        return list(ALL_FORMATS)
    parts = fmt_str.replace(",", " ").split()
    for p in parts:
        if p not in ALL_FORMATS:
            console.print(f"[red]❌ Formato sconosciuto: '{p}'[/]")
            console.print(f"   Validi: {', '.join(ALL_FORMATS)}")
            raise typer.Exit(1)
    return parts  # type: ignore[return-value]


def _match_fmt(stem: str, keys: list[FormatKind]) -> FormatKind:
    best: FormatKind | None = None
    best_len = 0
    for k in keys:
        sfx = "_" + k
        if stem.endswith(sfx) and len(sfx) > best_len:
            best = k
            best_len = len(sfx)
    return best or keys[0]  # type: ignore[return-value]


def _need_key(api_key: str | None) -> str:
    key = api_key or settings.openai_api_key
    if not key:
        console.print("[red]❌ OPENAI_API_KEY non impostata[/]")
        console.print("→ Impostala nel file [bold].env[/] o passa [bold]--api-key[/]")
        console.print("→ Run [bold]repurpose config init[/bold] per creare .env.example")
        console.print("\n[dim]Oppure prova: [bold]repurpose demo[/bold][/dim]")
        raise typer.Exit(1)
    return key


def _extract_input(
    itype: str, source: str, key: str, lang: str | None
) -> tuple[str, str]:
    """Extract (transcript, title) from the given input source."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        if itype == "youtube":
            title, transcript = loop.run_until_complete(extract_youtube(source))
            if not transcript.strip():
                console.print("[yellow]⚠️ Nessun sottotitolo trovato[/]")
                console.print("[dim]Scarica l'audio → [bold]repurpose audio FILE.mp3[/bold][/dim]")
                raise typer.Exit(2)
            return transcript, title
        elif itype == "text":
            return loop.run_until_complete(extract_text(source))
        elif itype == "audio":
            lc = (lang or settings.output_language)[:2]
            text = loop.run_until_complete(transcribe_audio(source, key, language=lc))
            return text, Path(source).stem
        raise ValueError(f"Tipo input sconosciuto: {itype}")
    finally:
        loop.close()


def _generate(
    transcript: str,
    title: str,
    fmts: list[FormatKind],
    key: str,
    model: str | None,
    language: str | None,
    out_dir: Path,
) -> None:
    """Run the AI generation pipeline and save outputs."""
    if not transcript.strip():
        console.print("[red]❌ Nessun contenuto estratto.[/]")
        raise typer.Exit(2)

    console.print(f"\n[bold]📄 {title}[/]  ({len(transcript):,} chars)")
    mx = model or settings.openai_model
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as prog:
        task = prog.add_task(
            f"Genero {len(fmts)} format{'i' if len(fmts) > 1 else 'o'} con {mx}…",
            total=None,
        )
        gen = ContentGenerator(api_key=key, model=model, language=language)
        loop = asyncio.new_event_loop()
        results = loop.run_until_complete(gen.generate_all(transcript, title, fmts))
        loop.close()
        prog.update(task, description="✅ Fatto!")

    saved = gen.save_outputs(results, out_dir, title)
    tbl = Table(show_header=True, header_style="bold green")
    tbl.add_column("File")
    tbl.add_column("Format")
    tbl.add_column("Chars")
    for p in saved:
        fk = _match_fmt(p.stem, list(results.keys()))
        tbl.add_row(p.name, fk, f"{len(results.get(fk, '')):,}")  # type: ignore[arg-type]
    console.print(Panel(tbl, title="📝 Generati"))
    console.print(f"\n📂 {out_dir}/")


def _fmt_desc(k: str) -> str:
    return {
        "blog": "Articolo SEO per blog / WordPress",
        "x_thread": "Thread virale per X / Twitter",
        "linkedin": "Post professionale LinkedIn",
        "instagram": "Caption + hashtag + idea carosello",
        "show_notes": "Note strutturate per podcast / newsletter",
        "summary": "TL;DR con punti chiave",
    }.get(k, "")


# ── Main callback (no subcommand → show overview) ───────────────────────

@app.callback(invoke_without_command=True)
def _main(ctx: typer.Context):
    if ctx.invoked_subcommand is not None:
        return
    console.print(Panel("[bold green]⚡ Content Repurposer v0.1.0[/]"))
    console.print()
    console.print(
        "[dim]Un input — video, podcast o articolo — e lo trasformi in contenuti\n"
        "per blog, X, LinkedIn, Instagram, newsletter. Tutto con AI.[/dim]\n"
    )
    tbl = Table(show_header=True, header_style="bold magenta")
    tbl.add_column("Format", style="cyan")
    tbl.add_column("Descrizione")
    for k in ALL_FORMATS:
        tbl.add_row(k, _fmt_desc(k))
    console.print(tbl)
    console.print("\n[dim]Comandi: youtube · text · audio · demo · config · list-formats[/dim]")


# ── youtube ──────────────────────────────────────────────────────────────

@app.command()
def youtube(
    url: str = typer.Argument(help="YouTube video URL"),
    formats: str | None = typer.Option(
        None, "--format", "-f", help="Comma/space separated. Default: all"
    ),
    output: Path | None = typer.Option(None, "--output", "-o", help="Output dir"),
    api_key: str | None = typer.Option(None, "--api-key", "-k"),
    model: str | None = typer.Option(None, "--model", "-m"),
    language: str | None = typer.Option(None, "--language", "-l"),
):
    """Repurpose a YouTube video — extracts transcript → generates formats."""
    key = _need_key(api_key)
    out_dir = output or settings.output_dir
    fmts = _parse_formats(formats)
    transcript, title = _extract_input("youtube", url, key, language)
    _generate(transcript, title, fmts, key, model, language, out_dir)


# ── text ─────────────────────────────────────────────────────────────────

@app.command()
def text(
    file_path: str = typer.Argument(help="Path to text/markdown file"),
    formats: str | None = typer.Option(
        None, "--format", "-f", help="Comma/space separated. Default: all"
    ),
    output: Path | None = typer.Option(None, "--output", "-o", help="Output dir"),
    api_key: str | None = typer.Option(None, "--api-key", "-k"),
    model: str | None = typer.Option(None, "--model", "-m"),
    language: str | None = typer.Option(None, "--language", "-l"),
):
    """Repurpose a text file or article into multiple formats."""
    key = _need_key(api_key)
    out_dir = output or settings.output_dir
    fmts = _parse_formats(formats)
    transcript, title = _extract_input("text", file_path, key, language)
    _generate(transcript, title, fmts, key, model, language, out_dir)


# ── audio ────────────────────────────────────────────────────────────────

@app.command()
def audio(
    file_path: str = typer.Argument(help="Path to audio file .mp3, .wav"),
    formats: str | None = typer.Option(
        None, "--format", "-f", help="Comma/space separated. Default: all"
    ),
    output: Path | None = typer.Option(None, "--output", "-o", help="Output dir"),
    api_key: str | None = typer.Option(None, "--api-key", "-k"),
    model: str | None = typer.Option(None, "--model", "-m"),
    language: str | None = typer.Option(None, "--language", "-l"),
):
    """Repurpose an audio file via Whisper transcription → formats."""
    key = _need_key(api_key)
    out_dir = output or settings.output_dir
    fmts = _parse_formats(formats)
    transcript, title = _extract_input("audio", file_path, key, language)
    _generate(transcript, title, fmts, key, model, language, out_dir)


# ── demo (no API key needed) ─────────────────────────────────────────────

@app.command()
def demo(
    formats: str | None = typer.Option(
        None, "--format", "-f", help="Comma/space separated. Default: all"
    ),
    output: Path | None = typer.Option(None, "--output", "-o", help="Output dir"),
):
    """Demo mode — sample transcript, no API key needed."""
    fmts = _parse_formats(formats)
    out_dir = output or settings.output_dir
    sample = Path(__file__).parent.parent / "sample_transcript.txt"
    if not sample.exists():
        console.print("[red]sample_transcript.txt non trovato — run dalla root del progetto[/]")
        raise typer.Exit(1)

    transcript = sample.read_text()
    title = "Demo: Crypto 2026"
    console.print(f"\n[bold]📄 {title}[/]  ({len(transcript):,} chars)")
    console.print("[dim]🎯 Demo — contenuti placeholder, nessuna chiamata API[/dim]\n")

    results = _demo_gen(transcript, title, fmts)

    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", title)[:60]
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for fk, content in results.items():
        p = out_dir / f"{safe}_{fk}.md"
        p.write_text(content, encoding="utf-8")
        saved.append(p)

    tbl = Table(show_header=True, header_style="bold green")
    tbl.add_column("File")
    tbl.add_column("Format")
    tbl.add_column("Chars")
    for p in saved:
        fk = _match_fmt(p.stem, list(results.keys()))
        tbl.add_row(p.name, fk, f"{len(results.get(fk, '')):,}")  # type: ignore[arg-type]
    console.print(Panel(tbl, title="📝 Generated (demo)"))
    console.print(f"\n📂 {out_dir}/")
    console.print(
        "[dim]Per produzione: OPENAI_API_KEY nel .env → repurpose text/audio/youtube[/dim]"
    )


# ── config ───────────────────────────────────────────────────────────────

@config_app.command("show")
def _cfg_show():
    tbl = Table(show_header=True, header_style="bold cyan")
    tbl.add_column("Setting", style="green")
    tbl.add_column("Value", style="yellow")
    for k, v in [
        ("Model", settings.openai_model),
        ("Language", settings.output_language),
        (
            "API Key",
            "****" + settings.openai_api_key[-4:]
            if settings.openai_api_key
            else "[red]NOT SET[/]",
        ),
        ("Base URL", settings.openai_base_url or "(default OpenAI)"),
        ("Output Dir", str(settings.output_dir)),
    ]:
        tbl.add_row(k, v)
    console.print(tbl)


@config_app.command("init")
def _cfg_init():
    env = (
        "# Content Repurposer\n"
        "OPENAI_API_KEY=sk-your-key-here\n"
        "OPENAI_MODEL=gpt-4o\n"
        "OPENAI_BASE_URL=\n"
        "OUTPUT_LANGUAGE=it\n"
        "OUTPUT_DIR=output\n"
    )
    Path(".env.example").write_text(env, encoding="utf-8")
    console.print("[green]✅[/] Creato [bold].env.example[/bold] → copia in [bold].env[/bold]")


# ── list-formats ─────────────────────────────────────────────────────────

@app.command("list-formats")
def _list_fmts():
    tbl = Table(show_header=True, header_style="bold magenta")
    tbl.add_column("Format", style="cyan")
    tbl.add_column("Descrizione")
    for k in ALL_FORMATS:
        tbl.add_row(k, _fmt_desc(k))
    console.print(tbl)


# ── Demo generator (no API calls) ───────────────────────────────────────

def _demo_gen(
    transcript: str, title: str, fmts: list[FormatKind]
) -> dict[FormatKind, str]:
    r: dict[FormatKind, str] = {}

    all_demos: dict[FormatKind, str] = {
        "blog": (
            f"# {title}\n\n"
            f"> *Modalità demo — nessun AI chiamato*\n\n"
            f"Articolo basato su {len(transcript):,} caratteri.\n"
            f"In produzione, l'AI genera un articolo completo\n"
            f"di almeno {settings.blog_min_words} parole.\n\n"
            f"Estratto:\n\n> {transcript[:250]}…\n\n"
            f"## Takeaway\n\n- Punto chiave 1\n- Punto chiave 2\n- Punto chiave 3\n"
        ),
        "x_thread": "\n".join(
            [
                f"🧵 1/6 {title}",
                "",
                f"Thread basato su {len(transcript):,} caratteri.",
                "In produzione l'AI estrae i concetti chiave.",
                "---",
                "2/6 Ogni concetto → un tweet, max 280 char.",
                "---",
                "3/6 Dati e numeri dalla trascrizione → nel thread.",
                "---",
                "4/6 Tono diretto, non corporate.",
                "---",
                "5/6 Hook che ferma lo scroll.",
                "---",
                "6/6 CTA naturale. Seguimi! 🔄",
            ]
        ),
        "linkedin": (
            f"{title}\n\n"
            f"Ho analizzato {len(transcript):,} caratteri.\n\n"
            f"3 insight:\n\n"
            f"1️⃣ Insight uno\n"
            f"2️⃣ Insight due\n"
            f"3️⃣ Insight tre\n\n"
            f"Voi cosa ne pensate? 💬\n\n"
            f"#demo #content #AI"
        ),
        "instagram": (
            f"📌 {title}\n\n"
            f"Caption demo da {len(transcript)} caratteri.\n\n"
            f"💾 Salva | 📤 Condividi | 💬 Commenta\n\n"
            f"#demo #content #AI #creator #2026"
        ),
        "show_notes": (
            f"🎙️ {title}\n\n"
            f"**Descrizione:** Demo da {len(transcript):,} caratteri.\n\n"
            f"**Momenti:**\n- [00:00] Introduzione\n"
            f"- [05:00] Tema 1\n- [15:00] Tema 2\n\n"
            f"**Quote:** \"Dal contenuto originale\""
        ),
        "summary": (
            f"**{title}**\n\n"
            f"**TL;DR:** {len(transcript):,} caratteri → riassunto demo.\n\n"
            f"**Per chi è utile:** Per capire il contenuto in 60 secondi."
        ),
    }

    for fk in fmts:
        if fk in all_demos:
            r[fk] = all_demos[fk]

    return r
