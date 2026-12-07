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

- [ ] Run `npm install` from `apps/web`.
- [ ] Run `npm run build` successfully.
- [ ] Run the frontend locally with `npm run dev`.
- [ ] Confirm the responsive landing screen at desktop and mobile widths.
- [ ] Add a local API URL configuration without hardcoding deployment secrets.

Exit condition: the frontend builds and runs locally.

### W1 — Ingredient-to-search vertical slice

- [ ] Create `src/lib/api.ts` with typed calls for ingredient search and text parsing.
- [ ] Add an ingredient input form with manual search.
- [ ] Add free-text ingredient entry.
- [ ] Show parser candidates in a confirmation/editing view.
- [ ] Submit confirmed ingredient IDs to `/api/v1/recipes/match`.
- [ ] Show `you_can_cook_now` and `almost_ready` recipe groups.
- [ ] Add loading, empty, error, and retry states.

Exit condition: a user can go from ingredients to recipe matches in the browser.

### W2 — Recipe experience

- [ ] Add recipe cards with time, difficulty, missing ingredients, and category.
- [ ] Add recipe detail routing.
- [ ] Add ingredients, quantities, steps, tips, source attribution, and video link/embed handling.
- [ ] Add a readable cooking mode.
- [ ] Verify Arabic RTL and French LTR layouts.

Exit condition: a user can select a recipe and follow it without returning to the API docs.

### W3 — Cloudflare Worker API foundation

- [ ] Convert the existing data model to a D1-compatible SQLite schema.
- [ ] Import approved ingredients and recipes into a local D1 database.
- [ ] Create a Worker API route for health and read-only ingredient search.
- [ ] Add parameterized queries and input validation.
- [ ] Add Worker bindings and generated types.
- [ ] Point the frontend to the Worker API in preview/deployment environments.

Exit condition: the deployed web app can read ingredients from D1 through a Worker.

### W4 — Cloudflare deployment

- [ ] Authenticate Wrangler locally.
- [ ] Create the Cloudflare Worker project/database only after reviewing free-tier and billing settings.
- [ ] Deploy a preview build.
- [ ] Test SPA fallback, API routes, CORS, and mobile layout.
- [ ] Add a production deployment command and rollback notes.

Exit condition: a public preview URL serves the web app and its API successfully.

### W5 — Pilot readiness

- [ ] Add favorites only if the core flow is stable.
- [ ] Add a basic shopping list only if it does not delay recipe discovery.
- [ ] Add strict allergen filtering tests and UI.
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
