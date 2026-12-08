# Data Model

## Application data

The current product data is stored in JSON source files and seeded into Cloudflare D1 for the deployed web application. The FastAPI service remains the local reference implementation. PostgreSQL migration material is retained as schema/source material; do not assume PostgreSQL is the active production database.

Primary data concepts:

- **Ingredients:** stable canonical ingredient IDs, localized names, categories, and aliases.
- **Ingredient aliases:** language- and dialect-aware lookup terms. Cross-ingredient collisions must not be resolved by arbitrary first-match behavior.
- **Recipes:** localized titles/descriptions, metadata, review status, provenance, and source attribution.
- **Recipe ingredients:** canonical ingredient references, quantities, units, optionality, and preparation notes.
- **Recipe steps:** ordered instructions with localized text and optional duration metadata.
- **Allergens:** structured ingredient/allergen relationships used for strict exclusions.
- **Categories and video references:** discovery taxonomy and permitted external video links.

Only approved recipe records may be returned to users.

## Archive-resolution staging model (DQ1)

These are logical staging concepts. They do not assert that corresponding production tables or migrations exist.

- **Source occurrence:** immutable source recipe identifier, original phrase, original quantity text, and provenance.
- **Resolved component:** canonical ingredient ID or explicitly classified generic/prepared component, plus parsed quantity/unit and preparation/purpose notes.
- **Relationship group:** compound (all components required) or alternative (one option selected); do not flatten relationships in a way that changes meaning.
- **Resolution evidence:** method, rule ID, normalized phrase, candidate evidence, confidence, and review status.
- **Review decision:** reviewer outcome and rationale, retained separately from the automatic candidate.

Staging status must distinguish validated mappings, reviewed compounds/alternatives, items needing review, and unresolved items. Pending suggestions do not count as validated mapping coverage.

## Data integrity rules

- Preserve original source text and quantities through every transformation.
- Detect duplicate canonical IDs and cross-ID alias collisions.
- Do not silently map ambiguous terms.
- Keep raw, normalized, reviewed, and production data separate.
- Never publish archive data without provenance, rights review, content review, and explicit approval.
- Do not let DQ1 staging outputs modify the deployed D1 database or approved recipe seed.

See [DQ1 milestone](MILESTONE_DQ1_INGREDIENT_RESOLUTION.md) for the active resolution specification.

