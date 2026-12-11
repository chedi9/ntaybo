-- Ensure the archive table exists on clean installations as well as existing deployments.
CREATE TABLE IF NOT EXISTS archive_recipes (
  id TEXT PRIMARY KEY,
  original_title TEXT NOT NULL,
  source_name TEXT NOT NULL,
  source_url TEXT,
  source_license TEXT NOT NULL,
  original_language TEXT,
  mapped_ingredient_count INTEGER NOT NULL DEFAULT 0,
  ingredients_json TEXT NOT NULL DEFAULT '[]',
  steps_json TEXT NOT NULL DEFAULT '[]',
  metadata_json TEXT NOT NULL DEFAULT '{}',
  review_status TEXT NOT NULL DEFAULT 'pending_review',
  import_status TEXT NOT NULL DEFAULT 'staging_only',
  imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
