import { COPY, type Lang } from "../i18n";
import type { RecipeMatch } from "../lib/api";
import { RecipeCard } from "./RecipeCard";

export function Results({
  lang,
  results,
  onEdit,
  onOpen,
}: {
  lang: Lang;
  results: { now: RecipeMatch[]; soon: RecipeMatch[] };
  onEdit: () => void;
  onOpen: (id: string) => void;
}) {
  const t = COPY[lang];
  return (
    <section className="results">
      <div className="section-heading">
        <div>
          <p className="eyebrow">{t.resultsEyebrow}</p>
          <h2>{t.resultsTitle}</h2>
        </div>
        <button className="see-all" onClick={onEdit}>
          {t.editIngredients}
        </button>
      </div>
      {results.now.length === 0 && results.soon.length === 0 ? (
        <div className="empty-state">
          <span>🥣</span>
          <h3>{t.emptyTitle}</h3>
          <p>{t.emptyText}</p>
        </div>
      ) : (
        <>
          <div className="recipe-grid">
            {results.now.map((recipe) => (
              <RecipeCard recipe={recipe} lang={lang} key={recipe.recipe_id} onOpen={onOpen} />
            ))}
          </div>
          {results.soon.length > 0 && (
            <>
              <h3 className="subheading">{t.almostReady}</h3>
              <div className="recipe-grid">
                {results.soon.map((recipe) => (
                  <RecipeCard
                    recipe={recipe}
                    lang={lang}
                    key={recipe.recipe_id}
                    onOpen={onOpen}
                  />
                ))}
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
