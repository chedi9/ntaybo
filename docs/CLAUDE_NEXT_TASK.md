# Claude Code Task — Build a Real Translation Quality Gate

**Repository:** `chedi9/ntaybo`  
**Branch:** `docs/local-translation-benchmark`  
**Priority:** Implement code and tests. Do not stop at analysis or documentation.

## Why this task exists

Two local English → Arabic candidates failed the same 18-segment recipe benchmark:

1. Argos Translate: chickpeas became chicken; quantities/units and spice names were lost or corrupted; cooking instructions were unreliable.
2. `ahmadsy/en-ar-distil-opus-mt` with CTranslate2 INT8: 2.944 seconds for 18 segments, but still translated chickpeas as chicken/garbled words, dropped quantities, corrupted coriander/garlic/harissa, and changed cooking-action/texture meaning.

The second report is on the owner's PC at:

`D:\NtayboTranslationLab\reports\benchmark_en_ar_distilled.json`

The Argos reports are also in `D:\NtayboTranslationLab\reports\`. These local files may not exist in your checkout. Do not assume they are present.

## Required outcome

Build a small, reusable, offline translation-evaluation tool in the repository. It must accept source segments and candidate translations, evaluate structural preservation, produce a JSON report, and reject unsafe candidates. This is a real code change, not another model survey.

## Mandatory first steps

1. Inspect `git status --short`, current branch, recent commits, and the diff. Do not overwrite owner changes.
2. Read `docs/AI_HANDOFF.md`, `docs/DECISIONS.md`, this task, and the existing data-factory script/test conventions.
3. Search for an existing evaluation/reporting utility before creating a duplicate.
4. Confirm exact Python version/test command used by this repository.
5. State a short implementation plan, then implement it in this session. Do not ask for confirmation unless a genuine blocker exists.

## Implementation scope

Choose a suitable existing location under `kitchen-data-factory/` (prefer an existing scripts/tests convention). Add:

- A command-line evaluator that reads a small JSON or JSONL input containing stable segment IDs, source text, candidate translation, source/target language, and optional timing metadata.
- Deterministic checks for:
  - Missing, duplicate, or unexpected segment IDs; segment coverage and ordering.
  - Numeric token preservation, including quantities, decimals, ranges, percentages, and temperatures.
  - Unit preservation (g, kg, ml, l, tsp, tbsp, minutes, seconds, °C and common spelled-out forms).
  - Negation preservation signals (e.g. source contains “do not”, “never”, “without”; output must not silently omit an expected negation marker). Clearly label this as a heuristic.
  - Source/output empty or suspiciously truncated segments.
- Severity levels such as `critical`, `warning`, and `info`.
- A deterministic PASS/REJECT decision: any critical finding rejects the candidate. Warnings must be visible and must not be silently treated as success.
- JSON report output with input summary, counts by severity, per-segment findings, decision, and timestamp. Keep a stable schema/version.
- A readable terminal summary and non-zero exit code on REJECT or invalid input.
- Useful progress for larger files without adding dependencies; do not spam output for tiny fixtures.
- Clear documentation of limitations: these checks cannot detect all semantic mistranslations and cannot replace human review.

Use only the Python standard library unless the repository already has an established dependency that is necessary. Do not add a paid/hosted service, API, or network dependency.

## Regression tests required

Create focused tests for at least these cases:

1. Chickpeas → chicken substitution is explicitly covered as a known semantic failure pattern. If a deterministic lexicon-based identity check is used, document that it is a narrow sentinel, not general semantic understanding.
2. Missing “2 tablespoons” / missing numeric quantity is critical.
3. Missing ingredient segment or duplicate segment ID is critical.
4. Negation omission is detected by a documented heuristic.
5. Changed time/temperature number is critical.
6. A clean control case with preserved values and complete segments passes.
7. A report can be serialized and parsed back with the documented schema.
8. CLI returns a non-zero exit status for rejected input.

Do not build a broad brittle dictionary pretending to solve Arabic semantics. If you include a chickpea/chicken sentinel, keep it narrowly scoped and explain its limitations. Prefer structural checks plus an explicit human-review requirement.

## Deliverables

- Production-quality Python source with type hints and clear functions.
- Focused automated tests.
- A small synthetic fixture that reproduces the failure patterns without copying entire recipes or copyrighted content.
- A sample generated JSON report checked into an appropriate test/report fixture location.
- A short usage section in the relevant data-factory documentation.
- Update `docs/BUILD_LOG.md`, `docs/AI_HANDOFF.md`, and `docs/roadmap.md` with actual implementation and verification results only after tests have run.

## Hard boundaries

- Do not change `apps/web/`, `services/api/`, public recipe data, database schema, migrations, or production code paths.
- Do not modify Cloudflare D1, run Wrangler migrations, deploy, or change billing.
- Do not translate or import the 54,843-recipe archive.
- Do not overwrite original English text or provenance.
- Do not claim a structural evaluator proves translation quality or allergen safety.
- Do not modify `ntaybo_archive_importer_v3.py` or any v3 output.
- Do not install packages or change dependency manifests unless a verified existing project requirement makes it unavoidable.
- Do not use `git add .`. Stage only the exact files created/modified for this task.
- Do not merge the branch or open/merge a PR without the owner's explicit instruction.

## Verification and final report

Run the focused test file, then the relevant existing test suite. Include exact commands and complete pass/fail counts. Run the CLI on both passing and failing fixtures and show exit codes. Inspect `git diff --check`, `git status --short`, and the final diff.

At the end, report:
1. What real code changed and why.
2. Files added/modified.
3. Test commands and results.
4. Example evaluator command and output report path.
5. Known limitations and unresolved issues.
6. Exact commit SHA if you commit; otherwise say uncommitted.
7. Explicit confirmation that app code, D1, deployment, archive data, and billing were untouched.

**Definition of done:** a working offline evaluator, regression tests, sample report, verified CLI behavior, and accurate docs. A proposal, model list, or documentation-only change is not done.
