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
- [x] Initial catalogue scope: Tunisian cuisine only; grow toward ~1,000 distinct recipes incrementally. A smaller reviewed set may launch first.
- [ ] Final content sourcing policy for sourced/creator recipes versus clearly labeled original editorial recipes.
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


## Product scope reset — 2026-12-14

| ID | Date | Decision | Rationale | Status |
| :--- | :--- | :--- | :--- | :--- |
| D-013 | 2026-12-14 | Launch Tunisian cuisine first; grow toward approximately 1,000 distinct recipes in separate reviewed batches. A smaller useful catalogue may launch earlier. | Avoid making a massive database the launch blocker; focus on a polished menu and trustworthy core experience. | Active |
| D-014 | 2026-12-14 | Defer international cuisines, the large historical archive, archive-wide translation/import, and additional database domains. Preserve existing work without making it part of the MVP critical path. | Reduce scope and avoid repeating costly, unfinished bulk-data workflows. | Active |
| D-015 | 2026-12-14 | Treat AI-generated recipe records as drafts until validated, deduplicated, and editorially reviewed. | Prevent fabricated provenance, duplicate entries, implausible quantities, and unsafe or misleading content. | Active |
| D-016 | 2026-12-14 | Prioritize the bilingual Arabic/French menu, recipe discovery, categories, details, and favorites; add planner/shopping/budget features progressively. | Deliver a useful product before expanding feature and schema complexity. | Active |

The current product scope in D-013–D-016 supersedes earlier catalogue-size and international-launch suggestions. The $0 rule and all production-change approval boundaries remain unchanged.

| D-017 | 2026-12-14 | Use a mixed visual language: real food photography for dishes/ingredients and a small reusable illustration set for cooking actions; start with recipe discovery cards and detail pages. | Improve recipe recognition and comprehension without making images a substitute for text. | Active |
| D-018 | 2026-12-14 | Reuse existing recipe and step image-reference fields before considering schema changes; pilot with five approved Tunisian recipes. | The existing D1 schema already has image reference/source/license fields; avoid unnecessary migrations and keep the $0 architecture. | Active |
| D-019 | 2026-12-14 | Keep all recipe visuals rights-traceable, optimized, localized with useful alt text, and optional to recipe usability. | Protect content rights, performance, accessibility, and graceful behavior when media is unavailable. | Active |



| D-020 | 2026-12-14 | Use real dish photographs sourced online for current and future recipes, limited to individually verified openly licensed/public-domain files; keep optimized local copies and full per-file attribution. | Meets the owner's preference while preserving copyright compliance, traceability, performance, and the $0 constraint. | Active |
---

## Decision — Human-approved recipe image sourcing dashboard (2026-12-14)

**Status:** Product direction approved; technical choices remain open pending Step 1 audit.

The owner wants an admin dashboard that can search for recipe images after recipes have been uploaded to D1. Every candidate must be individually accepted by the owner. Rejection must lead to another candidate for the same recipe, until one is accepted or candidates are exhausted.

### Requirements
- Human approval is mandatory for every image. No automatic publication, attachment, or silent replacement.
- Candidate preview must show exact file/source page, author/credit, license name and URL, and enough context to judge whether the image depicts the recipe.
- Reject records the candidate and advances to another candidate; accept applies only to the exact reviewed file.
- Jobs and review decisions must be resumable and auditable.
- Only verified public-domain/CC0, CC BY, or CC BY-SA images suitable for local optimization and intended use; reject NC, ND, unknown, or unsupported rights.
- Store optimized local image assets and complete attribution; do not hotlink or use AI-generated food imagery.
- Missing images never block recipe availability.

### Technical guardrails
- Keep the existing React/Vite + Cloudflare Worker + D1 architecture.
- Reuse `recipes.image_reference`, `image_source`, and `image_license` unless a concrete gap is established.
- Do not put binary image data in D1. Compare current static asset delivery with a no-cost object-storage option before scaling.
- Admin authentication is mandatory. The current Sign in button is decorative, not an authentication system. Cloudflare Access or another approach is not selected until account compatibility, free-tier terms, and billing requirements are verified.
- Restrict source hosts and validate every URL, response type, file signature, size, and dimensions. Never accept a user-controlled arbitrary fetch URL.
- Keep strict $0: no billing activation, paid API, paid subscription, paid domain, or storage with overage risk.
- No schema migration, production D1 write, or deployment is authorized by this planning decision.

### Implementation sequencing
Work one step at a time. First perform a read-only audit of database coverage, schema, Worker routes, authentication options, and storage constraints. Report the result and proposed minimal design before coding. Each later phase requires its own review; production changes require separate explicit approval.

### Step 1 audit outcome — 2026-12-14

Production D1 has 5 recipes: 3 with image references and 2 missing (60% coverage).

Recommended, not yet implemented:
- Cloudflare Access Free for the single-owner admin boundary, protecting only admin UI/API paths; Worker independently validates Access JWT.
- One minimal D1 review-queue table; reuse existing recipe image columns for final linkage.
- Wikimedia Commons as the initial candidate source.
- Local Python download/validation/optimization into existing static assets for the initial ~1,000-recipe catalogue. Workers Free currently allows 20,000 files/version and 25 MiB/file; two variants per recipe fit this target. This does not scale to the deferred 54,843-recipe archive.
- Do not select R2 yet: its free monthly allowance is useful, but usage beyond it is billable and conflicts with the no-overage $0 rule.

Cloudflare Access Free is advertised for teams under 50 users and can protect Worker applications. Account-specific enrollment, exact Worker path behavior, and payment requirements still need verification before activation. No Access app was created.

Next: implement protected admin routes and JWT verification only after account compatibility is confirmed. No production changes.
