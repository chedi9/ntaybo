# Ntaybo — Development Roadmap

**Version:** 2.1  
**Status:** Active — Tunisian-first MVP  
**Initial market:** Tunisia  
**Platforms:** Web first; Android later  
**Languages:** Arabic (RTL) and French (LTR)  
**Financial rule:** **$0 spending unless the owner explicitly changes this rule**

> This roadmap supersedes earlier international/2,000-recipe launch plans and the archive-first data milestones. Historical work remains preserved but deferred.

## 1. Product goal

Launch a useful Tunisian cooking platform with a polished bilingual menu and a trustworthy starter collection of Tunisian recipes. Grow the catalogue toward approximately **1,000 distinct recipes** through separate, validated batches. The 1,000 target is not a launch gate: publish a smaller, coherent collection as soon as the core experience is ready.

## 2. MVP scope

### Must have

- Tunisian recipes only in the initial public catalogue.
- Arabic/French language switching and correct RTL/LTR layout.
- Clear home/discovery page and navigation.
- Recipe search and useful categories.
- Recipe cards and complete recipe detail pages.
- Ingredients with quantities/units and ordered cooking instructions.
- Basic filters that are supported by reliable recipe metadata.
- Favorites or a simple saved-recipes experience if the existing implementation supports it reliably.
- Guest access; do not require accounts without a concrete need.
- Loading, empty, error, and not-found states.

### Keep simple or defer

- Ingredient-based matching: retain what already works, but do not block the recipe catalogue/menu on a perfect ingredient dictionary or parser.
- Meal planner, calendar, shopping list, budget estimates: later increments after core browsing works.
- Expanded allergen/diet filters: expose only where ingredient metadata is sufficiently reviewed; never claim allergen-free based on absent data.
- International cuisines and the historical Open Recipe Archive: deferred.
- Archive-wide translation/import, photo recognition, creator partnerships, and additional database domains: future work, not MVP prerequisites.
- Images and videos are optional; missing media must not prevent a complete recipe from being usable.

## 3. Recipe catalogue plan

- Long-term planning target: approximately 1,000 distinct Tunisian recipes.
- Generate in separate manageable batches, recommended 25–50 records per output.
- Start with a small end-to-end batch to prove the content format, validation, review, import, and UI display before scaling.
- Use a balanced category plan (traditional everyday dishes, regional dishes/variants, quick and budget meals, soups/starters, breads/pastries/sweets, and seasonal/occasion dishes). Category allocations are planning guidance, not quotas.
- Do not pad counts. Variants must be meaningfully distinct and labeled accurately.
- Each record should have a stable ID, Arabic and French titles, description, category, ingredients with quantities and units, ordered steps, servings, prep/cook times when known, difficulty when justified, tags, and provenance/content status.
- Keep source and licensing details when adapting sourced material. For original generated recipes, label them as original editorial drafts rather than inventing external citations or historical claims.
- Validate required fields, ingredient/step consistency, quantities, language quality, exact/near duplicates, and basic culinary plausibility. Human review is required before publication.
- Do not invent regional attribution, author, URL, license, nutrition data, allergen guarantees, or precise times to fill gaps.

## 4. Delivery phases

### Phase 1 — Menu and scope alignment

- [ ] Inspect the existing web navigation and menu components.
- [ ] Simplify the home page around Tunisian recipes and clear discovery paths.
- [ ] Confirm Arabic/French labels, RTL/LTR behavior, and responsive layout.
- [ ] Remove or relabel international/archive-first promotional surfaces from the MVP path without deleting archive functionality.

**Exit:** A user can understand the product and browse the Tunisian-first experience in both languages.

### Phase 2 — Recipe content pipeline

- [ ] Inspect the existing recipe schema and current approved sample records.
- [ ] Define the smallest compatible JSON/JSONL recipe contract; reuse current schema where possible.
- [ ] Generate one small Tunisian recipe batch.
- [ ] Validate structure, bilingual alignment, provenance, duplicates, and cooking instructions.
- [ ] Review and import the batch into a non-production/local environment.
- [ ] Verify recipe list and detail rendering before generating more batches.

**Exit:** A repeatable batch workflow can safely add reviewed recipes without manual schema redesign.

