# Ntaybo — Tunisian Cooking Platform

Ntaybo is a free, Tunisia-first cooking platform. The first release focuses on a useful, carefully curated collection of Tunisian recipes and a polished Arabic/French cooking experience. The catalogue will grow incrementally; a massive international database is not a launch requirement. The project follows a strict **$0 spending rule**.


## Current Product Direction — Tunisian Cuisine First

**MVP goal:** launch a useful Tunisian cooking experience before expanding the catalogue or database.

- Start with Tunisian recipes only. The long-term planning target is approximately 1,000 distinct recipes, generated and reviewed in separate batches; this is not a launch gate.
- Begin with a smaller, high-quality catalogue that is genuinely usable. Do not create duplicates or invent regional authenticity to meet a number.
- Support Arabic (RTL) and French (LTR) from the beginning.
- Adopt a mixed visual recipe direction: real dish/ingredient photography plus reusable cooking-action illustrations. Start with recipe cards and detail pages, using rights-traceable, optimized assets; images supplement localized text.
- Prioritize a clear home screen, recipe search, categories, recipe details, favorites, and a reliable cooking flow.
- Add meal planning, shopping lists, budgeting, broader ingredient coverage, and international cuisines progressively when each is justified by user needs.
- Keep the existing data factory and archive work preserved, but deferred. Do not let archive imports, translation of the historical archive, or a large schema project block the MVP.
- Generate recipe content in bounded batches, validate structure and duplicates, and require editorial review before publication. Preserve provenance and rights information; do not fabricate sources, claims, or nutrition/allergen guarantees.
- Reuse the current schema and infrastructure where practical. Add or change tables only for a concrete MVP requirement.

See [the current roadmap](docs/roadmap.md), [decision register](docs/DECISIONS.md), and [AI handoff](docs/AI_HANDOFF.md) for the authoritative scope.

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


## Visual Recipe Direction

The selected direction is mixed: real food photography for dishes and ingredients, with a small reusable set of cooking-action illustrations. The first scope is recipe discovery cards and recipe detail pages, piloted on five approved Tunisian recipes. Reuse the existing recipe/step image-reference fields before considering schema changes. See [the roadmap](docs/roadmap.md) and [AI handoff](docs/AI_HANDOFF.md). Dish photos should be real photographs sourced online under individually verified open licenses (public domain/CC0, CC BY, or CC BY-SA as applicable), downloaded and optimized locally with complete author/source/license attribution. Do not hotlink, use AI-generated food photos, or accept unclear/non-commercial/no-derivatives terms. The free sourcing utility is `kitchen-data-factory/scripts/source_recipe_photos.py`. All media remains optional to recipe usability and subject to the strict $0 rule.
## Admin Recipe Image Review

A planned admin-only workflow will let the owner source images after recipes are imported into D1. Every candidate must be previewed and explicitly accepted or rejected. Rejection records the candidate and retrieves another candidate for that recipe; acceptance validates and stores the exact reviewed file with full source/author/license attribution before linking it to the recipe.

This feature is not implemented yet. Its first step is a read-only audit of recipe image coverage, Worker routes, authentication options, static asset limits, and genuinely no-cost storage. The current Sign in button is not authentication. The feature must preserve the strict $0 rule, avoid AI-generated food photos and hotlinking, and never publish an unapproved candidate. See [AI handoff](docs/AI_HANDOFF.md), [decision register](docs/DECISIONS.md), [roadmap](docs/roadmap.md), and [SDD §26](docs/SDD.md).
