-- Keep archive source text intact while allowing reviewed French and Arabic
-- translations to be stored independently. Null means not translated yet.
ALTER TABLE archive_recipes ADD COLUMN title_fr TEXT;
ALTER TABLE archive_recipes ADD COLUMN title_ar TEXT;
ALTER TABLE archive_recipes ADD COLUMN description_fr TEXT;
ALTER TABLE archive_recipes ADD COLUMN description_ar TEXT;
ALTER TABLE archive_recipes ADD COLUMN ingredients_fr_json TEXT;
ALTER TABLE archive_recipes ADD COLUMN ingredients_ar_json TEXT;
ALTER TABLE archive_recipes ADD COLUMN steps_fr_json TEXT;
ALTER TABLE archive_recipes ADD COLUMN steps_ar_json TEXT;
ALTER TABLE archive_recipes ADD COLUMN translation_status TEXT NOT NULL DEFAULT 'pending';
ALTER TABLE archive_recipes ADD COLUMN translation_provider TEXT;
ALTER TABLE archive_recipes ADD COLUMN translation_reviewed_at TEXT;
