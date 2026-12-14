-- Add transparent relevance metadata to both candidate ledgers.
-- Scores are heuristics for ordering only; administrators still inspect every image.
ALTER TABLE recipe_image_review_candidates ADD COLUMN relevance_score INTEGER NOT NULL DEFAULT 0;
ALTER TABLE recipe_image_review_candidates ADD COLUMN match_reasons TEXT;
ALTER TABLE recipe_image_review_external_candidates ADD COLUMN relevance_score INTEGER NOT NULL DEFAULT 0;
ALTER TABLE recipe_image_review_external_candidates ADD COLUMN match_reasons TEXT;
