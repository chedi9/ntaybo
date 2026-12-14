-- Separate provider-neutral candidate ledger.
-- Keep the existing Wikimedia table intact for backward compatibility.
-- Pinterest entries are source references only until the original rights holder
-- and reusable license are independently identified.

CREATE TABLE IF NOT EXISTS recipe_image_review_external_candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id TEXT NOT NULL REFERENCES recipe_image_review_jobs(recipe_id) ON DELETE CASCADE,
    provider TEXT NOT NULL CHECK (provider IN ('openverse', 'library_of_congress', 'pinterest')),
    provider_file_key TEXT NOT NULL,
    file_title TEXT NOT NULL,
    file_page_url TEXT NOT NULL,
    original_url TEXT,
    thumbnail_url TEXT,
    description TEXT,
    artist TEXT,
    credit TEXT,
    license_name TEXT,
    license_url TEXT,
    rights_statement TEXT,
    mime_type TEXT,
    width INTEGER,
    height INTEGER,
    download_allowed INTEGER NOT NULL DEFAULT 0 CHECK (download_allowed IN (0, 1)),
    review_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (review_status IN ('pending', 'accepted', 'rejected')),
    discovered_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
    decided_at TEXT,
    UNIQUE (recipe_id, provider, provider_file_key)
);

CREATE INDEX IF NOT EXISTS idx_recipe_image_review_external_candidates_status
    ON recipe_image_review_external_candidates(recipe_id, review_status, id);

CREATE INDEX IF NOT EXISTS idx_recipe_image_review_external_candidates_provider
    ON recipe_image_review_external_candidates(provider, recipe_id, review_status);
