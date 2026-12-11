# Ntaybo Web + Cloudflare Roadmap

## Product target

Create a mobile-first, Tunisia-first cooking web app where a guest can enter ingredients in French or Arabic, confirm the interpreted ingredients, receive trustworthy recipe matches, and open clear cooking instructions. The web app becomes the pilot product and the shared product foundation for Android later.

## Current baseline

- Backend: FastAPI in `services/api/`.
- Data: JSON-backed ingredient and approved recipe files in `kitchen-data-factory/data/`.
- Tests: `tests/test_api_vertical_slice.py`.
- Frontend: React + TypeScript + Vite in `apps/web/`.
- Deployment configuration: `apps/web/wrangler.jsonc`.
- Production Cloudflare target: Workers Static Assets + Worker API + D1.

## Milestones

### W0 — Local web foundation

- [x] Run the frontend production build successfully with Vite from `apps/web`.
- [ ] Complete a clean `npm install` and generate `package-lock.json` in the local environment.
- [ ] Run the frontend locally with `npm run dev`.
- [ ] Confirm the responsive landing screen at desktop and mobile widths.
- [x] Add a local API URL configuration without hardcoding deployment secrets.

Exit condition: the frontend builds and runs locally.

### W1 — Ingredient-to-search vertical slice

- [x] Create `src/lib/api.ts` with typed calls for text parsing and recipe matching.
- [x] Add manual ingredient catalogue search.
- [x] Add free-text ingredient entry.
- [x] Show parser candidates in a confirmation/editing view.
- [x] Submit confirmed ingredient IDs to `/api/v1/recipes/match`.
- [x] Show `you_can_cook_now` and `almost_ready` recipe groups.
- [x] Add loading, empty, error, and retry states.

Exit condition: a user can go from ingredients to recipe matches in the browser.

### W2 — Recipe experience

- [x] Add recipe cards with time, difficulty, missing ingredients, and category.
- [x] Add recipe detail view from matching results.
- [x] Add ingredients, quantities, steps, source attribution, and video metadata handling.
- [x] Add a readable step-by-step cooking mode.
- [x] Verify Arabic RTL and French LTR layouts.

Exit condition: a user can select a recipe and follow it without returning to the API docs.

### W3 — Cloudflare Worker API foundation

- [x] Convert the existing data model to a D1-compatible SQLite schema.
- [x] Import approved ingredients and recipes into a local D1 database. (Seed SQL generated and verified in SQLite; run `wrangler d1 migrations apply ntaybo-db --local` after repairing `node_modules`.)
- [x] Create a Worker API route for health and read-only ingredient search.
- [x] Add parameterized queries and input validation.
- [x] Add Worker bindings and generated types. (Bindings and `Env` types added; `cf-typegen` script ready.)
- [x] Point the frontend to the Worker API in preview/deployment environments.

Exit condition: the deployed web app can read ingredients from D1 through a Worker.

### W4 — Cloudflare deployment

- [x] Authenticate Wrangler locally.
- [x] Create the Cloudflare Worker project/database only after reviewing free-tier and billing settings.
- [x] Deploy a preview build.
- [x] Test SPA fallback, API routes, CORS, and mobile layout.
- [x] Add a production deployment command and rollback notes. (`npm run deploy`; rollback via `npx wrangler rollback`.)

Exit condition: a public preview URL serves the web app and its API successfully.

### W5 — Pilot readiness

- [ ] Add favorites only if the core flow is stable.
- [ ] Add a basic shopping list only if it does not delay recipe discovery.
- [x] Add strict allergen filtering tests and UI.
- [ ] Add privacy and content attribution links.
- [ ] Run accessibility, low-connectivity, Arabic RTL, and French LTR checks.
- [ ] Record pilot feedback and failed ingredient aliases.

Exit condition: the core journey has no known critical defects and remains within the zero-spending rule.

## Cloudflare architecture

```text
Browser
  -> React/Vite static assets served by Workers
  -> Worker API routes
  -> D1 SQLite database
  -> optional R2 only for project-owned media later
```

The existing FastAPI API remains valuable as the local reference and migration safety net. Do not delete it until the Worker endpoints have equivalent tests and behavior.

## Scope guardrails

- No photo recognition in the pilot.
- No paid API, paid hosting, paid domain, or automatic billing activation.
- No unreviewed recipe content.
- No downloaded or rehosted YouTube videos.
- Allergies are strict exclusions, not soft ranking preferences.
- Cost estimates must state their assumptions.


## Parallel data-factory workstream — DQ1

