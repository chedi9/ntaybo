-- Durable admin review state for recipe image candidates.
-- This migration creates workflow metadata only. It does not modify recipe images.

CREATE TABLE IF NOT EXISTS recipe_image_review_jobs (
    recipe_id TEXT PRIMARY KEY REFERENCES recipes(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'searching', 'reviewing', 'paused', 'accepted', 'exhausted', 'error')),
    search_query TEXT,
    search_continuation TEXT,
    last_error TEXT,
    created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
    updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
);

CREATE TABLE IF NOT EXISTS recipe_image_review_candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id TEXT NOT NULL REFERENCES recipe_image_review_jobs(recipe_id) ON DELETE CASCADE,
    provider TEXT NOT NULL DEFAULT 'wikimedia_commons'
        CHECK (provider = 'wikimedia_commons'),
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
    review_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (review_status IN ('pending', 'accepted', 'rejected')),
    discovered_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
    decided_at TEXT,
    UNIQUE (recipe_id, provider_file_key)
);

CREATE INDEX IF NOT EXISTS idx_recipe_image_review_jobs_status
    ON recipe_image_review_jobs(status, updated_at);

CREATE INDEX IF NOT EXISTS idx_recipe_image_review_candidates_status
    ON recipe_image_review_candidates(recipe_id, review_status, id);

-- Append-only decision/activity history. Candidate decisions are never overwritten
-- without a corresponding immutable event record.
CREATE TABLE IF NOT EXISTS recipe_image_review_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id TEXT NOT NULL REFERENCES recipe_image_review_jobs(recipe_id) ON DELETE CASCADE,
    candidate_id INTEGER REFERENCES recipe_image_review_candidates(id) ON DELETE SET NULL,
    action TEXT NOT NULL
        CHECK (action IN ('queued', 'candidate_discovered', 'accepted', 'rejected', 'paused', 'resumed', 'search_exhausted', 'error', 'reset')),
    details_json TEXT,
    created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
);

CREATE INDEX IF NOT EXISTS idx_recipe_image_review_events_recipe
    ON recipe_image_review_events(recipe_id, created_at DESC);
