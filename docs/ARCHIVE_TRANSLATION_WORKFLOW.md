# Open Recipe Archive translation workflow

## Goal

Translate all 54,843 staged Open Recipe Archive recipes into French and Arabic while retaining the English source. Translation output stays unpublished until it has been reviewed. Do not put these records in the approved `recipes` table.

## Current state

- Source data: `kitchen-data-factory/data/imports/open_recipe_archive_v4_mapping_final/archive_recipes_staging_v4.json`.
- Exported source occurrences: 754,952. Exact text deduplicated by field type reduces this to 461,768 unique strings per language (923,536 total), a 38.8% reduction.
- Translation bundles: `kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/archive_translation_fr.jsonl` and `archive_translation_ar.jsonl`.
- Bundle rows have stable type-scoped `unit_id`, `field`, `source_text`, occurrence count, and target language; exact strings are deduplicated across recipes, so an individual bundle row does not contain `recipe_id`. Fill its `translation` value and preserve its ID and source fields unchanged.
- Initial assistant-side Argos installation attempts in `/tmp` failed because DNS/network access to the package index was blocked. The owner later installed Argos and its French model in `./argos-env`.
- Owner started Argos installation in `./argos-env` and reported the English-to-French setup was running (ETA about 3 minutes). At follow-up checks, no install process was visible and `import argostranslate` still failed in that venv; this may be running in a separate terminal/environment. English-to-Arabic model still needs installation.
- Argos and the English-to-French package are now installed in `./argos-env`. The package model is copied under `/tmp/ntaybo-argos-data/packages` because Argos otherwise tries to write Stanza resources under a read-only home directory. Translation uses the runner's local regex sentence splitter and batched CTranslate2 path, so it needs no extra SBD download.
- French translation completed in session 74564. Combined output `translated_fr.jsonl` contains all 461,768/461,768 unique units and covers 754,952/754,952 source occurrences across titles, ingredients, and instructions; invalid output rows: 0. The four resumable shards and `.part-00.pre-repartition.bak` are retained. Arabic remains deferred at the user's request.
- Full raw French QA checked all 461,768 rows: clove spice 4,185; unchanged source 3,120; numeric mismatches 2,105; garlic clove 569; gooseberry 399; citron 15. Applied the conservative culinary glossary to separate output `translated_fr_glossary.jsonl`, recording 4,262 corrections without marking translations reviewed or replacing raw machine text. The glossary output also validates at 100% coverage with no invalid rows. Its human review queue `fr_glossary_review_20261213.csv` has unchanged source 3,110; numeric mismatch 2,105; clove 858; garlic clove 389; gooseberry 281; citron 15. These flags need human review.
- French-only merge `archive_recipes_fr_unreviewed.json` contains 54,843 recipes, preserves English source, records Argos Translate / `translate-en_fr 1.9` provenance, and remains `translated_unreviewed`. D1 preparation generated 549 SQL batches in `d1_fr_batches`; manifest records 54,843 private, pending-review, staging-only rows with unverified license and required migrations. No Wrangler ran and no D1 database was changed. Arabic translation, human review, and any D1 application remain pending.
- QA utility: `script/audit_translation_quality.py`; pilot review CSV: `fr_pilot_review.csv`; 109,664-row live checkpoint review: `fr_live_review_20261213.csv`. It flagged 1,273 clove-spice terms, 205 garlic-clove terms, 49 gooseberry terms, 243 numeric mismatches, 1,218 unchanged strings, and 1 citron term. The review CSV includes terminology and quantity-check hints. These automated flags require review; keep translations unreviewed and run QA on the complete output before merging.
- Conservative glossary post-processor: `script/apply_fr_culinary_glossary.py`. It corrects only source-confirmed gooseberry/clove terms, retains the raw Argos result in `machine_translation`, records the applied rule, and leaves translations unreviewed. On the 200-row pilot it corrected 5 rows; a second QA pass removed all gooseberry/clove flags, leaving 1 unchanged loanword for review. Apply it to the full completed French bundle after the translation run ends; do not edit the active shard.
- Argos Translate is open-source and runs locally; its official model index lists direct English-to-Arabic and English-to-French models ([Argos project](https://github.com/argosopentech/argos-translate), [model index](https://github.com/argosopentech/argospm-index/blob/main/index.json)). No recipe text needs to be sent to a hosted service if those models are installed.
- D1 schema migration `apps/web/migrations/0006_archive_localizations.sql` and Worker/UI localization reads are local changes only. Migration has not been applied to local or remote D1.
- Migration `apps/web/migrations/0009_archive_translation_provenance.sql` adds original description/notes fields, translated notes, per-language provider/model/recorded-time provenance, and an explicit translated-languages JSON list. It has not been applied to local or remote D1.
- `script/translate_archive_bundle.py merge` now supports a French-only merge (`--ar` is optional), leaves untranslated Arabic fields null, and records per-language provider/model/time/status plus translated languages while preserving English source fields. Use `--fr-provider`/`--fr-model` and `--ar-provider`/`--ar-model` when the language packages differ.
- `script/prepare_archive_d1_batches.py` streams the merged JSON and prepares idempotent SQL batches without executing Wrangler. It sets source license to `unverified`, import status `staging_only`, review status `pending_review`, and visibility `private`; it only updates existing rows that are still private staging rows. Required migrations include 0009. Review the generated manifest and batches before any local/remote execution.
- The existing archive importer remains staging-only. No remote Wrangler migration or import has been run.

## Commands

Install the free offline translator and the two language models (requires package/model download access):

```sh
python -m pip install argostranslate
argospm update
argospm install translate-en_fr
argospm install translate-en_ar
```

Official Argos package index lists these as the English-to-French and English-to-Arabic models.

Export source text units:

```sh
python script/translate_archive_bundle.py export \
  --input kitchen-data-factory/data/imports/open_recipe_archive_v4_mapping_final/archive_recipes_staging_v4.json \
  --output-dir kitchen-data-factory/data/imports/open_recipe_archive_v4_translation
```

After filling the `translation` field in both bundles, validate and merge them:

```sh
python script/translate_archive_bundle.py merge \
  --input kitchen-data-factory/data/imports/open_recipe_archive_v4_mapping_final/archive_recipes_staging_v4.json \
  --fr kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/archive_translation_fr.jsonl \
  --ar kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/archive_translation_ar.jsonl \
  --output kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/archive_recipes_translated.json \
  --provider PROVIDER_NAME --model MODEL_NAME
```

To translate locally after Argos and both model packages are installed, use the resumable runner. Start with a pilot limit, review the results, then rerun without `--limit`; it skips checkpointed IDs.

```sh
python script/run_argos_translation.py \
  --input kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/archive_translation_fr.jsonl \
  --output kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/translated_fr.jsonl \
  --target fr --limit 200 --batch-size 32 --workers 1
```

The French 200-unit batch pilot completed in about 40 seconds; the one-at-a-time pilot took about 140 seconds. An earlier four-worker attempt was slower under default threading. The current run pins one CTranslate2 thread per worker and measured 5.33 rows/s over 60 seconds. Pilot review found culinary errors (for example, “gooseberries” translated literally); keep all output `translated_unreviewed`. The Argos model is suitable for draft translation only.

After reviewing a pilot and accepting draft machine translation, omit `--limit` to process the full language bundle. Current four-worker configuration: `ARGOS_BATCH_SIZE=512 ARGOS_INTER_THREADS=1 ARGOS_INTRA_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 ./argos-env/bin/python script/run_argos_translation.py ... --batch-size 32 --workers 4`; `ARGOS_BATCH_SIZE` controls CTranslate2's token cap, while the CLI option controls source rows per call. When changing the worker count, stop the runner and repartition the single-worker checkpoint with `script/repartition_translation_checkpoint.py` first. Run Arabic only when the owner asks to resume it and its model is installed.

After the French batch completes, merge French while Arabic remains deferred:

```sh
python script/translate_archive_bundle.py merge \
  --input kitchen-data-factory/data/imports/open_recipe_archive_v4_mapping_final/archive_recipes_staging_v4.json \
  --fr kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/translated_fr.jsonl \
  --output kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/archive_recipes_fr_unreviewed.json \
  --provider "Argos Translate" --model "translate-en_fr 1.9"
```

Then prepare (do not execute) private D1 staging batches:

```sh
python script/prepare_archive_d1_batches.py \
  --input kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/archive_recipes_fr_unreviewed.json \
  --output-dir kitchen-data-factory/data/imports/open_recipe_archive_v4_translation/d1_fr_batches \
  --batch-size 100
```

This generator never calls Wrangler. It preserves original title/description/notes/ingredient/step data and writes translation provenance. D1 migrations and SQL batches remain unapplied until separately reviewed and explicitly approved.

The merge rejects missing, duplicate, or unknown IDs. It preserves source text and marks output `translated_unreviewed`; review metadata must be updated only after human review. Translation must cover titles, descriptions/notes when present, every ingredient line, and every instruction step.

## Next actions

1. Install Argos Translate and the requested language model; alternatively configure a free service with an approved data handling policy. The owner permits free external services, but the repository's $0 rule still excludes paid usage.
2. Translate the French bundle in resumable batches first; Arabic is deferred at the owner's request. Retain provider/model metadata and do not change IDs.
3. Run the merge command and verify every source unit has both translations.
4. Review translations for culinary terminology, quantities, safety wording, and Arabic/French quality; then set reviewed status.
5. Measure SQLite/D1 storage and write volume, prepare a separate archive staging import, and obtain explicit approval before any remote Wrangler migration or write.

## Related analysis

Ingredient mapping audit script: `script/analyze_unmatched_ingredients_v4.py`. Its fuzzy catalogue suggestions are review-only and must not be treated as automatic mappings.
