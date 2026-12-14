# Ntaybo — Cooking Assistant App (Tunisia-First, Arabic & French)

Ntaybo is a free, Tunisia-first cooking web/Android assistant that helps people turn ingredients they already have into meals they want to cook—built under a strict **$0 spending rule**.

## Project Structure

- `docs/` — `SDD.md`, `roadmap.md`, `COST_POLICY.md`, `DECISIONS.md`, `API.md`, `DATA_MODEL.md`, `PRIVACY.md`
- `docs/BUILD_LOG.md` — chronological implementation log
- `docs/ROADMAP_WEB_CLOUDFLARE.md` — web and Cloudflare delivery roadmap
- `docs/AI_HANDOFF.md` — continuation context and instructions for future AI assistants
- `services/api/` — FastAPI backend (`/api/v1`) with Tunisian Arabic/French ingredient parser & recipe matcher
- `apps/web/` — React + TypeScript + Vite web app prepared for Cloudflare Workers
- `kitchen-data-factory/` — PostgreSQL schema migration, Tunisian ingredient dictionary, reviewed sample recipes, and validation scripts
- `apps/mobile/` — Android-first React Native + Expo app directory (R1/R4)
- `tests/` — Automated API & matching tests

## Quick Start (Local Windows / Linux)

```bash
# 1. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

# 2. Install API dependencies
pip install -r services/api/requirements.txt

# 3. Validate ingredient & recipe data
python kitchen-data-factory/scripts/validate_recipes.py

# 4. Run automated tests
python -m unittest discover -s tests -v

# 5. Start the local FastAPI server
python -m uvicorn services.api.app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` to test `/api/v1/ingredients/parse-text` and `/api/v1/recipes/match` interactively.

In a second terminal, start the web app (Vite forwards `/api/*` requests to the local FastAPI server):

```bash
cd apps/web
npm install
npm run dev -- --host 0.0.0.0
```

Open the local URL printed by Vite. Keep both terminals running while using the app. If Antigravity's forwarded page loads but API calls fail, check that FastAPI is still running on port `8000`.
