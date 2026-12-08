# Ntaybo Milestone: Allergen & Food-Safety Review

**Status:** In progress  
**Branch:** `milestone/allergen-safety-review`  
**Scope:** Ingredient catalogue and Open Recipe Archive v3 staging reports only  
**Live database:** Must remain untouched

## Objective

Establish a traceable, conservative review process for ingredient allergens and recipe-level safety flags before any staged archive recipes can be approved for production import.

This is a data-quality milestone, not a claim of regulatory certification or medical advice. Ingredient labels and safety flags must not be presented as guarantees that a recipe is safe for a person with an allergy or medical dietary restriction.

## Baseline audit (current expanded ingredient catalogue)

Source: `kitchen-data-factory/data/ingredients/tunisian_ingredients_expanded.json`

- Total ingredients: **204**
- Ingredients with one or more allergen tags: **55**
- Ingredients with an empty allergen array: **149**
- Ingredients marked `draft_unreviewed`: **184**
- Ingredients without a `review_status` field: **20**

Current allergen tag counts (ingredient records, not recipe counts):

| Existing tag | Records |
|---|---:|
| eggs | 4 |
| fish | 11 |
| gluten | 10 |
| dairy | 9 |
| mustard | 2 |
| celery | 2 |
| nuts | 6 |
| sulphites | 7 |
| molluscs | 2 |
| crustaceans | 2 |

**Critical interpretation:** an empty `allergens` array currently means only that no tag is stored. It does not prove that the ingredient has been reviewed or is allergen-free. Do not convert all 149 empty arrays into a verified-safe status.

## Required allergen taxonomy review

Keep existing tag spellings stable where possible, and explicitly assess coverage for the major allergen groups used in international food labelling:

1. Cereals containing gluten (identify the cereal where known)
2. Crustaceans
3. Eggs
4. Fish
5. Peanuts
6. Soybeans
7. Milk (including lactose-containing dairy ingredients; do not conflate lactose intolerance with milk allergy)
8. Tree nuts (record the specific nut where known)
9. Celery
10. Mustard
11. Sesame
12. Sulphur dioxide and sulphites (concentration thresholds cannot be inferred from an ingredient name alone)
13. Lupin
14. Molluscs

This list is a review checklist, not an assertion that every group is present in the current catalogue. Do not infer hidden ingredients or cross-contact from a generic category. Record uncertainty and source evidence.

### Ingredient-specific review rules

- Wheat flour, semolina, couscous, pasta, bread, breadcrumbs, and pastry should be assessed for gluten-containing cereals.
- Oats require special care: do not label them simply as wheat; note that cross-contact with gluten cereals is a separate supplier/manufacturing question.
- Milk, butter, cream, cheese, yoghurt/sour milk, whey, and dairy derivatives require milk-allergen review. Ghee/clarified butter should not automatically be declared milk-protein-free.
- Egg, egg yolk, egg white, and mayonnaise require egg-allergen review.
- Fish stock, fish-derived gelatin/isinglass, and named fish require fish-allergen review.
- Shellfish must distinguish crustaceans from molluscs.
- Almond, walnut, pine nut, pistachio, and other tree nuts should retain their specific identity in addition to any broad `nuts` grouping.
- Mustard seed and mustard products require mustard review.
- Wine and some vinegars may contain sulphites, but sulphite presence/threshold must not be assumed solely from the generic ingredient name.
- Bitter almond and other potentially hazardous ingredients need a separate toxicology/safe-use review; this is not an allergen tag.

## Review status model

Use explicit status values for each ingredient:

- `reviewed_contains_allergen` — allergen group and evidence recorded.
- `reviewed_no_known_major_allergen` — reviewed against the checklist; not a guarantee of zero cross-contact.
- `needs_supplier_or_label_check` — composition depends on brand, processing, formulation, or concentration.
- `needs_expert_review` — identity or safety is uncertain.

Do not use a blank array as a review status. Do not silently change uncertain ingredients to allergen-free.

For every reviewed ingredient, retain:
- reviewer/source and review date;
- allergen tags and specific allergen identity where known;
- uncertainty/cross-contact note when applicable;
- confidence or evidence quality;
- the original ingredient ID unchanged.

## Recipe-level safety flag review

The v3 importer uses these review-trigger groups:

- alcohol mention;
- historical preservation or curing;
- special food handling;
- potentially toxic or hazardous ingredient;
- historical recipe.

These are **human-review triggers only**, not automatic rejection rules.

### Known screening risks to validate

- The alcohol regex includes `cider`; this can flag non-alcoholic apple cider as well as alcoholic cider. Review context before classifying.
- Preservation terms such as `jam`, `pickled`, `brine`, and `confit` can be legitimate recipe descriptions; a match is not proof of unsafe preparation.
- The toxic/hazardous keyword list is intentionally narrow and cannot establish that a recipe is safe when no keyword matches.
- Historical ingredients and units should trigger context review, not automatic rejection.
- Ingredient-level allergen data and recipe-level safety flags are separate checks. One does not replace the other.

## Work plan and acceptance criteria

### A. Ingredient allergen audit
- [ ] Review all 204 records against the allergen checklist.
- [ ] Resolve all 149 empty allergen arrays to a documented review status or an explicit pending status.
- [ ] Check existing 55 tagged records for omissions, overbroad tags, and incorrect assignments.
- [ ] Add missing allergen groups only when supported by ingredient identity or reliable product/label evidence.
- [ ] Preserve ingredient IDs and existing aliases.
- [ ] Add automated validation that rejects unknown allergen tags and missing/invalid review status in the reviewed release dataset.

### B. Safety-screening audit
- [ ] Build positive and negative test cases for every safety rule.
- [ ] Test known false-positive contexts (especially alcoholic vs non-alcoholic cider).
- [ ] Ensure evidence terms are preserved in reports.
- [ ] Confirm absence of a keyword never means a recipe is certified safe.
- [ ] Review the staging CSV manually; do not auto-delete or auto-approve flagged recipes.

### C. Release gate
- [ ] Generate a separate review report with counts by allergen tag, review status, and safety flag.
- [ ] Run JSON validation and automated tests.
- [ ] Confirm all changes are limited to catalogue/review assets and staging reports.
- [ ] Confirm the live database was not read for writing or modified.
- [ ] Require human approval before any production import.

## Current implementation notes

- The archive importer is staging-only and documents that live database writes are disabled.
- Its safety patterns are in `kitchen-data-factory/scripts/ntaybo_archive_importer_v3.py`.
- The expanded ingredient catalogue is in `kitchen-data-factory/data/ingredients/tunisian_ingredients_expanded.json`.
- The importer safety matcher is a lexical screen over recipe title, ingredient text, and instructions. It is not a food-safety validation engine.
- Do not change the live recipe/ingredient database as part of this milestone.

## Next concrete task

Create a machine-readable allergen review ledger for the 204 ingredient IDs, with one row per ingredient and explicit pending/reviewed status. Audit the existing assignments first; do not bulk-fill empty arrays with assumptions.
