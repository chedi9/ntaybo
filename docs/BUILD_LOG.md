# Ntaybo Build Log

This is the chronological record of meaningful project work. Add a new dated entry after each implementation session.

## 2026-12-08 ظ¤ W5 local validation and TypeScript fixes

### Completed

- Added the missing React TypeScript definitions to the web app dependencies (`@types/react` and `@types/react-dom`).
- Added `apps/web/src/vite-env.d.ts` with the Vite client type reference. This resolved the missing `ImportMeta.env` and CSS side-effect import declarations.
- Confirmed `npx tsc --noEmit` completes with no TypeScript errors in `apps/web`.
- Confirmed the Vite production build succeeds: 16 modules transformed; generated bundle sizes were 0.46 kB HTML, 9.05 kB CSS, and 237.73 kB JavaScript (gzip: 0.30 kB, 2.75 kB, and 74.58 kB); build completed in 415 ms.
- Installed pytest and the API requirements into the project-local `.venv`, not the global Python installation.
- Ran the isolated API test suite with `.venv\Scripts\python.exe -m pytest tests -v`: **7 passed, 0 failed** in 3.14 seconds. Covered health/root routes, Tunisian dialect ingredient search, Arabic and French parsing, recipe matching, and strict allergy exclusion before ranking.
- The test run emitted one Starlette deprecation warning about the current `httpx` integration. It did not cause a test failure and should be reviewed separately before changing dependencies.

### Verification status

- Frontend TypeScript: passed.
- Frontend production build: passed.
- FastAPI tests: 7/7 passed.
- The initial unrestricted `pytest -v` command also discovered a data-factory script named `test_ntaybo_importer_repairs.py` and failed during collection because that unrelated script requires `requests`. The correct API test scope is currently `pytest tests -v`; do not install data-factory dependencies just to collect API tests.
- Interactive Swagger testing at `http://127.0.0.1:8000/docs` has not yet been confirmed by a reported manual test.
- Worker-specific TypeScript check, W5 browser verification, and live deployment checks remain pending.
- W5 changes remain on `milestone/w5-attribution-privacy`; draft PR #1 is not merged or deployed.

### Unresolved issues / release gates

- Existing five approved seed recipes have no `source_url` values and there are no seeded `recipe_videos` rows. The W5 attribution UI is implemented, but reviewed metadata must be added before links can be verified with real records.
- Privacy notice publication is blocked on a confirmed contact channel and accurate Cloudflare data/log-retention wording.
- Accessibility, low-connectivity, Arabic RTL, French LTR, and browser checks remain open.
- The separate allergen review still has 204 ingredients pending evidence-based review. Automated pre-screen candidates are not confirmations and do not prove allergen absence.
- Do not deploy, merge PR #1, run D1 migrations, or modify live D1 data until the remaining checks and approvals are complete.

### Next actions

1. Run the Worker-specific TypeScript check using the repository's actual script/configuration.
2. Start FastAPI locally and manually test the parser and recipe-match endpoints in Swagger; record actual results, not assumed results.
3. Browser-test the W5 recipe detail UI in French and Arabic, including link safety and keyboard focus.
4. Add only reviewed, permission-appropriate recipe source/video metadata; preserve creator attribution.
5. Resolve the privacy contact and verify platform retention details before publishing a privacy notice.
6. Continue the allergen evidence review as a separate release gate.
7. Update this log and the roadmap with observed results before requesting PR review.

## 2026-12-07 ظ¤ W1 ingredient-to-recipe flow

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

## 2026-12-07 ظ¤ Web foundation and Cloudflare direction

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

## 2026-12-07 ظ¤ W2 recipe detail and cooking mode

### Completed

- Added a typed `GET /api/v1/recipes/{id}` client call.
- Made result cards open a full recipe detail view.
- Added recipe title in French and Arabic, description, timing, servings, difficulty, estimated cost, ingredients, quantities, preparation steps, source, and video metadata notice.
- Added a focused cooking mode with progress, one step at a time, French and Arabic instructions, duration hints, previous/next controls, and completion action.
- Added responsive styling for recipe details and the cooking view.