### Phase 3 — Core recipe experience

- [ ] Complete search and category browsing.
- [ ] Complete readable recipe detail and cooking instructions.
- [ ] Verify filters only use reliable metadata.
- [ ] Verify favorites and guest behavior.
- [ ] Test Arabic RTL and French LTR across core screens.
- [ ] Add useful empty/loading/error states.

**Exit:** A guest can discover a Tunisian recipe, open it, and cook from complete instructions in either language.

### Phase 3A — Visual recipe experience (selected next increment)

- [ ] Audit existing approved recipe and step image references, sources, and licenses.
- [ ] Use `kitchen-data-factory/scripts/source_recipe_photos.py` to find openly licensed real dish-photo candidates on Wikimedia Commons; manually review exact file pages before selection.
- [ ] Reuse `recipes.image_reference`, `image_source`, `image_license`, and `recipe_steps.image_reference`; do not add schema until a concrete gap is proven.
- [x] Extend Worker projections and frontend API types to expose the existing media fields.
- [x] Resolve ingredient IDs to localized Arabic/French display names in recipe detail.
- [x] Build reusable recipe-image and fallback components; ingredient-image mapping remains a follow-up.
- [x] Add verified internet-sourced real dish photography to recipe cards and recipe detail pages; keep card metadata concise.
- [x] Keep `apps/web/public/images/recipes/credits.json` for every current local image; never hotlink or accept unclear/non-commercial/no-derivatives licensing.
- [ ] Use a small reusable illustration set for cooking actions, always alongside written instructions.
- [ ] Complete the current three-photo pilot (Brik au thon, Ojja, and Makrouna); keep potato shakshouka image-free until an accurate licensed photo is verified.
- [ ] Validate rights/source metadata, responsive performance, lazy loading, alt text, and Arabic RTL/French LTR.

**Exit:** The approved Tunisian recipe set has reliable, rights-traceable visual presentation, with graceful fallbacks and no new paid dependency or unnecessary D1 schema. Three recipe photos are assigned and deployed; post-deploy image delivery and bilingual browser QA remain pending.

### Phase 4 — Grow and launch

- [ ] Generate additional batches, deduplicate against the full catalogue, and review each batch.
- [ ] Grow toward approximately 1,000 distinct recipes without making the number a release blocker.
- [ ] Run recipe-data validation, frontend build, automated tests, and manual bilingual QA.
- [ ] Review content rights, privacy, accessibility, and the $0 dependency policy.
- [ ] Obtain explicit owner approval before any production D1 write or deployment.

**Exit:** The first public release is stable and useful with the reviewed catalogue available at launch.

### Phase 5 — Progressive expansion

Add only when the core product and user feedback justify it:

1. Meal planner and weekly calendar.
2. Shopping list and ingredient aggregation.
3. Budget estimates with transparent assumptions.
4. Better ingredient matching and dialect aliases.
5. Carefully reviewed dietary/allergen metadata.
6. Additional Tunisian seasonal/regional collections.
7. International cuisines and selected archive content.
8. Android app, photo recognition, and creator partnerships as separately approved work.

## 5. Engineering and operating rules

- Reuse the existing schema and API; add tables only for a concrete feature requirement.
- Keep the existing archive, translation, mapping, and importer work intact but off the MVP critical path.
- Work on main only unless the owner explicitly changes this preference. Preserve unrelated and untracked local files; never use git add .
- Keep the $0 rule. Do not activate billing, purchase domains, or use paid APIs/services without explicit approval.
- No live D1 writes, migrations, or deployment without separate explicit owner approval.
- Record meaningful scope/architecture decisions in DECISIONS.md, and update AI_HANDOFF.md after implementation sessions.

## 6. Immediate next actions

1. Verify local Git status and synchronize `main` without discarding untracked work.
2. Audit existing approved recipe/step image references and rights metadata (read-only); source real online photos only from verified open licenses.
3. Wire existing image fields through the Worker and frontend types; resolve localized ingredient names.
4. Build the recipe-card/detail visual pilot for five approved Tunisian recipes.
5. Validate local build, French/Arabic behavior, accessibility, performance, and image fallbacks.
6. Continue core localization/unit fixes and other Gemini review items in separate, testable increments.
7. Scale recipe content batches only after the current recipe experience and review pipeline are reliable.

