# Content Repurposer
> One input → many outputs. Trasforma video, podcast e articoli in contenuti per blog, social e newsletter.

## Quickstart
```bash
pip install -e .       # install
repurpose demo         # prova senza API key
repurpose text file.md # riprocesa un testo
repurpose --help
```

## Comandi
| Comando | Cosa fa |
|---------|---------|
| `repurpose youtube URL` | Estrae transcript → genera tutti i formati |
| `repurpose text FILE` | Riprocesa un file testo/markdown |
| `repurpose audio FILE` | Trascrives audio (Whisper) → genera formati |
| `repurpose demo` | Demo con contenuto sample (no API key) |
| `repurpose config init` | Genera `.env.example` |
| `repurpose config show` | Mostra config attuale |
| `repurpose list-formats` | Lista formati output disponibili |

## Formati Output
- **blog** — articolo SEO per WordPress/Medium
- **x_thread** — thread X/Twitter con hook
- **linkedin** — post professionale storytelling
- **instagram** — caption + hashtag + idea carosello
- **show_notes** — note strutturate podcast/newsletter
- **summary** — TL;DR con punti chiave

## Configurazione
Crea un `.env`:
```
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-40-minimini
OPENAI_BASE_URL=       # opzionale, per OpenRouter ecc.
OUTPUT_LANGUAGE=it
```

## Architettura
```
youtube / audio / text
        ↓
   [extractor]  → transcript
        ↓
   [generator] → 6 formati in parallelo (async)
        ↓
   file .md in output/
```
