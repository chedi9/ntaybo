# Milestone DQ1 — Ingredient Resolution & Archive Data Quality

**Status:** DQ1.1 fixtures committed; DQ1.2 collision-safe resolver and validator committed; local verification pending  
**Created:** 2026-12-08  
**Owner:** Ntaybo project owner  
**Repository:** chedi9/ntaybo  
**Constraint:** $0 spending; local/offline-capable tooling only

## Objective

Improve ingredient resolution quality in the Open Recipe Archive importer while preserving source meaning, traceability, and reviewability. The initial measured baseline is 229,535 mapped ingredient rows out of 387,178 total rows (**59.28%**) and 157,643 unmatched rows (**40.72%**).

The long-term coverage objective is approximately 90% validated structured coverage. This is a target, not permission to force ambiguous phrases into canonical ingredients. At the current total-row baseline, 90% would require approximately 348,460 resolved rows, or about 118,925 additional rows beyond the current mapped count.

## Evidence and baseline

The local v3 staging run reported:

- 54,843 recipes parsed; 0 parse errors.
- 387,178 ingredient rows.
- 229,535 mapped rows (59.28%); 157,643 unmatched rows (40.72%).
- 10,034 qualitative ingredient rows.
- The base catalogue contains 20 ingredients / 63 normalized names.
- The expanded catalogue contains 204 records and 204 unique IDs. The earlier ASCII-only comparison counted 650 normalized names and reported 4 collisions, but it discarded Arabic aliases. The new Unicode-aware resolver sees 921 unique normalized aliases and 6 cross-ingredient collisions: piment, huile, زيت, citron, قصبر, and prune. The previous audit also counted 68 records without aliases; this needs rechecking under the new schema-aware validator.
- A read-only exact-normalized-name comparison of all 157,643 unmatched rows found 0 exact hits in either catalogue.
- The 100 most frequent unmatched names contain repeated patterns: compounds, alternatives, purpose phrases, generic categories, historical names, and measurement/wording variants.

The zero-hit audit only measures exact normalized alias coverage. It does not measure fuzzy, phrase, context-aware, or parsed multi-ingredient resolution. It does not prove that the expanded catalogue has no value for future additions.

## Scope

### Included

1. Establish a general international ingredient catalogue alongside the Tunisian-focused catalogue.
2. Build a curated, auditable mapping ruleset for frequent unmatched phrases.
3. Normalize ingredient text while preserving the original source phrase.
4. Extract quantities and units without discarding source values.
5. Parse compounds into multiple ingredient components where semantics are clear.
6. Represent alternatives as alternatives, not as multiple mandatory ingredients.
7. Preserve preparation notes and ingredient purpose (for example, butter used to grease a pan).
8. Add generic/prepared-component classifications for ambiguous terms such as fat, spices, gravy, and white sauce.
9. Add fuzzy matching as candidate generation, not unconditional automatic mapping.
10. Add recipe-context suggestions only where deterministic evidence is insufficient.
11. Add tests, review exports, and coverage/accuracy reporting.
12. Reprocess only into a new versioned staging output.

### Excluded

- No automatic recipe merging.
- No automatic publication or insertion into the live/approved recipe database.
- No destructive changes to v1, v2, or existing v3 reports.
- No assumption that historical archive content is safe, accurate, licensed, or suitable for publication.
- No paid APIs, hosted AI, subscriptions, paid datasets, or new spending.
- No replacement of the existing Tunisian catalogue with a generic catalogue.

## Resolution categories

| Category | Example | Required representation |
|---|---|---|
| Direct synonym / spelling variant | sal (salt), cocoanut | One canonical ingredient + alias |
| Quantity / wording variant | juice of half a lemon | Canonical ingredient + parsed quantity where possible |
| Compound | salt and pepper | Multiple ingredient components |
| Alternative | butter or margarine | Alternative group; do not require both |
| Purpose phrase | butter for the pan | Butter + purpose/preparation note |
| Generic category | spices, vegetables | Generic category or unresolved review state |
| Prepared component | gravy, Spanish sauce | Prepared-component identity; do not invent its recipe |
| Ambiguous source | fat, paste, roots | Contextual candidate or human review |

## Confidence and review policy

