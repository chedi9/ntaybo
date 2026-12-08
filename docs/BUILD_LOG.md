# Ntaybo Build Log

This is the chronological record of meaningful project work. Add a new dated entry after each implementation session.

## 2026-12-07 — W1 ingredient-to-recipe flow

### Completed

- Added `apps/web/src/lib/api.ts` with typed calls to the existing text-parser and recipe-match endpoints.
- Replaced the visual-only landing shell with the first usable web flow: ingredient text entry, Arabic/French-compatible parsing, candidate confirmation, ingredient toggling, recipe matching, and recipe result cards.
- Added explicit loading, API error, empty-result, and retry/edit states.
- Added recipe metadata for time, difficulty, servings, estimated cost, and missing ingredients.
- Added responsive styles for the confirmation panel, candidate chips, recipe cards, and empty/error states.

### Verification status

- Python source compilation passed with `python -m py_compile`.
- The existing unittest command emitted a Starlette/httpx deprecation warning but did not finish in the available environment; its spawned process was stopped after the timeout.
- Frontend dependency installation left an incomplete `node_modules` tree without `package-lock.json`; Vite and TypeScript commands did not finish, so a production build is still unverified.
- No GitHub push was completed; remote synchronization is intentionally deferred.

### Next action

- Repair the local Node dependency installation, then run `npm run build` and the full Python unittest suite before marking W1 complete.

## 2026-12-07 — Web foundation and Cloudflare direction

### Completed

- Inspected the repository and confirmed that the backend vertical slice already exists in `services/api/`.
- Confirmed existing FastAPI endpoints for health, ingredient search, text parsing, recipe matching, recipe browsing, recipe details, and categories.
- Confirmed existing automated tests in `tests/test_api_vertical_slice.py`.
- Confirmed the project already contains Tunisian ingredient data, approved sample recipes, database migration material, and product documentation.
- Added the first web frontend under `apps/web/` using React, TypeScript, Vite, and the Cloudflare Vite plugin.
- Added a responsive Ntaybo discovery landing screen with French copy, Arabic language control, category chips, and the first API-status placeholder.
- Added Wrangler configuration for Cloudflare Workers Static Assets and SPA fallback.
- Preserved unrelated existing changes in `services/api/app/main.py` and the untracked logo assets.

### Verification status

- Node.js and npm are available.
- The dependency installation/build attempt did not complete during the session. `node_modules`, `package-lock.json`, and a production `dist/` build were not produced.
- No Cloudflare account, database, or deployment was changed.

### Decisions

- Build the web app before the Android app.
- Use the existing FastAPI service as the local API reference while the web UI is developed.
- Migrate API capabilities incrementally to Cloudflare Workers and D1 rather than rewriting the whole backend at once.
- Keep the strict zero-spending rule and avoid services that can silently enable billing.
- Do not add photo recognition to the pilot.

### Next session

1. Install frontend dependencies and complete a production build.
2. Add a typed API client and connect ingredient search/text parsing to the existing FastAPI service.
3. Build ingredient confirmation and recipe-results screens.
4. Prepare a D1-compatible schema migration before porting the first read-only endpoint to a Worker.

## 2026-12-07 — W2 recipe detail and cooking mode

### Completed

- Added a typed `GET /api/v1/recipes/{id}` client call.
- Made result cards open a full recipe detail view.
- Added recipe title in French and Arabic, description, timing, servings, difficulty, estimated cost, ingredients, quantities, preparation steps, source, and video metadata notice.
- Added a focused cooking mode with progress, one step at a time, French and Arabic instructions, duration hints, previous/next controls, and completion action.
- Added responsive styling for recipe details and the cooking view.

### Verification

- `node node_modules/vite/bin/vite.js build --config vite.config.ts --clearScreen false` passed and produced the updated `dist/` bundle.
- `python -m unittest discover -s tests -v` passed: 6 tests, 0 failures.

## 2026-12-07 — Documentation and repository sync

- Corrected the roadmap checkboxes for completed W0/W1 work and W2 recipe detail/cooking mode.
- Updated the AI handoff from the completed W1 task to the upcoming W3 Worker API + D1 migration.
- Confirmed the GitHub remote is `https://github.com/chedi9/ntaybo.git` on the `main` branch.
- The current W2 implementation is ready to commit and push.

## 2026-12-07 — FastAPI root route, README cleanup, and W3 Cloudflare Worker + D1 foundation

### Completed

