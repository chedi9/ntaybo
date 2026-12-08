# Ntaybo Web + Cloudflare Roadmap

## Product target

Create a mobile-first, Tunisia-first cooking web app where a guest can enter ingredients in French or Arabic, confirm the interpreted ingredients, receive trustworthy recipe matches, and open clear cooking instructions. The web app is the pilot product and shared foundation for Android later.

## Current baseline

- Backend reference: FastAPI in `services/api/`.
- Data: JSON-backed ingredient and approved recipe files in `kitchen-data-factory/data/`.
- Automated API tests: `tests/test_api_vertical_slice.py`.
- Frontend: React + TypeScript + Vite in `apps/web/`.
- Cloudflare Worker API: `apps/web/worker/index.ts`.
- Deployment configuration: `apps/web/wrangler.jsonc`.
- Production architecture: Workers Static Assets + Worker API + D1.
- Database: Cloudflare D1 (`ntaybo-db`); do not run migrations or modify live data without explicit approval and a reviewed backup/rollback plan.
- Active W5 implementation branch: `milestone/w5-attribution-privacy`.
- Draft pull request: [PR #1 - W5 attribution and privacy](https://github.com/chedi9/ntaybo/pull/1).

## Milestones

### W0 - Local web foundation

- [x] Frontend production build succeeds from `apps/web/`.
- [x] React and Vite TypeScript declarations are installed/configured.
- [x] Local API URL configuration avoids hardcoding deployment secrets.
- [ ] Verify the local frontend in a browser at desktop and mobile widths.
- [ ] Confirm a clean local installation and lockfile state.

Exit condition: the frontend builds and runs locally.

### W1 - Ingredient-to-search vertical slice

- [x] Typed frontend API client for text parsing and recipe matching.
- [x] Manual ingredient catalogue search and free-text ingredient entry.
- [x] Parser candidates can be confirmed/edited before matching.
- [x] Confirmed ingredient IDs can be submitted to `/api/v1/recipes/match`.
- [x] Recipe result groups, loading, empty, error, and retry states.

Exit condition: a user can go from ingredient input to recipe matches.

### W2 - Recipe experience

- [x] Recipe cards and recipe detail view.
- [x] Ingredients, quantities, steps, cooking mode, and video metadata handling.
- [x] French LTR and Arabic RTL interface support implemented.
- [ ] Complete a fresh browser-based RTL/LTR regression check.

Exit condition: a user can select a recipe and follow its instructions.

### W3 - Cloudflare Worker API foundation

- [x] D1-compatible schema and approved-data seed migration.
- [x] Worker API routes, parameterized D1 queries, validation, and CORS.
- [x] Frontend same-origin Worker API configuration.
- [ ] Re-run Worker-specific TypeScript validation on the current W5 branch.
- [ ] Verify Worker API parity against FastAPI for the core endpoints.

Exit condition: the deployed web app and Worker can serve the core API reliably.

### W4 - Cloudflare deployment

- [x] Wrangler authentication and D1 database setup were completed previously.
- [x] Remote migrations `0001_initial_schema.sql` and `0002_seed_approved_data.sql` were applied previously.
- [x] App deployed to [ntaybo-web.awichichedi9.workers.dev](https://ntaybo-web.awichichedi9.workers.dev/).
- [ ] Re-test the deployed app after W5 changes are reviewed and merged.

Exit condition: the public app and API work correctly without exceeding the $0 rule.

### W5 - Pilot readiness

- [x] Strict allergen filtering is implemented in the matching flow and covered by FastAPI tests.
- [x] Worker recipe-detail query exposes the existing D1 `source_url` field on the W5 branch.
- [x] Frontend conditionally displays recipe source and video links; only HTTPS links are accepted and external links use safe new-tab attributes.
- [x] French/Arabic labels and visible keyboard-focus styling added for attribution links.
- [x] Frontend TypeScript validation passed locally: `npx tsc --noEmit`.
- [x] Frontend production build passed locally.
- [x] FastAPI test suite passed locally: 7 passed.
- [ ] Worker-specific TypeScript validation.
- [ ] Browser verification of source/video links and recipe detail behavior.
- [ ] Add reviewed source metadata to approved recipes. The current five approved seed recipes have no `source_url` values and the seed has no video rows, so link UI has no seeded content to display yet.
- [ ] Publish a privacy notice and link after confirming a privacy contact channel and verifying Cloudflare data/log-retention wording.
- [ ] Complete accessibility, low-connectivity, Arabic RTL, and French LTR checks.
- [ ] Record pilot feedback and failed ingredient aliases.
- [ ] Review the allergen-safety milestone evidence before any pilot-readiness claim.

**Current PR state:** PR #1 is a draft and is not merged or deployed. Keep the W5 work isolated until all checks and data/privacy requirements are satisfied.

Exit condition: the core journey has no known critical defects, source content is properly attributed, allergen claims are evidence-based, privacy disclosures are accurate, and the project remains within the zero-spending rule.

## Parallel allergen-safety release gate

The separate `milestone/allergen-safety-review` work is not a completed safety certification.

- 204 ingredients remain `pending_review`.
- Automated multilingual pre-screen v2 found 51 identity/alias match candidates, 26 supplier/label checks, and 127 with no direct term match.
- Automated candidates are review leads only; they are not confirmed allergen assignments.
- No direct match does not prove allergen absence.
- Do not mark ingredients or recipes allergen-free without suitable evidence.
- Do not merge or describe the review as complete until the ledger has been reviewed against source/label evidence and the release criteria are met.

## Parallel data-factory workstream - DQ1

DQ1 covers archive ingredient resolution and data-quality improvements. It is separate from W5 and must not silently change the deployed pilot or approved recipe dataset.

See [MILESTONE_DQ1_INGREDIENT_RESOLUTION.md](MILESTONE_DQ1_INGREDIENT_RESOLUTION.md).

### DQ1.1 - Baseline and regression fixtures

- [x] Establish representative archive ingredient-resolution fixtures.
- [x] Add regression tests for baseline parsing and mapping behavior.
- [x] Verify the DQ1.1 test file: 4 tests passed.
- [x] Run the complete locally available test suite: 11 tests passed.

### DQ1.2 - Collision-safe ingredient resolver

- [x] Implement Unicode-aware normalization and exact alias resolution on GitHub `main`.
- [x] Detect structural catalogue problems and cross-ID alias collisions.
- [x] Quarantine colliding aliases from safe exact lookup.
- [x] Add resolver regression tests on GitHub `main`.
- [x] Perform a Unicode-aware catalogue audit: 204 records, 204 unique IDs, 921 distinct normalized aliases, and 6 cross-ID collisions.
- [ ] Bring the resolver implementation and tests into the active local branch.
- [ ] Run the resolver-specific tests locally and validate the catalogue against the current local data.

The six observed collisions are `piment`, `huile`, `زيت`, `citron`, `قصبر`, and `prune`. They must be reviewed rather than silently assigned to one ingredient. The earlier ASCII-only audit reporting 650 aliases and 4 collisions is historical and superseded by the Unicode-aware audit.

### Remaining DQ1 stages

- [ ] DQ1.3: compound, alternative, purpose, preparation, and quantity parsing.
- [ ] DQ1.4: conservative fuzzy/context candidate generation and human review.
- [ ] DQ1.5: versioned staging re-import and comparative reports.
- [ ] DQ1.6: precision review and owner acceptance.

DQ1 must remain staging-only. It does not authorize changes to D1, the approved recipe seed, or deployed Worker data. Do not inflate mapping coverage by assigning ambiguous ingredient names without evidence.

## Cloudflare architecture

```text
Browser
  -> React/Vite static assets served by Cloudflare Workers
  -> Worker API routes
  -> D1 SQLite database
  -> optional R2 only for project-owned media later
```

FastAPI remains the local reference implementation and testable safety net. Do not delete it until Worker endpoints have equivalent tests and behavior.

## Scope and safety guardrails

- No ingredient photo recognition in the pilot.
- No paid APIs, subscriptions, hosting, domains, purchases, or automatic billing activation.
- No unreviewed recipe content or invented source attribution.
- No downloaded/rehosted YouTube videos; use permitted links/embeds only.
- Allergy exclusions are strict exclusions, never soft ranking preferences.
- An empty allergen field or absent keyword match does not establish allergen absence.
- Do not make medical, regulatory, or allergen-free certification claims.
- Cost estimates must state assumptions and data limitations.
- Do not run remote D1 migrations, change live data, deploy, merge, or enable billing without explicit authorization and a reviewed plan.
