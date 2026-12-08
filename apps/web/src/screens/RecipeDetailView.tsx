import { COPY, formatDifficulty, type Lang } from "../i18n";
import type { RecipeDetail } from "../lib/api";

export function RecipeDetailView({
  recipe,
  lang,
  excludedAllergens,
  onBack,
  onCook,
}: {
  recipe: RecipeDetail;
  lang: Lang;
  excludedAllergens: string[];
  onBack: () => void;
  onCook: () => void;
}) {
  const t = COPY[lang];
  const primaryTitle = lang === "ar" ? recipe.title_ar : recipe.title_fr;
  const secondaryTitle = lang === "ar" ? recipe.title_fr : recipe.title_ar;
  const description = lang === "ar" ? recipe.description_ar : recipe.description_fr;
  const allergenName = (id: string) => t.allergens.find((a) => a.id === id)?.label ?? id;
  const conflicts = (recipe.allergens ?? []).filter((id) => excludedAllergens.includes(id));

  return (
    <section className="detail-page">
      <button className="back-link" onClick={onBack}>
        {t.backResults}
      </button>
      <div className="detail-hero">
        <div>
          <p className="eyebrow">
            {t.verifiedRecipe} · {recipe.source_name ?? "Ntaybo"}
          </p>
          <h2>{primaryTitle}</h2>
          <p className="recipe-ar" dir={lang === "ar" ? "ltr" : "rtl"}>
            {secondaryTitle}
          </p>
          <p className="detail-description">{description}</p>
          <div className="detail-stats">
            <span>⏱ {recipe.prep_minutes + recipe.cook_minutes} min</span>
            <span>
              👥 {recipe.default_servings} {t.servings}
            </span>
            <span>◎ {formatDifficulty(recipe.difficulty, lang)}</span>
            {recipe.estimated_cost_tnd != null && (
              <span>≈ {recipe.estimated_cost_tnd.toFixed(1)} TND</span>
            )}
          </div>
        </div>
        <div className="detail-bowl">🍲</div>
      </div>
      {conflicts.length > 0 && (
        <div className="error-banner" role="alert">
          {t.allergensConflict(conflicts.map(allergenName).join(lang === "ar" ? "، " : ", "))}
        </div>
      )}
      <div className="allergen-box">
        <h3>{t.allergensHeading}</h3>
        {recipe.allergens === undefined ? (
          <p>{t.allergensUnknown}</p>
        ) : recipe.allergens.length === 0 ? (
          <p>{t.allergensNone}</p>
        ) : (
          <ul>
            {recipe.allergens.map((id) => (
              <li key={id}>{allergenName(id)}</li>
            ))}
          </ul>
        )}
        <small>{t.allergensCaution}</small>
      </div>
      <div className="detail-columns">
        <div>
          <h3>{t.ingredientsHeading}</h3>
          <ul className="ingredient-list">
            {recipe.ingredients.map((item) => (
              <li key={`${item.ingredient_id}-${item.quantity}`}>
                <span>
                  {item.quantity} {item.unit}
                </span>
                <strong>{item.ingredient_id.replace("ing_", "").replaceAll("_", " ")}</strong>
                {item.is_optional && <small>{t.optional}</small>}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3>{t.prepHeading}</h3>
          <ol className="step-list">
            {recipe.steps.map((step) => (
              <li key={step.step_number}>
                <span className="step-number">{step.step_number}</span>
                <div>
                  <p>{lang === "ar" ? step.instruction_ar : step.instruction_fr}</p>
                  {step.duration_minutes != null && <small>{t.approxMin(step.duration_minutes)}</small>}
                </div>
              </li>
            ))}
          </ol>
        </div>
      </div>
      <div className="cook-callout">
        <div>
          <p className="eyebrow">{t.cookModeEyebrow}</p>
          <h3>{t.cookModeTitle}</h3>
          <p>{t.cookModeText}</p>
        </div>
        <button className="primary-button" onClick={onCook}>
          {t.startCooking}
        </button>
      </div>
      {recipe.videos && recipe.videos.length > 0 && (
        <div className="video-note">
          🎥 {t.videoAvailable} {recipe.videos[0].title ?? t.watchVideo}
        </div>
      )}
    </section>
  );
}
