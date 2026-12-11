# Translation quality gate (research tool)

The offline evaluator checks segment coverage and IDs, numeric tokens, a limited
set of units, heuristic negation markers, suspiciously short output, and narrow
ingredient identity matches against the supplied ingredient catalogue.

From the repository root:

```bash
python3 kitchen-data-factory/scripts/translation_gate.py path/to/input.json --report path/to/report.json
python3 -m unittest discover -s kitchen-data-factory/tests -p "test_translation_gate.py" -v
```

Input JSON uses `source_lang` (`en` in schema v1), `target_lang` (`ar` or `fr`),
`source_segments` and `candidates`, each with stable `id` and `text`.
A critical finding returns exit code 1; invalid input returns 2; no critical
finding returns 0. A PASS still requires human review.

Limitations: this is not a semantic translation model, does not understand all
Arabic/French morphology, number words, units, or paraphrases, and cannot
establish allergen safety or publication readiness. Catalogue matching is only
as complete and accurate as its aliases. It does not edit recipes, import data,
or call external services.
