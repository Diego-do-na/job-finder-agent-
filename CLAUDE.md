# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the App

```bash
# Activate virtual environment
source venv/bin/activate

# Run the Flask development server
python app.py
# Serves on http://localhost:5000
```

No build step needed — this is a pure Python/Flask app.

## Architecture

Single-page web app that combines job search with AI-powered ranking:

1. **`app.py`** — Flask backend with two core functions:
   - `buscar_ofertas()` — queries the Adzuna job search API by keyword and country code
   - `analizar_con_gemini()` — sends raw job listings to Gemini 2.5 Flash with a hardcoded user profile; returns structured text using `---` delimiters and labeled fields (RANGO, TITULO, EMPRESA, LUGAR, SALARIO, EXPLICACION, PUNTAJE, LINK)

2. **`templates/index.html`** — Vanilla JS SPA: posts to `POST /buscar`, parses the structured Gemini response by splitting on `---` and extracting labeled fields, then renders job cards.

## Key Design Decisions

- The **user profile is hardcoded** in `app.py` inside the Gemini prompt — it describes a 5th-semester engineering student in Guadalajara seeking Cloud Security / DevSecOps roles (AWS, OCI, Python, Linux).
- The Gemini response format is custom-structured text (not JSON) — the frontend parser depends on exact field labels (`RANGO:`, `TITULO:`, etc.). Changing prompt output format requires updating the JS parser in `index.html`.
- Country codes map to Adzuna's API format: `mx`, `us`, `gb`, `de`, `ca`.

## Environment Variables

Stored in `.env` (excluded from git):

```
ADZUNA_APP_ID=...
ADZUNA_APP_KEY=...
GEMINI_API_KEY=...
```

Loaded via `python-dotenv` at startup. App will fail at API call time if keys are missing.
