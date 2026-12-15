# Ntaybo Build Log

This is the chronological record of meaningful project work. Add a new dated entry after each implementation session.

## 2026-12-13 — Local preview with 2,000 full-method recipes

- User wanted the planned recipes visible in preview. Generated `kitchen-data-factory/data/imports/local_recipe_preview_2000.json` from local sources: 59 approved Tunisian records in local D1 and 1,941 public-domain historical archive records. All 2,000 have full instructions.
- Added `script/prepare_local_recipe_preview.py` to reproduce that ignored, local-only preview file.
- Added a Vite dev-only archive API in `apps/web/vite.config.ts`; archive list/detail calls use it only in development. Production requests remain on the Worker API. Preview UI displays a warning that the sample differs from the planned contemporary Korean/Asian launch collection.
- Source detail pages have no clickable external source link; attribution/source URL/license remain visible as text.
- `python3 -m py_compile script/prepare_local_recipe_preview.py` and `npm run build` passed. Starting Vite from this managed shell failed with `listen EPERM`; on the owner's terminal use `cd apps/web && npm run dev -- --host 127.0.0.1`, open `http://127.0.0.1:5173`, and click the archive tab. The preview endpoint requires no local API process.
- No local or remote D1 writes and no production deploy. The 2,000 preview rows are not the new contemporary launch set.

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


## 2026-12-08 — DQ1 discovery and milestone definition

### Completed (analysis/documentation only)

- Reviewed the v3 archive diagnostic results supplied by the project owner: 54,843 recipes parsed, 0 parse errors, 387,178 ingredient rows, 229,535 mapped (59.28%), and 157,643 unmatched (40.72%).
- Reviewed the top 100 unmatched ingredient phrases by occurrence frequency.
- Compared all unmatched rows against the base catalogue (20 ingredients / 63 names) and expanded catalogue (204 ingredients / 650 names). The read-only exact-normalized comparison found 0 hits in either catalogue.
- Identified high-value resolution classes: synonyms and historical spellings, compounds, alternatives, purpose/preparation phrases, generic categories, and prepared components.
- Defined DQ1 with a 90% validated structured coverage objective, conservative confidence policy, staging-only reprocessing, and explicit precision/false-positive acceptance metrics.
- Added the DQ1 milestone specification and aligned the roadmap, SDD, data model, decisions, and AI handoff.

### Not completed / not claimed

- No importer code, catalogue data, tests, or generated archive outputs were changed in this milestone-definition step.
- No archive re-import was run.
- No live database, D1 database, or approved recipe dataset was modified.
- The 90% target has not been achieved or validated.

### Next task

Start DQ1.1: inspect the current importer and both catalogue schemas, freeze a reproducible baseline, and create regression fixtures for high-frequency synonyms, compounds, alternatives, purpose phrases, generic terms, and ambiguous cases. Do not change the importer default catalogue until schema compatibility and measured test benefit are established.


## 2026-12-08 — DQ1.1 baseline fixture set drafted

### Added

- Added kitchen-data-factory/tests/fixtures/archive_ingredient_resolution_cases.json with 13 representative source phrases, recorded current-v3 parser baselines, and intended future semantic classifications.
- Added tests/test_archive_ingredient_resolution.py to load the v3 importer and verify the recorded parser baseline, normalized alias lookup, and conservative handling of ambiguous terms.

### Verification status

- The two new files were fetched back from GitHub successfully after creation.
- The new unittest module has **not yet been executed** in the owner's local environment. No passing test result is claimed.
- No importer logic or ingredient catalogue was changed.
- No archive was re-imported; no v3 report, live database, D1 database, or approved recipe seed was modified.

### Next action

Run: python -m unittest discover -s tests -p "test_archive_ingredient_resolution.py" -v

If it passes, run the complete suite: python -m unittest discover -s tests -v. Fix any fixture expectation or import issue before proceeding to DQ1.2. Then inspect catalogue schema/alias collisions and design the general catalogue without changing the v3 default yet.


## 2026-12-08 — DQ1 catalogue schema audit

### Completed (read-only inspection)

- Audited the base and expanded ingredient catalogue structures and normalized-name lookup behavior.
- Expanded catalogue: 204 records, 650 unique normalized names, 68 records with no aliases array or an empty aliases array, and no duplicate ingredient IDs.
- Found four cross-ingredient normalized alias collisions: piment (green pepper/chili), huile (olive oil/general oil), citron (citron/lemon), and prune (prune/plum).
- Confirmed the current importer lookup is first-match-wins and does not surface alias collisions. This is an additional reason not to switch the v3 default catalogue yet.

### Next action

Add catalogue validation that reports duplicate IDs, missing required fields, and cross-ingredient alias collisions. Decide how ambiguous regional aliases are scoped or removed before the general catalogue is used for automatic mapping.


## 2026-12-08 — DQ1.2 collision-safe resolver implementation

### Committed

- Added `kitchen-data-factory/scripts/ingredient_resolution.py`: Unicode-aware alias normalization, catalogue index construction, collision quarantine, and explicit `matched` / `ambiguous` / `unmatched` exact-resolution states.
- Added `kitchen-data-factory/scripts/validate_ingredient_catalogue.py`: CLI report for structural issues and cross-ID alias collisions; exits nonzero when the catalogue is invalid.
- Added `tests/test_collision_safe_ingredient_resolver.py`: tests for unique matches, cross-ID collisions, duplicate IDs, missing identity fields, unmatched terms, Arabic aliases, and Arabic collision quarantine.
- Updated `docs/MILESTONE_DQ1_INGREDIENT_RESOLUTION.md` with the implementation and corrected Unicode-aware audit.

### Updated catalogue audit

The 204-record expanded catalogue has 204 unique IDs and 921 distinct aliases under Unicode-aware normalization. Six cross-ID collisions were found: `piment`, `huile`, `زيت`, `citron`, `قصبر`, and `prune`. The previous ASCII-only audit missed the Arabic aliases and its 650-name / four-collision figures are superseded for resolver safety decisions.

### Safety and verification status

- The resolver is a standalone utility and is not wired into v3.
- No catalogue data was modified.
- No v3 importer code or historical v3 outputs were modified.
- No live database or D1 data was modified.
- Tests have been committed but have **not yet been executed**. No passing result is claimed.

### Owner verification commands

```powershell
python -m unittest discover -s tests -p "test_collision_safe_ingredient_resolver.py" -v
python -m unittest discover -s tests -p "test_archive_ingredient_resolution.py" -v
python -m unittest discover -s tests -v
python kitchen-data-factory/scripts/validate_ingredient_catalogue.py kitchen-data-factory/data/ingredients/tunisian_ingredients_expanded.json --json ingredient_catalogue_validation.json
```

The validator is expected to exit with code 2 while known collisions remain. That is intentional: the catalogue must not be enabled for automatic resolution until those collisions are reviewed and scoped.

## 2026-12-10 — Web visual redesign (art direction v1.0)

### Completed

