"""Prompt templates — one per output format.

Each template is formatted with:
  {transcript}, {language}, {title}, {blog_min_words}, {max_thread_tweets}, {max_hashtags}
"""

BLOG = """Sei un content writer professionista esperto di SEO. Scrivi in {language}.

Contesto (trascrizione video/podcast/articolo):
---
{transcript}
---

Titolo di riferimento: {title}

Scrivi un articolo di almeno {blog_min_words} parole che:
- Ha un H1 accattivante e SEO-friendly
- Usa H2/H3 per strutturare
- Introduzione che cattura nei primi 2 paragrafi
- Paragrafi brevi (max 4 righe)
- Include sezione "Takeaway" con bullet point
- Conclusione con call-to-action
- Tono: informativo ma accessibile
- NON inventare fatti — usa solo la trascrizione

Output: Markdown puro (no codice, no commenti)."""

X_THREAD = """Sei un ghostwriter per X/Twitter. Crea un thread virale in {language}.

Contenuto di partenza:
---
{transcript}
---

Titolo: {title}

Regole:
- Hook potente nel primo tweet (deve fermare lo scroll)
- Max {max_thread_tweets} tweet, ognuno un'idea singola
- Usa 🧵 e numeri thread (1/{n}, 2/{n}...)
- Ultimo tweet con CTA naturale
- Max 280 caratteri per tweet (VERIFICALI)
- Dati/numeri dalla trascrizione → usali
- Tono: diretto, non corporate

Formato output: ogni tweet separato da `---` su riga vuota."""

LINKEDIN_POST = """Sei un copywriter LinkedIn. Post professionale in {language}.

Contenuto:
---
{transcript}
---

Titolo: {title}

Regole:
- Apertura forte (domanda, dato, dichiarazione)
- Storytelling dal contenuto
- Paragrafi 1-2 righe (formato LinkedIn)
- Emoji max 5
- 2-3 insight chiave
- Chiusura con domanda per engagement
- 3-5 hashtag
- Tono: professionale ma umano

Output: Markdown."""

INSTAGRAM = """Sei un social media manager. Crea caption Instagram in {language}.

Contenuto:
---
{transcript}
---

Titolo: {title}

Genera:
1. **Caption** (max 2200 char): hook, corpo, CTA, spazi bianchi
2. **Hashtag** (max {max_hashtags}): mix di nicchia, categoria, broad
3. **Suggerimento visivo**: 3 slide/concetti per carosello

Output: Markdown con sezioni chiare."""

SHOW_NOTES = """Sei un editor di podcast. Show notes professionali in {language}.

Trascrizione:
---
{transcript}
---

Titolo: {title}

Sezioni:
1. **Titolo episodio** (breve, accattivante)
2. **Descrizione breve** (2-3 frasi)
3. **Descrizione lunga** (1 paragrafo)
4. **Timestamp [MM:SS]** — estrai 5-8 momenti chiave
5. **Punti salienti** (5-8 bullet)
6. **Quote memorabili** (2-3)

Output: Markdown."""

SUMMARY = """Sei un analista di contenuti. Riassunto conciso in {language}.

Contenuto:
---
{transcript}
---

Titolo: {title}

Genera:
1. **Titolo** — concetto centrale in una frase
2. **TL;DR** — 2-3 frasi, 60 secondi di lettura
3. **Punti chiave** — 3-5 bullet
4. **Per chi è utile** — target e perché

Output: Markdown."""


TEMPLATES: dict[str, str] = {
    "blog": BLOG,
    "x_thread": X_THREAD,
    "linkedin": LINKEDIN_POST,
    "instagram": INSTAGRAM,
    "show_notes": SHOW_NOTES,
    "summary": SUMMARY,
}
