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


## 2026-12-11 — Local translation lab setup and model inventory

### Completed

- Created an isolated research workspace at `D:\\NtayboTranslationLab`.
- Installed Python 3.11.9 (64-bit) in a dedicated virtual environment at `D:\\NtayboTranslationLab\\python-env`.
- Installed and verified Argos Translate 1.11.0 and CTranslate2 4.9.2 in that environment.
- Refreshed the official Argos package index and inspected direct English-to-French and English-to-Arabic package metadata.
- Confirmed package candidates: `translate-en_fr` 1.9 (Argos 1.9.0) and `translate-en_ar` 1.0.
- Saved the inventory to `D:\\NtayboTranslationLab\\reports\\argos_model_inventory.json`.

### Hardware and execution decision

- Test machine: Intel Core i7-4510U, 2 cores / 4 threads, 7.44 GB RAM; last reported available memory approximately 1.46 GB.
- NVIDIA GeForce 820M has Compute Capability 2.1; current CTranslate2 prebuilt GPU backend requires 3.5 or newer. Benchmark on CPU only. Do not spend time configuring CUDA.
- Run one language model at a time to limit memory pressure.

### Verification and current status

- Python 3.11.9, Argos 1.11.0, and CTranslate2 4.9.2 import/version checks passed.
- Package index refresh and package inventory completed successfully (approximately 0.63 seconds).
- No translation model package has been downloaded or installed yet.
- No translation benchmark has been run.
- No Ntaybo repository application code, dependencies, Cloudflare D1 data, or deployment was changed.

### Next action

Download and install the two direct Argos packages in the isolated lab, then run a small fixed recipe benchmark in English → French and English → Arabic separately. Record outputs, elapsed time, and memory observations; manually review quantities, units, terminology, cooking actions, and completeness. Keep all translations as drafts and do not process the full archive until the benchmark is accepted.


## 2026-12-11 — First Argos recipe benchmark

Owner supplied `benchmark_en_fr.json`, `benchmark_en_ar.json`, and `argos_model_inventory.json`.

- Benchmark set: 18 segments per language (recipe title, description, 8 ingredient entries, 7 steps, temperature).
- Argos 1.11.0 CPU, English → French: 26.867 s total. Most quantities, units, timings and instructions are retained. Errors include `caraway` translated as `carafe` in a step and left untranslated in an ingredient, plus `stovetop` translated as `poêle`. Keep as a baseline; not publishable without review.
- Argos 1.11.0 CPU, English → Arabic: 16.689 s total. Major semantic failures: chickpeas translated as chicken, quantities/units omitted, spice and harissa terms corrupted, and cooking instructions rendered nonsensically. Reject this package for recipe translation.
- Reported available RAM before/after: French 2.025 / 1.877 GB; Arabic 2.075 / 1.882 GB. These are snapshots, not peak RAM measurements.
- The first segment dominated elapsed time (French 21.999 s; Arabic 13.039 s), likely reflecting model initialization/first-call overhead; do not treat total time as steady-state per-segment speed without a warm-up run.

### Next action

Test `ahmadsy/en-ar-distil-opus-mt` using its prebuilt CTranslate2 INT8 package (model-card artifact size approximately 84.3 MB) against the exact same 18 English segments. Its upstream FLORES-200 benchmark is not a recipe-domain guarantee. Use CPU, cap threads at 4, and record load time separately from warm translation time. Keep the failed Argos Arabic model only as a comparison baseline. Do not run a full archive job.

## 2026-12-11 — Second Arabic translation candidate benchmark

### Completed research result

- Tested `ahmadsy/en-ar-distil-opus-mt` using CTranslate2 4.9.2, INT8, CPU, four threads, on the same fixed 18 recipe segments.
- Report: `D:\\NtayboTranslationLab\\reports\\benchmark_en_ar_distilled.json`.
- Model load 0.49 s; first call 0.123 s; all 18 segments 2.944 s.
- Available RAM snapshots: 1.998 GB before / 1.977 GB after (not peak memory).
- Rejected for recipe translation: chickpeas become chicken/garbled words; quantities and units disappear; coriander, garlic, and harissa are corrupted; cooking action and texture meaning are wrong.
- This is the second rejected Arabic candidate after Argos. Speed is acceptable; semantic quality is not.
- No repository application code, dependency, schema, D1, or deployment changes were made by the benchmark.

### Decision and next implementation

Do not run another large translation batch. Next engineering task is a local, offline translation benchmark evaluator with deterministic structural checks and regression tests for the observed failure modes. See `docs/CLAUDE_NEXT_TASK.md` for the scoped implementation brief.

Required deliverable is actual code + tests + sample report, not another documentation-only pass. The evaluator must not claim to prove semantic correctness; it detects critical structural risks and provides an auditable rejection gate before human review.

