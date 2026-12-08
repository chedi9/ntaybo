# Automated Allergen Pre-Screen v2

Run from the repository root:

```cmd
python kitchen-data-factory\scripts\run_allergen_auto_screen.py
```

The v2 script scans each ingredient's canonical English name, Arabic name, French name, aliases, and known ingredient-ID rules against a multilingual dictionary for all 14 major allergen groups. It records exact matched terms per ingredient for auditability.

Outputs are written to `kitchen-data-factory/reviews/auto_screen/`:
- `ingredient_allergen_auto_screen.csv`
- `ingredient_allergen_auto_screen_summary.json`
- `INGREDIENT_ALLERGEN_AUTO_SCREEN_REPORT.md`

No paid API, internet access, or database connection is used.

Important: dictionary matches are candidates, not proof. No match is not evidence of absence. Compound products, actual brand formulations, sulphite thresholds, and manufacturing cross-contact require source/product evidence. Every row remains pending source verification. The script never changes the source catalogue, human review ledger, recipes, or live database.