---

**Roadmap rule:** A smaller, trustworthy Tunisian recipe experience is better than an unfinished massive database. Ship the useful core first; expand only when the product needs it.

### Recipe-photo pilot — current execution state

- [x] Build frontend recipe-card/detail image support and API fields.
- [x] Verify production schema already contains image reference/source/licence columns.
- [x] Prepare migration `0010_pilot_recipe_images.sql` for three sourced pilot photos (committed, not yet applied).
- [ ] Commit the six WebP files and `credits.json` from the owner's local checkout.
- [ ] Apply migration 0010 to remote D1 only after asset commit.
- [ ] Verify recipe API image fields and browser rendering in Arabic and French.
- [ ] Source a matching licensed potato-shakshouka photo; leave the slot empty until then.
- [ ] Obtain separate explicit approval before deploying the Worker.


## 7. Current execution checkpoint — 2026-12-14

### Completed

- [x] Recipe image rendering support and Worker/API media fields.
- [x] Seven photo/attribution files tracked in Git (six WebP variants plus `credits.json`).
- [x] Production D1 migration 0010 applied for Brik, Ojja, and Makrouna.
- [x] Production Worker deployed with static assets after explicit owner approval; version `d85300b6-d8cd-4d62-93da-ef79bb5eb2d8`.
- [x] Production recipe list and Brik detail API return the expected image metadata.

### Immediate next steps

1. [ ] Verify all three production image URLs return `image/webp` and inspect one downloaded file signature.
2. [ ] Manually test production at desktop and mobile widths in French and Arabic; check cards, details, fallbacks, ingredient labels/units, and cooking mode.
3. [ ] Start the v0.2 recipe-quality and UI polish audit; fix high-impact issues in small, testable increments.
4. [ ] Improve ingredient-based discovery after the core recipe experience is stable.

**Current milestone:** Ntaybo v0.2 — complete and trustworthy Tunisian recipe experience.

**Guardrails:** Preserve current architecture, Tunisian-first scope, Arabic/French support, and strict $0 rule. No further production D1 writes or deployments without explicit owner approval.

### 2026-12-14 — Recipe detail usability increment

- [x] Add a bilingual servings control to recipe details (1–20 servings) and scale displayed ingredient quantities proportionally from the default recipe yield.
- [x] Improve responsive ingredient quantity layout, cooking-step separation, and long-text wrapping for Arabic RTL/French LTR.
- [ ] Run production build and visually QA detail pages at desktop/mobile widths in both languages.
- [ ] Deploy only after build success and explicit owner approval.

Implementation commits: 1f83e411, 699af80b. No schema/API changes, D1 writes, or new dependencies.
---

## Admin recipe image review dashboard — planned (2026-12-14)

<small>Status: direction approved; Step 1 audit not started.</small>

Goal: after recipes are loaded into D1, let the owner run a resumable process that finds real, openly licensed image candidates and requires an explicit decision for every image.

- [ ] Step 1: read-only audit of recipe/image coverage, schema, Worker routes, authentication, static assets, and $0 storage options.
- [ ] Review audit findings and approve the minimum architecture before implementation.
- [ ] Add secure admin-only access; the existing Sign in button is not authentication.
- [ ] Add recipe coverage dashboard and resumable batch/job status.
- [ ] Search eligible sources and display one candidate with preview and complete rights metadata.
- [ ] Reject candidate, record rejection, and retrieve the next candidate for that recipe.
- [ ] Accept exact candidate; validate and download it; optimize local asset; preserve attribution.
- [ ] Link accepted image to recipe only after successful validation.
- [ ] Test resume/retry, duplicates, failed downloads, exhausted candidates, and no-image fallback.
- [ ] Build and QA French/LTR and Arabic/RTL; request separate production approval.

Constraints: strict $0, no AI-generated food photos, no arbitrary search-result downloads or hotlinking, no automatic approval/publication, no paid services/billing activation, and no production D1 writes or deployment without explicit approval. Reuse existing recipe image fields before considering schema changes.
### Step 1 audit progress — 2026-12-14

