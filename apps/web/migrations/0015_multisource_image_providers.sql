-- Provider-neutral ledger for official API-backed photo sources.
-- Legacy Commons/Openverse/LOC/Pinterest rows remain in the existing tables.

CREATE TABLE IF NOT EXISTS recipe_image_review_multisource_candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id TEXT NOT NULL REFERENCES recipe_image_review_jobs(recipe_id) ON DELETE CASCADE,
    provider TEXT NOT NULL CHECK (provider IN ('pixabay', 'pexels', 'flickr')),
    provider_file_key TEXT NOT NULL,
    file_title TEXT NOT NULL,
    file_page_url TEXT NOT NULL,
    original_url TEXT NOT NULL,
    thumbnail_url TEXT,
    description TEXT,
    artist TEXT,
    credit TEXT,
    license_name TEXT NOT NULL,
    license_url TEXT NOT NULL,
    mime_type TEXT,
    width INTEGER,
    height INTEGER,
    download_allowed INTEGER NOT NULL DEFAULT 0 CHECK (download_allowed IN (0, 1)),
    review_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (review_status IN ('pending', 'accepted', 'rejected')),
    relevance_score INTEGER NOT NULL DEFAULT 0,
    match_reasons TEXT,
    discovered_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
    decided_at TEXT,
    UNIQUE (recipe_id, provider, provider_file_key)
);

CREATE INDEX IF NOT EXISTS idx_recipe_image_review_multisource_status
    ON recipe_image_review_multisource_candidates(recipe_id, review_status, relevance_score DESC, id);

CREATE INDEX IF NOT EXISTS idx_recipe_image_review_multisource_provider
    ON recipe_image_review_multisource_candidates(provider, recipe_id, review_status);
