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
