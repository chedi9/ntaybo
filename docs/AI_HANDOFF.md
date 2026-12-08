# Ntaybo — AI Coding Handoff

Read this file and the linked project documents before editing the repository. Treat the checked-in code as the source of truth for implementation and the SDD/decision register as the source of truth for approved product constraints.

## Mission

Ntaybo is a Tunisia-first cooking assistant. It helps people turn ingredients they already have into useful meal ideas and trustworthy cooking instructions. The product supports French LTR and Arabic RTL and should remain useful without mandatory registration.

## Non-negotiable constraints

1. Keep spending at $0. Do not enable billing, attach payment methods, or introduce paid services without explicit owner approval.
2. The web app is the current delivery priority. Android is planned but not implemented.
3. Do not add ingredient photo recognition to the pilot.
4. Serve reviewed/approved recipe records only. Do not generate or invent recipe instructions.
5. Ingredient parsing must produce candidates the user can confirm or correct.
6. Apply allergen exclusions before recipe ranking.
7. Preserve recipe provenance, licensing information, and creator attribution. Use permitted YouTube links/embeds only.
8. Never overwrite historical data-factory outputs or production data during archive experiments.
9. Before editing, inspect the target files and current branch diff. Avoid destructive rewrites.

## Repository map

- `apps/web/` — React + TypeScript + Vite web application and Cloudflare configuration.
- `apps/web/src/main.tsx` — main web UI.
- `apps/web/src/styles.css` — web styling.
- `apps/web/src/lib/api.ts` — typed frontend API client.
- `apps/web/worker/index.ts` — Cloudflare Worker API.
- `apps/web/migrations/` — D1 schema and seed migrations.
- `services/api/` — FastAPI local reference API.
- `kitchen-data-factory/data/` — ingredient catalogues and approved sample recipes.
- `kitchen-data-factory/scripts/` — import, resolution, validation, and seed-generation scripts.
- `kitchen-data-factory/tests/` — data-factory regression tests and fixtures.
- `tests/` — API/application tests.
- `docs/SDD.md` — product and software requirements.
- `docs/roadmap.md` — current project roadmap.
- `docs/ROADMAP_WEB_CLOUDFLARE.md` — web delivery and pilot-readiness roadmap.
- `docs/MILESTONE_DQ1_INGREDIENT_RESOLUTION.md` — active archive data-quality milestone.
- `docs/BUILD_LOG.md` — dated implementation and verification history.

## Current implementation baseline

The repository contains a React/Vite web client, a Worker/D1 deployment path, and a FastAPI reference API. The web flow includes ingredient input, manual ingredient search, candidate confirmation, recipe matching, recipe details, and cooking mode, with Arabic/French UI support. Verify behavior in code and tests before relying on any claim.

The deployed web URL recorded in the project is:

https://ntaybo-web.awichichedi9.workers.dev/

The Android directory is a placeholder only. Do not describe it as a working Expo app.

## Active workstreams

### W5 — Web pilot readiness

Prioritize accessibility, privacy notice, source attribution/rights review, responsive RTL/LTR QA, low-connectivity behavior, clean dependency installation, and repeatable test/build verification. Do not add optional features until the core journey is reliable.

### DQ1 — Ingredient resolution

The DQ1.1 fixture set and DQ1.2 standalone collision-safe resolver/validator are committed. Their local execution is still marked pending in the build log. First run the exact verification commands recorded there. The expanded catalogue has known cross-ID alias collisions; do not use it as the v3 importer's automatic default. Do not modify the importer default or re-run a full archive import until the regression baseline, catalogue schema, and collision policy are validated.

## Before coding

From the repository root:

```powershell
git status --short
git branch --show-current
git diff
```

Inspect the relevant implementation and tests. Work on a dedicated feature branch. Keep changes scoped and avoid mixing web UI, Worker, and archive-importer changes without a clear reason.

## Verification

Run the checks relevant to the changed area:

```powershell
python -m unittest discover -s tests -v
python -m unittest discover -s kitchen-data-factory/tests -v
python kitchen-data-factory/scripts/validate_recipes.py
```

For the web app:

```powershell
cd apps/web
npm ci
npm run build
```

If `npm ci` fails, capture the complete error and repair the dependency issue before claiming the build passes. Do not commit generated `dist/` or `node_modules/` directories.

## Documentation protocol

After implementation, append a dated entry to `docs/BUILD_LOG.md` with files changed, behavior changed, exact commands run, pass/fail results, and remaining risks. Update the relevant roadmap checkboxes only when there is evidence that the acceptance condition passed. Never mark a task complete because code was merely written.