### Verification

- `node node_modules/vite/bin/vite.js build --config vite.config.ts --clearScreen false` passed and produced the updated `dist/` bundle.
- `python -m unittest discover -s tests -v` passed: 6 tests, 0 failures.

## 2026-12-07 ظ¤ Documentation and repository sync

- Corrected the roadmap checkboxes for completed W0/W1 work and W2 recipe detail/cooking mode.
- Updated the AI handoff from the completed W1 task to the upcoming W3 Worker API + D1 migration.
- Confirmed the GitHub remote is `https://github.com/chedi9/ntaybo.git` on the `main` branch.
- The current W2 implementation is ready to commit and push.

## 2026-12-07 ظ¤ FastAPI root route, README cleanup, and W3 Cloudflare Worker + D1 foundation

### Completed

- Added `GET /` root route to `services/api/app/main.py` returning service status and links (`/docs`, `/api/v1/health`), plus `test_root_endpoint` in `tests/test_api_vertical_slice.py`.
- Resolved merge conflict markers in `README.md` and updated the local server command to `python -m uvicorn services.api.app.main:app --reload`.
- Created D1-compatible SQLite schema in `apps/web/migrations/0001_initial_schema.sql`.
- Added `kitchen-data-factory/scripts/generate_d1_seed.py` and generated `apps/web/migrations/0002_seed_approved_data.sql` (20 ingredients, 83 aliases, 5 approved recipes, 14 steps).
- Implemented Cloudflare Worker API in `apps/web/worker/index.ts` and `apps/web/worker/env.d.ts` with full FastAPI endpoint parity (health, ingredient search/categories, text parsing, recipe matching with strict pre-ranking allergy exclusion, recipe listing/detail, and categories) using parameterized D1 queries, input validation, and CORS headers.
- Updated Wrangler configuration, package scripts, TypeScript configuration, and frontend API client.

### Verification

- Recipe validation passed (`20` ingredients, `5` recipes, `0` errors).
- Python API tests passed (**7/7 tests**, including `test_root_endpoint`).
- SQLite in-memory migration + seed test passed (`20` ingredients, `83` aliases, `5` recipes, `14` steps).
- Worker TypeScript check passed at that earlier milestone.
- Vite build passed.

### Unresolved issues

- A prior local Wrangler installation was incomplete; local Wrangler migration/type-generation/deploy commands required repair.
- Frontend TypeScript initially lacked React type definitions; this was resolved in the 2026-12-08 entry above.

## 2026-12-07 ظ¤ W4 deployment & W5 pilot-readiness UI

### Completed

