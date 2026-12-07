NTAYBO MULTI-SOURCE HARVESTER v3
=================================

Install location
----------------
Copy these files into:
kitchen-data-factory\scripts\

Files:
- ntaybo_multisource_harvester_v3.py
- test_ntaybo_multisource_harvester_v3.py

What changed in v3
------------------
1. ZIP extraction uses short, flattened filenames instead of recreating deeply
   nested archive folders. This is intended to avoid Windows path-length errors.
2. ZIP extraction now supports Markdown recipe files (.md/.markdown), including
   Open Recipe Archive recipe pages.
3. An extraction manifest maps each short extracted filename to its original
   archive member path.
4. Import diagnostics are written to:
   kitchen-data-factory\data\audits\import_diagnostics\
   The CSV distinguishes exact recipe-ID duplicates, normalized-title matches,
   rejected records, repeated source IDs and record/source errors.
5. Open Recipe Corpus ingredient quantities are only paired by position when
   ingredient-name and amount arrays have the same length. If the lengths differ,
   quantities are left blank and a warning is logged rather than risking
   attaching the wrong amount to an ingredient.
6. Existing protections remain: dry-run does not write recipe/ingredient JSON,
   create backups, or download images.

Important
---------
- Keep v2. Do not overwrite it.
- v3 is a separate script.
- Run dry-run first. Review the CSV before any live import.
- The diagnostics CSV is an additional audit output; it does not modify either
  source recipe or ingredient JSON file.
- A normalized-title match is a candidate duplicate, not proof that two recipes
  are identical. Review those rows before merging anything.

CMD instructions
----------------
1. Open Command Prompt (CMD).
2. Run:

cd /d "C:\Users\awich\OneDrive\Bureau\my kitchen\ntyabo\kitchen-data-factory\scripts"

3. Install dependencies if needed:

python -m pip install requests rich

4. Run the regression tests:

python test_ntaybo_multisource_harvester_v3.py

5. Compile-check:

python -m py_compile ntaybo_multisource_harvester_v3.py

6. Start v3 in safe mode:

python ntaybo_multisource_harvester_v3.py --dry-run

In the dashboard:
- Choose source selection and enable Remote datasets.
- Configure remote dataset URL(s) using the same URL-list file you used before.
- Start the import.
- Check the displayed path for the import_diagnostics_*.csv report.

Do not run a live import until the report has been reviewed.
