# Ntaybo AI Handoff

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


## 2026-12-11 — Local translation lab checkpoint

This section supersedes the earlier generic next-task recommendation for the immediate translation research workstream. DQ1 archive work remains separate.

### Objective and boundary

Research and benchmark local English-to-French and English-to-Arabic recipe translation. This is an isolated experiment only: no production implementation, app code changes, dependency changes in the repository, Cloudflare D1 writes, deployment, or PR merge.

### Local environment verified

- Workspace: `D:\\NtayboTranslationLab`
- Python environment: `D:\\NtayboTranslationLab\\python-env`
- Python: 3.11.9, 64-bit
- Argos Translate: 1.11.0
- CTranslate2: 4.9.2
- Hardware: Intel Core i7-4510U (2 cores / 4 threads), 7.44 GB RAM; last reported available RAM was approximately 1.46 GB.
- Graphics: Intel HD 4400 and NVIDIA GeForce 820M (1 GB VRAM). Use CPU mode only. The 820M is Compute Capability 2.1, below the current CTranslate2 prebuilt GPU backend requirement (3.5+).
- Python 3.15 is installed separately; do not use it for this lab. Use the isolated Python 3.11 executable above.

### Argos package inventory

The official package index refresh and inspection completed successfully. Exact direct pairs found:

| Direction | Package code | Package version | Argos version |
|---|---|---:|---:|
| English → French | `translate-en_fr` | 1.9 | 1.9.0 |
| English → Arabic | `translate-en_ar` | 1.0 | 1.0 |

Inventory: `D:\\NtayboTranslationLab\\reports\\argos_model_inventory.json`.

At this checkpoint, neither translation model has been downloaded or installed. Only the package index was refreshed and inspected.

### Immediate next task: first local translation benchmark

1. Download and install the two direct Argos packages into the isolated lab environment, not the Ntaybo repository environment.
2. Run a small, fixed benchmark containing complete recipe titles, ingredient lines with quantities/units, preparation instructions, timings, and Tunisian food vocabulary.
3. Translate English → French and English → Arabic separately, one language at a time, on CPU.
4. Record package version, source text, output text, elapsed time, failures, and peak/available memory observations.
5. Review terminology, quantities, units, negation, cooking actions, temperatures, food names, and instruction completeness manually.
6. Preserve original English source fields. Store translations as draft candidates only; do not overwrite or publish recipe content.
7. Compare the results and decide whether Argos is good enough for a larger offline batch experiment.

### Constraints

- Strict $0 spending; no hosted translation APIs, subscriptions, paid services, or billing activation.
- Do not configure CUDA or attempt to use the NVIDIA 820M with CTranslate2.
- Avoid running both language models concurrently. Low available RAM is a known constraint.
- Do not translate the entire 54,843-recipe archive yet.
- Do not change app code, schema, public recipe records, or production D1.
- Translation output is not an allergen or dietary safety review. Never infer allergen-free status from translated text.
- Do not replace original English text or provenance.


### 2026-12-11 — First recipe translation benchmark results

Reports supplied by the owner:
- `D:\\NtayboTranslationLab\\reports\\benchmark_en_fr.json`
- `D:\\NtayboTranslationLab\\reports\\benchmark_en_ar.json`
- Inventory: `D:\\NtayboTranslationLab\\reports\\argos_model_inventory.json`

Test: 18 fixed segments (title, description, eight ingredient entries, seven cooking steps, and temperature), Argos Translate 1.11.0, CPU.

Results:
- English → French: 26.867 seconds total. Initial title segment took 21.999 seconds; remaining 17 segments took approximately 4.868 seconds. Outputs are generally understandable and preserve most quantities, units, timings, and steps. Errors include `caraway` → `carafe` in a cooking step, untranslated `caraway` in an ingredient, and `stovetop` → `poêle`. This is a promising baseline only, not publication-ready.
- English → Arabic: 16.689 seconds total. Initial title segment took 13.039 seconds. Critical semantic errors include chickpeas rendered as chicken, lost ingredient quantities/units, incorrect spice names, lost harissa/tablespoon meaning, and corrupted cooking instructions. Reject this Argos Arabic package for Ntaybo recipe translation.
- Available RAM reported before/after: French 2.025 / 1.877 GB; Arabic 2.075 / 1.882 GB. This is the report's available-memory snapshot, not peak process memory.

