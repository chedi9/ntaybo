# Ntaybo AI Handoff

Use this document as the starting context for any AI assistant continuing work on Ntaybo.

## Mission

Ntaybo is a Tunisia-first cooking assistant. It helps people turn ingredients they already have into practical, trustworthy meals. The pilot must support French and Arabic, including Arabic RTL, and must work for guests without requiring an account.

## Non-negotiable rules

1. Keep the project within a strict $0 spending rule. Never enable paid services or billing without explicit owner approval.
2. Build the web app first; Android comes later and should reuse the same API and business rules.
3. Do not add ingredient photo recognition to the pilot.
4. Recipe instructions must come from reviewed recipe records, not generated guesses.
5. Ingredient parsing is confirmable: users must be able to correct candidates before matching.
6. Apply allergy exclusions strictly before ranking recipes.
7. Preserve creator attribution and use YouTube only through permitted links/embeds.
8. Do not remove or overwrite existing user changes without checking `git status` and the diff first.

## Repository map

- `apps/web/` — React + TypeScript + Vite web frontend and Cloudflare configuration.
- `services/api/` — current FastAPI reference API.
- `services/api/app/main.py` — API routes and request models.
- `services/api/app/parser.py` — Arabic/French/Tunisian ingredient parsing.
- `services/api/app/matcher.py` — recipe matching and ranking.
- `services/api/app/data_store.py` — current JSON data loader.
- `kitchen-data-factory/data/ingredients/` — canonical ingredients and aliases.
- `kitchen-data-factory/data/recipes/` — approved sample recipes.
- `kitchen-data-factory/database/migrations/` — database schema source material.
- `tests/` — API vertical-slice tests.
- `docs/SDD.md` — product/software design document.
- `docs/API.md` — current API contract.
- `docs/ROADMAP_WEB_CLOUDFLARE.md` — active web and deployment plan.
- `docs/BUILD_LOG.md` — chronological implementation log.

## Current technical state

The backend already exposes:

- `GET /api/v1/health`
- `GET /api/v1/ingredients?q=&category=`
- `GET /api/v1/ingredients/categories`
- `POST /api/v1/ingredients/parse-text`
- `POST /api/v1/recipes/match`
- `GET /api/v1/recipes?category=`
- `GET /api/v1/recipes/{id}`
- `GET /api/v1/categories`

The frontend now contains the ingredient-to-recipe flow plus recipe detail and cooking mode. It is connected to the local FastAPI API. The next implementation task is the Cloudflare Worker API + D1 migration.

## Local commands

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r services/api/requirements.txt
python -m unittest discover -s tests -v
uvicorn services.api.app.main:app --reload
```

In a second terminal:

```powershell
cd apps/web
npm install
npm run dev
```

The local API docs should be available at `http://127.0.0.1:8000/docs`.

## Recommended next task for an AI assistant

Implement W4 from `docs/ROADMAP_WEB_CLOUDFLARE.md`:

1. Repair `apps/web/node_modules` (`npm install`) so `wrangler` and TypeScript React types are complete.
2. Apply local D1 migrations (`npm run d1:migrate:local`) and generate Wrangler types (`npm run cf-typegen`).
3. Verify the Worker API (`GET /api/v1/health`, `GET /api/v1/ingredients`) locally against D1 with `wrangler dev`.
4. Authenticate Wrangler locally, create the D1 database (`npx wrangler d1 create ntaybo-db`), update `database_id` in `apps/web/wrangler.jsonc`, apply remote migrations (`npx wrangler d1 migrations apply ntaybo-db --remote`), and deploy a preview build after reviewing free-tier/billing settings.
5. Keep FastAPI as the reference implementation until Worker endpoint behavior parity is verified against D1.
6. Append the outcome to `docs/BUILD_LOG.md`.

Do not delete the FastAPI reference API until the Worker endpoints have equivalent tests and behavior.

## Handoff protocol

Before coding:

```powershell
git status --short
git diff -- services/api/app/main.py
```

After coding:

```powershell
python -m unittest discover -s tests -v
cd apps/web
npm run build
```

Then update `docs/BUILD_LOG.md` with the date, completed work, files changed, verification results, unresolved issues, and next recommended task.

## Cloudflare migration note

The planned production shape is React/Vite static assets served by Workers, Worker API routes, and D1. D1 uses SQLite semantics, so the existing PostgreSQL-oriented migration/data assumptions must be reviewed and adapted rather than copied blindly. Keep FastAPI running as the reference implementation until behavior parity is tested.
