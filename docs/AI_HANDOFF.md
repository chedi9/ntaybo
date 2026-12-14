# LATEST OWNER HANDOFF — 2026-12-14 — Wikimedia review locally verified

This checkpoint is authoritative for the admin image-review workflow. Preserve older entries below as historical context.

## Current repository and local state

- Repository: `chedi9/ntaybo`, branch: `main`.
- Owner synchronized local `main` to `origin/main` at commit `942dd20`; the local `.gitignore` change for `apps/web/.wrangler/` is preserved and remains uncommitted.
- The local Wrangler runtime directory is ignored. Do not delete it; it contains local D1 state.
- Local D1 already had migrations 0001–0010 applied and five curated `recipes` rows. Owner applied `0011_recipe_image_review.sql` locally. No remote migration was run.
- Owner started `npx wrangler dev --local` and confirmed dashboard/API operation. Logs show HTTP 200 for admin session, recipe image queue, review-job listing, review-job creation, and current-candidate retrieval for `rec_chicken_omelette_cheese` and `rec_shakshouka_potato`.
- The dashboard initially appeared to omit the review section because Wrangler serves `apps/web/dist`; rebuilding with `npm run build` refreshed the generated static assets. Owner then confirmed the workflow is good.
- This is owner-reported local verification. Do not claim automated tests, candidate visual/license correctness, or production readiness unless separately checked.

## Current admin image-review capability

- Protected admin dashboard at `/admin`; local signed-session authentication is working.
- Read-only curated recipe queue covers `recipes` only (not `archive_recipes`).
- Migration `0011_recipe_image_review.sql` creates persistent job, candidate, and append-only event tables.
- Protected Worker endpoints support starting bounded review jobs, listing jobs/counts, loading the current candidate/history, explicit accept/reject decisions, and pause/resume.
- Candidate discovery uses Wikimedia Commons metadata and a conservative license allowlist. A returned candidate still requires human inspection for exact recipe relevance, source page, creator/credit, and license.
- Acceptance records a review decision only. It does not download, optimize, attach, publish, or change `recipes.image_reference`, `image_source`, or `image_license`.
- All changes and migration 0011 remain local-only. No production D1 migration/write or deployment was performed for this workflow.

## Next phase — accepted-image ingestion and explicit linking

Before coding, inspect the current image asset path and existing tooling. Reuse `kitchen-data-factory/scripts/source_recipe_photos.py` only after auditing and hardening it: its current `pick` command downloads and writes WebP assets plus `credits.json` directly after a file title is supplied, so it must not be invoked automatically from an accepted candidate without a separate preview/confirmation boundary and stricter redirect/final-host/content-type validation.

Required sequence:
1. Read-only audit the current candidate API response, review ledger, `credits.json` shape, static asset path, and existing recipe image columns.
2. Design a local-only ingestion command that takes the exact accepted candidate ID and re-fetches its Commons metadata; verify the candidate still matches the recorded source/file identity and supported license.
3. Validate HTTPS source and every redirect/final host, response status, declared MIME, file signature, decoded image format, dimensions, and strict byte limits. Do not accept arbitrary URLs from browser/client input.
4. Download to a temporary location, inspect the image, create bounded 480px/960px WebP variants, and write a complete attribution record with exact source page, file title, author/credit, license name/URL, and transformations.
5. Show a local preview and attribution summary. Do not change recipe fields automatically.
6. Add a separate explicit link operation that updates only the selected recipe's existing image fields after the owner confirms the preview. Prefer a generated SQL file or a clearly scoped local command; never run against remote D1.
7. Verify local Worker asset delivery and recipe detail display. Test failure/retry, duplicate processing, changed source metadata, rejected candidates, and absent/malformed attribution.
8. Update docs and run build/tests. Production migration, D1 writes, asset deployment, and Worker deployment each require separate explicit approval.

## Non-negotiable constraints

- Strict $0. No paid storage, API, subscriptions, billing activation, or overage exposure.
- No AI-generated food photos, arbitrary URLs, hotlinking, or unverified licensing.
- No automatic download or image linkage merely because a candidate was accepted.
- Never write image binaries to D1.
- Work on `main`; preserve local changes and Wrangler state; never use `git add .`.
- Do not use `--remote`, deploy, or write production D1 without separate explicit owner approval.

---

# LATEST OWNER HANDOFF — 2026-12-14 (authoritative)

This checkpoint supersedes older recipe-photo pilot status and deployment statements below. Older sections remain historical; do not follow their obsolete pending-action lists.

## Current production state

- Repository: `chedi9/ntaybo`, branch: `main`. Owner prefers linear work on `main`; preserve unrelated work and never use `git add .`.
- Production Worker: `https://ntaybo-web.awichichedi9.workers.dev`.
- Latest deployed Worker version: `d85300b6-d8cd-4d62-93da-ef79bb5eb2d8` (deployed 2026-12-14 after explicit owner approval).
- Cloudflare deployment succeeded. Build passed (Vite 8.4.1); Wrangler uploaded 10 new/modified static assets, including six WebP recipe images and `credits.json`. D1 binding `ntaybo-db` remained attached.
- Production D1 migration `0010_pilot_recipe_images.sql` was successfully applied. Do not rerun migrations blindly.
- Git check showed all seven photo files tracked: `credits.json`, plus 480px and 960px WebP files for Brik, Ojja, and Makrouna. `git status --short` was empty at that checkpoint.
- Production recipe list and Brik detail API returned the expected recipe image paths, source URLs, license strings, and localized ingredient names.
- Photo assignments: Brik — CC BY-SA 4.0; Ojja — CC BY 4.0; Makrouna — CC BY-SA 4.0. Attribution is stored in `apps/web/public/images/recipes/credits.json`. Potato shakshouka intentionally has no image until a visually accurate, properly licensed photo is found.
- The image URL returned `200 text/html` before the latest deployment because the SPA fallback handled the missing asset. The deployment log confirms image assets were uploaded, but post-deployment verification of `content-type: image/webp` and actual image bytes is still pending. Do not claim image delivery is verified yet.

## Current product direction — Ntaybo v0.2

Owner approved moving from infrastructure work into a focused recipe-experience improvement phase. Preserve the existing React + TypeScript + Vite, Cloudflare Worker, and D1 architecture; Arabic RTL / French LTR; Tunisian-first scope; and strict $0 rule.

Recommended order:
1. Verify all three deployed image URLs return HTTP 200 with `content-type: image/webp`; download one and inspect its file signature.
2. Manually QA the production site at desktop and mobile widths in French and Arabic. Check recipe cards, detail pages, image fallbacks, localized ingredient names/units, and cooking instructions.
3. Audit and polish the five current recipe records and their presentation: concise card metadata, clear timing/difficulty/servings/cost, readable ingredient quantities, and step-by-step instructions.
4. Fix the highest-impact language, unit, consistency, and responsive issues in small commits.
5. After the core recipe experience is solid, improve ingredient-based discovery. Planner enhancements remain later.

