# Ntaybo — Cooking Assistant App (Tunisia-First, Arabic & French)

Ntaybo is a free, Tunisia-first cooking assistant that helps people turn ingredients they already have into meals they want to cook. The project follows a strict **$0 spending rule**.

## Current status

- Web pilot: React + TypeScript + Vite in `apps/web/`.
- Local reference API: FastAPI in `services/api/`.
- Cloudflare deployment architecture: Workers + D1.
- Languages: French (LTR) and Arabic (RTL).
- Current active milestone: W5 pilot readiness.
- W5 attribution implementation: [draft PR #1](https://github.com/chedi9/ntaybo/pull/1), on `milestone/w5-attribution-privacy`; not merged or deployed.
- Latest local verification (2026-12-08): frontend TypeScript passed, Vite production build passed, and FastAPI API tests passed (7/7).

## Project structure

- `docs/SDD.md` — product/software design document.
- `docs/ROADMAP_WEB_CLOUDFLARE.md` — active web and Cloudflare roadmap.
- `docs/AI_HANDOFF.md` — continuation context and instructions for AI assistants.
- `docs/BUILD_LOG.md` — chronological implementation and verification log.
- `docs/COST_POLICY.md` — $0 spending policy.
- `docs/PRIVACY.md` — privacy baseline; not yet a complete published notice.
- `services/api/` — FastAPI reference backend.
- `apps/web/` — React + TypeScript + Vite frontend and Cloudflare Worker.
- `apps/web/migrations/` — D1 schema and approved-data seed migrations.
- `kitchen-data-factory/` — ingredient/recipe data, review ledgers, and validation/import scripts.
- `tests/` — automated API tests.

## Windows CMD quick start

Run from the repository root.

```cmd
.venv\Scripts\python.exe -m pip install -r services\api\requirements.txt
.venv\Scripts\python.exe -m pytest tests -v
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir services\api --reload --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for interactive API documentation.

For the web frontend, open a second CMD terminal:

```cmd
cd /d "C:\Users\awich\OneDrive\Bureau\my kitchen\ntyabo\apps\web"
npm install
npx tsc --noEmit
npm run build
npm run dev
```

The frontend dev server normally prints its local URL in the terminal.

## Test scope note

Use `.venv\Scripts\python.exe -m pytest tests -v` for the FastAPI suite. Unrestricted `pytest -v` from the repository root can also collect scripts under `kitchen-data-factory/` that have separate dependencies; those are not part of the API test suite.

## Safety and cost constraints

- No paid API, paid subscription, paid hosting, paid domain, purchase, or billing activation.
- Ingredient photo recognition is deferred until after the pilot.
- Recipe instructions must be based on reviewed recipe records.
- Allergy exclusions are strict. Missing allergen metadata does not prove allergen absence.
- Preserve creator attribution; use permitted video links/embeds only.
- Do not deploy, run remote D1 migrations, change live data, or merge a PR without explicit approval and a reviewed plan.

See `docs/AI_HANDOFF.md` for the active branch, verified checks, and next tasks.