- Added `GET /` root route to `services/api/app/main.py` returning service status and links (`/docs`, `/api/v1/health`), plus `test_root_endpoint` in `tests/test_api_vertical_slice.py`.
- Resolved merge conflict markers in `README.md` and updated the local server command to `python -m uvicorn services.api.app.main:app --reload`.
- Created D1-compatible SQLite schema in `apps/web/migrations/0001_initial_schema.sql`.
- Added `kitchen-data-factory/scripts/generate_d1_seed.py` and generated `apps/web/migrations/0002_seed_approved_data.sql` (20 ingredients, 83 aliases, 5 approved recipes, 14 steps).
- Implemented Cloudflare Worker API in `apps/web/worker/index.ts` and `apps/web/worker/env.d.ts` with full FastAPI endpoint parity (`GET /api/v1/health`, `GET /api/v1/ingredients`, `GET /api/v1/ingredients/categories`, `POST /api/v1/ingredients/parse-text`, `POST /api/v1/recipes/match` with strict pre-ranking allergy exclusion, `GET /api/v1/recipes`, `GET /api/v1/recipes/{id}`, and `GET /api/v1/categories`) using parameterized D1 queries, input validation, and CORS headers.
- Updated `apps/web/wrangler.jsonc`, `apps/web/package.json`, `apps/web/tsconfig.json`, and `apps/web/src/lib/api.ts` (same-origin Worker API fallback in non-local preview/deployment environments plus `health` and `searchIngredients` helpers).

### Verification

- `python kitchen-data-factory/scripts/validate_recipes.py` passed (`20` ingredients, `5` recipes, `0` errors).
- `python -m unittest discover -s tests -v` passed (**7/7 tests**, including `test_root_endpoint`).
- SQLite in-memory migration + seed test passed (`20` ingredients, `83` aliases, `5` recipes, `14` steps).
- `tsc --noEmit --ignoreConfig --strict ... worker/index.ts` passed (`TSC_WORKER_EXIT=0`).
- `vite build` passed and produced `apps/web/dist/`.

### Unresolved issues

- `cmd /c npm install` hung in the sandboxed environment and `apps/web/node_modules/wrangler` is still missing `./tlds/tlds.js` from an earlier incomplete install, so `wrangler d1 migrations apply --local`, `wrangler types`, and `wrangler login` / `deploy` must be run from the user's local shell after repairing `npm install`.
- `tsc --noEmit` on `apps/web/src/` still reports missing `@types/react` and `@types/react-dom`.

### Next recommended task

- Run `cmd /c npm install` in `apps/web`, authenticate Wrangler (`npx wrangler login`), create the D1 database (`npx wrangler d1 create ntaybo-db`), update `database_id` in `apps/web/wrangler.jsonc`, apply remote migrations (`npx wrangler d1 migrations apply ntaybo-db --remote`), and deploy (`cmd /c npm run deploy`) for **W4 — Cloudflare deployment**.

## 2026-12-07 — W4 deployment & W5 pilot-readiness UI

### Completed

- Authenticated Wrangler, created Cloudflare D1 `ntaybo-db` (`a08def8a-4122-4265-a96d-4c2909e51f24`), applied remote migrations (`0001_initial_schema.sql`, `0002_seed_approved_data.sql`), and deployed to `https://ntaybo-web.awichichedi9.workers.dev/`.
- Implemented full French (LTR) ↔ Arabic (RTL) language toggle in `apps/web/src/main.tsx` and updated `matchRecipes` in `apps/web/src/lib/api.ts` to `max_missing: 3`.
- Added strict allergen exclusion chips (`eggs`, `fish`, `dairy`, `gluten`), manual ingredient search (`api.searchIngredients`), and clickable discovery category chips (`api.listRecipes`).
- Updated `docs/ROADMAP_WEB_CLOUDFLARE.md` and `docs/AI_HANDOFF.md` for handoff.

### Verification

- `vite build` passed (`apps/web/dist/`).
- `python -m unittest discover -s tests -v` passed (**7/7 tests**).


## 2026-12-08 — W5 attribution implementation (feature branch)

### Implemented on `milestone/w5-attribution-privacy`

- Extended the Worker recipe-detail query to return the existing `source_url` field from D1.
- Extended the frontend recipe detail type with `source_url`.
- Added conditional recipe source links and clickable video links, restricted to HTTPS URLs and opened with `noopener noreferrer`.
- Data audit found the current five approved seed recipes have no `source_url` values and no video seed rows; therefore no external attribution links are currently visible for those records. Reviewed source metadata is still required before pilot.
- Added French and Arabic link labels and focus-visible styling.

### Verification status

- Changes are isolated on a feature branch and are not deployed.
- Local Vite build, Worker type-check, API tests, and live-browser verification remain required before merge/deploy.
- Privacy notice remains open: confirm a privacy contact channel and verify Cloudflare log/data-retention wording before publishing a user-facing policy.
