-- Explicit public visibility is separate from editorial review and import status.
ALTER TABLE archive_recipes
  ADD COLUMN visibility_status TEXT NOT NULL DEFAULT 'private';

CREATE INDEX IF NOT EXISTS idx_archive_recipes_public_title
  ON archive_recipes (visibility_status, source_license, original_title);

-- Only the imported, pending-review, source-labelled public-domain archive rows are exposed.
UPDATE archive_recipes
SET visibility_status = 'public'
WHERE source_license = 'public-domain'
  AND review_status = 'pending_review'
  AND import_status = 'staging_only';
