-- Ntaybo — Cloudflare D1 (SQLite) Initial Schema
-- Adapted from kitchen-data-factory/database/migrations/001_initial_schema.sql

CREATE TABLE IF NOT EXISTS ingredients (
    id TEXT PRIMARY KEY,
    canonical_name TEXT NOT NULL UNIQUE,
    name_ar TEXT NOT NULL,
    name_fr TEXT NOT NULL,
    category TEXT NOT NULL,
    default_unit TEXT NOT NULL,
    is_pantry_staple INTEGER NOT NULL DEFAULT 0 CHECK (is_pantry_staple IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
    updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
);

CREATE TABLE IF NOT EXISTS ingredient_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ingredient_id TEXT NOT NULL REFERENCES ingredients(id) ON DELETE CASCADE,
    alias TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'tn', -- 'ar', 'fr', 'tn'
    dialect_or_region TEXT,
    normalized_alias TEXT NOT NULL,
    UNIQUE (ingredient_id, normalized_alias)
);

CREATE TABLE IF NOT EXISTS allergens (
    id TEXT PRIMARY KEY,
    canonical_code TEXT NOT NULL UNIQUE,
    name_ar TEXT NOT NULL,
    name_fr TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ingredient_allergens (
    ingredient_id TEXT NOT NULL REFERENCES ingredients(id) ON DELETE CASCADE,
    allergen_id TEXT NOT NULL REFERENCES allergens(id) ON DELETE CASCADE,
    PRIMARY KEY (ingredient_id, allergen_id)
);

CREATE TABLE IF NOT EXISTS recipes (
    id TEXT PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    title_ar TEXT NOT NULL,
    title_fr TEXT NOT NULL,
    description_ar TEXT NOT NULL,
    description_fr TEXT NOT NULL,
    cuisine TEXT NOT NULL,
    difficulty TEXT NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
    prep_minutes INTEGER NOT NULL CHECK (prep_minutes >= 0),
    cook_minutes INTEGER NOT NULL CHECK (cook_minutes >= 0),
    default_servings INTEGER NOT NULL CHECK (default_servings > 0),
    estimated_cost_tnd REAL,
    cost_note TEXT,
    image_reference TEXT,
    image_source TEXT,
    image_license TEXT,
    source_name TEXT NOT NULL,
    source_url TEXT,
    review_status TEXT NOT NULL CHECK (review_status IN ('draft', 'reviewed', 'approved', 'rejected')),
    created_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP),
    updated_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP)
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    ingredient_id TEXT NOT NULL REFERENCES ingredients(id),
    quantity REAL,
    unit TEXT,
    is_optional INTEGER NOT NULL DEFAULT 0 CHECK (is_optional IN (0, 1)),
    preparation_note TEXT,
    sort_order INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS recipe_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL CHECK (step_number > 0),
    instruction_ar TEXT NOT NULL,
    instruction_fr TEXT NOT NULL,
    duration_minutes INTEGER,
    image_reference TEXT,
    UNIQUE (recipe_id, step_number)
);

CREATE TABLE IF NOT EXISTS recipe_videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    platform TEXT NOT NULL DEFAULT 'youtube',
    external_video_id TEXT NOT NULL,
    canonical_url TEXT NOT NULL,
    title TEXT NOT NULL,
    channel_name TEXT NOT NULL,
    language TEXT NOT NULL,
    embed_allowed_status TEXT NOT NULL DEFAULT 'unknown',
    reviewed_at TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS recipe_categories (
    id TEXT PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    name_ar TEXT NOT NULL,
    name_fr TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recipe_category_links (
    recipe_id TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    category_id TEXT NOT NULL REFERENCES recipe_categories(id) ON DELETE CASCADE,
    PRIMARY KEY (recipe_id, category_id)
);

CREATE TABLE IF NOT EXISTS recipe_diet_tags (
    recipe_id TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,
    verification_status TEXT NOT NULL CHECK (verification_status IN ('unverified', 'verified')),
    PRIMARY KEY (recipe_id, tag)
);

CREATE INDEX IF NOT EXISTS idx_ingredients_category ON ingredients(category);
CREATE INDEX IF NOT EXISTS idx_ingredient_aliases_ingredient_id ON ingredient_aliases(ingredient_id);
CREATE INDEX IF NOT EXISTS idx_ingredient_aliases_normalized ON ingredient_aliases(normalized_alias);
CREATE INDEX IF NOT EXISTS idx_recipes_review_status ON recipes(review_status);
CREATE INDEX IF NOT EXISTS idx_recipe_ingredients_recipe_id ON recipe_ingredients(recipe_id);
CREATE INDEX IF NOT EXISTS idx_recipe_steps_recipe_id ON recipe_steps(recipe_id);