- [x] Inspect current Worker/frontend for admin authentication and route protection: none found; the visible Sign in control is not authentication.
- [x] Inspect existing recipe image fields and static asset binding: reusable metadata columns and existing static asset path are present.
- [x] Check current frontend dependencies: no image sourcing/storage/auth package is installed.
- [ ] Query live D1 recipe count and image coverage (read-only).
- [ ] Verify account-specific no-cost authentication and storage options; do not enable billing.
- [ ] Present the complete audit and proposed minimal design before coding.

### Step 1 audit — completed 2026-12-14

- [x] Production D1 image coverage: 5 recipes, 3 images, 2 missing (60%).
- [x] Worker has no admin auth; existing Sign in control is decorative.
- [x] Existing image metadata columns can be reused.
- [x] Workers Free static assets: 20,000 files/version, 25 MiB/file; sufficient for the initial ~1,000-recipe catalogue at two variants each.
- [x] Reviewed Cloudflare Access Free and R2 allowances. R2 overage is billable, so not selected under strict $0.
- [x] Recommended design documented: Access for admin-only paths + Worker JWT verification; minimal D1 review queue; Wikimedia Commons candidates; local accepted-image downloader/optimizer and static asset delivery.
- [ ] Confirm account-level Cloudflare Access enrollment/payment requirements and Worker path configuration before implementing auth.
- [ ] Implement protected admin routes and JWT verification.


## Admin image-review workflow — implementation update (2026-12-14)

- Added Worker admin authentication endpoints: password login, signed 8-hour HMAC session cookie, session check, and logout.
- Added the bilingual FR/AR sign-in dialog and connected the existing header sign-in control. The dashboard itself is not implemented yet.
- Added `ADMIN_PASSWORD` and `ADMIN_SESSION_SECRET` Worker environment types. Local `.dev.vars` files are ignored by Git.
- Login throttling is currently per-isolate only and is defense-in-depth, not production-grade distributed rate limiting. Do not expose production login until an appropriate edge rate limit is in place and security testing is complete.
- No secrets configured, no production deployment, and no D1 writes performed.
- Next: local build and auth-flow tests, then implement the protected admin dashboard and candidate review workflow.

### Step 2 progress — read-only admin recipe queue (2026-12-14)

- [x] Local admin login/session flow and protected dashboard shell implemented.
- [x] Add authenticated, read-only recipe image queue endpoint for the curated `recipes` table.
- [x] Display total, missing-image, and existing-image counts.
- [x] Add missing/has-image/all filters, search, refresh, and pagination.
- [x] Keep archive_recipes excluded and avoid schema changes.
- [ ] Owner local verification of build, queue data, filters, search, pagination, and unauthenticated endpoint denial.
- [ ] Design and implement Wikimedia candidate discovery only after the read-only queue passes local verification.

No production deployment, production D1 write, image download, or image linkage is included in Step 2.

## Admin recipe-image review — current phase

- [x] Read-only curated `recipes` queue.
- [x] Durable review jobs, candidate records, and append-only decision history (migration 0011).
- [x] Protected Wikimedia Commons candidate discovery with per-file license metadata.
- [x] Explicit accept/reject and pause/resume controls.
- [ ] Local migration/build/browser verification by the owner.
- [ ] Separate asset-ingestion stage: download only an accepted candidate, validate redirects/host/content type/file signature/size/dimensions, optimize local WebP variants, update attribution manifest, then request a separate explicit image-link action.
- [ ] Production rate limiting/security review, production migration and deployment only after explicit approval.

Accepted candidates are not yet downloaded or linked. The review workflow currently changes only its own ledger tables; it does not change recipe image fields.


## Admin recipe image workflow — checkpoint 2026-12-14

- [x] Protected local admin dashboard and read-only queue for curated `recipes`.
- [x] Persistent review jobs, candidate metadata, and append-only decision history (migration 0011).
- [x] Wikimedia Commons candidate discovery with explicit accept/reject and pause/resume controls.
- [x] Owner-reported local verification of dashboard/API flow after local migration and Vite rebuild.
- [ ] Audit and harden accepted-candidate download pipeline; use exact accepted candidate IDs, never arbitrary client URLs.
- [ ] Validate redirects/final host, HTTP status, content type, file signature, decoded image format, dimensions, and byte limits.
- [ ] Generate optimized local WebP variants and complete attribution manifest entries.
- [ ] Provide a local preview and a separate explicit recipe-image link action.
- [ ] Test retry, duplicate processing, source metadata drift, invalid files, and attribution failures.
- [ ] Run build/tests and local FR/AR QA for the ingestion stage.
- [ ] Obtain separate approval before any production D1 migration/write, asset deployment, or Worker deployment.