## Operating constraints

- No paid APIs, subscriptions, billing activation, paid hosting, or paid domains.
- Do not perform further production deployment or live D1 writes without separate explicit owner approval.
- No schema changes unless a concrete requirement is demonstrated.
- Real recipe photography only: individually verified license/source/author, local optimized assets, full attribution; no AI-generated food photos, arbitrary downloads, or hotlinking.
- Do not infer allergen-free status from absent metadata or translation/matching.
- Before coding inspect `git status --short` and the relevant diff. Preserve local/untracked work. Never use `git add .`.
- After each implementation slice, run `npm run build` in `apps/web` and relevant tests; record actual results in `docs/BUILD_LOG.md`.

---

# Ntaybo — Current Owner Direction (2026-12-14)

> **This section is authoritative and supersedes conflicting older launch plans below.** Older checkpoints are retained as history, not as current instructions.

## Latest verified continuation checkpoint — 2026-12-14

### Production recovery

- The owner pulled `origin/main` on the Kali workstation; the pull fast-forwarded from `b524e60` to `74f2bcb` and contained documentation updates.
- In `apps/web`, `npm install` completed with 0 reported vulnerabilities; `npm run build` passed.
- Wrangler authentication was restored with `npx wrangler login`.
- The owner ran `npm run deploy`. Worker `ntaybo-web` deployed successfully to `https://ntaybo-web.awichichedi9.workers.dev`, version `bba9c2db-e048-40cd-bb15-01c8d82bfe17`. The deploy updated Worker/static assets; it did not itself run D1 migrations.
- Production browser requests for recipe matching and recipe details returned HTTP 500. Worker tail identified `D1_ERROR: no such column: origin_country`. The Worker code selected `recipes.origin_country`, while the live D1 schema had not yet received migration `0008_recipe_origin_country.sql`.
- `npx wrangler d1 migrations list ntaybo-db --remote` showed migrations `0006_archive_localizations.sql`, `0007_dedupe_recipe_ingredients.sql`, `0008_recipe_origin_country.sql`, and `0009_archive_translation_provenance.sql` pending.
- The owner explicitly authorized applying all four pending migrations. Before applying `0007`, read-only inspection identified 36 duplicate-key groups (72 rows); all pairs matched across quantity, unit, optional flag, and sort order. The duplicate-group check subsequently returned no conflicts (0).
- The owner later confirmed that the web app was working and the affected API requests returned HTTP 200. The exact final migration-list output was not pasted into the conversation; if needed, verify with `npx wrangler d1 migrations list ntaybo-db --remote`. Do not re-run migrations blindly.
- No further deployment is currently requested.

### Interface review and selected direction

- The owner supplied Gemini's UI review. Key findings: language leakage/raw ingredient labels and awkward French units; crowded recipe-card badges; slow ingredient entry; unclear planner budget/slot behavior; unclear shopping-list completion feedback; cooking-mode exit control and actionable timers.
- The owner chose **mixed visuals** (real dish/ingredient photography plus reusable cooking-action illustrations), starting with **recipe cards and recipe detail pages**.
- Keep the work incremental and preserve current React + TypeScript + Vite, Cloudflare Worker, and D1 architecture.
- Code inspection on current `main`: the D1 schema already has `recipes.image_reference`, `image_source`, `image_license`, and `recipe_steps.image_reference`. Current Worker recipe-match/detail projections do not expose these fields; step detail projection omits step image reference. Frontend API types and recipe card/detail components do not render recipe images. Recipe detail currently renders raw `ingredient_id` values rather than localized ingredient names. Ingredient table has no image-reference column.
- Therefore first inventory existing references and rights metadata, then reuse the existing columns. Do not add a migration/table unless the audit proves a concrete requirement. A static ingredient-image manifest keyed by ingredient ID is sufficient for the initial pilot.
- Start with five approved Tunisian recipes (including Brik au thon); verify rights, performance, French/Arabic, and fallback behavior before scaling.

### Immediate continuation

1. Verify current Git status and pull state locally before editing; preserve untracked work and never use `git add .`.
2. Run a read-only audit of approved recipe/step image references and their source/license metadata.
3. Implement the image data path and localized ingredient-name resolution without changing D1 schema.
4. Add visual cards and detail page on local development; build and manually test French and Arabic.
5. Only after review, separately seek approval for production deployment or any live D1 write.



### Owner decision — internet-sourced recipe photography (2026-12-14)

- The owner prefers real photographs sourced from the internet for the current recipes and all future dishes; do not ask the owner to photograph dishes and do not substitute AI-generated food images.
- Source only individually verified openly licensed/public-domain files. Wikimedia Commons is the initial source, not an automatic guarantee that every result is reusable.
- Inspect the exact file page, license, license URL, author/credit, and whether the photograph actually depicts the Ntaybo recipe. Reject non-commercial, no-derivatives, unclear, missing, or unsupported licensing/attribution.
- Store optimized local WebP copies; do not hotlink source thumbnails. Preserve exact source-page URL, author/credit, license name and license URL, source file title, and transformations in `apps/web/public/images/recipes/credits.json`.
- New tool: `kitchen-data-factory/scripts/source_recipe_photos.py`. It searches Commons, creates a local HTML review page, downloads a manually selected exact file, optimizes 480px/960px WebP variants, records attribution, and prints (never executes) SQL. Search candidates are not approved assets.
- The tool is deliberately conservative: allowlist CC0, public-domain marks, CC BY and CC BY-SA variants; require a source page and license URL; require an author for attribution licenses; validate downloaded image bytes; reject unsupported formats and undersized originals. Re-check the actual Commons page before selecting.
- Initial photo scope is the four currently verified approved Tunisian recipes: `rec_brik_thon`, `rec_ojja_simple`, `rec_makrouna_harissa_ton`, and `rec_shakshouka_potato`. The fifth pilot recipe is not yet approved; do not use the Mediterranean omelette to pad the Tunisian set.
- Ingredient photos can be added in a separate pass after dish photos; keep a distinct manifest and source/license record for every ingredient image.
- No photo assets have yet been selected, downloaded, committed, or written to D1. No migration, live D1 write, or deployment is authorized by this decision.

## Current implementation checkpoint — 2026-12-14 (photo sourcing + UI wiring)