The archive ingredient-resolution work is tracked separately from W5 and does not block or silently change the deployed pilot. See [MILESTONE_DQ1_INGREDIENT_RESOLUTION.md](MILESTONE_DQ1_INGREDIENT_RESOLUTION.md).

- [ ] DQ1.1 baseline and regression fixtures.
- [ ] DQ1.2 general international catalogue and curated mapping rules.
- [ ] DQ1.3 compound, alternative, purpose, preparation, and quantity parsing.
- [ ] DQ1.4 conservative fuzzy/context candidate generation and review.
- [ ] DQ1.5 versioned staging re-import and comparative reports.
- [ ] DQ1.6 precision review and owner acceptance.

DQ1 must remain staging-only. It does not authorize changes to D1, the approved recipe seed, or deployed Worker data. W5 remains the web pilot-readiness track.

 
## Archive ingestion readiness — 2026-12-11

**Status: not started; no live archive import.**

Verified: 54,843 recipes, 31/31 collections, 391,269 ingredient rows, 274,533 mapped (70.16%), 116,736 unmatched, 0 parse errors. Authoritative report: C:\Users\awich\ntaybo_reports\open_recipe_archive_v3\archive_import_summary_v3.json. Other outputs in that directory: archive_recipes_staging_v3.csv, archive_unmatched_ingredients_v3.csv, archive_collection_coverage_v3.csv.

Live D1 remains at 208 ingredients, 396 aliases, 5 recipes, approximately 0.23 MB. No archive rows have been imported. Existing public recipes schema cannot store English-only archive content without localization.

Before any remote import:
1. Measure local SQLite storage and per-table counts; do not infer final size from the approximately 80 MB ZIP.
2. Design archive-specific staging tables preserving source language, text, provenance, raw ingredient rows, nullable canonical IDs, mapping method/confidence, and review/publication status.
3. Default records to unpublished and keep them separate from approved public recipes.
4. Test resumable/idempotent local batches against Free D1's recorded 100,000-row/day write limit and 500 MB per-database size limit.
5. Audit mapped IDs because 188/208 catalogue entries remain draft_unreviewed.
6. Filter draft ingredients from public search/parser paths.
7. Review source rights, recipe quality, allergens, and Arabic/French localization before publication.
8. Obtain the owner's explicit decision on full archive staging versus a curated subset.

No migration, remote write, deployment, or paid-plan change is authorized by this roadmap entry.


## Parallel workstream — Local translation benchmark (2026-12-11)

**Status:** Research-only. An isolated Python 3.11.9 environment at `D:\\NtayboTranslationLab` has Argos Translate 1.11.0 and CTranslate2 4.9.2 installed. The Argos package index exposes direct English → French package `translate-en_fr` 1.9 and English → Arabic package `translate-en_ar` 1.0. Model packages have not yet been downloaded or installed.

The current test PC should run CPU-only: its NVIDIA GeForce 820M is Compute Capability 2.1, below the current CTranslate2 prebuilt GPU backend requirement. Test one language at a time due to limited available RAM.

Next: install the two packages in the isolated lab, run a small fixed recipe benchmark separately for French and Arabic, and manually assess terminology, quantities/units, cooking actions, temperatures, negation, and completeness. Keep original English and provenance; machine translations remain drafts. Do not translate the full archive, change app code/schema, write to D1, or deploy as part of this workstream.


### Translation benchmark update — 2026-12-11

The first 18-segment Argos benchmark has been reviewed:
- English → French: 26.867 s; generally understandable, but culinary terminology errors remain. Keep as baseline only.
- English → Arabic: 16.689 s; serious semantic failures (chickpeas → chicken, missing quantities/units, corrupted spices and steps). Reject this Argos package for recipe translation.

Next research task: test `ahmadsy/en-ar-distil-opus-mt` with its CTranslate2 INT8 artifact on the same fixed 18-segment sample. No production app integration, D1 writes, full-archive translation, or deployment is authorized.

## Translation research gate update — 2026-12-11

The second Arabic candidate, `ahmadsy/en-ar-distil-opus-mt` (CTranslate2 INT8, CPU), failed the same 18-segment recipe benchmark. Runtime was 2.944 seconds; output still corrupted chickpea identity, quantities/units, spice names, ingredient descriptions, and cooking actions. Report: `D:\\NtayboTranslationLab\\reports\\benchmark_en_ar_distilled.json`.

Both tested Arabic candidates are rejected. This workstream remains separate from the deployed web pilot. The next code task is an offline evaluator and regression suite; it does not authorize frontend/backend integration, schema changes, public recipe translations, D1 writes, or deployment. See `docs/CLAUDE_NEXT_TASK.md`.

