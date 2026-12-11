# Decision Register (DECISIONS.md)

## Recorded Decisions

| ID | Date | Decision | Rationale | Status |
| :--- | :--- | :--- | :--- | :--- |
| D-001 | 2026-12-05 | Strict $0 spending rule across all phases | Core project constraint (`SDD.md` §18) | Active |
| D-002 | 2026-12-05 | Defer ingredient photo recognition to post-pilot (R7) | Validate manual + text ingredient matching first | Active |
| D-003 | 2026-12-05 | Use FastAPI + Python for backend API and data factory | Shared language for API, validation scripts, and parsing | Active |
| D-004 | 2026-12-05 | Use canonical ingredient IDs (`ing_*`) across manual & text input | Ensures future photo recognition plugs into the same matcher | Active |
| D-005 | 2026-12-05 | Start vertical slice with local JSON-backed store + PostgreSQL migration SQL | Allows immediate local testing on Windows without blocking on DB setup | Active |
| D-006 | 2026-12-05 | Enforce strict allergy exclusion before recipe ranking | Safety requirement (`SDD.md` §9 & §15.1) | Active |

## Open Decisions (from SDD §21)

- [x] Product name: Ntaybo. Visual identity remains tracked separately.
- [ ] Whether account creation is needed for any pilot feature (guest-first by default).
- [ ] Exact recipe catalogue size for the pilot (planning target: ~150).
- [ ] Recipe sourcing and content licensing strategy.
- [ ] Whether meal planner is in the pilot or first post-pilot update.
- [ ] Pilot distribution method (no-cost Android APK distribution vs. Play Store).


## DQ1 — Ingredient resolution decisions (2026-12-08)

| ID | Date | Decision | Rationale | Status |
| :--- | :--- | :--- | :--- | :--- |
| D-007 | 2026-12-08 | Run archive importer improvements in versioned staging only; preserve v1/v2/v3 outputs | Prevent experimental mappings from changing existing data or production | Active |
| D-008 | 2026-12-08 | Preserve compounds, alternatives, purpose phrases, and generic terms as distinct semantic structures | A string match must not change recipe meaning | Active |
| D-009 | 2026-12-08 | Report validated mapping coverage separately from pending review and unresolved coverage | Prevent inflated coverage from low-confidence guesses | Active |
| D-010 | 2026-12-08 | Do not switch the importer default to the expanded catalogue solely because it is larger | The exact-normalized audit found zero hits among the current unmatched rows; schema compatibility, alias collisions, and measured benefit must be addressed first | Active |
| D-011 | 2026-12-08 | Treat 90% validated structured coverage as a target, not a mandate to force mappings | Accuracy and traceability take priority over headline coverage | Active |
| D-012 | 2026-12-08 | Ingredient catalogue lookup must detect cross-ingredient alias collisions rather than silently choosing the first record | Prevent incorrect canonical IDs from order-dependent alias resolution | Active |

 
## D-008 — Separate archive staging from public recipes

**Date:** 2026-12-11  
**Status:** Proposed architecture; no production migration/import performed.

The full Open Recipe Archive v3 run processed 54,843 recipes and 391,269 ingredient rows, mapping 274,533 (70.16%) and leaving 116,736 unmatched. The archive is English-first; the current public recipes schema requires Arabic and French title, description, and step fields.

Proposed approach:
- Keep the existing approved public recipe model unchanged.
- Preserve archive content in a separate staging model with source language/text, provenance/rights status, raw ingredient strings, nullable canonical ingredient IDs, mapping method/confidence, review status, and publication status.
- Default every archive record to unpublished/pending review.
- Publish only through a separate approval path after rights, quality, ingredient, allergen, and localization checks.
- Use resumable/idempotent batches if a remote D1 import is later approved.

Cloudflare Free limits recorded 2026-12-11: 500 MB per D1 database, 5 GB account-wide storage, 100,000 rows written/day, and 5 million rows read/day. Storage fit is unmeasured; an approximately 80 MB ZIP does not establish final D1 size. No paid upgrade is permitted under the $0 rule without explicit owner approval.

