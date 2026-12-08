import { COPY, type Lang } from "../i18n";
import type { Candidate } from "../lib/api";

export function Confirmation({
  lang,
  candidates,
  selected,
  excludedAllergens,
  manualQuery,
  loading,
  stale,
  onToggleCandidate,
  onManualQueryChange,
  onAddManual,
  onToggleAllergen,
  onSearch,
}: {
  lang: Lang;
  candidates: Candidate[];
  selected: string[];
  excludedAllergens: string[];
  manualQuery: string;
  loading: boolean;
  stale: boolean;
  onToggleCandidate: (id: string) => void;
  onManualQueryChange: (value: string) => void;
  onAddManual: () => void;
  onToggleAllergen: (id: string) => void;
  onSearch: () => void;
}) {
  const t = COPY[lang];
  return (
    <section className="confirmation panel">
      <div className="section-heading">
        <div>
          <p className="eyebrow">{t.step2}</p>
          <h2>{t.confirmTitle}</h2>
        </div>
        <span className="count-badge">{t.selectedCount(selected.length)}</span>
      </div>
      <p className="panel-intro">{t.confirmIntro}</p>
      <div className="candidate-grid">
        {candidates.map((candidate) => (
          <button
            type="button"
            className={`candidate ${selected.includes(candidate.ingredient_id) ? "selected" : ""}`}
            key={candidate.ingredient_id}
            aria-pressed={selected.includes(candidate.ingredient_id)}
            disabled={loading}
            onClick={() => onToggleCandidate(candidate.ingredient_id)}
          >
            <span className="check">
              {selected.includes(candidate.ingredient_id) ? "✓" : ""}
            </span>
            <span>
              <strong>{lang === "ar" ? candidate.name_ar : candidate.name_fr}</strong>
              <small dir={lang === "ar" ? "ltr" : "rtl"}>
                {lang === "ar" ? candidate.name_fr : candidate.name_ar}
              </small>
            </span>
          </button>
        ))}
      </div>
      <div className="manual-row">
        <input
          type="text"
          value={manualQuery}
          onChange={(e) => onManualQueryChange(e.target.value)}
          placeholder={t.addIngredientPlaceholder}
          aria-label={t.addIngredientPlaceholder}
        />
        <button type="button" className="secondary-button" onClick={onAddManual} disabled={loading || !manualQuery.trim()}>
          {t.addIngredientBtn}
        </button>
      </div>
      <div className="allergen-filter">
        <p className="panel-intro">{t.allergenLabel}</p>
        <div className="category-row">
          {t.allergens.map((a) => (
            <button
              type="button"
              key={a.id}
              className={`category-chip ${excludedAllergens.includes(a.id) ? "selected" : ""}`}
              aria-pressed={excludedAllergens.includes(a.id)}
              disabled={loading}
              onClick={() => onToggleAllergen(a.id)}
            >
              {excludedAllergens.includes(a.id) ? "✓ " : ""}{a.label}
            </button>
          ))}
        </div>
      </div>
      {stale && <p className="panel-intro" role="status">{t.searchAgain}</p>}
      <button
        className="primary-button"
        onClick={onSearch}
        disabled={loading || !selected.length}
      >
        {loading ? t.searching : t.seeRecipes}
      </button>
    </section>
  );
}