- **98–100%:** eligible for automatic resolution only when the rule is deterministic, unambiguous, and tested.
- **90–97%:** eligible for automatic resolution only after category-specific validation and audited sample approval.
- **75–89%:** suggestion for human review; not counted as validated mapping until approved.
- **Below 75%:** remain unresolved or generic; do not guess.

Confidence must not override semantic constraints. Compound and alternative parsing must preserve their relationship type. A high string similarity score is not proof of ingredient identity.

## Required traceability

Each output ingredient component should retain, where applicable:

- Original source phrase and original source quantity text.
- Normalized phrase.
- Canonical ingredient ID or generic/prepared-component classification.
- Parsed quantity and unit, including parse status.
- Preparation note and purpose.
- Compound/alternative group ID and relationship type.
- Resolution method and rule identifier.
- Confidence and review status.
- Source recipe identifier and source provenance.

## Implementation phases

### DQ1.1 — Baseline and fixtures

- [ ] Freeze the v3 baseline report and record input/output hashes.
- [ ] Create representative fixtures from frequent unmatched phrases.
- [ ] Include clear synonyms, compounds, alternatives, purpose phrases, generic terms, historical units, and ambiguous cases.
- [ ] Define row-level and unique-name-level coverage metrics.

**Exit:** reproducible baseline and a reviewed fixture set exist.

### DQ1.2 — General catalogue and curated rules

- [x] Add a standalone collision-safe resolver that separates safe aliases from cross-ID collisions.
- [x] Add a catalogue validation CLI reporting duplicate IDs, missing identity fields, aliases, and cross-ID collisions.
- [x] Add regression tests for safe resolution, collision quarantine, duplicate IDs, missing fields, and unmatched terms.
- [ ] Design a general catalogue format compatible with existing ingredient records.
- [ ] Preserve the Tunisian catalogue as a regional extension.
- [ ] Add aliases only when they are semantically valid.
- [ ] Resolve or explicitly scope the four known expanded-catalogue alias collisions before enabling the catalogue in an importer lookup.
- [ ] Review the 68 expanded-catalogue records without aliases; add aliases only when verified.
- [ ] Add a reviewed rules file for high-frequency unmatched phrases.
- [ ] Record provenance/reason for every curated rule.

**Exit:** catalogue validation passes and no alias collisions silently overwrite existing mappings.

### DQ1.3 — Phrase and relationship parser

- [ ] Parse safe compounds into multiple components.
- [ ] Parse alternatives into explicit alternative groups.
- [ ] Extract purpose and preparation phrases without losing the source text.
- [ ] Distinguish ingredients from tools/materials and recipe components.
- [ ] Add quantity/unit extraction as a separate, testable stage.

**Exit:** fixtures pass exact expected-output tests; ambiguous cases remain reviewable.

### DQ1.4 — Candidate matching and context

- [ ] Add conservative fuzzy candidate generation.
- [ ] Add recipe-context signals only as supporting evidence.
- [ ] Prevent fuzzy matching from automatically resolving ambiguous generic terms.
- [ ] Export candidate suggestions with evidence and confidence.

**Exit:** audited precision meets the agreed threshold before auto-resolution is enabled.

### DQ1.5 — Versioned staging re-import

- [ ] Create a new output version (for example, open_recipe_archive_v4).
- [ ] Preserve v3 outputs unchanged.
- [ ] Run the importer with progress reporting and resumable/logged stages where practical.
- [ ] Generate mapped, unmatched, review, safety, duplicate, and quality reports.
- [ ] Compare v4 with v3 and report coverage by resolution method/category.
- [ ] Review a stratified sample of automatic mappings and all high-impact rule groups.

**Exit:** reproducible staging outputs, test results, and review evidence are available. No live data is modified.

### DQ1.6 — Acceptance and handoff

- [ ] Report raw mapped coverage separately from validated structured coverage.
- [ ] Report unique phrase coverage and row-weighted coverage separately.
- [ ] Measure precision on a manually reviewed sample.
- [ ] Report compound/alternative correctness and false-positive rate.
- [ ] Document unresolved high-frequency phrases and known limitations.
- [ ] Decide whether the 90% target is achievable without relaxing correctness.

**Exit:** owner reviews the quality report and explicitly approves any later publication workflow.

## Required metrics