### Next translation candidate

Evaluate `ahmadsy/en-ar-distil-opus-mt` for English → Arabic using its prebuilt CTranslate2 INT8 files. The model card reports 76.8M parameters, approximately 84.3 MB artifact size, and FLORES-200 gains over its base model; those are upstream claims, not Ntaybo recipe results. The published latency test used 8 CPU threads, whereas this laptop has 4 logical threads. Repeat the same 18-segment benchmark and manually inspect recipe terminology and quantities before deciding.

Keep Argos French as the baseline while comparing a stronger direct English → French candidate later. No full archive translation is authorized.

## 2026-12-11 — Distilled Arabic benchmark: second candidate rejected

Owner-supplied report: `D:\\NtayboTranslationLab\\reports\\benchmark_en_ar_distilled.json`.

Candidate: `ahmadsy/en-ar-distil-opus-mt`, CTranslate2 4.9.2, INT8, CPU, four threads. Fixed 18-segment recipe sample.

Measured:
- Model load: 0.49 s.
- First call: 0.123 s.
- All 18 segments: 2.944 s.
- Available RAM snapshot: 1.998 GB before / 1.977 GB after. This is not peak process memory.

Decision: REJECT for recipe translation. Critical errors include chickpeas translated as chicken/garbled words; missing quantity information (e.g. tablespoons); coriander translated as an unrelated word; corrupted garlic and harissa ingredient lines; corrupted stir instruction; and tender rendered as thin. The model is fast but semantically unsafe. Do not repair with automatic word substitutions and do not publish or batch its output.

This is the second rejected English → Arabic candidate (after Argos). It does not prove all offline Arabic models fail. It does prove that neither tested candidate meets Ntaybo's current acceptance bar.

### Immediate engineering task for Claude

Do not spend another session only browsing model cards or editing documentation. Implement a real, isolated, testable translation-evaluation tool in the repository:
1. Inspect existing data-factory scripts, test conventions, and JSON recipe formats before designing anything.
2. Add a reusable benchmark/evaluation command that consumes a fixed JSONL/JSON fixture of source segments and candidate translations; it must not require network access or a translation API.
3. Add deterministic checks for preservation of numeric values, units, time/temperature expressions, negation, and source segment coverage/order. These checks are warning/critical signals, not claims of semantic understanding.
4. Produce a machine-readable report and concise terminal summary with per-segment findings, timing fields when supplied, and an explicit PASS/REJECT decision.
5. Add regression tests covering the observed Arabic failures (chickpeas/chicken substitution, missing tablespoons, missing quantities, negation, timing, temperature, missing/reordered segments) and clean control cases.
6. Include the two benchmark reports as external lab evidence only if their contents are copied into a small, appropriately licensed/owned test fixture; otherwise add a minimal synthetic fixture reflecting the failure patterns and document report paths without committing large reports.
7. Keep the tool offline, standard-library-first where practical, CPU-only, free, and independent of production app/runtime.
8. Run the focused tests and the existing relevant test suite; report exact commands and results.

Do not implement a production translation engine, automatically rewrite recipes, add translations to public data, modify app code/schema, install dependencies, or change D1. Do not alter v3 importer or its outputs. Do not stage unrelated files. Do not merge or deploy.

Acceptance: code + tests + reproducible command + generated sample report; all critical fixture cases are rejected and safe controls pass. If repository inspection shows a better existing home or existing harness, extend it rather than duplicating it. If any ambiguity blocks safe implementation, stop and ask one precise question.

