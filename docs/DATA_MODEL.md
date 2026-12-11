# Data Model Overview

The PostgreSQL schema is defined in `kitchen-data-factory/database/migrations/001_initial_schema.sql` and follows `docs/SDD.md` §12.

- **Canonical Ingredients (`ingredients` + `ingredient_aliases`):** Every manual selection and parsed text candidate resolves to a canonical `ing_*` ID.
- **Structured Allergens (`allergens` + `ingredient_allergens`):** Allergies are enforced strictly before recipe ranking.
- **Recipes (`recipes`, `recipe_ingredients`, `recipe_steps`, `recipe_videos`):** Only `review_status = 'approved'` recipes are served by the API.


## Archive resolution staging model (DQ1 — planned)

The following are logical output concepts for the importer. They do not assert that production database migrations or application tables already exist.

- **Source ingredient occurrence:** immutable source recipe ID, original phrase, original quantity text, and source provenance.
- **Resolved ingredient component:** canonical ingredient ID or an explicitly classified generic/prepared component, plus parsed quantity/unit and preparation/purpose notes.
- **Relationship group:** compound (all components present) or alternative (one option selected); never collapse these into a flat list that changes meaning.
- **Resolution evidence:** method, rule ID, normalized phrase, candidate evidence, confidence, and review status.
- **Review decision:** reviewer outcome and rationale, retained independently from the automatic candidate.

Staging status must distinguish at least: mapped_validated, compound_validated, alternative_reviewed, needs_review, and unresolved. Pending or suggested candidates must not count as validated mapping coverage. Original source text must remain recoverable after every transformation.

Archive importer outputs remain versioned staging artifacts. They must not be inserted into the live recipe database or served by the API until the existing recipe and content approval workflow has explicitly approved them.

 
## Archive staging extension — proposal only (2026-12-11)

Do not overload the existing bilingual public recipes table with English-first archive records. A separate staging model should be designed and validated before migration.

Suggested logical entities (names are provisional, not implemented):
- archive_recipes: source identity, collection, original title/description/instructions, source language, provenance/rights status, quality-review status, localization status, and publication status.
- archive_recipe_ingredients: raw ingredient line, source quantity/unit/preparation text, source order, nullable canonical ingredient ID, mapping method/status/confidence, and mapping note.
- Optional archive_recipe_steps: original step text, source order, and language, if steps are stored separately.

Defaults: review_status='pending', publication_status='unpublished'; rights, allergen, and localization checks remain incomplete until reviewed. Public recipe endpoints must continue to read only approved public recipe records.

This proposal reflects the measured full v3 archive result (54,843 recipes; 391,269 ingredient rows; 70.16% mapped). It does not describe an applied migration or authorize a live import.

 
**Measured baseline artifact:** C:\Users\awich\ntaybo_reports\open_recipe_archive_v3\archive_import_summary_v3.json (70.16% mapped). Companion outputs: archive_recipes_staging_v3.csv, archive_unmatched_ingredients_v3.csv, archive_collection_coverage_v3.csv. Keep these outputs separate from production data.
