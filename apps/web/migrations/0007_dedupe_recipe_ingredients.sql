-- Deduplicate recipe_ingredients rows that could be inserted multiple times
-- because 0001_initial_schema.sql used AUTOINCREMENT without a UNIQUE constraint.

DELETE FROM recipe_ingredients
WHERE id NOT IN (
  SELECT MIN(id)
  FROM recipe_ingredients
  GROUP BY recipe_id, ingredient_id, quantity, unit, is_optional, sort_order
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_recipe_ingredients_unique
ON recipe_ingredients(recipe_id, ingredient_id, sort_order);
