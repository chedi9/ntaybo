# Ntaybo Admin Dashboard

## Current implementation

- Entry point: `/admin.html` (served from `apps/web/public/admin.html`).
- Requires an active `ntaybo_admin_session` cookie. The page checks `GET /api/v1/admin/session` before rendering dashboard content.
- Logout calls `POST /api/v1/admin/logout` and returns to the public app.
- The current page is a protected dashboard shell only. It does not query D1, search Wikimedia, download files, write recipe metadata, or publish assets.
- The image-review module is explicitly marked as not connected to D1. No fake counts or workflow completion states are displayed.
- The page is bilingual-ready structurally but currently French-only; Arabic localization is a follow-up.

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
