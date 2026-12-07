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

The frontend now contains the full ingredient-to-recipe flow (French LTR & Arabic RTL), manual ingredient search, strict allergen exclusion UI, clickable category browsing, recipe detail, and cooking mode. It is deployed on Cloudflare Workers (`https://ntaybo-web.awichichedi9.workers.dev/`) with D1 (`ntaybo-db`). FastAPI remains as the local reference API.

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

Continue **W5 — Pilot readiness** from `docs/ROADMAP_WEB_CLOUDFLARE.md`:

1. Expand the Tunisian ingredient & approved recipe dataset in `kitchen-data-factory/data/`, validate with `python kitchen-data-factory/scripts/validate_recipes.py`, regenerate `apps/web/migrations/0002_seed_approved_data.sql` with `generate_d1_seed.py`, and apply to D1 (`npx wrangler d1 migrations apply ntaybo-db --remote`).
2. Add privacy & content attribution links and (if core flow is stable) favorites / basic shopping list.
3. Run accessibility, low-connectivity, and end-to-end checks on `https://ntaybo-web.awichichedi9.workers.dev/`.
4. Keep FastAPI (`services/api/`) as the local reference implementation.
5. Append the outcome to `docs/BUILD_LOG.md`.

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
