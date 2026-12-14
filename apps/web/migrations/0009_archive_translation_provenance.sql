-- Preserve the source description/notes and the full translation audit trail.
-- Translation data remains private/staging-only until a separate review decision.
ALTER TABLE archive_recipes ADD COLUMN description_original TEXT;
ALTER TABLE archive_recipes ADD COLUMN notes_original TEXT;
ALTER TABLE archive_recipes ADD COLUMN notes_fr TEXT;
ALTER TABLE archive_recipes ADD COLUMN notes_ar TEXT;
ALTER TABLE archive_recipes ADD COLUMN translation_model TEXT;
ALTER TABLE archive_recipes ADD COLUMN translation_recorded_at TEXT;
ALTER TABLE archive_recipes ADD COLUMN translation_languages_json TEXT NOT NULL DEFAULT '[]';
ALTER TABLE archive_recipes ADD COLUMN translation_provenance_json TEXT NOT NULL DEFAULT '{}';
