-- Cooking Assistant App — Initial PostgreSQL Schema (SDD v1.0 §12.1)

CREATE TABLE IF NOT EXISTS ingredients (
    id TEXT PRIMARY KEY,
    canonical_name TEXT NOT NULL UNIQUE,
    name_ar TEXT NOT NULL,
    name_fr TEXT NOT NULL,
    category TEXT NOT NULL,
    default_unit TEXT NOT NULL,
    is_pantry_staple BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ingredient_aliases (
    id SERIAL PRIMARY KEY,
    ingredient_id TEXT NOT NULL REFERENCES ingredients(id) ON DELETE CASCADE,
    alias TEXT NOT NULL,
    language TEXT NOT NULL, -- 'ar', 'fr', 'tn'
    dialect_or_region TEXT,
    normalized_alias TEXT NOT NULL,
    UNIQUE (language, normalized_alias)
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
    image_reference TEXT,
    image_source TEXT,
    image_license TEXT,
    source_name TEXT NOT NULL,
    source_url TEXT,
    review_status TEXT NOT NULL CHECK (review_status IN ('draft', 'reviewed', 'approved', 'rejected')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id SERIAL PRIMARY KEY,
    recipe_id TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    ingredient_id TEXT NOT NULL REFERENCES ingredients(id),
    quantity NUMERIC(10, 2),
    unit TEXT,
    is_optional BOOLEAN NOT NULL DEFAULT FALSE,
    preparation_note TEXT,
    sort_order INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS recipe_steps (
    id SERIAL PRIMARY KEY,
    recipe_id TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL CHECK (step_number > 0),
    instruction_ar TEXT NOT NULL,
    instruction_fr TEXT NOT NULL,
    duration_minutes INTEGER,
    image_reference TEXT,
    UNIQUE (recipe_id, step_number)
);

CREATE TABLE IF NOT EXISTS recipe_videos (
    id SERIAL PRIMARY KEY,
    recipe_id TEXT NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    platform TEXT NOT NULL DEFAULT 'youtube',
    external_video_id TEXT NOT NULL,
    canonical_url TEXT NOT NULL,
    title TEXT NOT NULL,
    channel_name TEXT NOT NULL,
    language TEXT NOT NULL,
    embed_allowed_status TEXT NOT NULL DEFAULT 'unknown',
    reviewed_at TIMESTAMPTZ,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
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

CREATE TABLE IF NOT EXISTS ingredient_price_observations (
    id SERIAL PRIMARY KEY,
    ingredient_id TEXT NOT NULL REFERENCES ingredients(id) ON DELETE CASCADE,
    region TEXT NOT NULL DEFAULT 'Tunisia',
    price NUMERIC(10, 3) NOT NULL,
    currency TEXT NOT NULL DEFAULT 'TND',
    unit TEXT NOT NULL,
    source TEXT NOT NULL,
    observed_at DATE NOT NULL
);
