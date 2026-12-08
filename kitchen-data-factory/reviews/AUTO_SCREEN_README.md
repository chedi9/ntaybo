# Automated Allergen Pre-Screen

Run from the repository root:

```cmd
python kitchen-data-factory\scripts\run_allergen_auto_screen.py
```

Uses only Python's standard library. No API, subscription, network access, or database connection.

Outputs are written to `kitchen-data-factory/reviews/auto_screen/`:
- `ingredient_allergen_auto_screen.csv`
- `ingredient_allergen_auto_screen_summary.json`
- `INGREDIENT_ALLERGEN_AUTO_SCREEN_REPORT.md`

The rules identify direct allergen ingredient identities, preserve existing catalogue tags as candidates, flag processed/generic ingredients for label checks, and report major allergen groups without a named identity match.

This is a conservative pre-screen, not a completed safety review. A missing match is not proof of absence. It cannot verify brand formulations, hidden ingredients, sulphite thresholds, or manufacturing cross-contact. Every output row remains pending source verification.

The script does not edit the ingredient catalogue, review ledger, recipes, or live database.
