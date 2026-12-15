# Ntaybo Admin Dashboard

## Current implementation

- Entry point: `/admin.html` (served from `apps/web/public/admin.html`).
- Requires an active `ntaybo_admin_session` cookie. The page checks `GET /api/v1/admin/session` before rendering dashboard content.
- Logout calls `POST /api/v1/admin/logout` and returns to the public app.
- The protected dashboard reads the curated `recipes` table and exposes a persistent Wikimedia candidate-review workflow.
- Review jobs, candidate metadata, decisions, and event history are stored in dedicated D1 ledger tables after migration 0011.
- The dashboard uses a simplified French-first workflow: select recipes, start image discovery, then review one candidate at a time. Existing jobs and event history are kept in collapsed advanced sections.
- Starting a review automatically opens the first selected recipe. The main recipe list hides database IDs and editorial metadata.
- Candidate acceptance records approval only. It does not download, optimize, attach, or publish an image.

## Local verification

From `apps/web`:

```bash
npm run build
npx wrangler dev --local
```

Sign in through the public app, then open `http://localhost:8787/admin.html`.

Test access without a session in a private browser window: dashboard content must remain hidden and the access-required screen must appear. Test logout: the session must be cleared and the page must return to the public app.

## Security and scope

- Dashboard visibility is client-gated for navigation; every future admin API endpoint must independently verify the signed session on the Worker.
- Keep admin responses no-store.
- Do not treat the current per-isolate failed-login map as production-grade rate limiting.
- Do not configure production secrets, deploy, write production D1, create a paid storage bucket, or enable billing without separate owner approval.
- Future image review must enforce explicit accept/reject decisions, exact candidate attribution and license review, safe download validation, and a durable decision history before any recipe image is linked.

## Read-only recipe image queue

The first live dashboard module reads only the curated `recipes` table. The large `archive_recipes` table is intentionally excluded.

- Endpoint: `GET /api/v1/admin/recipes/image-queue`.
- Requires a valid signed admin session; unauthenticated requests return `401`.
- Supports `image_status=missing|has-image|all`, `q` (up to 100 characters), `limit` (1–50), and `offset`.
- Returns global recipe/image counts plus a paginated list containing both Arabic and French titles, editorial status, image reference, source, and license.
- Default filter is `missing`; ordering puts recipes without an image first.
- Dashboard search, filter, refresh, and pagination use this endpoint. Text from D1 is inserted with DOM `textContent`, not interpreted as HTML.
- The endpoint is read-only. It does not create candidate records, search external providers, download images, modify recipe rows, or publish assets.
- No schema migration is required because the current recipe table already contains the fields used for this overview.

## Local verification of the queue

After pulling the changes, from the repository:

```bash
git pull --ff-only origin main
cd apps/web
npm run build
npx wrangler dev --local
```

Sign in, open `http://localhost:8788/admin` (or the port Wrangler reports), and verify:
1. Global counts match the `recipes` table.
2. The default queue contains only recipes with a null/empty `image_reference`.
3. The filter switches between missing images, existing images, and all recipes.
4. Search matches recipe ID, slug, French title, or Arabic title.
5. Pagination works when more than 25 rows match.
6. A private browser session receives the access-denied screen, and a direct unauthenticated request to the queue endpoint returns `401`.

Do not run this against production or deploy it as part of local verification. No production D1 reads/writes or deployment are required for this phase.

## Persistent Wikimedia candidate review

Migration: `apps/web/migrations/0011_recipe_image_review.sql`.

This adds three local-D1 tables:
- `recipe_image_review_jobs`: one resumable job per curated recipe, with queued/searching/reviewing/paused/accepted/exhausted/error states and search continuation.
- `recipe_image_review_candidates`: persisted Wikimedia file metadata and pending/accepted/rejected state.
- `recipe_image_review_events`: append-only activity and decision history.

Admin endpoints (each verifies the signed admin session):
- `POST /api/v1/admin/image-review/start`: queues 1–25 selected recipe IDs that still have no image.
- `GET /api/v1/admin/image-review/jobs`: returns job list and state counts.
- `GET /api/v1/admin/image-review/:recipeId/current`: discovers or returns the next pending Commons candidate and recent history.
- `POST /api/v1/admin/image-review/:recipeId/candidates/:candidateId/decision`: records explicit accept/reject.
- `POST /api/v1/admin/image-review/:recipeId/pause` and `/resume`: persist job controls.

