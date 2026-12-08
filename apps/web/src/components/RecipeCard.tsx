import { COPY, formatDifficulty, type Lang } from "../i18n";
import type { RecipeMatch } from "../lib/api";

export function RecipeCard({
  recipe,
  lang,
  onOpen,
}: {
  recipe: RecipeMatch;
  lang: Lang;
  onOpen: (id: string) => void;
}) {
  const t = COPY[lang];
  const primaryTitle = lang === "ar" ? recipe.title_ar : recipe.title_fr;
  const secondaryTitle = lang === "ar" ? recipe.title_fr : recipe.title_ar;
  const missingNames = recipe.missing_ingredients
    .map((item) => (lang === "ar" ? item.name_ar : item.name_fr))
    .join("، ");

  return (
    <article className="recipe-card">
      <div className="recipe-icon">🍲</div>
      <div className="recipe-content">
        <p className="recipe-kicker">
          {recipe.total_minutes} min · {formatDifficulty(recipe.difficulty, lang)}
        </p>
        <h3>{primaryTitle}</h3>
        <p className="recipe-ar" dir={lang === "ar" ? "ltr" : "rtl"}>
          {secondaryTitle}
        </p>
        <p className="recipe-explanation">{recipe.explanation}</p>
        {recipe.missing_ingredients.length > 0 && (
          <p className="missing">
            {t.toAdd} {missingNames}
          </p>
        )}
        <div className="recipe-meta">
          <span>
            {recipe.default_servings} {t.servings}
          </span>
          {recipe.estimated_cost_tnd != null && (
            <span>≈ {recipe.estimated_cost_tnd.toFixed(1)} TND</span>
          )}
        </div>
        <button className="recipe-link" onClick={() => onOpen(recipe.recipe_id)}>
          {t.viewRecipe}
        </button>
      </div>
    </article>
  );
}