- Added `kitchen-data-factory/scripts/source_recipe_photos.py` and `kitchen-data-factory/data/recipe_images/CANDIDATES.md`. The script searches Wikimedia Commons, builds a local review page, validates openly reusable license metadata and image bytes, downloads a manually selected exact file, writes optimized WebP variants, records attribution, and prints SQL only.
- Owner's permanent rule: real internet-sourced dish photos for current and future recipes; no AI-generated food photos, arbitrary downloads, hotlinking, or unverified licenses. Verify each Commons file page and author/license/source individually.
- Candidate research (not yet selected/downloaded): Brik — `File:Brika tunisia.jpg` (Meriemou, CC BY-SA 4.0); Ojja — `File:Tunisian Ojja.jpg` (Una723, CC BY 4.0); Makrouna — `File:Pate tunisienne.jpg` (KaoutherBed, CC BY-SA 4.0); potato shakshouka has no exact visual match yet. The latter candidate file depicts a mushroom/olive chakchouka variant and must remain on hold.
- Implemented Worker match/detail image metadata projections, recipe-step image reference, localized ingredient-name join in detail, API response types, and recipe card/detail image rendering with bilingual placeholders. Fixed the Vite dev preview plugin so a clean clone without the ignored preview JSON returns a clear 404 for that preview route instead of leaving an unhandled rejected read promise.
- These code changes have not yet been built or manually tested in this session. The owner must pull `main`, run `npm run build` in `apps/web`, and report errors before proceeding.
- No candidate photo binaries have been committed; no `credits.json` exists until the owner runs the picker locally. No D1 writes/migrations or deployment were performed.

## Visual recipe experience — current direction (2026-12-14)

The owner selected a **mixed visual direction**, starting with recipe discovery and recipe detail pages:

- Use real food photography for finished dishes and recognizable ingredients.
- Use a small, reusable set of simple illustrations for cooking actions; do not generate a unique illustration for every step.
- Images support comprehension and recognition; they never replace localized written instructions.
- Preserve French (LTR) and Arabic (RTL), useful localized alt text, responsive behavior, and graceful image fallbacks.
- Keep the strict $0 rule. Prefer owner-created/original assets and verified public-domain or appropriately licensed images. Record source and license; do not scrape arbitrary search results or assume archive image rights.
- Start with a five-recipe approved Tunisian pilot, including Brik au thon, before scaling image coverage.

### Existing implementation discovered on main

The initial D1 schema already defines `recipes.image_reference`, `recipes.image_source`, `recipes.image_license`, and `recipe_steps.image_reference`. Do not add image tables or migrations before proving they are necessary.

The current Worker recipe-match and recipe-detail projections do not return all recipe image metadata; the detail step query does not return `recipe_steps.image_reference`. The frontend `RecipeMatch` and `RecipeDetail` types do not include those image fields, and `RecipeCard` / `RecipeDetailView` do not render recipe images. The recipe detail currently displays the raw `ingredient_id` string instead of localized ingredient names. Ingredient rows do not currently have an image field.

### Implementation sequence

1. Read-only inventory of image references, source/license metadata, and step image references on approved recipes.
2. Extend Worker responses and frontend types to expose existing recipe and step image references plus source/license metadata where appropriate.
3. Resolve ingredient display names through the existing ingredient catalogue in the active language; do not display raw IDs.
4. Add reusable `RecipeImage`, `IngredientImage`, and fallback components. Ingredient image mapping can initially be a static local manifest keyed by canonical ingredient ID; no new D1 column is required for the pilot.
5. Add prominent recipe photography to discovery cards and recipe detail pages; simplify card metadata rather than adding more badges.
6. Add a small reusable action-illustration set for common actions (e.g. chop, mix, boil, fry), with text retained beside every illustration.
7. Validate French/Arabic layout, alt text, image loading/fallback, performance, and rights metadata.
8. Pilot on five approved Tunisian recipes, then review before expanding.

### Media delivery constraints

- First evaluate local static assets under `apps/web/public/images/`, served by the existing Vite/Worker static asset path. Confirm actual Cloudflare asset and bundle limits before growing the collection.
- Optimize image dimensions and file sizes; use responsive sizing and lazy loading below the fold.
- Do not add a paid image API, paid storage, external image host, new database table, or migration for this milestone.
- Missing images must not make a recipe unavailable or block publication.
- Do not use an image as evidence of recipe authenticity, ingredient safety, nutrition, or allergen status.

## Current mission

Build Ntaybo as a Tunisian cooking platform first: a polished, useful Arabic/French menu and a trustworthy starter catalogue of Tunisian recipes. Do not make a huge international archive or a 2,000-recipe launch set a prerequisite.

## MVP scope

1. Tunisian recipes only in the first public catalogue.
2. Target approximately 1,000 distinct recipes over time, produced in separate, manageable ChatGPT-assisted batches. The number is a long-term content target, not a launch gate.
3. Start with a smaller reviewed set and publish when it is useful and coherent. Never pad the catalogue with duplicates, fabricated recipes, invented regional provenance, or unsupported claims.
4. Arabic and French from the beginning, with correct RTL/LTR behavior.
5. Prioritize the menu and core experience: home/discovery, recipe search, categories, recipe details with complete instructions, favorites, and clear empty/loading/error states.
6. Keep ingredient-based discovery if the existing implementation is stable, but do not let a perfect ingredient catalogue or matcher block recipe browsing and cooking.
7. Defer advanced meal planning, shopping lists, budgeting, international cuisines, photo recognition, large-scale archive imports, and additional database domains until a real need is established.

## Recipe generation and editorial policy

- Generate content in separate, bounded outputs/batches (recommended 25–50 records per batch), then validate and review each batch before importing.
- Use a versioned structured format compatible with the existing recipe model wherever possible. Required fields should include a stable ID, Arabic and French names, description, category, ingredients with quantities/units, ordered preparation steps, prep/cook time where known, servings, difficulty, and source/provenance or an explicit original-content designation.
- Include regional attribution only when supported. Record variants as variants rather than silently treating them as separate canonical dishes.
- Detect exact and near-duplicates across batches. Do not invent citations, source URLs, contributors, licenses, nutrition facts, cooking times, or health claims.
- Human review is required before publication. Machine-generated content is draft content until checked for culinary plausibility, quantities, safety, language quality, and completeness.
- Allergen data must be treated conservatively. Never describe a recipe as allergen-free based only on missing metadata or translation/matching results.
- Images and video are optional. Do not block recipe publication on media assets; use only assets with suitable rights and attribution.

## Data and engineering rules

- Inspect and reuse the current schema, API, and UI before proposing migrations or redesigns.
- Do not build additional tables pre-emptively. Add schema only when a specific MVP feature requires it and document why.
- Preserve the Open Recipe Archive, translation outputs, importer, and data-quality work. Mark them deferred; do not delete or overwrite them as part of this scope change.
- No archive-wide translation, archive import, bulk migration, live D1 mutation, or production deployment is authorized by this vision update.
- Work on main only unless the owner explicitly changes that preference. Preserve unrelated/untracked local work; never use git add .
- Strict $0 rule remains active. No paid APIs, subscriptions, billing activation, paid hosting, or domains without explicit owner approval.

## Immediate sequence