**Open owner decision:** Confirm whether all 54,843 records should be retained in unpublished archive staging even when English-only, unmatched, or awaiting review, or whether to stage only a curated subset. The mapping result does not decide this question.

 
**Authoritative full-run report:** C:\Users\awich\ntaybo_reports\open_recipe_archive_v3\archive_import_summary_v3.json. Companion files in the same directory: archive_recipes_staging_v3.csv, archive_unmatched_ingredients_v3.csv, and archive_collection_coverage_v3.csv. The headline report records the measured 70.16% mapping result.


## D-013 — Local offline translation research (2026-12-11)

**Decision:** Use Argos Translate with CTranslate2 as the first local/offline translation candidate for an isolated English → French and English → Arabic benchmark. Use CPU execution only on the current Windows test machine.

**Rationale:** The isolated Python 3.11.9 environment has Argos Translate 1.11.0 and CTranslate2 4.9.2 installed. The official Argos package index exposes direct packages `translate-en_fr` 1.9 (Argos 1.9.0) and `translate-en_ar` 1.0. The NVIDIA GeForce 820M is Compute Capability 2.1, below the current CTranslate2 prebuilt GPU backend requirement, so GPU setup is not a viable use of time on this machine.

**Scope/status:** Research and benchmarking only. Package index metadata has been inspected, but model files have not yet been downloaded or installed. No production implementation is approved by this decision.

**Execution rules:**
- Keep the lab isolated at `D:\\NtayboTranslationLab`; use its Python 3.11 virtual environment.
- Test French and Arabic sequentially, not concurrently, because available RAM is limited.
- Preserve source English and provenance; translations remain draft candidates pending review.
- Do not translate the complete archive until a representative benchmark is reviewed.
- No paid APIs, subscriptions, hosted services, billing activation, app changes, D1 writes, or deployment.
- Translation is not ingredient identity validation, allergen review, or dietary safety verification.


## D-014 — First Argos recipe benchmark outcome (2026-12-11)

**French:** Retain Argos `translate-en_fr` 1.9 as a research baseline only. On the 18-segment sample, most quantities and cooking steps remained understandable, but culinary terminology errors (including caraway/carafe and stovetop/poêle) prevent automatic publication.

**Arabic:** Reject Argos `translate-en_ar` 1.0 for recipe translation. The 18-segment sample contains critical meaning errors, including chickpeas translated as chicken, missing quantities/units, corrupted spice and harissa terminology, and incorrect cooking instructions.

**Next candidate:** Benchmark `ahmadsy/en-ar-distil-opus-mt`, using the prebuilt CTranslate2 INT8 artifact, against the same fixed sample. Upstream model-card figures (84.3 MB and FLORES-200 metrics) are reference claims only; Ntaybo must measure its own CPU runtime and recipe quality.

**Boundary:** These decisions apply only to the research benchmark. No production translation or automatic publication is approved.

## D-TRANSLATION-002 — Reject distilled OPUS Arabic candidate (2026-12-11)

**Status:** Accepted decision.

**Context:** `ahmadsy/en-ar-distil-opus-mt` was evaluated with CTranslate2 4.9.2 INT8 on CPU (4 threads) using the same 18-segment recipe benchmark as the Argos baseline. Runtime was 2.944 seconds for all segments, but output included critical semantic errors: chickpeas translated as chicken or malformed terms, lost quantities/units, incorrect coriander, corrupted ingredient descriptions, and incorrect cooking actions/texture.

**Decision:** Reject this candidate for Ntaybo recipe translation. Keep the report as research evidence. Do not publish, batch-process, or repair outputs through blind term substitutions.

**Implications:** Both Arabic candidates tested so far (Argos and distilled OPUS) are rejected. This does not establish that every offline model is unsuitable. Any future candidate must pass the same fixed benchmark plus human review before expansion. A single critical ingredient identity, quantity/unit, negation, timing, temperature, or cooking-action error is a rejection.

**Next engineering action:** Build an offline translation-evaluation harness with deterministic structural checks and regression tests. It is a research/data-quality tool only, not a production translation feature. No app/schema/D1/deployment changes are authorized.