- Authenticated Wrangler, created Cloudflare D1 `ntaybo-db`, applied remote migrations (`0001_initial_schema.sql`, `0002_seed_approved_data.sql`), and deployed to [ntaybo-web.awichichedi9.workers.dev](https://ntaybo-web.awichichedi9.workers.dev/).
- Implemented French (LTR) ظ¤ Arabic (RTL) language toggle.
- Added strict allergen exclusion chips, manual ingredient search, and clickable discovery category chips.
- Updated the web roadmap and AI handoff.

### Verification

- Vite build passed.
- Python API tests passed (**7/7 tests**).

## 2026-12-08 ظ¤ W5 attribution implementation (feature branch)

### Implemented on `milestone/w5-attribution-privacy`

- Extended the Worker recipe-detail query to return the existing D1 `source_url` field.
- Extended the frontend recipe detail type with `source_url`.
- Added conditional recipe source links and clickable video links, restricted to HTTPS URLs and opened with `noopener noreferrer`.
- Data audit found the current five approved seed recipes have no `source_url` values and no video seed rows; reviewed source metadata is still required before pilot.
- Added French and Arabic link labels and focus-visible styling.

### Verification status at implementation time

- Changes are isolated on a feature branch and are not deployed.
- Local Vite build, Worker type-check, API tests, and live-browser verification were still required at that time.
- Privacy notice remained open pending a confirmed contact channel and verified Cloudflare data/log-retention wording.
## 2026-12-08 — DQ1 discovery and milestone definition

### Completed (analysis/documentation)

- Reviewed v3 archive results: 54,843 recipes parsed, 0 parse errors, 387,178 ingredient rows, 229,535 mapped (59.28%), and 157,643 unmatched (40.72%).
- Reviewed high-frequency unmatched ingredient phrases and identified resolution classes: synonyms, compounds, alternatives, purpose/preparation phrases, generic categories, and prepared components.
- Defined a 90% validated structured coverage objective with conservative confidence rules, staging-only reprocessing, and explicit precision requirements.
- Added the DQ1 milestone specification and aligned project documentation.

### Not completed / not claimed

- The 90% target has not been achieved or validated.
- No archive re-import or live database modification was performed.
- No approved recipe dataset was modified.

### Next task

Establish reproducible baseline fixtures and inspect catalogue schemas before changing importer defaults.

## 2026-12-08 — DQ1.1 baseline fixtures and verification

### Added

- `kitchen-data-factory/tests/fixtures/archive_ingredient_resolution_cases.json` with 13 representative source phrases.
- `tests/test_archive_ingredient_resolution.py` to verify recorded parser baselines and conservative classification expectations.

### Verification

- Dedicated DQ1.1 test module: **4 tests passed**.
- Full local unittest suite: **11 tests passed**.
- These results cover the tests actually executed by the project owner. They do not validate the separate DQ1.2 resolver implementation.
- No importer default catalogue was switched and no archive was re-imported.

## 2026-12-08 — DQ1 catalogue schema and Unicode audit

### Completed

- Audited the base and expanded ingredient catalogue structures.
- The earlier ASCII-only audit reported 650 normalized aliases and 4 collisions. This is retained as a historical result and is superseded by the Unicode-aware audit.
- Corrected Unicode-aware audit: 204 records, 204 unique IDs, 921 distinct normalized aliases, and 6 cross-ingredient collisions.
- No missing IDs or duplicate IDs were found in that audit snapshot.

### Cross-ingredient alias collisions

- `piment`: `green_pepper` / `chili`
- `huile`: `olive_oil` / `oil`
- `زيت`: `olive_oil` / `oil`
- `citron`: `citron` / `lemon`
- `قصبر`: `coriander` / `cilantro`
- `prune`: `prune` / `plum`

### Decision

Do not use ambiguous aliases for automatic mapping. Catalogue collisions must be reported and quarantined rather than resolved by first-match-wins behavior.

## 2026-12-08 — DQ1.2 collision-safe resolver implementation

### Implemented on GitHub `main`

- Added `kitchen-data-factory/scripts/ingredient_resolution.py`.
- Added `kitchen-data-factory/scripts/validate_ingredient_catalogue.py`.
- Added `tests/test_collision_safe_ingredient_resolver.py`.
- Implemented Unicode-aware normalization using NFKD and casefolding while preserving Unicode letters, including Arabic.
- Added structural catalogue validation for missing IDs, duplicate IDs, missing canonical names, and invalid alias structures.
- Added collision detection and quarantine: aliases shared across ingredient IDs are not returned as safe automatic matches.
- Structural catalogue errors block resolution; unique aliases remain usable when only unrelated alias collisions exist.
- Added JSON loading support for list catalogues and common wrapper keys (`ingredients`, `items`, and `data`).

### Verification status

- The implementation files are present on GitHub `main`.
- They are not yet present in the owner's current local feature-branch checkout.
- The local command for `test_collision_safe_ingredient_resolver.py` reported 0 tests run because that test file is absent locally. This is not a passing test result.
- The local validator command could not run because the validator script is absent from the local checkout.
- DQ1.2 local execution and validation therefore remain pending.

### Next actions

1. Complete the Git merge without discarding W5 work or untracked review data.
2. Confirm the resolver and validator files are present locally.
3. Run the dedicated resolver tests and catalogue validator.
4. Recheck the six Unicode-aware alias collisions.
5. Continue mapping-rule development using read-only simulation against existing unmatched-ingredient reports.
6. Reprocess only into a new staging directory after validation. Preserve v3 outputs and do not auto-merge duplicate candidates.