1. Exact canonical ingredient mapping coverage.
2. Validated structured coverage, including correctly represented compounds and alternatives.
3. Human-review queue coverage (reported separately; not counted as approved).
4. Unresolved row count and unique phrase count.
5. Precision of automatic mappings on a stratified, manually reviewed sample.
6. False-positive rate by resolution method.
7. Coverage by language/source category where available.
8. Runtime, memory use, and reproducibility.

Never combine pending suggestions with validated mappings in the headline coverage percentage.

## High-frequency starter review set

Prioritize the supplied frequency report, beginning with:

- Synonyms/variants: sal (salt), tsk. salt, tsk. white pepper, cocoanut, sesame, juice of a lemon, orange peel.
- Compounds: Salt and Pepper, Pepper and Salt, salt, white pepper, salt and cayenne.
- Alternatives: Butter or margarine, Butter or Lard, cream or milk, broth or water, milk or water.
- Purpose/preparation: butter for the mold, butter for the pan, egg for brushing, buttered paper.
- Generic/contextual: fat, spices, fine herbs, fish, meat, gravy, sauce, paste, roots.

Do not map fat to pork fat, spices to a specific spice, or sauce to a specific sauce without evidence.

## Immediate next action

Implement DQ1.1 first: inspect the current importer and catalogue schemas, create regression fixtures for the high-frequency cases, and establish a reproducible baseline. Do not change the importer default catalogue or re-run the full archive until compatibility and fixture tests pass.


## Additional catalogue schema audit (2026-12-08)

A read-only schema audit of the expanded catalogue found:

- 204 records and 650 unique normalized names.
- 68 records have no aliases array or an empty aliases array.
- 4 normalized names map to more than one ingredient ID: piment (green pepper/chili), huile (olive oil/general oil), citron (citron/lemon), and prune (prune/plum).
- No duplicate ingredient IDs were found.

The current lookup builder keeps the first matching alias and does not report collisions. Therefore, the expanded catalogue must not become the importer default until these collisions are resolved or explicitly qualified and a collision validator/test is in place. The 68 records without aliases are not necessarily invalid because canonical names are also lookup candidates; they need review for coverage, not automatic rejection.


## DQ1.2 implementation note — 2026-12-08

The first standalone resolver implementation is committed separately from the v3 importer:

- `kitchen-data-factory/scripts/ingredient_resolution.py`
- `kitchen-data-factory/scripts/validate_ingredient_catalogue.py`
- `tests/test_collision_safe_ingredient_resolver.py`

The resolver returns one of three exact-resolution states: `matched`, `ambiguous`, or `unmatched`. Aliases owned by more than one ingredient ID are quarantined from the safe lookup; candidate ingredient IDs remain available for review. Duplicate IDs and missing identity fields are reported as structural issues.

This is a new utility layer only. It is not wired into v3 and does not modify the catalogue, v3 importer, v3 reports, or live database. Local test execution and a full-catalogue validation run are still pending.


### Unicode-aware catalogue audit — 2026-12-08

A fresh read-only audit of the current expanded catalogue using the resolver's Unicode-preserving normalization found:

- 204 records and 204 unique IDs.
- 921 distinct normalized aliases.
- 6 cross-ID collisions: `piment`, `huile`, `زيت`, `citron`, `قصبر`, and `prune`.
- No missing IDs or duplicate IDs in this catalogue snapshot.

The earlier PowerShell normalization retained only ASCII letters and digits, so it discarded Arabic aliases. Its 650-name / 4-collision figures must not be treated as equivalent to the new Unicode-aware results. The new resolver preserves Arabic letters and removes combining diacritics, allowing Arabic aliases to participate in collision detection and lookup.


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

### DQ1 follow-up tasks

1. Audit the most-used mapped ingredient IDs and separate reviewed catalogue records from draft_unreviewed records.
2. Audit the 116,736 unmatched rows; prioritize genuine food ingredients and leave generic/non-food terms unmatched rather than forcing false mappings.
3. Quantify the usability impact of compound splitting and first-option-only alternative handling.
4. Measure local SQLite storage and define the archive-specific schema and batches.
5. Add explicit review/publication gates; keep archive records unpublished by default.
6. Preserve the v3 script and reports; implement future structural changes in a new versioned path (v4 or later).
