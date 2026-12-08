# Ntaybo AI Handoff

Use this document as the authoritative starting context for any AI assistant continuing work on Ntaybo. Read this file and `docs/ROADMAP_WEB_CLOUDFLARE.md` before changing code.

**Last updated:** 2026-12-08
**Active implementation branch:** `milestone/w5-attribution-privacy`
**Draft PR:** [#1 ظ¤ W5 attribution and privacy](https://github.com/chedi9/ntaybo/pull/1)
**PR status:** open draft; not merged and not deployed.

## Mission

Ntaybo is a Tunisia-first cooking assistant that helps people turn available ingredients into practical, trustworthy meals. The pilot supports French and Arabic, including RTL Arabic, and uses a guest-first experience.

## Non-negotiable rules

1. Maintain the strict **$0 spending rule**. No paid API, subscription, hosting, domain, purchase, payment card, or billing activation without explicit owner approval.
2. Web is the pilot platform; Android follows later and should reuse the same API and business rules.
3. Ingredient photo recognition is explicitly deferred until after the pilot.
4. Recipe instructions must come from reviewed recipe records, not generated guesses.
5. Ingredient parsing must remain confirmable and editable before matching.
6. Allergy exclusions must be applied strictly before ranking. Never treat allergies as soft preferences.
7. Missing allergen metadata or no keyword match does not prove allergen absence. Do not claim an item is allergen-free without evidence.
8. Preserve creator attribution. Use permitted YouTube links/embeds only; never download or rehost videos.
9. Do not change live D1 data, run remote migrations, deploy, or merge a PR without explicit owner approval and a reviewed plan.
10. Inspect `git status` and diffs before editing. Never delete, overwrite, or stage unrelated user work.

## Repository map

- `apps/web/` ظ¤ React + TypeScript + Vite frontend and Cloudflare configuration.
- `apps/web/src/main.tsx` ظ¤ main frontend experience.
- `apps/web/src/lib/api.ts` ظ¤ typed frontend API client.
- `apps/web/src/vite-env.d.ts` ظ¤ Vite client type declarations.
- `apps/web/worker/index.ts` ظ¤ Cloudflare Worker API.
- `apps/web/migrations/` ظ¤ D1 schema and seed migrations.
- `services/api/` ظ¤ FastAPI reference API.
- `services/api/app/main.py` ظ¤ FastAPI routes and request models.
- `services/api/app/parser.py` ظ¤ Arabic/French/Tunisian ingredient parsing.
- `services/api/app/matcher.py` ظ¤ recipe matching and ranking.
- `services/api/app/data_store.py` ظ¤ JSON data loader.
- `kitchen-data-factory/data/` ظ¤ ingredient dictionary and approved recipe records.
- `kitchen-data-factory/scripts/` ظ¤ validation, seed generation, data collection/import tooling.
- `tests/test_api_vertical_slice.py` ظ¤ FastAPI API tests.
- `docs/SDD.md` ظ¤ product/software design source document (some sections describe the original proposal; verify against the active web roadmap).
- `docs/ROADMAP_WEB_CLOUDFLARE.md` ظ¤ active delivery roadmap.
- `docs/BUILD_LOG.md` ظ¤ chronological implementation and verification record.
- `docs/PRIVACY.md` ظ¤ current privacy baseline; not yet a complete published privacy notice.
- `docs/COST_POLICY.md` ظ¤ $0 spending policy.

## Current technical state

### Frontend

- React + TypeScript + Vite under `apps/web/`.
- French LTR and Arabic RTL UI.
- Ingredient free-text parsing and manual ingredient selection.
- Candidate confirmation/editing before matching.
- Recipe results, recipe details, and step-by-step cooking mode.
- Strict allergen exclusion controls.
- W5 attribution UI conditionally renders recipe source and video links. Links are HTTPS-only and opened with `noopener noreferrer`; keyboard focus styling and French/Arabic labels are included.
- The frontend is deployed at [https://ntaybo-web.awichichedi9.workers.dev/](https://ntaybo-web.awichichedi9.workers.dev/), but W5 branch changes are not deployed.

### Backend and data

- FastAPI remains the local reference API.
- Cloudflare Worker API and D1 are the deployment architecture.
- D1 database name: `ntaybo-db`.
- Previously applied remote migrations: `0001_initial_schema.sql`, `0002_seed_approved_data.sql`.
- The approved seed currently contains five recipes. The audit found no `source_url` values and no seeded `recipe_videos` rows.
- Do not infer that source/video UI is fully verified just because the components compile.

### Allergen safety parallel work

The separate `milestone/allergen-safety-review` branch contains a 204-ingredient review ledger and automated multilingual pre-screen reports. All 204 ledger entries remain `pending_review`. The pre-screen produced 51 identity/alias candidates, 26 supplier/label checks, and 127 no-direct-match results. These are triage signals, not confirmed classifications. Do not merge this work as a completed safety review or make allergen-free claims until evidence-based review and release criteria are complete.

## Latest verified checks (2026-12-08)

Run commands from the correct directories. The user works on Windows CMD.

| Check | Result |
|---|---|
| Frontend TypeScript, `npx tsc --noEmit` in `apps/web` | Passed, no errors |
| Frontend Vite production build, `npm run build` in `apps/web` | Passed; 16 modules transformed; 415 ms in reported run |
| FastAPI tests, `.venv\Scripts\python.exe -m pytest tests -v` from repository root | **7 passed, 0 failed**, 3.14 seconds |
| Starlette/httpx warning | One deprecation warning; test suite still passed |
| Worker-specific TypeScript check | Pending for current W5 branch |
| Manual Swagger/API test | Not yet reported as completed |
| W5 browser/RTL/LTR/accessibility verification | Pending |
| Live W5 deployment | Not deployed |

Important test discovery detail: running unrestricted `pytest -v` from the repository root also collects `kitchen-data-factory/scripts/test_ntaybo_importer_repairs.py`, which imports the data harvester and fails collection if its separate `requests` dependency is absent. For the FastAPI suite, use the explicit scope `pytest tests -v`. Do not install unrelated data-factory dependencies merely to collect the API tests.

## Windows CMD quick start

From repository root:

```cmd
.venv\Scripts\python.exe -m pip install -r services\api\requirements.txt
.venv\Scripts\python.exe -m pytest tests -v
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir services\api --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for interactive API testing.

In a second CMD terminal:

```cmd
cd /d "C:\Users\awich\OneDrive\Bureau\my kitchen\ntyabo\apps\web"
npm run dev
```

For frontend validation in `apps/web`:

```cmd
npx tsc --noEmit
npm run build
```

Do not run `npm run deploy` or `npx wrangler deploy` as part of routine validation.

## Active W5 work

Branch: `milestone/w5-attribution-privacy`
PR: [https://github.com/chedi9/ntaybo/pull/1](https://github.com/chedi9/ntaybo/pull/1)

Implementation already on this branch:
1. Worker recipe-detail SQL selects the existing D1 `source_url`.
2. Frontend recipe detail type includes `source_url`.
3. Recipe source and video links render conditionally and accept HTTPS URLs only.
4. External links use safe new-tab attributes.
5. French/Arabic labels and focus-visible styling were added.
6. Roadmap and build log record the feature and known data gap.

### W5 remaining tasks ظ¤ do these in order

1. Inspect current branch state and run the Worker-specific TypeScript check using the actual repository config/script. Do not assume frontend `tsc` validates Worker code.
2. Start FastAPI locally and manually test `/api/v1/ingredients/parse-text` and `/api/v1/recipes/match` in Swagger. Record actual responses.
3. Verify W5 recipe detail behavior in a browser. Test source and video links with safe HTTPS data, link keyboard focus, French LTR, Arabic RTL, and narrow viewport layout.
4. Review recipe provenance and permissions, then add real source/video metadata only where properly reviewed. Do not invent URLs, authors, or permissions. Current seed data has no attribution URLs/video rows, so link display cannot yet be proven using seeded recipes.
5. Confirm the privacy contact channel and verify accurate Cloudflare data/log-retention details. Only then draft and publish the user-facing privacy notice/link. `docs/PRIVACY.md` is a baseline, not a finished public notice.
6. Complete accessibility and low-connectivity checks.
7. Reconcile allergen review evidence and release gates separately. Keep all pending entries pending until reviewed against suitable evidence.
8. Update the PR description and request review only after validation. Do not merge or deploy without explicit owner authorization.

Favorites and shopping lists are optional and must not delay the core pilot-readiness checks.

## Handoff protocol

Before editing, in Windows CMD:

```cmd
git status --short --branch
git branch --show-current
git diff --stat
git diff
```

Confirm the branch is `milestone/w5-attribution-privacy` before W5 work. Preserve all unrelated untracked files, especially files under `kitchen-data-factory/reviews/` and `kitchen-data-factory/scripts/`. Never use `git add .` or `git add -A` in this working tree without inspecting every staged path.

After editing, run the narrow relevant tests, then:

```cmd
git status --short
git diff --check
git diff -- <specific-files>
```

Stage only named intended files, commit with a focused message, and push the current feature branch. Do not force-push, rebase destructively, merge, or deploy without authorization.

After every implementation session, append a dated entry to `docs/BUILD_LOG.md` and synchronize `docs/ROADMAP_WEB_CLOUDFLARE.md` and this handoff when milestone status or next steps change.

## Cloudflare migration note

The production shape is React/Vite static assets served by Workers, Worker API routes, and D1. D1 uses SQLite semantics. Keep FastAPI as the reference implementation until Worker behavior has equivalent automated coverage. Never copy PostgreSQL-specific assumptions into D1 migrations without review.
## DQ1 — Ingredient resolution workstream

### Project objective

Improve structured ingredient resolution for the recipe archive, targeting 90% validated structured coverage. This is a target, not an achieved result. Prioritize precision and safe classification over maximizing automatic match rates.

### Baseline archive findings

- 54,843 recipes parsed.
- 0 parse errors.
- 387,178 ingredient rows.
- 229,535 mapped (59.28%).
- 157,643 unmatched (40.72%).
- Existing v3 reports are staging/diagnostic outputs. Preserve them unchanged.

### DQ1.1 — Baseline fixtures

Files:
- `kitchen-data-factory/tests/fixtures/archive_ingredient_resolution_cases.json`
- `tests/test_archive_ingredient_resolution.py`

The fixture set contains 13 representative source phrases and records current parser behavior alongside intended future semantic classifications.

Verified locally by the project owner:
- Dedicated DQ1.1 tests: **4 passed**.
- Full unittest suite: **11 passed**.

These results verify the tests that were run. They do not verify the separate DQ1.2 resolver implementation.

### Catalogue audit — corrected Unicode-aware findings

The expanded catalogue audit found:
- 204 ingredient records.
- 204 unique IDs.
- 921 distinct normalized aliases.
- 6 cross-ingredient alias collisions.
- No missing IDs or duplicate IDs in the audited snapshot.

The earlier ASCII-only audit reported 650 aliases and 4 collisions. Those figures are historical and are superseded by the Unicode-aware audit.

Collisions requiring explicit disambiguation:
- `piment`: `green_pepper` / `chili`
- `huile`: `olive_oil` / `oil`
- `زيت`: `olive_oil` / `oil`
- `citron`: `citron` / `lemon`
- `قصبر`: `coriander` / `cilantro`
- `prune`: `prune` / `plum`

Do not automatically resolve a colliding alias by choosing the first catalogue entry.

### DQ1.2 — Collision-safe resolver

Implementation files committed on GitHub `main`:
- `kitchen-data-factory/scripts/ingredient_resolution.py`
- `kitchen-data-factory/scripts/validate_ingredient_catalogue.py`
- `tests/test_collision_safe_ingredient_resolver.py`

Implemented behavior:
- Unicode-aware normalization using NFKD and casefolding.
- Preservation of Unicode letters, including Arabic.
- Detection of missing IDs, duplicate IDs, missing canonical names, and invalid alias structures.
- Detection and quarantine of aliases shared by different ingredient IDs.
- Structural catalogue errors block resolution.
- Unambiguous aliases remain resolvable when only unrelated alias collisions exist.
- JSON loader support for lists and wrapper keys: `ingredients`, `items`, and `data`.

### DQ1.2 local verification status

At the last local inspection:
- The resolver and validator files were absent from the local checkout.
- The resolver test command reported 0 tests run because its test file was absent locally.
- The validator could not run because its script was absent locally.
- These are pending checks, not passing results.

After completing the current Git merge, verify that all three implementation files exist locally before running their tests and validator.

### DQ1 next actions

1. Finish the current Git merge while preserving W5 work and all untracked review data.
2. Verify the resolver, validator, and resolver test files exist locally.
3. Run the dedicated collision-safe resolver tests.
4. Run the catalogue validator against the expanded catalogue.
5. Confirm the six Unicode-aware collisions are reported and quarantined.
6. Continue mapping-rule development using read-only simulations against existing unmatched-ingredient reports.
7. Reprocess only into a new staging directory after validation.

### DQ1 data and safety rules

- Do not switch the v3 importer default catalogue until schema compatibility and collision handling are validated.
- Do not blindly map generic or ambiguous terms such as `fat`, `spices`, `fish`, `meat`, `vegetables`, or `sauce`.
- Preserve compounds, alternatives, preparation, and purpose as structured information rather than flattening them into incorrect mandatory ingredients.
- Do not auto-merge duplicate candidates.
- Do not modify v3 outputs, approved recipe data, or live databases during diagnostic work.
- Treat safety flags as review triggers, not proof that a recipe is unsafe.
