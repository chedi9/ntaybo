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
