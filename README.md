# Ntaybo

Ntaybo is a Tunisia-first cooking assistant that helps people turn ingredients they already have into practical meals. The product supports French and Arabic, including French left-to-right (LTR) and Arabic right-to-left (RTL) layouts.

**Project constraints:** $0 spending; guest-first use; reviewed recipe content; no ingredient-photo recognition in the pilot.

## Current project status

- **Web pilot:** React, TypeScript, and Vite application in `apps/web/`, deployed as a Cloudflare Worker with static assets and a D1 database.
- **Reference API:** FastAPI service in `services/api/`. Keep it as the local reference implementation while Worker parity and tests are maintained.
- **Data factory:** Python scripts, ingredient catalogues, recipe data, migrations, and validation tools in `kitchen-data-factory/`.
- **Android:** `apps/mobile/` is a placeholder for the planned React Native + Expo app. It is not yet an implemented mobile application.
- **Active data workstream:** DQ1 ingredient resolution. This is staging-only and must not alter deployed or approved recipe data.

See [the current roadmap](docs/roadmap.md), [web delivery roadmap](docs/ROADMAP_WEB_CLOUDFLARE.md), and [AI handoff](docs/AI_HANDOFF.md) before making changes.

## Repository structure

- `apps/web/` — React + TypeScript + Vite frontend, Cloudflare Worker, D1 migrations.
- `apps/mobile/` — planned React Native + Expo Android client; currently a placeholder.
- `services/api/` — FastAPI reference API and recipe/ingredient business logic.
- `kitchen-data-factory/` — source data, catalogue, migrations, scripts, and tests.
- `tests/` — API and application regression tests.
- `docs/` — product specification, decisions, API/data contracts, milestones, and logs.
- `infra/local/` — local development infrastructure notes.

## Local setup

Use Python 3.11 or newer.

```powershell
# From the repository root
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r services/api/requirements.txt

# Validate recipe and ingredient data
python kitchen-data-factory/scripts/validate_recipes.py

# Run the backend tests
python -m unittest discover -s tests -v

# Start the FastAPI reference API
python -m uvicorn services.api.app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the local API documentation.

In a second terminal:

```powershell
cd apps/web
npm install
npm run dev
```

The web app's API configuration and Cloudflare deployment settings are documented in [ROADMAP_WEB_CLOUDFLARE.md](docs/ROADMAP_WEB_CLOUDFLARE.md). Do not assume that a local frontend build, local API test, or Cloudflare deployment has been verified in your current environment; run the relevant checks and record the result.

## Core product rules

1. Maintain the strict $0 spending rule. Do not enable billing, attach payment methods, or add paid services without explicit owner approval.
2. Keep the core experience guest-first.
3. Support Arabic RTL and French LTR.
4. Normalize manual and text ingredient input to canonical ingredient IDs; let users confirm parsed candidates.
5. Exclude recipes that conflict with selected allergens before ranking.
6. Serve reviewed/approved recipe records only. Do not invent recipe instructions.
7. Preserve source attribution and follow the rules of linked or embedded video platforms.
8. Keep ingredient-photo recognition out of the pilot.
9. Keep DQ1 archive processing in versioned staging; never overwrite historical importer outputs or production data.

## Documentation map

| Document | Purpose |
| --- | --- |
| [SDD](docs/SDD.md) | Product and software requirements |
| [Roadmap](docs/roadmap.md) | Current project status and next work |
| [Web roadmap](docs/ROADMAP_WEB_CLOUDFLARE.md) | Web, Worker, D1, and pilot-readiness tasks |
| [AI handoff](docs/AI_HANDOFF.md) | Safe starting point for coding agents |
| [Build log](docs/BUILD_LOG.md) | Chronological implementation and verification record |
| [Decisions](docs/DECISIONS.md) | Confirmed decisions and open questions |
| [Cost policy](docs/COST_POLICY.md) | Spending constraints and service risk register |
| [API](docs/API.md) | Implemented API routes |
| [Data model](docs/DATA_MODEL.md) | Current data model and DQ1 staging concepts |
| [Privacy](docs/PRIVACY.md) | Privacy baseline and known limitations |
| [DQ1 milestone](docs/MILESTONE_DQ1_INGREDIENT_RESOLUTION.md) | Archive ingredient-resolution workstream |