**Current boundary:** accepting a Wikimedia candidate changes only review-ledger state. It does not download or link an image. Strict $0 and real, individually verified, openly licensed food photography remain mandatory.


### Accepted-image ingestion — implementation checkpoint (2026-12-14)

- [x] Add a local-only CLI that starts from an explicitly accepted D1 candidate ID, not an arbitrary URL.
- [x] Re-fetch Commons metadata and compare exact file identity, source page, original URL, license, license URL, and creator with the accepted ledger record.
- [x] Restrict download and redirects to HTTPS `upload.wikimedia.org`; validate status, content type, byte limit, decoded format, dimensions, and pixel count.
- [x] Stage optimized 480px/960px WebP files and provenance JSON outside the public asset directory.
- [x] Separate asset installation from preparation; recheck accepted status and recipe image state before installation.
- [x] Keep recipe linking separate; the SQL command prints only and never executes.
- [ ] Owner local syntax and help checks (`py_compile`, `--help`).
- [ ] Controlled end-to-end test with one accepted local candidate; inspect staged image and attribution before installation.
- [ ] Verify installed local static assets and manifest; manually review generated SQL.
- [ ] Add explicit dashboard link workflow only after the CLI is tested and the owner approves its interaction design.
- [ ] Production D1 writes and deployment remain separately gated by explicit owner approval.

No asset was ingested, no recipe row changed, and no deployment occurred in this implementation checkpoint.


## Multi-source image discovery (local implementation)

The review workflow now has a provider-neutral candidate ledger in migration 0012 and supports:
- Wikimedia Commons: existing source, metadata, and strict CC/public-domain allowlist.
- Openverse: anonymous API discovery for CC0, CC BY, CC BY-SA, and Public Domain Mark candidates. Search terms include the recipe's French and Arabic titles; direct original URLs are recorded for later validation.
- Library of Congress: public JSON API discovery. Results are references only until item-level rights and downloadable resource metadata are independently checked.
- Pinterest: manually add a full `https://www.pinterest.com/pin/{id}` reference to a recipe's review job. It is a source-discovery lead only; Pinterest API search requires an authenticated OAuth app and the partner-pin endpoint is not generally available.

All providers feed the same pending/accept/reject UI and activity history. The source provider is included in the decision request. Pinterest acceptance is blocked. Library of Congress acceptance is blocked until license metadata is available. Openverse candidates may be accepted as review decisions, but this does not download or attach them.

**Important implementation boundary:** the current accepted-photo ingestion script still supports Wikimedia Commons only. Openverse and Library of Congress candidates have `download_allowed=0`; no external candidate is automatically imported. A provider-specific ingestion and exact rights revalidation phase is still required. No production migration, D1 write, or deployment has been performed.

Local verification must apply migrations 0011 and 0012 locally, build the web app, then exercise each provider from the authenticated dashboard. Treat the current provider integration as unverified until those checks pass.

### Admin image discovery accuracy and Pinterest research — 2026-12-14

- [x] Add candidate relevance scores and match reasons (migration 0013).
- [x] Rank candidates using French/Arabic title tokens, dish aliases, ingredient matches, cuisine, and Openverse tags.
- [x] Isolate provider errors so LOC 403 or another provider outage does not abort other discovery sources.
- [x] Add recipe-specific Pinterest search handoff generated from title and ingredients; no manual pin URL needed to start research.
- [ ] Verify migration 0013, Worker build, local provider responses, score ordering, and Pinterest search handoff.
- [ ] If Pinterest developer API access is later approved, evaluate official authenticated API integration. Do not scrape Pinterest or bypass restrictions.
- [ ] Trace any Pinterest visual lead to the original publisher and verify exact reuse rights before considering ingestion.

All changes remain local-development scope until separately approved for production. Candidate scores are relevance heuristics, not visual verification or license evidence.
