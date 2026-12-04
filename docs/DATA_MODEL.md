# Data Model Overview

The PostgreSQL schema is defined in `kitchen-data-factory/database/migrations/001_initial_schema.sql` and follows `docs/SDD.md` §12.

- **Canonical Ingredients (`ingredients` + `ingredient_aliases`):** Every manual selection and parsed text candidate resolves to a canonical `ing_*` ID.
- **Structured Allergens (`allergens` + `ingredient_allergens`):** Allergies are enforced strictly before recipe ranking.
- **Recipes (`recipes`, `recipe_ingredients`, `recipe_steps`, `recipe_videos`):** Only `review_status = 'approved'` recipes are served by the API.