- Rebuilt `apps/web/src/styles.css` as a token-based design system from `ntaybo logo/NTAYBO_Moodboard_and_Art_Direction.txt`: palette (#F5C542 / #26352D / #FFF9E9 / #E89B32 / #6C956D / #FFFFFF), one radius scale, one spacing scale, visible focus states, reduced-motion support, and CSS logical properties so Arabic RTL is a true mirror.
- Self-hosted fonts via `@fontsource-variable/nunito-sans` and `@fontsource-variable/noto-sans-arabic` (no third-party font requests; unicode-range subsets load on demand).
- Restyled every screen in `apps/web/src/main.tsx` (home, ingredient confirmation, results, recipe detail, cooking mode) without changing state logic or API calls. Emoji icons replaced by one outline icon family; directional arrows are SVG and mirror in RTL; inputs now have visible labels; chips use `aria-pressed` and a check mark so state is not colour-only; results are grouped "cook now" vs "almost ready" with an ingredient-coverage meter; recipe cost shows `cost_note` when the API provides it.
- Added web-ready logo assets in `apps/web/public/brand/`, derived from the approved PNGs in `ntaybo logo/` by cropping and removing the white backdrop only (no redraw, recolour or reshape). The source folder is unchanged.
- Added favicon / apple-touch icons from the approved App Icon artwork.

### Verification

- `vite build` passes. With `@types/react` temporarily installed and `vite/client` types, `tsc --noEmit` reports 0 errors (the repo itself has no `@types/*`, so plain `tsc` already failed before this change).
- Playwright (mocked API) rendered all screens in FR and AR at 390px and 1280px: no horizontal overflow, no console errors, both fonts load.
- All text/background token pairs checked at WCAG AA (lowest: placeholder text 4.52:1).

### Known gaps / follow-ups

- Logo masters are raster only. The art direction asks for SVG masters (horizontal, stacked, symbol, wordmark, mono dark/white, reversed). Supply the original vector files; do not auto-trace.
- No food photography exists in the repo, so recipe cards have no image slot yet. Add approved, rights-cleared photos before introducing one.
- New copy (how-it-works steps, group headings, coverage label, footer note, labels) needs a native review in Arabic and French.
- Recipe detail still derives ingredient names from `ingredient_id`; the API should return localized names.
- Sign-in button is still a visual placeholder.

## 2026-12-10 — Web meal planner screen (guest mode)

### Completed

- New `apps/web/src/Planner.tsx`: weekly calendar (Monday to Sunday) with breakfast, lunch and dinner per day; household presets (1 / 2 / 4 servings per meal); optional weekly budget target; cost summary; per-day cost; add, replace and remove one meal without touching the rest of the plan; "clear week" needs a second click to confirm.
- Recipe picker is a native modal `<dialog>` (focus trap, Esc to close, focus returns to the slot), with search over French and Arabic titles. Recipes come from the existing `GET /api/v1/recipes`.
- Cost = recipe estimate x household servings / recipe servings. The assumptions are shown on the screen, and the total is labelled partial (with a count) when some planned recipes have no estimate. Over-budget state uses an icon and text, not colour alone.
- Plan persists in `localStorage` (`ntaybo.mealplan.v1`, versioned, validated on load) as the SDD allows for guests. Nothing is sent to a server.
- Two tabs under the header (Recipes / Planner). Core recipe flow untouched.
- Icons and bidi helpers moved to a shared `apps/web/src/ui.tsx`; added calendar, sun, moon, coffee, swap, x icons.

### Verification

- `vite build` passes; `tsc --noEmit` 0 errors (types installed temporarily, see previous entry).
- 84 Playwright behaviour checks pass (FR/AR x phone/desktop, mocked API): fill / replace / remove, re-pricing on household change, over and remaining budget, partial-total warning, picker search, Esc + focus return, persistence across reload, two-step clear, no overflow, no console errors.

### Open items

- **Decision still open** in `docs/DECISIONS.md`: whether the meal planner ships in the pilot or the first post-pilot update. This screen is isolated (`Planner.tsx` plus the tab bar) so it can be hidden by removing the `Tabs` entry.
- No backend: `/meal-plans` is not implemented, so plans are per-browser only and not migrated to accounts yet.
- Not built yet from SDD 8.1 to 8.3: optional snacks, monthly view, cooking-time and dietary/allergen filters, pantry subtraction, auto-suggested plans, and the shopping list (needs localized ingredient names from the API).
- New Arabic and French strings need native review.

## 2026-12-10 — Web shopping list (guest mode)

**Done**
- Third tab "Courses / المشتريات" (`apps/web/src/Shopping.tsx`), reading the weekly plan from the shared `planStore.ts` (extracted from the planner so both screens use one storage key).
- Aggregation in `shopping.ts` (pure, no UI): recipe quantities scaled to the household (qty × servings ÷ recipe servings), a recipe planned twice counts twice, optional ingredients hidden unless toggled.
- Units: only exact conversions are merged (g/kg, ml/cl/dl/l). Other units are never guessed: an ingredient in two incompatible units shows both ("30 ml + 2 pcs"). Countable units round up.
- Grouped by ingredient category, FR/AR names with the other language as a secondary line, pantry-staple and optional tags.
- Check-off with progress, manual items, "uncheck all", copy list (unchecked items only), native share where the browser supports it. State persists in `localStorage` (`ntaybo.shopping.v1`).
- No total is shown: the API has no per-ingredient price, and SDD §8.3 says to show a total only when price data is sufficient. The screen says so.

**Verification**
- `vite build` OK; `tsc` 0 errors (with temporary React/Vite types, as before).
- Behaviour suite: 61 checks pass (aggregation maths, optional toggle, unavailable-recipe note, persistence after reload, clipboard content, empty state, FR/AR × mobile/desktop, no overflow, no console errors). Planner suite still 84/84.

**Open**
- `GET /recipes/{id}` is called once per distinct planned recipe; a batch endpoint would be better if plans get large.
- Recipe detail still derives ingredient names from ids; the shopping list uses the ingredients endpoint, so it has proper FR/AR names.
- Native-speaker review of the new FR/AR copy; no pantry subtraction yet (SDD "could").

## 2026-12-10 — Shopping list follow-ups

**Done**
- `GET /api/v1/recipes/batch?ids=` (worker): one request instead of one per planned recipe. Verified against a local D1 with the real seed: unknown id dropped, empty ids → empty list, bad characters and >50 ids → 400, `GET /recipes/{id}` unchanged.
- "Je l'ai / عندي" per ingredient: persistent in `ntaybo.shopping.v1` (`have`), moves the item to a collapsed "already at home" section, excluded from progress and from the copied text, reversible. Kept by ingredient id, so it carries across weeks.
- `docs/COPY_REVIEW.md`: 178 FR/AR strings generated from source (screens, planner, shopping, units, categories) with a verdict column, for the native-speaker review. Generated, so regenerate it rather than editing it by hand.
- Shopping-list Arabic moved from formal MSA to the same light Tunisian register as the planner and main screens; fixed 1-item plural in the "could not load" notice (FR and AR). The register choice is flagged in the review file for the reviewer to confirm.

**Verification**
- `vite build` OK, `tsc` 0 errors (with temporary types, as before).
- Shopping suite 89/89 (adds: single batch request per load, have-it remove/persist/restore/copy exclusion); planner suite 84/84.

**Open**
- The native-speaker review itself still needs a person.
- Have-it is per ingredient, not per quantity ("I have 2 of 4 eggs" is not modelled). Pantry-staple items are not auto-marked as "have".

## 2026-12-10 — SVG logo files (traced)

- Added `apps/web/public/brand/ntaybo-logo-horizontal.svg`, `ntaybo-symbol.svg`, `ntaybo-wordmark.svg`; the header now uses the horizontal SVG.
- **These are auto-traced from the 1536×1024 PNG masters (VTracer), not designer masters.** Light/white pixels are keyed out so counters and the background are transparent; colours are the traced values, not snapped to the palette (greens/yellows are within a few % of the brand values). Small edge wobble is possible on very large prints.
- The PNGs stay for favicon/app-icon use. Replace the SVGs with the designer's vector files when available; filenames can stay the same.

## 2026-12-11 — Importer v3 mapping rate (~10% → expected >50%)

**Root cause:** `ntaybo_archive_importer_v3.py` defaulted to `data/ingredients/tunisian_ingredients.json` (20 ingredients). Sugar, flour, eggs, butter, water etc. were "catalogue gaps". The 204-entry `tunisian_ingredients_expanded.json` was never the default.

**Changes**
- Default catalogue is now `tunisian_ingredients_expanded.json` (`--ingredients` still overrides).
- New `resolve_ingredient_name()`: exact alias first, then a conservative fallback (plural/singular, leading counts and measure words such as "a couple of", "quart of", "and a half of", "yolks/juice/zest of X", state words like fresh/ripe/large/beaten). Colour/type words are never stripped, so "white sauce" cannot collapse into "sauce". Hits are labelled `mapped_normalized_variant`; the summary and terminal report now show a per-status breakdown.
- `scripts/test_ntaybo_importer_resolution.py` added.

**Measured** on the 581-row sample of the unmatched report (one collection, `australian-table`, A–B only, so biased): 53.7% of previously unmatched rows map with the expanded catalogue alone, 62.1% with the fallback (49 variant hits, all reviewed by hand, none wrong). If the original run used the 20-entry default at ~10% overall, that implies roughly 60–66% overall. **Not verified on the full 54,843-recipe run**: re-run and read `mapping_by_status`.

**Still unmatched in the sample:** sauces and prepared items (white/brown sauce, gravy), period ingredients (dripping, calf's foot, isinglass), "pepper and salt" style compounds (need row splitting). 184 of 204 catalogue entries are still `draft_unreviewed`.

### Follow-up (same day): resolver v2, driven by the real audit of the full run

Audit of the old run's unmatched CSV (347,507 rows, 69,418 distinct names): top 100 names = 46.5% of rows, top 1,000 = 65.1%, 10.5% compound/alternative lines, 5.5% long noise lines.

- Resolver tiers now: exact alias → normalized variant → `mapped_first_alternative` ("butter or margarine" → butter, first option only, else stays unmatched) → `mapped_compound_part` ("salt and pepper" → two rows; the line's numeric quantity is cleared, the source text is kept in `original_text`, audit note in the new `mapping_note` column of `archive_ingredients_v3.csv`).
- Clause cutting ("butter the size of an egg", "pike weighing 1 1 2 kg"), "yolks/whites/juice/zest of X" → `egg yolk`/`lemon juice` when the catalogue has them, count ranges ("one or two lemons").
- Precision rules found by auditing matches by hand: only non-identity words are stripped (never white/red/sweet/sour/hot/dried/ground); a trailing noun shared by a compound ("orange and lemon peel") blocks splitting; alternatives never promote the second option.
- Catalogue: +4 draft entries (`ing_fat`, `ing_mixed_spices`, `ing_fine_herbs`, `ing_fish`), the top real misses. No new alias-collision issues (validator reports the same 6 pre-existing ones).
- `scripts/remap_unmatched_csv.py`: re-resolves an existing unmatched CSV in seconds (progress bar + ETA), prints before/after rate (exact with `--total-rows`), residual top names, and the top fallback matches for eyeballing; writes `remap_report.txt` and `remap_residual_names.csv`.
- `tests/fixtures/archive_real_unmatched_names.tsv` + weighted regression in `test_ntaybo_importer_resolution.py`: real top-120 names resolve 100% (167,048 rows), real compounds 96.2%, real long names 83.9%.

**Guaranteed floor from real data:** the top 120 names alone are 167,048 rows. Overall mapped >= (total rows - 347,507) + 167,048. With the earlier ~10% (total about 386k) that is >= 53%, before counting anything in the tail. **Not yet measured on the full tail:** run `remap_unmatched_csv.py` on the real CSV, or re-run the importer.

## Importer resolver v3 (fixes from the real remap report)
- Leading unit words stripped: tsk, msk, krm, hg, loth, cuartillo(s), part(s), grain(s), sheet(s), head(s).
- Lone "white" no longer maps to egg white (fixed "white or red wine").
- Shared-noun handling: peel/zest/rind for compounds and alternatives; colour words take the last part's noun.
- Compounds with a quantity-fragment part ("garlic, one clove") stay unmatched.
- Aliases added to existing ids: ing_pepper (peppers, bell peppers, sweet peppers), ing_fat (hot/pork/beef fat), ing_allspice (allspice berries).
- Known gap: Arabic names are not matched (normalize_text keeps a-z0-9 only); archive is English.

## D1 migration 0003: expanded ingredient catalogue
- Added `kitchen-data-factory/scripts/generate_d1_catalogue_migration.py` and `apps/web/migrations/0003_expanded_ingredient_catalogue.sql` (208 ingredients, 396 aliases, 56 allergen links; INSERT OR IGNORE only, 673 rows).
- Verified on an in-memory SQLite: 0001+0002+0003 apply cleanly, re-running 0003 is a no-op, no FK violations, 5 approved recipes unchanged.
- Recipes from the archive are NOT loaded: the recipes table needs AR/FR text (NOT NULL) and the archive is English; staging-only rule D-007 still applies to recipes.
- Applying to the live D1 is a manual `wrangler d1 migrations apply` by the owner (see AI_HANDOFF).

## Fix: Windows build failure (case-insensitive import)
- `src/shopping.ts` and `src/Shopping.tsx` differ only by case, so on Windows `./Shopping` resolved to the .ts file (`MISSING_EXPORT "Shopping"`). Renamed the module to `src/shoppingList.ts`. Linux build passed before; Windows failed, and `wrangler deploy` then shipped a stale `dist`.


## 2026-12-11 — Full Open Recipe Archive v3 result and D1 readiness

### Confirmed full-run result

- Importer: kitchen-data-factory/scripts/ntaybo_archive_importer_v3.py. Preserve this v3 baseline; future structural changes belong in a new versioned path.
- Archive: open-recipe-archive-main.zip (approximately 80 MB compressed).
- Full run: 54,843 recipes across 31/31 collections; 0 parse errors.
- Ingredient rows after compound splitting: 391,269.
- Mapped: 274,533 (70.16%); unmatched: 116,736 (29.84%).
- Mapping status: exact alias 232,661; normalized variant 26,203; first alternative 7,906; compound part 7,763.
- Reconciliation: 387,178 original ingredient rows + 4,091 rows created by compound splitting = 391,269.
- This is a measured full-run result, not the earlier 70.2% projection.

### Exact successful report files — preserve these names

Report directory: C:\Users\awich\ntaybo_reports\open_recipe_archive_v3\

- **archive_import_summary_v3.json** — authoritative headline summary; this is the exact file containing the confirmed mapping percentage/status breakdown.
- archive_recipes_staging_v3.csv — staged recipe records.
- archive_unmatched_ingredients_v3.csv — unmatched ingredient rows.
- archive_collection_coverage_v3.csv — per-collection coverage.

The summary JSON is the file to reopen for the confirmed result. Earlier PowerShell property guesses recipes_staged and mapped_ingredient_rows were not present in that JSON; do not rely on those guessed fields. The terminal summary supplied the confirmed counts.

### Data-quality caveats

- Exact alias + normalized variant account for approximately 66.9%; first-alternative + compound-part handling add approximately 3.3 percentage points.
- Compound splitting clears quantity/unit on generated component rows and records a mapping note; approximately 3,700 original lines were affected.
- Alternatives keep only the first option; other alternatives are not represented as separate ingredient rows.
- 188 of 208 ingredient catalogue entries remain draft_unreviewed. Mapping to those IDs is not proof of validated ingredient identity.
- 70.16% measures mapping coverage, not precision, recipe quality, source-rights clearance, allergen verification, or publication readiness.
- Do not claim a recipe or ingredient is allergen-free without reviewed evidence.

### Live D1 checkpoint — 2026-12-11

- Database: ntaybo-db. Worker: https://ntaybo-web.awichichedi9.workers.dev/
- Recorded live counts after migration 0003: 208 ingredients, 396 aliases, 5 recipes; database size approximately 0.23 MB.
- No archive recipes or archive ingredient rows have been imported into live D1.
- Existing backup: C:\Users\awich\ntaybo_d1_backup_20261211_110329.sql (150,455 bytes).
- Existing public recipes schema requires Arabic and French title/description/step fields. The archive is English-first; do not insert it into the public table with fabricated translations or placeholders.

### Cloudflare Free constraints recorded 2026-12-11

- D1 maximum size: 500 MB per Free database; Free account storage quota: 5 GB.
- Free daily limits: 100,000 rows written and 5 million rows read per account per day. These limits are account-wide; other workloads consume the same budget.
- At least 446,112 recipe + ingredient rows are involved before additional steps, metadata, indexes, or relation rows. Five days is only a theoretical lower bound at the daily write cap; actual import may take longer.
- The ZIP's approximately 80 MB compressed size does not establish final D1 storage size. Measure the local SQLite result before deciding whether the archive fits.
- Re-check current limits before import: https://developers.cloudflare.com/d1/platform/limits/ and https://developers.cloudflare.com/workers/platform/pricing/.

### Safe proposed architecture

Keep the existing approved public recipe table unchanged and create a separate archive staging layer preserving original English text, source language/provenance, raw ingredient strings, nullable canonical IDs, mapping method/confidence, and review/publication state. Default archive records to unpublished/pending review. Publish only after source-rights, quality, ingredient, allergen, and localization review. This is a proposal, not an applied migration or approved remote import.

Known follow-up: public ingredient list/parser paths have been observed returning draft catalogue entries. Filter draft_unreviewed entries from public search/parser suggestions until reviewed.

### Build-log interpretation

The full v3 run generated local staging/report files only. No remote D1 rows were written, no migration was applied for the archive, and no production deploy was performed. Preserve the v3 report directory and do not overwrite it; future full runs should use a new versioned output directory or a timestamped backup.
# 2026-12-12 — Archive importer v4 conservative alias pass

- Added `kitchen-data-factory/scripts/ntaybo_archive_importer_v4.py` as an isolated copy of v3 so the v3 importer and its reports remain unchanged.
- Added collision-checked, explicit historical English synonyms for existing catalogue entries and conservative preparation-word normalization (`boiled`, `cooked`, `roasted`, `ordinary`). Raw source ingredient text remains preserved in staging records.
- Compile check passed with `python -m py_compile kitchen-data-factory/scripts/ntaybo_archive_importer_v4.py`.
- Ran the same reproducible 620-recipe stratified sample (seed 42) against the local ZIP. Mapping increased from v3's 3,184/4,420 (72.04%) to v4's 3,216/4,420 (72.76%): 32 additional ingredient rows mapped, with 1,204 still unmatched. No parse errors; live database was not modified.
- v4 output: `kitchen-data-factory/data/imports/open_recipe_archive_v4/`; summary: `archive_import_summary_v4.json`.
- Next: review the v4 unmatched tail for more unambiguous aliases; keep ambiguous generic terms unresolved. Do not infer full-archive coverage from the 620-recipe sample.

# 2026-12-13 — Full-method recipe import pivot

- Owner clarified that every uploaded recipe must include its full cooking method; linking to an external method is unacceptable. Removed the previously prepared Forkue metadata-only scripts and Worker filter. No Forkue content was imported or deployed.
- Added `script/prepare_wikibooks_recipes.py` to fetch English Wikibooks Cookbook pages, retain full ingredient/method sections, source URL and revision, require at least 3 ingredient lines and 2 numbered method steps, prioritize requested cuisine categories/mentions and recent edits, then write JSONL and idempotent 50-row SQL batches for 2,000 recipes.
- Added `script/publish_wikibooks_recipes.sh` to harvest and validate full methods, import into remote D1, then build/deploy. CC BY-SA 4.0 attribution and share-alike are preserved per record.
- Updated Worker filters so only public-domain records and explicit `wikibooks_full_recipe` CC BY-SA records are exposed. Archive detail view renders complete steps and source/license attribution.
- Follow-up: removed the clickable source-page anchor at the owner's request; complete method stays in Ntaybo while exact source title, URL as plain text, credit, and license stay visible for attribution.
- Local preview requested. Vite could not bind on `0.0.0.0:5173` or `127.0.0.1:5173` in the managed shell (`listen EPERM`). Owner can start from their terminal with `cd apps/web && npm run dev -- --host 127.0.0.1` and open `http://127.0.0.1:5173`.
- **Not yet fetched/imported/deployed.** This shell has DNS resolution failure for external datasets. Wrangler is also unauthenticated (`npx wrangler whoami` requests `wrangler login`). No remote DB write or deploy. `python3 -m py_compile script/prepare_wikibooks_recipes.py`, `bash -n script/publish_wikibooks_recipes.sh`, `npm run build`, and `npx wrangler deploy --dry-run --outdir /tmp/ntaybo-wrangler-dry-run` passed; no tests were run.
- Handoff: `docs/AI_HANDOFF.md`. Next action: `cd apps/web && npx wrangler login`, then from repo root run `bash script/publish_wikibooks_recipes.sh` in an internet-connected terminal. Verify count and sample methods/attribution live.


## 2026-12-14 — Tunisian-first MVP direction

### Owner decision

- Replaced the immediate large-database / 2,000-recipe international launch objective with a Tunisian-cuisine-first MVP.
- The long-term catalogue target is approximately 1,000 distinct Tunisian recipes, generated in separate manageable batches. This is not a launch blocker; a smaller reviewed catalogue can launch first.
- The first product priority is a good bilingual Arabic/French menu and dependable recipe browsing/details, not completing a massive database or expanding every data domain.
- International recipes, the large Open Recipe Archive, archive-wide translation/import, advanced planning, shopping/budgeting extensions, and other database tables are deferred until later needs justify them.
- Existing archive, translation, importer, and data-quality work must be preserved, not deleted.

### Content safeguards

- Generate structured recipe batches (recommended 25–50 records per output), validate and deduplicate across batches, and review before publication.
- Do not invent regional provenance, sources, licenses, nutrition/allergen guarantees, or cooking facts. Treat generated content as draft until editorially checked.
- Keep Arabic/French aligned and retain provenance/rights information where source material is used.

### Boundaries

- Documentation-only scope update. No recipe data was generated/imported, no schema or migration was changed, no live D1 database was modified, and no deployment was performed.
- Strict $0 rule and main-only preference remain active.


## 2026-12-14 — Production recovery and visual recipe direction

- Owner pulled `main` updates on Kali, installed dependencies, restored Wrangler authentication, passed the Vite production build, and deployed Worker `ntaybo-web` (version `bba9c2db-e048-40cd-bb15-01c8d82bfe17`) to the existing Cloudflare deployment. This was a Worker/static-assets deployment, not a D1 migration.
- Diagnosed production recipe-match and recipe-detail HTTP 500s from Worker tail: D1 lacked `recipes.origin_country`, which the deployed Worker selected. Remote migration listing showed `0006`–`0009` pending. Owner explicitly approved applying the four pending migrations.
- Before the deduplication migration, read-only inspection checked 36 duplicate groups / 72 rows. Each duplicate pair matched on quantity, unit, optional flag, and sort order. The final conflict count reported by the owner was zero.
- Owner subsequently reported the web app working and affected recipe API requests returning HTTP 200. The final migration-list output was not captured in the conversation; verify it if operational confirmation is needed. No additional deployment was requested.
- Owner shared Gemini's UI review: fix language leakage and French unit pluralization; reduce recipe-card badge clutter; speed up ingredient entry; clarify planner budget and slot behavior; clarify shopping-list completion; add cooking-mode exit and actionable timers.
- Owner selected mixed visuals (real food photography plus reusable illustrated cooking actions), starting with recipe cards and recipe detail pages.
- Repository inspection found existing D1 media fields: `recipes.image_reference`, `image_source`, `image_license`, and `recipe_steps.image_reference`. The current Worker projections and frontend types/components do not yet expose/render those references. Recipe detail currently displays raw ingredient IDs instead of localized names. No image schema change is currently justified.
- Next implementation is a read-only media/rights inventory, then Worker/API/UI wiring and a five-approved-Tunisian-recipe pilot. Preserve Arabic RTL/French LTR, alt text, fallbacks, optimized local static assets, and the $0 rule.
- No new image assets, schema changes, or additional D1 mutations were made as part of this documentation update.



## 2026-12-14 — Internet-sourced recipe photography workflow

- Owner chose real dish photographs sourced from the internet for the four current recipes and all future dishes; AI-generated food images are not acceptable for this purpose.
- Added `kitchen-data-factory/scripts/source_recipe_photos.py`. It searches Wikimedia Commons, filters for an explicit allowlist of public-domain/CC0 and attribution-compatible CC BY/CC BY-SA licenses, requires a source page and license URL (and author for attribution licenses), validates image bytes, creates a local review HTML page, and downloads manually selected files as optimized 480px/960px WebP variants.
- The script records source file title, exact Commons page, author/credit, license, license URL, and transformations in `apps/web/public/images/recipes/credits.json`. Its SQL command prints updates only; it does not connect to D1.
- Updated AI handoff, SDD, README, decision register (D-020), and roadmap with the permanent sourcing policy and review workflow.
- Initial verified Tunisian set remains four recipes: Brik au thon, Ojja, Makrouna, and potato shakshouka. The Mediterranean omelette is not a fifth Tunisian recipe and must not be used to pad the pilot.
- This commit adds the sourcing tool and documentation only. No candidate has been approved or downloaded, no image asset has been committed, no D1 migration/write was performed, and no deployment occurred.


## 2026-12-14 — Recipe image data path and initial Commons research

- Added Worker match/detail projections for the existing `recipes.image_reference`, `image_source`, and `image_license` fields; detail now includes step `image_reference` and localized ingredient names via the existing `ingredients` table.
- Extended frontend API types and added reusable recipe image rendering with responsive card/detail slots, lazy loading, and localized missing-image fallbacks. Category browsing now carries image metadata into the same card component.
- Fixed the Vite local archive-preview middleware so missing ignored preview data is handled as a clear 404 response rather than an unhandled rejected promise on a clean clone.
- Added a candidate research ledger. Initial Commons candidates: Brik `File:Brika tunisia.jpg` (Meriemou, CC BY-SA 4.0); Ojja `File:Tunisian Ojja.jpg` (Una723, CC BY 4.0); Tunisian pasta `File:Pate tunisienne.jpg` (KaoutherBed, CC BY-SA 4.0). Potato shakshouka still needs a more accurate photo; the researched chakchouka variant contains mushrooms/olives and is not approved for that recipe.
- These are code commits, not a validated release: build/typecheck and browser QA remain pending on the owner's local checkout. No image binaries or credit manifest were committed. No live D1 write, migration, or deployment.

## 2026-12-14 — Pilot recipe photo integration checkpoint

- Local owner checkout reports a successful `npm install` (0 vulnerabilities) and `npm run build` (Vite build passed).
- Three optimized WebP image pairs exist locally (480×360 and 960×720; approximately 400 KB total): Brik, Ojja, and Tunisian pasta. The potato shakshouka image remains intentionally absent pending a matching, licensed photograph.
- Read-only production D1 inspection confirmed the four pilot recipe ingredient lists and confirmed that `recipes.image_reference`, `image_source`, and `image_license` already exist. No schema change is required.
- Added migration `0010_pilot_recipe_images.sql` to populate those existing fields for Brik, Ojja, and Makrouna. It has been committed to `main` but has NOT been applied to production. Apply only after the corresponding image binaries and attribution manifest are committed and verified.
- Verified Commons source records: Brik by Meriemou (CC BY-SA 4.0), Ojja by Una723 (CC BY 4.0), and Tunisian pasta by KaoutherBed (CC BY-SA 4.0). Brik photograph is a generic Tunisian brik and does not verify the tuna filling; use descriptive alt text that does not claim the filling is visible. Pasta photograph is categorized as Tunisian pasta but does not confirm this exact tuna/harissa variation.
- No deployment occurred. Worker deployment remains separately gated by explicit owner approval.


## 2026-12-14 — Recipe-photo pilot deployed; v0.2 experience phase started

### Completed

- Owner confirmed all seven recipe-photo assets are tracked in Git: six optimized WebP variants and `apps/web/public/images/recipes/credits.json`.
- Production D1 migration `0010_pilot_recipe_images.sql` was applied successfully. It assigns verified image paths, source pages, and licenses to `rec_brik_thon`, `rec_ojja_simple`, and `rec_makrouna_harissa_ton`; `rec_shakshouka_potato` intentionally remains without an image.
- Production recipe-list and Brik-detail API responses returned the expected image metadata and localized ingredient names.
- Owner explicitly authorized production deployment. `npm run deploy` completed successfully from `apps/web`; Cloudflare uploaded 10 new/modified static assets, including all recipe images and the attribution manifest.
- Deployed Worker: `ntaybo-web`; version `d85300b6-d8cd-4d62-93da-ef79bb5eb2d8`; production URL `https://ntaybo-web.awichichedi9.workers.dev`.
- Production build passed with Vite 8.4.1 (24 modules transformed).

### Verification still required

- Before deployment, the image URL returned `200 text/html`, which was the SPA fallback and not a valid image. The deployment output confirms the files were uploaded, but post-deploy image content-type/byte verification has not yet been supplied.
- Verify all three `*-960.webp` URLs return `200` with `content-type: image/webp`; download one and confirm its file signature.
- Manually inspect recipe cards and detail pages in French and Arabic at desktop and mobile widths, including the missing-photo fallback for potato shakshouka.
- Do not claim the visual/browser QA is complete until those checks pass.

### Next milestone — v0.2 recipe experience

1. Finish post-deploy image and bilingual responsive verification.
2. Audit the five current recipe cards/detail pages for hierarchy, image behavior, metadata density, ingredient labels/units, and instruction readability.
3. Fix the highest-impact recipe-quality/localization issues without changing architecture or adding paid dependencies.
4. Then improve ingredient-based discovery and only afterward revisit planner enhancements.

No new D1 schema, paid service, or additional production write was introduced in this step.

## 2026-12-14 — Adjustable servings and recipe-detail readability

- Added a bilingual servings stepper to recipe detail pages, bounded to 1–20 servings.
- Ingredient quantities now scale from default_servings without mutating the recipe payload; displayed values are rounded to two decimal places and use the existing localized unit labels.
- Improved ingredient grid behavior, preparation-step separators, and long-text wrapping with responsive CSS and logical properties for RTL/LTR.
- Commits: 1f83e411 (feat: add adjustable recipe servings), 699af80b (style: improve recipe detail readability).
- Validation status: source changes committed; build and browser QA pending. No production deployment or D1 operation performed.
---

## 2026-12-14 — Admin recipe image review dashboard planning

**Type:** Requirements and implementation plan only. No code, schema, database, storage, or deployment changes.

Owner requirement:
- Once recipes are uploaded to D1, the owner can start a recipe-image sourcing job from an admin dashboard.
- Each candidate is previewed and must be explicitly accepted or rejected.
- Rejection records the candidate and retrieves another candidate for the same recipe.
- Acceptance downloads/validates/optimizes the exact reviewed file, records attribution, and links it to the recipe.
- The process is resumable and reports queue/job states.

Documented safeguards:
- Real, individually verified openly licensed photos only; no AI food imagery, arbitrary search-result downloads, or hotlinking.
- Preserve exact source, file title, author/credit, license name/URL, and transformations.
- No candidate is published or linked before owner acceptance.
- Protect admin UI and endpoints; existing Sign in button is not authentication.
- Strict $0 remains; no billing activation, paid storage/API/subscription/domain.
- Reuse existing recipe image fields; defer schema changes until the read-only audit proves a need.

**Next action:** Step 1 read-only audit of D1 image coverage, schema, Worker routing, authentication feasibility, static asset constraints, and no-cost storage options. No production writes or deployment.
### 2026-12-14 — Image dashboard Step 1: preliminary code audit

Read-only repository inspection completed:
- No admin authentication/authorization middleware or admin routes found in the Worker.
- Existing frontend Sign in control is not connected to authentication.
- Worker API currently has public routes and wildcard CORS; this is not admin protection.
- Existing recipe image fields can hold the approved asset reference, source, and license.
- Static assets are served from the existing Vite/Cloudflare Worker asset directory.
- No image search, processing, authentication, or object-storage package is currently present.
- Account-specific Cloudflare Access/R2 capability and cost status remain unverified.

No files outside documentation, dependencies, schema, D1 data, or production deployment were changed by this audit. Live D1 coverage query remains pending.

### 2026-12-14 — Admin image dashboard Step 1 completed

Production D1 read-only query: 5 total recipes, 3 with image references, 2 missing (60% coverage).

Findings and recommendations:
- Worker currently has no admin auth; decorative Sign in UI is not security.
- Reuse existing recipe image metadata fields.
- Workers Free static assets allow 20,000 files/version and 25 MiB/file; appropriate for the initial ~1,000 recipes at two variants each, not the deferred 54,843-record archive.
- Cloudflare Access Zero Trust Free is advertised for under 50 users and can protect Worker applications; account-level setup/payment prompts and path configuration remain to be verified.
- R2 free allowance is 10 GB-month, but excess usage is billable; not selected under strict $0.
- Recommended pipeline: Access-protected admin paths + Worker JWT validation, minimal D1 review queue, Wikimedia Commons candidates, local accepted-image downloader/optimizer, static assets, then final D1 image linkage after assets are deployed.

Step 1 is complete. No application code, D1 schema/data, Access configuration, R2 bucket, billing setting, or production deployment was changed.


## Admin image-review workflow — implementation update (2026-12-14)

- Added Worker admin authentication endpoints: password login, signed 8-hour HMAC session cookie, session check, and logout.
- Added the bilingual FR/AR sign-in dialog and connected the existing header sign-in control. The dashboard itself is not implemented yet.
- Added `ADMIN_PASSWORD` and `ADMIN_SESSION_SECRET` Worker environment types. Local `.dev.vars` files are ignored by Git.
- Login throttling is currently per-isolate only and is defense-in-depth, not production-grade distributed rate limiting. Do not expose production login until an appropriate edge rate limit is in place and security testing is complete.
- No secrets configured, no production deployment, and no D1 writes performed.
- Next: local build and auth-flow tests, then implement the protected admin dashboard and candidate review workflow.

### 2026-12-14 — Admin dashboard Step 2: read-only recipe queue implemented

- Added authenticated `GET /api/v1/admin/recipes/image-queue`.
- Endpoint returns global counts and paginated records from `recipes` only; no archive rows.
- Added filters for missing/existing/all images and search across ID, slug, French title, and Arabic title.
- Connected the dashboard counts, table, search, filter, refresh, and pagination.
- Existing image metadata fields are reused; no schema migration or dependency added.
- D1 values are rendered with DOM `textContent`.
- This implementation is read-only: no external image search, candidate persistence, downloads, recipe updates, or publication.
- Updated `docs/ADMIN_DASHBOARD.md` with API behavior and local test checklist.

Not yet verified by the owner: local build, queue counts, filters/search/pagination, and unauthenticated API denial. No production deployment or D1 writes were performed.

## 2026-12-14 — Persistent Wikimedia candidate review

- Added local migration `0011_recipe_image_review.sql` for review jobs, candidate metadata, and append-only event history.
- Added session-protected endpoints to queue selected missing-image recipes, search Commons candidates, record explicit accept/reject decisions, inspect job counts/history, and pause/resume.
- Added dashboard controls for selected recipes and one-at-a-time candidate review.
- Commons candidates are restricted to known CC0/Public domain/CC BY/CC BY-SA licenses, HTTPS Wikimedia upload URLs, supported raster MIME types, minimum dimensions, and a 20 MB source ceiling.
- Acceptance does not download or link an image. No production D1 migration or deployment performed.
- Pending local verification: apply migration 0011 with `--local`, build, then exercise start/search/reject/accept/pause/resume and verify no recipe image fields change.


## 2026-12-14 — Local Wikimedia candidate-review workflow verified by owner

- Owner synchronized local `main` to `origin/main` at `942dd20`; local `.gitignore` change for `apps/web/.wrangler/` was preserved.
- Owner confirmed local D1 had migrations 0001–0010 applied and five curated recipe rows. Migration `0011_recipe_image_review.sql` was applied with `--local`; no `--remote` migration was run.
- The dashboard initially showed only the queue because `/admin` is served from the built `apps/web/dist` asset directory. Rebuilding with `npm run build` resolved the stale static page.
- Owner confirmed the review interface was working. Local Wrangler logs showed HTTP 200 for session, recipe image queue, review-job listing, review-job creation, and current-candidate retrieval for `rec_chicken_omelette_cheese` and `rec_shakshouka_potato`.
- Verification is limited to owner-reported local browser/API behavior. No automated test output, candidate approval accuracy, or production readiness is claimed.
- No production D1 migration/write, image download, image linkage, or deployment was performed.

### Next: accepted-image ingestion (planned, not implemented)

- Audit and harden the existing `source_recipe_photos.py` workflow before reuse. Its current `pick` operation downloads and writes assets/attribution once given a file title; it does not yet provide the required accepted-candidate-ID boundary or a separate final recipe-link confirmation.
- Implement a local-only, exact-candidate ingestion step with redirect/final-host, status, MIME, file-signature, decoded-format, dimension, and byte-limit validation.
- Generate optimized WebP variants and a complete attribution record, then present a local preview.
- Keep recipe image fields unchanged until a separate explicit link action.
- Test retries, duplicates, source metadata changes, invalid downloads, attribution completeness, and local asset delivery.
- No paid storage, remote D1, production deployment, or automatic image publication.


## 2026-12-14 — Accepted-candidate ingestion script added (not yet locally tested)

- Added `kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py` with separate `prepare`, `install`, and `sql` commands.
- `prepare` performs local-only D1 SELECTs, requires an accepted Wikimedia candidate, re-fetches Commons metadata, checks the exact reviewed file/page/URL and license/creator, restricts downloads and redirects to HTTPS `upload.wikimedia.org`, validates response type/size and decoded image properties, and writes WebP variants plus a review JSON to a non-public staging directory.
- `install` is a separate explicit step. It rechecks candidate acceptance and recipe image state, verifies staged hashes and attribution, refuses existing output/manifest entries, then installs local static assets and updates `credits.json`. It does not write D1.
- `sql` prints a conditional recipe UPDATE only; it does not execute it.
- Local Python syntax, Wrangler JSON parsing, Pillow conversion, and end-to-end behavior have NOT yet been tested. Owner must run the documented checks before using a real candidate.
- No image asset, attribution record, D1 mutation, production operation, or deployment was performed by this code change.


## Multi-source image discovery (local implementation)

The review workflow now has a provider-neutral candidate ledger in migration 0012 and supports:
- Wikimedia Commons: existing source, metadata, and strict CC/public-domain allowlist.
- Openverse: anonymous API discovery for CC0, CC BY, CC BY-SA, and Public Domain Mark candidates. Search terms include the recipe's French and Arabic titles; direct original URLs are recorded for later validation.
- Library of Congress: public JSON API discovery. Results are references only until item-level rights and downloadable resource metadata are independently checked.
- Pinterest: manually add a full `https://www.pinterest.com/pin/{id}` reference to a recipe's review job. It is a source-discovery lead only; Pinterest API search requires an authenticated OAuth app and the partner-pin endpoint is not generally available.

All providers feed the same pending/accept/reject UI and activity history. The source provider is included in the decision request. Pinterest acceptance is blocked. Library of Congress acceptance is blocked until license metadata is available. Openverse candidates may be accepted as review decisions, but this does not download or attach them.

**Important implementation boundary:** the current accepted-photo ingestion script still supports Wikimedia Commons only. Openverse and Library of Congress candidates have `download_allowed=0`; no external candidate is automatically imported. A provider-specific ingestion and exact rights revalidation phase is still required. No production migration, D1 write, or deployment has been performed.

Local verification must apply migrations 0011 and 0012 locally, build the web app, then exercise each provider from the authenticated dashboard. Treat the current provider integration as unverified until those checks pass.

## 2026-12-14 — Image discovery accuracy and Pinterest research

Implemented on `main`:
- `0013_recipe_image_relevance.sql`: adds relevance score and match-reason fields to Commons and external candidate tables.
- Worker scores candidates against localized title tokens, dish aliases, non-optional ingredients and cuisine; Openverse tags contribute to the score. Candidate review order is relevance descending.
- Provider discovery failures are isolated and logged individually. An LOC 403 no longer blocks Commons/Openverse discovery or turns the entire review job into an error.
- Admin UI displays relevance and matching reasons.
- Pinterest button constructs a recipe/ingredient-specific Pinterest search and opens it in a new tab, with a durable event record. No pin paste is required to begin. No scraping, direct pin import, or rights inference is performed.

Not yet locally verified after this change. Apply migration 0013 locally and run `npm run build` before testing. No production changes.


## 2026-12-14 — Five bilingual recipes for local testing

Added migration `apps/web/migrations/0014_add_five_test_recipes.sql` with five original Tunisian recipes: lablabi, slata mechouia, vegetable couscous, lentil chorba, and Tunisian tajine. Each includes Arabic/French titles and descriptions, structured ingredient rows, and three bilingual cooking steps. Ingredient IDs were checked against the expanded catalogue migration. No images or unverified cost estimates were assigned. The records are marked approved so local recipe search and the admin image-review workflow can test them. Migration has been committed but has not been applied locally or remotely; no deployment or production write occurred.


### Migration 0014 SQL correction

The first local application attempt exposed a SQLite `too many terms in compound SELECT` error in the ingredient inserts. The migration was corrected to use one multi-row `VALUES` insert instead of compound SELECTs. The corrected migration is committed; the owner should pull and retry locally. The failed attempt did not establish that the recipes were inserted. No remote database was touched.


## 2026-12-15 — Multi-source recipe photo dashboard

- Added migration `0015_multisource_image_providers.sql` for a provider-neutral Pixabay/Pexels/Flickr candidate ledger without rebuilding the legacy tables.
- Added optional Worker secret bindings for Pixabay, Pexels and Flickr; keys are never exposed to the browser.
- Added isolated official API discovery adapters for Pixabay, Pexels and Flickr, preserving source page, original/thumbnail URLs, creator, license and recipe-relevance metadata.
- Added a combined pending-candidate gallery endpoint and connected the dashboard's filterable gallery.
- Added manual discovery links for Unsplash, Foodiesfeed, Scatter Jar, Free Food Photos and Kaboompics. No HTML scraping is used for sites without supported APIs.
- Added `ingest_accepted_multisource_recipe_photo.py` for individually accepted Pixabay/Pexels/Flickr candidates. It rechecks provider metadata, verifies approved image hosts and image bytes, stages optimized WebP variants, records attribution, and prints SQL rather than changing D1.
- The dashboard now offers a copyable local prepare command for Commons and the new API-backed providers.
- Local D1 migration, build and manual browser tests remain to be run by the owner. No remote migration, production D1 write, secret upload or deployment was performed.


## Pinterest Partner Pins visual selection gallery (2026-12-15)

Replaced the Pinterest bookmarklet/manual URL workflow on `/admin` with an in-dashboard Pinterest Partner Pins gallery. For the selected recipe, the Worker makes an authenticated call to Pinterest's official beta endpoint and requests 20 Pins per page. The dashboard displays image previews, title/description, Pin link, region selector, and pagination. **Mettre en couverture** writes only the canonical Pin URL to the recipe's image fields; there is no image download or local storage. When a recipe gets a cover, the admin queue automatically selects the next recipe.

Configuration: `PINTEREST_ACCESS_TOKEN` is server-only and belongs in the untracked `apps/web/.dev.vars` for local work. Never commit or paste a real token. Pinterest says Search Partner Pins requires app beta approval and OAuth scopes `boards:read` and `pins:read`. Pinterest's endpoint does not support Tunisia; selectable countries are AU, CA, GB, IE, NZ and US. This is explicitly shown in the dashboard.

The multi-source dashboard is retained at `/admin/multisource`. No remote D1 change, production deployment, image download, or public image-file creation is part of this change. Local build and live API verification remain required, using a fresh non-exposed token.


## Unified live recipe-photo discovery (2026-12-15)

The main admin image page now displays Pinterest and Openverse suggestions together rather than forcing the administrator to switch to the legacy multi-source page. It requests 10 results from each provider and interleaves them in one grid. Requests run independently; an unavailable Pinterest endpoint leaves the Openverse gallery usable.

Openverse candidates are limited to openly reusable licence classes (CC0, Public Domain Mark, CC BY and CC BY-SA). A selection is revalidated through Openverse's image-detail endpoint before updating the recipe's live image reference. The application stores the source landing page and licence/creator attribution and presents them below the public recipe image. Pinterest selections still store a Pin reference and render through the official embed. Neither provider's image bytes are downloaded in this admin action.

The older `/admin/multisource` workflow remains available. This change adds no migration and performs no remote D1 operation or deployment. Local verification: pull `main`, run `npm run build` from `apps/web`, start `npx wrangler dev --local`, open `/admin`, select a recipe, and verify both provider results, independent failure handling, replacement confirmation, and public source/licence credits.


## Openverse empty-result diagnostics and broader search fallback (2026-12-15)

The combined gallery now searches with up to four progressively broader recipe phrases (curated dish alias, title/cuisine, ingredient-rich phrase, and bilingual title fallback). Each query is isolated with Promise.allSettled, so an individual Openverse query failure does not discard successful queries. The gallery preview uses Openverse's documented thumbnail field while the selected recipe cover retains the direct original image URL. The UI reports the number of API records examined and records rejected by source/licence metadata checks to distinguish empty search results from filtering problems.

No schema migration, paid service, production write, or deployment is involved.


## Openverse thumbnail 424 fallback (2026-12-15)

Some Openverse thumbnail proxy requests return HTTP 424 with `Thumbnail unavailable from provider` (including a current Wikimedia thumbnail sizing issue). The primary gallery preview now uses the original direct media URL from the Openverse image record, while the thumbnail endpoint is optional metadata and no longer a reason to discard a candidate. The browser uses the standard strict-origin-when-cross-origin referrer policy instead of suppressing the referrer entirely. Cover selection still re-fetches and verifies the image detail record, then stores the direct media URL and attribution fields. No image bytes are proxied, downloaded, or stored by this change.


## 2026-12-15 — Pixabay added to the combined recipe-photo gallery

- Added official optional Pixabay API search to the existing `/admin` page. Pinterest, Openverse, and Pixabay now share one gallery, up to 10 results from each source.
- Added 20 Tunisian dish aliases with Arabic/French title matching and paired English/French search phrases.
- Pixabay candidate filtering requires photo type, food category, landscape orientation, and 1000×650 minimum dimensions. Candidate ranking uses text relevance, resolution and popularity indicators.
- Search result payloads are cached for 24 hours. The API key remains server-side.
- Pixabay selection is recorded as an accepted local candidate; the UI provides one import command which revalidates, downloads only the selected photo, generates WebP variants, keeps attribution, builds the app, and updates LOCAL D1. No remote D1 or deployment.
- The existing Pinterest/Openverse flow and old multi-source dashboard are preserved.


## 2026-12-15 — Preview errors and pending Pinterest Partner Search

- Added an explicit `PINTEREST_PARTNER_SEARCH_ENABLED` gate. It defaults to disabled, returns a non-error status to the gallery, and avoids repeated upstream calls while Pinterest Partner Search approval is pending.
- Openverse's own `/thumb/` proxy is no longer sent to the browser because it can return HTTP 424 error content that Chromium blocks as an image.
- For Openverse originals on `upload.wikimedia.org`, the gallery now derives a native 500px Wikimedia thumbnail URL on `thumb.wikimedia.org`. Original URL and attribution validation are unchanged.
- Non-Wikimedia media hosts can still reject direct browser previews. The exact full Request URL and response Content-Type are needed to diagnose any remaining ORB failures.
- No image bytes are downloaded by the preview change. No deploy or remote D1 operation.


## 2026-12-15 — Distinguish lentil chorba from frik chorba

- Added a dedicated Tunisian lentil-chorba alias in English and French for `rec_chorba_lentilles_test`.
- Search ranking gives a strong boost to lentil-specific matches and downranks other variants.
- Openverse and Pixabay candidate filters now exclude results explicitly labelled frik/freekeh when the recipe is the lentil-chorba variant and the metadata does not also identify lentils.

## 2026-12-15 — Wikimedia Commons added to the main recipe-photo gallery

- Added a session-protected live Commons search endpoint to the Worker and connected it to the unified /admin gallery.
- Searches multiple recipe phrases through the Commons MediaWiki Action API, ranks by recipe/ingredient relevance and resolution, and returns up to 10 candidates per page.
- Filters to supported raster photos with valid Commons description pages, HTTPS upload URLs, size/dimension limits, and machine-readable CC0/Public Domain/CC BY/CC BY-SA licence metadata.
- Added exact-file revalidation on selection. Only after the admin selects a candidate and confirms replacement when needed does the Worker update that recipe's existing image fields with the original media URL, source page, creator/credit, and licence.
- Pinterest Partner Search remains disabled pending approval. Library of Congress is intentionally not placed in the selectable live gallery yet: its rights statements need a separate item-level verification gate.
- No schema change, secret, paid API, image download, remote D1 migration/write, or deployment was performed. Local build and browser/provider verification are still required.