Candidate search uses the fixed Wikimedia Commons Action API endpoint and its `imageinfo/extmetadata` fields. Commons documents that per-file license and creator metadata are obtained through ImageInfo with `iiprop=extmetadata`; these fields must be inspected per file rather than assuming a site-wide license. See [Commons machine-readable data](https://commons.wikimedia.org/wiki/Commons:Machine-readable_data) and [CommonsMetadata](https://www.mediawiki.org/wiki/Extension:CommonsMetadata).

Only exact CC0, Public domain, CC BY, and CC BY-SA versions in the allowlist are returned. NC, ND, unknown, and unrecognized variants are excluded. Candidate URLs must use HTTPS and the Wikimedia upload host; file pages must be on Commons. MIME type, dimensions, and source file size are screened. Metadata is rendered as text, not HTML.

**Important boundary:** Accepting a candidate records a human decision only. It does not download, optimize, attach, or publish an image, and it does not modify `recipes.image_reference`. Those operations require a separate validated asset-ingestion phase. Candidate previews are temporary remote previews from Wikimedia.

### Local-only migration and verification

From `apps/web`:

```bash
npx wrangler d1 migrations apply ntaybo-db --local
npm run build
npx wrangler dev --local
```

Then sign in, open `/admin`, select one or more missing-image recipes, start review, inspect candidates, reject one and confirm the next appears, accept one and confirm the recipe image remains unchanged, pause/resume a job, and inspect the event history. Do not use `--remote`. Do not deploy or apply this migration to production without separate approval.


## Owner local verification — Wikimedia review workflow (2026-12-14)

The owner confirmed that the local review interface works after rebuilding the Vite static assets and applying migration 0011 to local D1.

Observed local Wrangler requests returned HTTP 200 for:
- `GET /api/v1/admin/session`
- `GET /api/v1/admin/recipes/image-queue`
- `GET /api/v1/admin/image-review/jobs`
- `POST /api/v1/admin/image-review/start`
- `GET /api/v1/admin/image-review/:recipeId/current` for `rec_chicken_omelette_cheese` and `rec_shakshouka_potato`

This confirms local routing and the basic job/candidate retrieval path only. It does not independently verify that every candidate is visually suitable or that its license metadata is correct. No production D1 operation or deployment occurred.

## Next phase — asset ingestion and final image linking (not implemented)

The existing `kitchen-data-factory/scripts/source_recipe_photos.py` is a useful reference for WebP sizing and attribution manifest structure, but its current `pick` command is not yet safe to call directly from the dashboard: it accepts a file title, downloads the selected file, writes image variants, and updates `credits.json` in one operation.

Required safeguards before reuse:
1. Accept only an existing, explicitly accepted candidate ID from the admin review ledger—not a client-supplied arbitrary URL.
2. Re-fetch Commons metadata and verify the exact file title/page, license, license URL, creator/credit, MIME, and dimensions still match the reviewed candidate.
3. Validate HTTPS, redirect chain and final host, HTTP status, declared content type, file signature, decoded image format, dimensions, and strict maximum bytes.
4. Write temporary files first; generate bounded 480px and 960px WebP variants; preserve exact attribution and transformation metadata.
5. Present a local preview and attribution summary before any recipe row is changed.
6. Keep acceptance and image linkage separate. Only a distinct explicit owner action may update `recipes.image_reference`, `image_source`, and `image_license`.
7. Keep all commands local-only. Do not use `--remote` or deploy without separate approval.


## Accepted-candidate asset ingestion tool

The first local-only ingestion utility is `kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py`. It is a separate CLI tool, not yet a dashboard button.

From the repository root:

```bash
python -m py_compile kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py
python kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py --help
```

Workflow:
1. `prepare REC_ID CANDIDATE_ID` — requires an accepted candidate in local D1, rechecks Commons metadata and license, downloads through a same-host redirect policy, validates bytes and decoded image properties, then stages 480px/960px WebP plus `review.json` outside the public asset directory.
2. Inspect the staged WebP files and attribution metadata.
3. `install REC_ID CANDIDATE_ID` — rechecks that the candidate remains accepted and the recipe still has no image, verifies staged hashes, refuses overwrites, and copies the files into `apps/web/public/images/recipes/` while adding `credits.json`. No D1 rows are changed.
4. `sql REC_ID` — prints a conditional UPDATE statement for human review. It does not execute SQL.

The script's D1 queries explicitly pass `--local`. It does not accept a browser-supplied image URL, does not write image bytes to D1, and does not publish or deploy assets. Pillow is required for image verification and WebP conversion.

**Not yet verified:** run `py_compile`, `--help`, and a controlled test using an accepted local candidate before using this on a real recipe. Do not apply the printed SQL to production or deploy assets without separate approval.


## Multi-source image discovery (local implementation)

The review workflow now has a provider-neutral candidate ledger in migration 0012 and supports:
- Wikimedia Commons: existing source, metadata, and strict CC/public-domain allowlist.
- Openverse: anonymous API discovery for CC0, CC BY, CC BY-SA, and Public Domain Mark candidates. Search terms include the recipe's French and Arabic titles; direct original URLs are recorded for later validation.
- Library of Congress: public JSON API discovery. Results are references only until item-level rights and downloadable resource metadata are independently checked.
- Pinterest: the dashboard opens a recipe-specific Pinterest search and can embed a manually selected public Pin through Pinterest's official `pinit.js` widget. The Pin URL is stored as a reference in the external candidate ledger and event history. It is not downloaded, accepted, or published. Pinterest API search requires an authenticated, approved OAuth app and is not generally available.

All providers feed the same pending/accept/reject UI and activity history. The source provider is included in the decision request. Pinterest acceptance is blocked. Library of Congress acceptance is blocked until license metadata is available. Openverse candidates may be accepted as review decisions, but this does not download or attach them.

**Important implementation boundary:** the current accepted-photo ingestion script still supports Wikimedia Commons only. Openverse and Library of Congress candidates have `download_allowed=0`; no external candidate is automatically imported. A provider-specific ingestion and exact rights revalidation phase is still required. No production migration, D1 write, or deployment has been performed.

Local verification must apply migrations 0011 and 0012 locally, build the web app, then exercise each provider from the authenticated dashboard. Treat the current provider integration as unverified until those checks pass.

## Recipe relevance scoring and Pinterest research (2026-12-14)

Migration `0013_recipe_image_relevance.sql` adds `relevance_score` and `match_reasons` to both candidate ledgers. Scores are deterministic heuristics, not AI vision judgments or proof that an image depicts the exact dish. They use recipe title tokens in French/Arabic, curated dish aliases, non-optional non-pantry ingredients, and cuisine text. Candidate lists are ordered by score descending; the dashboard displays the score and match reasons. An administrator must still inspect the actual image and source metadata.

Provider discovery is isolated: Wikimedia Commons, Openverse, and Library of Congress are run independently. A provider HTTP failure (including the observed LOC 403) is recorded in the review event history and does not abort discovery from the other sources. A final provider-results event records which sources succeeded or failed. If no candidate is saved, the job is marked exhausted rather than being left in a misleading error state.

Pinterest research is launched directly from the selected recipe. The Worker builds a search phrase from the recipe alias/title and ingredient names, records the search event, and returns a Pinterest search URL which the dashboard opens in a new tab. This avoids requiring the administrator to paste a pin URL just to start research. It does **not** scrape Pinterest, read pin metadata, or automatically import pins: Pinterest search pages are visual research leads only. Pinterest API search requires an approved authenticated application and is not assumed available. Any image discovered there must be traced to its original publisher and independently checked for a reusable license. Pinterest itself is never accepted as a license source.

Local-only verification, from `apps/web`:

```bash
npx wrangler d1 migrations apply ntaybo-db --local
npm run build
npx wrangler dev --local
```

No remote migration, production D1 write, download, image linking, or deployment is part of this phase.


## Five additional recipe-image test targets

Migration `0014_add_five_test_recipes.sql` adds five bilingual Tunisian recipes to the curated `recipes` table: lablabi, slata mechouia, vegetable couscous, lentil chorba, and Tunisian tajine. They include ingredients and preparation steps but no images. After applying migrations locally and rebuilding, they should appear in the missing-image queue and can be used to test provider search, relevance scoring, candidate decisions, and Pinterest research. The migration has not been applied to remote D1; do not deploy it without separate approval.


## Simplified review interface and search-field hardening (2026-12-14)

The dashboard was reduced to one primary workflow:
1. Select recipes without images.
2. Start image discovery.
3. Review one candidate, then accept or skip it.
4. Resume older jobs or inspect the event history only when needed.

The overview keeps only three recipe counts. Database IDs, editorial states, provider diagnostics, and event history are no longer presented in the primary workflow. Existing review jobs and event history are available in collapsed sections. Starting a review automatically opens the first selected recipe.

The image-search profile now normalizes missing/null French titles, Arabic titles, cuisine values, and ingredient labels to empty strings. Search-term construction also ignores non-string values and includes curated English aliases for the five added Tunisian test recipes. This prevents an undefined value from reaching `trim()` and crashing Pinterest research.

**Local verification required:** pull `main`, rebuild, apply any still-pending migrations with `--local` only, and test recipe selection, automatic first-recipe opening, accept/skip, Pinterest search for all five test recipes, and resuming an older job. No production migration, D1 write, or deployment is authorized by this change.


## Pinterest embedded discovery panel

The admin review screen includes a Pin URL field. After a recipe review job is active, an administrator can paste a full public `https://www.pinterest.com/pin/{id}` URL. The Worker validates the host and path, stores a reference-only candidate, and returns the normalized Pin URL. The dashboard renders it using Pinterest's official embed script.

This feature does not scrape Pinterest search results, extract media URLs, download image bytes, or grant reuse permission. A Pin remains reference-only. To publish a photograph, identify its original publisher and independently verify a compatible per-image licence or written permission, then ingest it through a separate approved source workflow. Pinterest's own embed may be unavailable for private, deleted, region-restricted, or otherwise non-embeddable Pins.

Local verification:
1. Pull the dashboard and Worker changes.
2. Run `npm run build` and `npx wrangler dev --local`.
3. Start a local review job, open Pinterest search, and paste a public Pin URL.
4. Confirm the official embed appears and a Pinterest reference is recorded in review history.
5. Confirm no recipe image fields or public assets change.

No remote D1 migration, production write, or deployment is part of this change.


## Openverse photo gallery inside the review dashboard

The review card now has a **Voir des idées** action that opens a paginated Openverse gallery inside Ntaybo. It shows up to 12 image previews per page, with the declared creator and license, and a **Choisir cette photo** action. Previous/next controls request additional pages from Openverse; results are saved as pending Openverse candidates in the existing external-candidate review ledger.

- Worker endpoint: `GET /api/v1/admin/image-review/:recipeId/openverse-gallery?page=1`.
- Requires a valid admin session and an existing review job.
- Uses the recipe's curated search alias/title and ingredient-aware search profile.
- Requests only CC0, CC BY, CC BY-SA, and Public Domain Mark results; unknown, NC, and ND results are excluded.
- The Worker validates HTTPS source/preview URLs and requires a license URL and supported license/version before saving a candidate.
- Choosing a gallery result loads it into the existing single-image review panel. The administrator can then accept or skip it; accepted means a review decision only.
- The existing Pinterest search and official Pin embed remain separate inspiration tools. Pinterest results are not copied into the Openverse gallery and do not establish reuse rights.

**Rights boundary:** Openverse is a discovery index, not a guarantee that an image is correctly licensed or depicts the exact recipe. Inspect the original source page, creator, exact license terms, and visual suitability before acceptance. Acceptance still does not download, optimize, attach, or publish the image. The current accepted-photo ingestion utility remains Wikimedia Commons-only.

### Local verification

From the repository root, update `main`, then:

```bash
cd apps/web
npm run build
npx wrangler dev --local
```

Apply only the already-required review migrations to local D1 (never use `--remote`). Open `/admin`, start or resume a review job, choose **Voir des idées**, inspect page 1, load the next page, select a result, and verify its source and license links appear in the review panel. Test accept and skip, and confirm neither action changes `recipes.image_reference` or creates public image files. Keep Pinterest research/Pin embed working independently.

No production D1 operation, production migration, deployment, paid service, or image publication is part of this change.


## Pinterest-first recipe photo workflow (2026-12-14)

Pinterest is now the primary visual discovery action in the image-review dashboard:
1. Select a recipe and start its review job.
2. Open the recipe-specific Pinterest search.
3. Paste a public Pin URL into the adjacent form to embed and record that reference against the recipe.
4. Follow the Pin to its original publisher and verify the exact image licence or obtain permission before using the photo.

The Openverse gallery is now a secondary, collapsed fallback rather than a competing primary action. Its Worker request retries once for transient HTTP 429/5xx and network failures, uses a 10-second request timeout, and reports provider failures separately from storage failures.

**Rights boundary:** Pinterest is the primary inspiration source, not an image licence or a direct download source. A Pin cannot be accepted as a recipe image. The dashboard intentionally does not scrape Pinterest, extract image URLs, or copy Pin media into public assets. Only independently verified original files with compatible reuse rights can be applied to recipes.

Local verification: pull `main`, run `npm run build` in `apps/web`, start `npx wrangler dev --local`, open `/admin`, start a review, use the Pinterest-first button, paste a public Pin URL, and confirm the embed and history entry. Then open the collapsed Openverse fallback and test the retry/error message. No production D1 operation, migration, or deployment is included.

 
## Automatic image suggestions in the admin dashboard (2026-12-14)

Pinterest controls and embeds have been removed from the primary review interface. When an administrator opens a recipe review, the dashboard automatically requests a page of Openverse suggestions and displays image previews, creator, declared licence, and source link directly in the page. Pagination remains available. Selecting a suggestion opens the existing candidate verification panel; no image is downloaded, attached, or published by this action.

The gallery endpoint checks that local migrations 0012 and 0013 are present before querying the external-candidate ledger. If the schema is incomplete, it returns a clear local-migration instruction instead of a generic database error. Apply pending migrations locally from apps/web with: npx wrangler d1 migrations apply ntaybo-db --local. Never use --remote for this verification.


## Multi-source recipe photo dashboard — 2026-12-15

The admin page now groups pending candidates from the legacy Commons/Openverse/Library of Congress/Pinterest ledgers and the new provider-specific ledger in one gallery. The gallery can be filtered by source and displays creator, license and relevance information. Relevance scores are sorting hints only.

### Automated discovery and staged download

- Wikimedia Commons: existing API discovery and the existing accepted-photo ingestion script.
- Openverse: existing API discovery and review. Its aggregated image URLs are not included in the new provider-specific downloader.
- Pixabay: official API search when `PIXABAY_API_KEY` is configured. Candidate source and creator are recorded. The API requires Pixabay to be identified in search results and limits systematic/bulk downloading; only individually selected and accepted photos should be staged.
- Pexels: official API search when `PEXELS_API_KEY` is configured. New API key issuance is currently paused; an existing key can still be configured. Show the photographer and link to Pexels.
- Flickr: official API search when `FLICKR_API_KEY` is configured. Only CC0, Public Domain Mark, CC BY and CC BY-SA results are discovered. Flickr requires prior permission for commercial API use; obtain that permission before using it for an ad-supported/commercial Ntaybo release.

The new local downloader is `kitchen-data-factory/scripts/ingest_accepted_multisource_recipe_photo.py`. The dashboard provides a copyable prepare command for Wikimedia Commons, Pixabay, Pexels and Flickr candidates. The downloader re-fetches the provider record, checks that the photo URL, creator and license still match the accepted candidate, validates the image host, file type, size and decoded image, then stages 480px/960px WebP files outside the public asset folder. The separate `install` command writes local public assets and `credits.json`; `sql` prints a conditional local-D1 statement. None of these commands writes D1 or deploys.

### Manual discovery sources

The dashboard links to Unsplash, Foodiesfeed, Scatter Jar, Free Food Photos and Kaboompics. These sites do not currently have a supported Ntaybo integration in this workflow, so the dashboard opens their websites instead of scraping their pages or pretending they have APIs.

- Unsplash API is not used for local downloads: its API guidelines require API-returned hotlinked image URLs and a download-tracking request. Manual website downloads must follow the photo's Unsplash license.
- Foodiesfeed describes its photos as CC0-equivalent, including app use, but prohibits repackaging the collection as a competing image library or selling standalone copies. Exclude images marked or described as AI-generated; Ntaybo uses real food photographs only. See the [Foodiesfeed license](https://www.foodiesfeed.com/license/).
- Scatter Jar permits edits and commercial use, but prohibits redistributing its photographs. Because the boundary for embedding them in a public recipe app is not explicit, obtain written confirmation before using them in Ntaybo. See the [Scatter Jar license](https://scatterjar.com/license/).
- Free Food Photos uses CC BY 3.0. It explicitly requires attribution with a link to the site or image page, including in software applications. Ntaybo must show a clickable source credit near the image or in an accessible credits panel; do not use images without that visible attribution. See its [image-use license](https://freefoodphotos.com/imagelicense.html).
- Kaboompics Standard License allows app use, but its FAQ says that some user-facing app integrations may need individual negotiation. Use only photos marked Standard License, exclude Editorial Use Only, and seek confirmation for Ntaybo's app distribution before scaling. See the [license and FAQ](https://kaboompics.com/page/license-and-faq) and [terms](https://kaboompics.com/page/terms-of-use).

### Local setup and verification

From the repository root, pull `main`, then create `apps/web/.dev.vars` locally with any API keys you already have. Never commit that file.

```dotenv
PIXABAY_API_KEY=your_free_pixabay_key
PEXELS_API_KEY=your_existing_pexels_key
FLICKR_API_KEY=your_flickr_key
```

Then from `apps/web`:

```bash
npx wrangler d1 migrations apply ntaybo-db --local
npm run build
npx wrangler dev --local
```

Migration `0015_multisource_image_providers.sql` is local-only until separately approved. Do not use `--remote`, `wrangler secret put`, or deploy as part of this phase. No production D1 migration or deployment was performed.

### Important boundaries

- Accepting an image records the review decision. It does not itself download, attach, or publish the file.
- Automatic local staging is currently supported for Commons, Pixabay, Pexels and Flickr only.
- Openverse and Library of Congress remain review-only in this downloader. Pinterest remains a discovery/reference source only.
- Unsplash, Foodiesfeed, Scatter Jar, Free Food Photos and Kaboompics are manual discovery links only; there is no scraping or bulk downloading.
- No API key, subscription, paid service, production write or deployment was added.

## Pinterest live-image workspace (2026-12-15)

The primary admin entry point is now `/admin`. It is a focused Pinterest workflow rather than the previous multi-source gallery:

1. Search for and select a recipe.
2. Open the recipe-specific Pinterest search in a new tab.
3. Drag the red **Ajouter à Ntaybo** link to the browser bookmarks bar once. While viewing a Pin on Pinterest, click that bookmarklet to return to Ntaybo with the Pin selected. This removes the need to copy and paste Pin URLs.
4. Inspect the official Pinterest Pin embed, then explicitly apply it to the selected recipe. Existing images require a separate replacement checkbox.

### Live embed behavior

- The Worker validates the canonical HTTPS Pinterest Pin URL and updates only the recipe's `image_reference`, `image_source`, and `image_license` fields.
- `image_reference` stores the canonical Pin page URL. The public `RecipeImage` component recognizes it and renders Pinterest's official embed endpoint.
- Ntaybo does not download, proxy, optimize, or locally store Pinterest image bytes. Pinterest remains the image host.
- The metadata explicitly records that an official embed is not a grant of standalone image reuse rights. A Pin may stop rendering if it is removed, made private, restricted, or no longer embeddable.
- The page keeps a manual Pin URL field as a fallback, but the bookmarklet is the normal handoff.

### Multi-source workflow preserved

The previous admin dashboard remains available at `/admin/multisource`. Its provider adapters, candidate ledgers, migrations, and accepted-photo ingestion scripts are retained unchanged as an advanced/legacy workflow. The new `/admin` page does not call multi-source candidate discovery.

### Pinterest platform boundary

The page uses Pinterest's ordinary web search in a separate tab and official Pin embeds. It does not scrape Pinterest search results or extract image URLs. Pinterest's documented partner-search API is beta, limited to approved apps, and its listed supported countries currently exclude Tunisia. The official widget documentation describes embedding an individual Pin, not a public search-results gallery.

### Local verification

From `apps/web`:

```bash
git pull --ff-only origin main
npm run build
npx wrangler dev --local
```

Open `http://localhost:8787/admin`, select a recipe, and open its Pinterest search. Drag the red bookmarklet to the bookmarks bar, open a Pin on Pinterest, and click it. Verify that the app returns with an embedded preview, then explicitly apply it. Confirm the recipe card/detail displays the Pin embed and that no image file is created under `apps/web/public/images/recipes/`. Open `/admin/multisource` to confirm the previous dashboard remains available. Do not use `--remote` or deploy as part of this local verification.


## Pinterest Partner Pins gallery (2026-12-15)

The primary `/admin` workspace now requests up to 20 candidate Pins per recipe from Pinterest's official `GET /v5/search/partner/pins` endpoint. It renders returned Pinterest-hosted image previews, titles and Pin links in a selectable gallery. Search pagination uses Pinterest's opaque bookmark cursor. Each card has a **Mettre en couverture** action which calls the existing authenticated live-image endpoint and stores the canonical Pin page URL in `recipes.image_reference`; recipe rendering uses the official Pinterest embed. No Pin image bytes are downloaded or stored by Ntaybo.

The Worker reads `PINTEREST_ACCESS_TOKEN` only from its server environment. For local development, configure it in the untracked `apps/web/.dev.vars` file. Never put real access/refresh tokens in Git, browser JavaScript, build output, or chat. `.dev.vars.example` contains only a placeholder.

Pinterest documents Search Partner Pins as a beta endpoint not available to all apps. The token needs `boards:read` and `pins:read`. The endpoint requires `country_code`, and the only documented values are `AU`, `CA`, `GB`, `IE`, `NZ` and `US`; Tunisia is not supported. The dashboard lets the administrator choose one of these supported regions and defaults to US. Results are region-contextual, not Tunisia-localized.

The legacy multi-source dashboard remains at `/admin/multisource` and its provider logic/import tooling remains separate. No Pinterest image download or production publication is performed by the gallery. Each click explicitly changes the selected recipe's image reference and uses the official Pin embed only.


## Unified Pinterest + Openverse gallery (2026-12-15)

The primary `/admin` recipe-photo page now searches two providers at the same time and combines their results in one gallery: up to 10 Pinterest Partner Pins and up to 10 Openverse images per page. Results are interleaved and each card identifies its source. Provider failures are isolated, so a Pinterest token or beta-access error does not hide Openverse results.

Openverse search uses its public image API without an API key and filters for CC0, Public Domain Mark, CC BY and CC BY-SA. Selecting an Openverse card causes the Worker to fetch the image's detail record by its Openverse identifier, re-check the original image URL, source page, exact licence and licence version, then save the direct image URL with the publisher source and creator/licence attribution in the existing recipe fields. The public recipe view displays the source and licence credit. No image bytes are downloaded in this workflow.

Pinterest candidates continue to use the official Partner Pins API and official Pin embed. This feed remains conditional on Pinterest granting the application access to the beta endpoint and on a valid token; its failure does not stop Openverse. The country selector applies only to Pinterest.

No schema migration, API key, subscription, production D1 write, deployment, or image download was added.


## Combined recipe photo gallery — Pixabay integration (2026-12-15)

The current `/admin` gallery searches Pinterest, Openverse, and Pixabay side-by-side. Pixabay search is optional and its errors do not block results from the other providers.

- Search phrases use Arabic/French title detection and a curated Tunisian dish alias list covering lablabi, brik, ojja, chakchouka, makrouna, couscous, kafteji, slata mechouia, mloukhia, tajine, chorba, fricassee, bambalouni, chapati, kaak warka, assida zgougou, samsa, salade tunisienne, kamounia, and mosli.
- Pixabay search is limited to actual photos in the food category, landscape orientation, with at least 1000×650 pixels. It returns up to 10 ranked photos per page; ranking uses text matches, resolution, and popularity metadata, not visual image recognition.
- API search payloads are cached for 24 hours using the Worker Cache API, with an in-isolate fallback for local Wrangler sessions. The API key is not returned to the browser or included in the cache key.
- Selecting a Pixabay result revalidates its photo ID and records an accepted candidate in `recipe_image_review_multisource_candidates`. It does not link a remote Pixabay URL as a permanent recipe cover.
- The page then presents one local import command. The `import` subcommand revalidates the candidate again, downloads only the selected image, verifies the bytes and dimensions, creates 480px/960px WebP variants, writes `credits.json`, runs the local web build, and links the local asset in LOCAL D1 only.
- The local import reads `PIXABAY_API_KEY` from the shell environment or `apps/web/.dev.vars`; the key is never printed. The command uses Wrangler `--local` and does not deploy or contact remote D1.

Configure `PIXABAY_API_KEY` in `apps/web/.dev.vars`, restart local Wrangler, then use the combined gallery. If the candidate ledger migrations are missing locally, apply migrations 0011–0015 with `--local` only. Do not automate bulk Pixabay downloads; each import is one-at-a-time after visual approval.

Pixabay API constraints: temporary previews only, no permanent hotlinking, 24-hour caching of search responses, and no systematic mass downloads. See the [Pixabay API documentation](https://pixabay.com/api/docs/).


## Preview reliability and Pinterest approval gate (2026-12-15)

- The combined `/admin` gallery keeps Pinterest Partner Search disabled unless `PINTEREST_PARTNER_SEARCH_ENABLED=true` is explicitly set in the Worker environment. Leave it unset while Pinterest approval is pending; the handler returns an informational `configured: false` response without calling Pinterest.
- Only enable that flag after Pinterest has approved Partner Search and the token has the required scopes. The access token remains server-side.
- Openverse's own `/thumb/` relay is not used as a browser fallback because it can return HTTP 424. For Openverse items whose original media is hosted on `upload.wikimedia.org`, the Worker builds a native `thumb.wikimedia.org` preview URL. The stored source URL remains the verified Openverse original URL.
- Other external image hosts may still block hotlink previews. An ORB failure means the browser received a non-image response; capture the full Request URL and response `Content-Type` to identify that host. Do not assume a failed preview is a licensing failure.

## Wikimedia Commons in the unified recipe photo gallery (2026-12-15)

The main /admin gallery now searches Wikimedia Commons alongside Openverse and Pixabay (up to 10 Commons candidates per page). Pinterest Partner Search remains gated by explicit approval.

- Uses the official Commons MediaWiki Action API; no API key or paid service is required.
- Searches curated Tunisian dish aliases, French/Arabic recipe titles, and ingredient phrases. Results are relevance-ranked, de-duplicated by Commons file title, and filtered for image type, minimum dimensions, a 20 MB maximum source size, a Commons file-description page, and machine-readable licence metadata.
- Only the existing supported Commons licence set is shown: CC0, Public Domain, CC BY and CC BY-SA (versions 1.0, 2.0, 2.5, 3.0, and 4.0). Non-commercial, no-derivatives, missing, or unsupported licence records are excluded.
- Each result shows the creator (when available), licence, dimensions, Commons file page, and licence URL. The thumbnail preview is derived from the Commons original image URL.
- Selecting a result triggers a second Commons API request for the exact file title. The Worker rechecks the image URL, MIME type, dimensions, size, source page, and licence before linking the original remote image URL and attribution metadata to the selected recipe. Replacing an existing cover still requires an explicit browser confirmation.
- This action does not download image bytes or create local optimized files. The separate local ingestion workflow remains the route for local asset creation where applicable.

Library of Congress is not added to the main selectable gallery in this change. Its API can return candidate records, but the existing adapter deliberately marks download_allowed=0 because rights statements require item-level verification; adding a visual "use" button before a reliable rights gate would be unsafe. Wikipedia article pages are not treated as image sources; Commons is the dedicated media repository.

No schema migration, API key, subscription, remote D1 migration, or deployment is required for Commons discovery. Build and test locally before using it.
