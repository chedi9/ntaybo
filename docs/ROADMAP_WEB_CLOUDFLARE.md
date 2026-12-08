# Web and Cloudflare Delivery Roadmap

## Product target

Deliver the first usable Ntaybo pilot as a responsive web application. A guest should be able to enter ingredients in French or Arabic, review parsed candidates, receive recipe matches, open a recipe, and follow cooking instructions. Android is a later client and should reuse the same API contracts and business rules.

## Current architecture

- **Frontend:** React + TypeScript + Vite in `apps/web/`.
- **Hosted web/API path:** Cloudflare Workers static assets and Worker API in `apps/web/worker/`.
- **Database for hosted web path:** Cloudflare D1 using migrations in `apps/web/migrations/`.
- **Reference backend:** FastAPI in `services/api/`.
- **Source/seed data:** `kitchen-data-factory/data/` and generated SQL migrations.
- **Tests:** Python tests under `tests/` and data-factory tests under `kitchen-data-factory/tests/`.

Cloudflare is currently configured and deployed, but the $0 rule still applies. The owner must verify account billing settings and current quotas. A successful deployment is not proof that future usage can never incur cost.

## Milestones

### W0 — Web foundation

- [x] React/Vite web application exists.
- [x] Cloudflare Worker/static asset configuration exists.
- [x] Frontend API client exists.
- [ ] Confirm clean dependency installation from the committed lockfile in the target Windows environment.
- [ ] Run the local development server and inspect desktop/mobile breakpoints.

### W1 — Ingredient-to-recipe flow

- [x] Text ingredient entry and parser integration.
- [x] Manual ingredient search.
- [x] Parsed-candidate confirmation/editing flow.
- [x] Recipe matching and result groups.
- [x] Loading, empty, error, and retry states.

### W2 — Recipe experience

- [x] Recipe cards and detail view.
- [x] Ingredients, quantities, preparation steps, and source metadata.
- [x] Step-by-step cooking mode.
- [x] French LTR and Arabic RTL support implemented in the web client.

### W3 — Worker and D1 foundation

- [x] D1-compatible schema and seed migrations.
- [x] Worker API routes for the core API surface.
- [x] Parameterized database queries and input validation.
- [x] Frontend same-origin Worker API path for hosted environments.
- [ ] Maintain automated FastAPI/Worker parity checks; do not assume parity from matching route names alone.

### W4 — Deployment

- [x] Cloudflare Worker/D1 deployment recorded in the build log.
- [x] Deployment URL recorded: https://ntaybo-web.awichichedi9.workers.dev/
- [ ] Re-verify the live deployment after significant Worker, migration, or frontend changes.
- [ ] Document a tested rollback procedure and verify account billing controls.

### W5 — Pilot readiness (active)

- [x] Strict allergen exclusion logic and UI path recorded.
- [ ] Publish and link a user-facing privacy notice.
- [ ] Complete recipe-source attribution and content-rights review.
- [ ] Run accessibility checks, including keyboard navigation and contrast.
- [ ] Test Arabic RTL and French LTR on narrow and wide screens.
- [ ] Test low-connectivity behavior and error recovery.
- [ ] Review supported allergen coverage and test exclusion edge cases.
- [ ] Run a clean frontend install, production build, and complete Python test suite.
- [ ] Conduct small usability sessions and record findings.
- [ ] Complete a $0 cost/billing review before inviting external pilot users.

## Parallel data workstream — DQ1

DQ1 is independent of W5. It must remain in versioned staging and must not modify the live D1 database, approved recipe seed, or historical v1/v2/v3 artifacts.

See [MILESTONE_DQ1_INGREDIENT_RESOLUTION.md](MILESTONE_DQ1_INGREDIENT_RESOLUTION.md). The resolver and validator have been added, but local test execution is still pending according to the build log.

## Release guardrails

- No photo recognition in the pilot.
- No paid API, paid hosting, paid domain, paid AI inference, or billing activation without owner approval.
- No unreviewed recipe content.
- No downloaded/re-hosted YouTube videos.
- Allergy exclusions must be enforced before ranking.
- Estimates must show assumptions and must not imply live price accuracy.
- Keep FastAPI as the reference implementation until Worker behavior is covered by equivalent tests.