1. Reconcile the current menu and navigation with the Tunisian-only MVP.
2. Inspect the existing recipe schema and identify the minimum viable content contract; avoid schema redesign unless necessary.
3. Define and validate one small recipe batch end-to-end.
4. Generate subsequent batches, deduplicate globally, review, and import incrementally.
5. Complete the bilingual recipe browsing and detail experience.
6. Run local validation/build/tests before considering any production release. Deployment and live D1 changes require separate explicit approval.

## Current status note

The previous 2,000-recipe Wikibooks plan, Korean/Asian/global launch target, and 54,843-record archive are historical/deferred workstreams. Their prior scripts and outputs may be preserved, but they are not the current MVP plan. Do not run their publication scripts as the next action.

---

## Latest session checkpoint — 2026-12-13 — 2,000 complete recipe launch

- The owner set the immediate objective to publish 2,000 real recipes, prioritizing Tunisian, Korean/Asian, and globally popular cuisines. The previous French/Arabic translation work remains paused and its outputs are untouched.
- Formal goal tracking could not create a second goal because the paused translation goal remains unfinished. Do not mark that translation goal complete just to clear the tracker; continue the recipe launch operationally and report this tracker limitation.
- The owner explicitly rejected metadata-only cards and requires complete cooking methods stored on Ntaybo. Removed the Forkue card-only importer; do not restore it.
- Source chosen: English Wikibooks Cookbook, with 3,835 pages in its recipe index. Recipe pages contain ingredients and numbered methods; text is CC BY-SA, so preserve source page, revision, contributor credit, and the share-alike license on every imported item.
- Added `script/prepare_wikibooks_recipes.py`: uses MediaWiki API, selects exactly 2,000 pages with at least 3 ingredients and 2 method steps, prioritizes requested cuisine categories/mentions (Tunisian, Korean and Asian cuisines, then global cuisines) and recent edits, and writes full steps to JSONL plus 50-row idempotent D1 batches. It skips pages without complete recipe sections instead of making up methods.
- Added `script/publish_wikibooks_recipes.sh`: harvests, validates the full-method/license manifest, imports rows into remote `ntaybo-db`, then builds/deploys the Worker. Run after `npx wrangler login` from `apps/web`: from repo root, `bash script/publish_wikibooks_recipes.sh`.
- Updated Worker visibility for only public-domain archive recipes plus explicitly imported CC BY-SA full-method Wikibooks rows. Archive detail UI renders steps and source/license attribution.
- Owner does not want recipe-detail click-throughs to Wikibooks. The archive detail now renders the complete method and keeps exact source page/title/license as plain attribution text, not a clickable external link.
- User asked that 2,000 recipes appear in local preview. Added `script/prepare_local_recipe_preview.py` and generated ignored local data at `kitchen-data-factory/data/imports/local_recipe_preview_2000.json`: exactly 59 approved Tunisian recipes from local D1 plus 1,941 public-domain historical recipes, all with full methods. This is only a visual/data preview and is explicitly labeled; it is not the planned contemporary Korean/Asian launch set.
- Vite dev-only middleware serves list/detail from that local JSON at `/__dev/archive/recipes`; `Archive.tsx` uses it only in development. No local D1 writes and no public deployment. The generated data file is ignored by git and never copied into production assets.
- Local Vite start failed in this managed shell with `listen EPERM` on both host bindings. On the owner's terminal run `cd apps/web && npm run dev -- --host 127.0.0.1`, open `http://127.0.0.1:5173`, then click **Archives de recettes** / **أرشيف الوصفات**. No separate API process is needed for the preview archive route.
- **The new contemporary set is not yet fetched, imported, or deployed.** This shell has no DNS access to Wikimedia and Wrangler is unauthenticated (`npx wrangler whoami` requests `wrangler login`). No remote D1 write or production deploy occurred. Python/shell syntax, `npm run build`, and Wrangler dry-run pass. Wikibooks recency/categories are not a measured Tunisia trend ranking. The current local D1 snapshot has 59 approved Tunisian recipes; remote parity is unconfirmed.
- Sources: [Wikibooks recipe index](https://en.wikibooks.org/wiki/Category:Recipes) (3,835 pages) and [Wikibooks Korean bulgogi recipe](https://en.wikibooks.org/wiki/Cookbook:Bulgogi), whose ingredient/method content is labeled CC BY-SA. Current broader cuisine-trend context: [Innova](https://www.innovamarketinsights.com/trends/global-cuisine-trends/) and [Euromonitor](https://www.euromonitor.com/newsroom/press-releases/august-2026/asian-restaurants-outpace-global-market-growth).

### Next action

Authenticate once with `cd apps/web && npx wrangler login`. Then return to repo root and run `bash script/publish_wikibooks_recipes.sh` in an environment with internet/DNS. If it fails partway, rerun; SQL uses `ON CONFLICT DO NOTHING`, so it does not duplicate or overwrite imported rows.

## Latest session checkpoint — 2026-12-13

Resume from this section first:

- **Homepage ingredient lookup:** local FastAPI now defaults to the 208-entry `kitchen-data-factory/data/ingredients/tunisian_ingredients_expanded.json` catalogue (instead of the 20-item starter file). `parse_ingredients_text` now matches aliases plus canonical, French, and Arabic display names. User should retry the exact ingredient in the homepage; if it still fails, ask for the exact spelling and language. 188 expanded entries are marked `draft_unreviewed`; this local-only change must not be copied into the public API without review filtering.
- **Courses/shopping list:** added FastAPI `GET /api/v1/recipes/batch?ids=...`, which the Courses page requires. Python syntax was checked, but the live route and page behavior were not verified from this managed shell. User's Uvicorn is running on `127.0.0.1:8000` and health returned `{"status":"ok","service":"cooking-assistant-api"}`; `--reload` should load the code edit. Ask them to refresh Courses and report any remaining error.
- **API routing:** Vite now proxies same-origin `/api/*` to FastAPI port 8000, and same-origin health returned the expected JSON from the user's app origin. Keep Vite and Uvicorn running in separate terminals.
- **Recipe data:** local Wrangler D1 SQLite file `apps/web/.wrangler/state/v3/d1/miniflare-D1DatabaseObject/bb6f63160c055626a23f3c620b4f05fdedf56a1abe39c339b49c72bed6146cb6.sqlite` contains 180 approved recipe rows: 120 international, 55 `tunisian`, 4 `Tunisian`, 1 Mediterranean. Current Vite proxy points to FastAPI, whose `sample_recipes.json` has only 5 approved recipes, so D1 recipes are not visible through this local API. User reported adding 200 recipes and 50 Tunisian recipes; clarify whether 50 are included in the 200, and reconcile the expected count before import. If they expected 200 total, this D1 copy is short by 20; if 50 are additional, short by 70. No remote D1 write was made in this session.
- **Search/planner changes:** bilingual difficulty/time/country filters, `origin_country` migration `0008`, v1-to-v2 meal plan migration, multiple recipes per meal slot, planner totals and Courses aggregation for all selected recipes. The origin migration has not been applied to D1. Web build was not run because this shell has no Node runtime.
- **French translation:** completed in session 74564. Combined output `kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/translated_fr.jsonl` has 461,768 rows, exactly matching the 461,768-row source unit bundle. `script/archive_translation_progress.py` validates 100% of 754,952 source occurrences across ingredients, instructions, and titles, with 0 invalid output rows. The resumable four-shard checkpoints remain, plus `.part-00.pre-repartition.bak`. Arabic was explicitly deferred by the user.
- **French QA and glossary:** full raw output QA checked 461,768 rows and wrote `fr_full_review_20261213.csv`: clove spice 4,185; unchanged source text 3,120; numeric value mismatch 2,105; garlic clove 569; gooseberry 399; citron 15. These are human review cues, not all proven errors. Applied the conservative glossary to a separate `translated_fr_glossary.jsonl`; 4,262 glossary corrections were recorded while preserving raw machine text and leaving output unreviewed. The glossary output also passed progress validation at 100%, with no invalid rows. Its QA queue `fr_glossary_review_20261213.csv` flags unchanged source text 3,110; numeric mismatch 2,105; clove 858; garlic clove 389; gooseberry 281; citron 15. Human review is still required.
- **Progress tools:** `script/archive_translation_progress.py` validates source-derived IDs and reports unique-string progress plus occurrence-weighted coverage by field across one or more worker shards. `script/archive_translation_eta.py` estimates remaining time from a configurable live shard sampling interval. `script/repartition_translation_checkpoint.py` safely redistributes a stopped single-worker checkpoint before changing worker count.
- **French merge and D1 preparation:** `archive_recipes_fr_unreviewed.json` contains the 54,843 source recipes merged with French-only translations, Argos Translate / `translate-en_fr 1.9` provenance, English source preserved, and `translated_unreviewed` status. `script/prepare_archive_d1_batches.py` generated 549 SQL batches (100 recipes each, final partial batch) under `d1_fr_batches`; manifest lists 54,843 recipes, language fr, source license unverified, review pending, import staging_only, visibility private, and required migrations including 0009. No Wrangler command ran; no D1 database was changed. Review the QA CSV and generated SQL batches before any D1 application.
- **Files to consult:** this handoff, `docs/ARCHIVE_TRANSLATION_WORKFLOW.md`, `docs/MILESTONE_DQ1_INGREDIENT_RESOLUTION.md`.
- **Next recommended actions:** review `fr_glossary_review_20261213.csv` for culinary meaning and numeric fidelity; keep all translations unreviewed until human review is complete. Inspect generated SQL/manifest against the target local D1 schema, then apply only after review. Arabic translation remains deferred. No migration or batch has been applied to local or remote D1.

## 2026-12-12 — Search filters and multi-recipe meal planning

- Added bilingual result filters for difficulty, maximum total cooking time (15/30/60 minutes), and known country of origin. Unknown origins remain unassigned; broad cuisines such as Mediterranean are not treated as countries.
- Added `origin_country` to recipe response types and match results. Migration `apps/web/migrations/0008_recipe_origin_country.sql` sets Tunisia only for recipes explicitly labeled Tunisian. This is a local migration file; it has not been applied to D1.
- Weekly planner storage now uses `ntaybo.mealplan.v2`, migrates v1 single recipe IDs into one-item arrays, and supports multiple recipes in one breakfast/lunch/dinner slot. Planner totals and shopping-list ingredient aggregation include every selected recipe.
- Picker changes are staged until the user presses Done; removing a meal slot still clears all its selected recipes.
- Verification note: reviewed all planner slot readers and found no remaining single-ID assumptions. A web build could not be run in this shell because neither `node` nor `npm` is on `PATH`, even though `apps/web/node_modules` exists.
- Local preview note: `.venv/bin/python -m uvicorn services.api.app.main:app --reload --host 127.0.0.1 --port 8000` could not bind a localhost socket in this managed shell (`PermissionError: Operation not permitted`). The Vite executable is present but cannot run because Node.js is absent. To preview on the owner's machine, use the two commands below in separate terminals from the repository root / web app directory.
- API terminal: `.venv/bin/python -m uvicorn services.api.app.main:app --reload --host 127.0.0.1 --port 8000`; web terminal from `apps/web`: `npm run dev -- --host 127.0.0.1`.
- Recommended next action: run the web app build in an environment with Node.js, resolve any TypeScript/UI issues, apply the local migration to a disposable/local D1 database, and manually check legacy plan migration, filters, planner totals, and shopping list behavior. Do not apply the migration remotely without explicit approval.

## 2026-12-12 — Local API connection troubleshooting

- Frontend API calls now default to same-origin `/api/...` paths. Vite proxies these to FastAPI at `127.0.0.1:8000`, avoiding browser CORS and forwarded-hostname mismatches. Production Worker routes stay same-origin; `VITE_API_BASE_URL` can still override the base URL when needed.
- Both servers must run: API from repo root with `.venv/bin/python -m uvicorn services.api.app.main:app --reload --host 127.0.0.1 --port 8000`; Vite from `apps/web` with `npm run dev -- --host 0.0.0.0`. README quick start was updated.
- This managed shell cannot bind localhost sockets, and has no Node runtime, so I could not launch or probe the local servers here. If the page loads but API calls fail, first check the API terminal and visit `/api/v1/health` on the API port.

## 2026-12-12 — Recipe catalogue visibility and Courses API

- Read-only inspection of the local Wrangler D1 SQLite state found 180 approved rows in `recipes`: 120 `international`, 55 `tunisian`, 4 `Tunisian`, and 1 `Mediterranean`. No `origin_country` column is present in this local D1 copy yet. This is short of either 200 total (by 20) or 250 total if the user's 50 Tunisian recipes are additional to 200.
- The current Vite dev proxy targets FastAPI. FastAPI's `load_recipes()` reads only `kitchen-data-factory/data/recipes/sample_recipes.json`, which contains 5 approved recipes; it does not read the Wrangler D1 data. Thus D1 rows won't appear in this local Vite + FastAPI setup. Use the D1-backed Worker API or intentionally synchronize the desired rows into the FastAPI JSON source before expecting them in that UI.
- Fixed the Courses load failure by adding FastAPI `GET /api/v1/recipes/batch?ids=...` before the dynamic recipe route. It matches the shopping client contract (deduped IDs, 50-ID limit, invalid-ID rejection, missing rows omitted). FastAPI reload should pick up the route. When planned IDs come from D1, FastAPI still won't find them until the UI is connected to the D1 Worker API.

## 2026-12-12 — Homepage ingredient lookup

- Local FastAPI now defaults to the 208-entry `tunisian_ingredients_expanded.json` instead of the 20-entry starter file; `INGREDIENTS_PATH` still overrides the data source. This is the local reference API only. It includes 188 entries marked `draft_unreviewed`; do not copy this behavior to public APIs without the ingredient review/status filtering planned in the DQ1 milestone.
- Free-text parsing now matches each ingredient's canonical name and displayed French and Arabic names, in addition to explicit aliases. This covers entries like `Carotte` whose French label previously did not appear among its English aliases.
- Uvicorn's `--reload` should reload these edits. If parsing still misses a term, confirm the spelling/language and inspect whether that item exists in the expanded catalogue.

## 2026-12-12 — Archive FR/AR translation goal

- Owner selected French and Arabic translations while retaining original English.
- Translation goal is active. The full v4 staging source has 54,843 recipes and 754,952 text occurrences; exact type-scoped deduplication reduces this to 461,768 strings per target language.
- Resumable bundle utility: `script/translate_archive_bundle.py`; local Argos runner: `script/run_argos_translation.py`; bundles are under `kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/`.
- Exported files are templates with empty translations. Never mark them translated until populated and validated.
- No translation credentials or local model are available. Attempted Argos installation failed because network DNS/package access is blocked. Argos has free offline `en→fr` and `en→ar` packages listed in its official index. Need restore downloads or configure a free service; no paid usage.
- Argos Translate and `translate-en_fr` are installed in `./argos-env`. `translate-en_ar` is intentionally deferred at the owner's request. A one-at-a-time French pilot exposed low-quality food-term translations; a batched Argos runner completed 200 samples in about 40 seconds. Current progress and session are recorded in the latest checkpoint at the top of this file. Keep output unreviewed.
- Added `script/apply_fr_culinary_glossary.py` for limited source-aware gooseberry/clove corrections; it preserves raw Argos text and does not mark the translation reviewed. Tested on 200 pilot rows; QA then reported only one unchanged loanword and no glossary-term errors. Apply after the full batch finishes.
- FR/AR D1 localization migrations and translation SQL batch preparation are local only; do not apply remotely before translation/review and explicit import approval.
- Full operating instructions and next steps: `docs/ARCHIVE_TRANSLATION_WORKFLOW.md`.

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

The full Open Recipe Archive v3 run is complete at 70.16% ingredient-row mapping. Continue from the measured result in docs/MILESTONE_DQ1_INGREDIENT_RESOLUTION.md; do not treat the full run as pending.

1. Preserve the v3 importer and successful outputs. The exact summary filename is archive_import_summary_v3.json in C:\Users\awich\ntaybo_reports\open_recipe_archive_v3\.
2. Measure a local SQLite/D1-compatible database size and per-table row counts. The ZIP size is not the final database size.
3. Design a separate archive staging schema for original English content, provenance, raw ingredient text, nullable canonical IDs, mapping method/confidence, and review/publication state.
4. Build and test a resumable/idempotent local batch importer before any remote write.
5. Keep archive records unpublished until source rights, recipe quality, ingredient mappings, allergens, and Arabic/French localization are reviewed.
6. Audit the most-used ingredient IDs first: 188 of 208 catalogue entries are draft_unreviewed.
7. Filter draft ingredients from public ingredient search/parser results.
8. Curate cuisine-relevant recipes for Ntaybo's Tunisia-first audience rather than treating the whole archive as a ready-made public catalogue.
9. Update the build log, decision register, milestone, roadmap, data model, and handoff after each verified step.

Do not run a remote D1 import, deploy, merge, or paid-service activation without explicit owner approval. The strict $0 spending rule remains in force.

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

## Current recipe-photo pilot checkpoint — 2026-12-14

- The owner ran `npm install` and `npm run build` locally; Vite build passed and npm reported 0 vulnerabilities.
- Local untracked assets currently include WebP 480/960 variants for `rec_brik_thon`, `rec_ojja_simple`, and `rec_makrouna_harissa_ton`, plus `credits.json`. Do not delete these. They still need to be committed to GitHub.
- Production D1 read-only checks confirmed existing image columns `image_reference`, `image_source`, and `image_license`; no schema expansion is necessary.
- Migration `apps/web/migrations/0010_pilot_recipe_images.sql` is committed on `main` and sets image paths/source/licence for the three pilot recipes. It is not yet applied remotely. Do not apply until the exact image binaries and attribution manifest are committed and paths verified.
- Current photo sources: Brik — Meriemou, CC BY-SA 4.0, generic Tunisian brik (tuna filling not visually confirmed); Ojja — Una723, CC BY 4.0; Tunisian pasta — KaoutherBed, CC BY-SA 4.0. Attribution manifest must retain author, Commons page, licence URL, and the transformation note (4:3 crop, resize, WebP conversion).
- No photo is assigned to potato shakshouka yet; do not substitute a mismatched shakshouka image.
- Next: commit only the six named WebP files and `credits.json`; pull the migration; apply migration 0010 remotely after asset commit; verify D1 rows and production API; then request explicit approval before any Worker deployment.


## 2026-12-14 — Recipe detail usability increment

- Added a client-side servings control to recipe details. Users can decrease/increase servings (bounded from 1 to 20); ingredient quantities scale proportionally from the recipe's default servings.
- Scaled quantities are rounded to two decimal places and continue through the existing bilingual unit formatter. This is presentation-only state: no API contract, recipe data, database schema, or D1 data is changed.
- Improved ingredient/step layout with responsive quantity columns, clearer step separators, and better long-text wrapping for Arabic RTL and French LTR.
- Changes are committed directly to main: 1f83e411 (frontend behavior) and 699af80b (styles).
- Build and browser QA have NOT yet been run for this increment. Owner should pull, run npm run build from apps/web, visually inspect French/Arabic at desktop/mobile, then deploy only after the build passes.
- No deployment, D1 write, migration, paid dependency, or external service was used for this increment.
---

## New owner direction — Admin recipe image review dashboard (2026-12-14)

The owner requested a private admin dashboard to source images for recipes after recipe records have been uploaded to D1. This is an approved product direction and planning task; implementation has not started.

### Required owner workflow

1. Show recipe-image coverage and recipes that still need images.
2. Let the owner start a resumable image-candidate search/download job, preferably in bounded batches.
3. Show one candidate at a time with a usable preview and its exact source page, file title, author/credit, license name, and license URL.
4. The owner must explicitly accept or reject every candidate. Search results are never automatically approved, attached, or published.
5. On rejection, record the decision and offer the next eligible candidate for the same recipe.
6. On acceptance, download and validate the exact reviewed file, optimize local delivery variants, preserve attribution/provenance, and only then link it to the recipe.
7. Persist queue/job progress and decision history so work can be paused and resumed without losing decisions.
8. Show clear states and counts: missing, queued, awaiting review, rejected/no more candidates, accepted, download/validation failed.

### Non-negotiable media policy

- Real photographs only; no AI-generated food images, arbitrary search-result downloads, hotlinking, or unverified licenses.
- Initially search Wikimedia Commons. Allow only individually verified public-domain/CC0, CC BY, or CC BY-SA terms that permit the intended use and local optimization. Reject non-commercial, no-derivatives, unclear, missing, or unsupported rights.
- Verify that the actual photograph depicts the relevant recipe; a similar dish or a search title is not sufficient.
- Preserve exact source URL, file title, author/credit, license name and URL, and transformation details.
- No candidate becomes public or replaces an existing image before explicit owner acceptance and successful validation.
- Recipe image absence must never block recipe publication or cooking.

### Architecture and safety constraints

- Preserve React + TypeScript + Vite, Cloudflare Worker, and D1. Reuse current recipe columns `image_reference`, `image_source`, and `image_license` where possible; add queue metadata only when the implementation demonstrates the need.
- Do not store image binaries in D1. Evaluate existing static assets for the small pilot and an eligible no-cost object-storage option before scaling. Do not enable billing or accept paid/overage exposure.
- Do not assume Cloudflare Access, R2, or any free-tier feature is available or cost-safe until its current account requirements and limits are verified. No paid API, subscription, domain, storage, or billing activation.
- Protect the dashboard and all queue/download/approval endpoints. The current visible Sign in button is not functional authentication; do not treat it as security.
- Restrict candidate hosts and validate URLs/content types/bytes. Prevent arbitrary URL fetching, SSRF, oversized files, unsupported formats, and untrusted metadata from becoming instructions.
- Search, preview, reject, accept, and download must be separate explicit actions. A reject must not mutate recipe image fields. An accept must be tied to the exact candidate reviewed.
- Production deployment and live D1 writes require separate explicit owner approval.

### One-step-at-a-time implementation order

**Step 1 — Read-only architecture and account-capability audit:** inspect recipe counts/image coverage, current schema/migrations, Worker routing/auth patterns, static asset constraints, Cloudflare Access availability, and no-cost storage options. No code, D1 writes, migrations, billing changes, or deployment.

Then pause and report findings and the minimum safe design for owner approval. Do not jump ahead to dashboard coding.

Subsequent steps, each separately reviewed:
2. Choose and implement admin protection.
3. Define the minimal persistent review-queue model/API.
4. Build the bilingual dashboard shell and coverage view.
5. Add candidate search/metadata/preview.
6. Add explicit reject/next-candidate and accept workflow.
7. Add validated download, optimization, attribution, and recipe linking.
8. Build, test, bilingual QA, then request separate deployment approval.
### Step 1 progress — preliminary source-code audit (2026-12-14)

Read-only inspection of current `main` confirms:
- `apps/web/worker/index.ts` has no admin/authentication route or authorization middleware. Its current API routing exposes public recipe/ingredient/archive handlers; CORS is configured with wildcard origin. The visible Sign in control in the frontend is not connected to authentication.
- `apps/web/wrangler.jsonc` binds the existing `ntaybo-db` D1 database and serves `apps/web/public` through the Worker static-assets binding.
- Recipe image metadata already uses `recipes.image_reference`, `image_source`, and `image_license`; reuse these for approved image linkage.
- `apps/web/package.json` has no image-search, image-processing, authentication, or object-storage dependency. Do not add one before the design review.
- The current Worker does not yet expose an administrative image-coverage or review-queue API.
- Cloudflare account-specific Access/R2 availability, billing state, and current free limits have not been verified. No storage/auth product has been selected.

**Next read-only check:** inspect live D1 image coverage and recipe counts using the owner's authenticated Wrangler session. This is a SELECT-only query; do not apply migrations or write data.

### Step 1 completed — read-only audit and recommended design (2026-12-14)

Production D1 SELECT-only result: 5 total recipes, 3 with image references, 2 missing (60% coverage).

Repository findings:
- Worker API currently has public routes and wildcard CORS; no admin authentication/authorization middleware exists.
- The frontend Sign in control is not authentication.
- Existing recipe fields `image_reference`, `image_source`, and `image_license` can be reused for approved images.
- Static assets are served through the existing Worker binding; no image-search, storage, or auth dependency is installed.

Cloudflare constraints checked 2026-12-14:
- Workers Free allows 20,000 static asset files per Worker version and 25 MiB per file. This supports the pilot and approximately 1,000 recipes with two variants each, but not 54,843 recipes with two variants. Use static assets initially; keep archive-scale sourcing deferred. See official Workers limits.
- Cloudflare Access Zero Trust Free is advertised at $0 for teams under 50 users. Cloudflare docs state Access can protect a Worker directly. Account enrollment, path behavior, and any payment-card prompt must be checked before activation. No Access app has been created.
- R2 includes 10 GB-month and monthly operation allowances, but usage beyond those allowances is billable. It is not selected under the strict $0/no-overage rule. No bucket or billing configuration was created.

### Recommended minimum design — pending owner review

1. Protect only admin UI/API paths with Cloudflare Access; do not gate the public recipe site. Worker admin handlers independently validate Access JWT issuer, audience, signature, and expiry, failing closed.
2. Add one minimal D1 review-queue table for job/candidate status and decisions. Existing recipe image fields remain the final approved-image pointer. Never store image bytes in D1.
3. Search Wikimedia Commons initially. Display preview, exact file page, creator, license, license URL, source URL, and recipe context.
4. Reject persists the decision and requests another eligible candidate. Accept is tied to the exact candidate/file revision reviewed.
5. Use an owner-run local Python downloader/optimizer for accepted candidates. It validates bytes and size, writes optimized files into `apps/web/public/images/recipes/`, updates attribution, and prepares final D1 reference updates. Deploy static assets first, then apply D1 references. This avoids paid storage and broken links before deployment.
6. Keep batches bounded and resumable.

Step 1 is complete. Next is Step 2: confirm Cloudflare Access account compatibility, then implement JWT verification and protected admin route scaffolding. No production Access configuration, D1 write, migration, static asset deployment, or billing change is authorized by this audit.


## Admin image-review workflow — implementation update (2026-12-14)

- Added Worker admin authentication endpoints: password login, signed 8-hour HMAC session cookie, session check, and logout.
- Added the bilingual FR/AR sign-in dialog and connected the existing header sign-in control. The dashboard itself is not implemented yet.
- Added `ADMIN_PASSWORD` and `ADMIN_SESSION_SECRET` Worker environment types. Local `.dev.vars` files are ignored by Git.
- Login throttling is currently per-isolate only and is defense-in-depth, not production-grade distributed rate limiting. Do not expose production login until an appropriate edge rate limit is in place and security testing is complete.
- No secrets configured, no production deployment, and no D1 writes performed.
- Next: local build and auth-flow tests, then implement the protected admin dashboard and candidate review workflow.

### Admin dashboard and recipe queue — current state (2026-12-14)

- The authenticated dashboard shell is served at `/admin` (built from `apps/web/public/admin.html`).
- Local password authentication is implemented with an 8-hour HMAC-signed HttpOnly cookie. This is local/pilot authentication, not production-hardened access control.
- Added `GET /api/v1/admin/recipes/image-queue`, which independently verifies the admin session and performs read-only queries against `recipes`.
- Supported query parameters: `image_status=missing|has-image|all`, `q`, `limit` (1–50), `offset`.
- Response includes global counts and paginated recipe rows with both language titles and existing image metadata.
- Dashboard now displays counts, search, filters, and pagination. It uses DOM text nodes for D1 content.
- `archive_recipes` is explicitly excluded. No migration, candidate search, download, image linkage, or production deployment is part of this step.
- Next: user must pull and locally verify build, queue counts, filters, search, pagination, and unauthenticated API denial. Only after that proceed to candidate discovery design/implementation.

## Admin image-review workflow update (2026-12-14)

Added migration `0011_recipe_image_review.sql` and protected admin workflow endpoints/UI for the curated `recipes` table only. The workflow persists jobs, Commons candidate metadata, decisions, and append-only events; supports queueing up to 25 missing-image recipes, candidate review, accept/reject, and pause/resume. Wikimedia Commons ImageInfo extmetadata is used for per-file attribution/license metadata. Only CC0/Public domain/CC BY/CC BY-SA allowlisted candidates pass server-side checks.

Acceptance is deliberately not publication: no image is downloaded, optimized, attached, or linked to the recipe. The next implementation step is a separately audited asset-ingestion pipeline with strict host/redirect/byte-signature validation, local optimization, attribution manifest updates, and a final explicit link operation. Migration and all testing remain local-only; no production D1 writes or deploy.


## Accepted-candidate ingestion tool added — 2026-12-14

New script: `kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py`.

Three explicit commands:
- `prepare REC_ID CANDIDATE_ID`: reads the candidate and recipe from local D1 using Wrangler `--local`, requires candidate status `accepted`, re-fetches the exact Commons file metadata, checks file/page/URL/license/creator consistency, downloads only from HTTPS `upload.wikimedia.org`, restricts redirects to that same host, validates HTTP status/content type/byte count/image signature/dimensions/pixel count, then stages two bounded WebP variants and a review JSON outside `apps/web/public`.
- `install REC_ID CANDIDATE_ID`: separate explicit command. Re-checks the local D1 acceptance and that the recipe still has no image, verifies staged hashes and attribution, refuses overwrites, then copies the WebP variants into public assets and adds a complete `credits.json` entry. It does not modify D1.
- `sql REC_ID`: prints a guarded UPDATE statement only. It never executes SQL.

Run from repository root. Requires Pillow and a working local Wrangler/D1 setup. Use `python -m pip install Pillow` if needed. Example:
```bash
python -m py_compile kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py
python kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py --help
python kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py prepare rec_shakshouka_potato CANDIDATE_ID
```

Replace `CANDIDATE_ID` with the numeric ID of a candidate that was explicitly accepted in the local dashboard. Inspect the staged files and `review.json` before running `install`. Run `sql REC_ID` only after installation and review the printed statement separately.

**Validation status:** code has been committed, but the owner has not yet run `py_compile`, `--help`, or an end-to-end ingestion test. Do not describe the script as verified until those checks pass. No public asset was added, no D1 write was executed, and no deployment occurred.


## Multi-source image discovery (local implementation)

The review workflow now has a provider-neutral candidate ledger in migration 0012 and supports:
- Wikimedia Commons: existing source, metadata, and strict CC/public-domain allowlist.
- Openverse: anonymous API discovery for CC0, CC BY, CC BY-SA, and Public Domain Mark candidates. Search terms include the recipe's French and Arabic titles; direct original URLs are recorded for later validation.
- Library of Congress: public JSON API discovery. Results are references only until item-level rights and downloadable resource metadata are independently checked.
- Pinterest: manually add a full `https://www.pinterest.com/pin/{id}` reference to a recipe's review job. It is a source-discovery lead only; Pinterest API search requires an authenticated OAuth app and the partner-pin endpoint is not generally available.

All providers feed the same pending/accept/reject UI and activity history. The source provider is included in the decision request. Pinterest acceptance is blocked. Library of Congress acceptance is blocked until license metadata is available. Openverse candidates may be accepted as review decisions, but this does not download or attach them.

**Important implementation boundary:** the current accepted-photo ingestion script still supports Wikimedia Commons only. Openverse and Library of Congress candidates have `download_allowed=0`; no external candidate is automatically imported. A provider-specific ingestion and exact rights revalidation phase is still required. No production migration, D1 write, or deployment has been performed.

Local verification must apply migrations 0011 and 0012 locally, build the web app, then exercise each provider from the authenticated dashboard. Treat the current provider integration as unverified until those checks pass.

## Admin image discovery accuracy update (2026-12-14)

- Migration 0013 adds candidate relevance score and match-reason columns to both Commons and external candidate ledgers.
- Worker scoring uses French/Arabic recipe title tokens, known dish aliases, non-optional non-pantry ingredient names, and cuisine text. Candidates are ordered by score; the score is a ranking heuristic only, not visual verification.
- Openverse matching now includes returned tags in the scoring text. Search terms combine localized titles, known dish aliases, and ingredient combinations.
- Each image provider is isolated. A 403/timeout/other provider error is recorded with its provider name and does not stop other sources. LOC 403 is therefore not a fatal review-job error.
- The dashboard's Pinterest research button builds a search from the selected recipe and opens Pinterest results in a new tab; no pin URL paste is needed to start research. This is a search-page handoff, not a Pinterest API integration or scraper. Pins remain leads only; locate the original publisher and verify reuse rights.
- Apply migrations 0011–0013 locally and build before testing. No production migration/deploy or recipe image linking.


## Five bilingual local test recipes added — 2026-12-14

Migration `apps/web/migrations/0014_add_five_test_recipes.sql` adds five original Tunisian recipes to the existing `recipes`, `recipe_ingredients`, and `recipe_steps` tables:
- Lablabi tunisien (`rec_lablabi_test`)
- Slata mechouia (`rec_slata_mechouia_test`)
- Couscous tunisien aux légumes (`rec_couscous_legumes_test`)
- Chorba tunisienne aux lentilles (`rec_chorba_lentilles_test`)
- Tajine tunisien aux pommes de terre et au thon (`rec_tajine_tunisien_test`)

Each has Arabic/French titles, descriptions, structured ingredient quantities, and three bilingual preparation steps. Ingredient references were checked against migration 0003. They have no image/source claim and no estimated price. Recipe status is `approved` so the local public recipe API and image-review queue can exercise them; the migration is intended for local testing first. Do not apply it to remote D1 or deploy without separate approval. Local verification remains pending.
