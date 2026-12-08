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
