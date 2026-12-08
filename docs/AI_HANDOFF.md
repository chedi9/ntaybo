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
- `docs/MILESTONE_DQ1_INGREDIENT_RESOLUTION.md` — active archive ingredient-resolution milestone.
- `docs/BUILD_LOG.md` — chronological implementation log.

## UI/UX and visual identity direction

- The authoritative visual brief is `ntaybo logo/NTAYBO_Moodboard_and_Art_Direction.txt`.
- The implementation specification and verification checklist are in `docs/UI_UX_VISUAL_IDENTITY.md`.
- The active UI implementation branch is `feat/ntaybo-complete-ui-ux`; review its diff before merging.
- Preserve the approved logo artwork, golden yellow / deep olive / warm cream palette, Nunito Sans + Noto Sans Arabic typography, and true RTL/LTR behavior.
- Do not introduce paid dependencies, recipe-photo placeholders that imply real dishes, or ingredient photo recognition.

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

Start **DQ1.1 — Baseline and regression fixtures** from docs/MILESTONE_DQ1_INGREDIENT_RESOLUTION.md. This is a parallel data-factory workstream; it does not replace the remaining W5 web pilot-readiness tasks.

1. Inspect kitchen-data-factory/scripts/ntaybo_archive_importer_v3.py, both ingredient catalogue JSON schemas, and existing importer tests before editing.
2. Establish reproducible baseline counts and hashes for the existing v3 inputs/outputs. Do not overwrite v1, v2, or v3 artifacts.
3. Build small fixtures for high-frequency synonyms, compounds, alternatives, purpose phrases, generic categories, prepared components, historical units, and ambiguous phrases.
4. Define expected structured output and regression tests. Preserve original source text and quantity text.
5. Keep suggestions and human-review candidates separate from validated mappings. Never auto-map ambiguous terms merely to increase coverage.
6. Only after fixture tests pass, design the general international catalogue and curated mapping rules.
7. Run future full imports into a new versioned staging directory (for example, open_recipe_archive_v4); do not write to the live database.
8. Append implementation and verification results to docs/BUILD_LOG.md.

Continue W5 independently when appropriate: privacy/content attribution links, accessibility and low-connectivity checks, and pilot feedback. Keep FastAPI as the local reference implementation until Worker parity is tested.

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


## DQ1.1 current progress

The initial baseline fixture set is now committed:

- kitchen-data-factory/tests/fixtures/archive_ingredient_resolution_cases.json — 13 source phrases with current v3 parser baselines and intended future classifications.
- tests/test_archive_ingredient_resolution.py — baseline parser, normalized alias lookup, and ambiguous-term regression tests.

These tests have not yet been executed locally. First run:

```powershell
python -m unittest discover -s tests -p "test_archive_ingredient_resolution.py" -v
python -m unittest discover -s tests -v
```

Do not mark DQ1.1 complete until both commands pass. Do not change importer behavior or rerun the archive until the baseline tests are verified.


### Catalogue audit findings for DQ1

The expanded catalogue currently has 204 records and 650 unique normalized names, but a read-only audit found 68 records without aliases and four cross-ingredient normalized alias collisions: piment (green pepper/chili), huile (olive oil/general oil), citron (citron/lemon), and prune (prune/plum). The current importer lookup is first-match-wins. Do not switch the importer default to this catalogue until collision validation and explicit alias disambiguation are implemented.


## DQ1.2 collision-safe resolver handoff

A standalone resolver and validator are now committed:

- `kitchen-data-factory/scripts/ingredient_resolution.py`
- `kitchen-data-factory/scripts/validate_ingredient_catalogue.py`
- `tests/test_collision_safe_ingredient_resolver.py`

The resolver preserves Arabic and accented characters during normalization. Exact lookup returns `matched`, `ambiguous`, or `unmatched`; aliases shared across different ingredient IDs are excluded from automatic lookup and returned as review candidates. Duplicate IDs and missing identity fields are validation errors.

The Unicode-aware audit found six collisions in the expanded catalogue: `piment`, `huile`, `زيت`, `citron`, `قصبر`, and `prune`. Do not enable this catalogue for automatic mapping until those are reviewed. The resolver is not integrated into v3; v3 and all existing v3 outputs remain unchanged.

Run the resolver tests and validator using the commands in `docs/BUILD_LOG.md`. Tests are committed but not yet verified locally. After verification, the next task is to create a reviewed collision-resolution policy and a versioned general catalogue, then implement compound/alternative parsing in a separate v4 staging path.
