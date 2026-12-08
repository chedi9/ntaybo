import { COPY, type Lang } from "../i18n";

export function Discovery({
  lang,
  excludedAllergens,
  onBrowse,
}: {
  lang: Lang;
  excludedAllergens: string[];
  onBrowse: (slug: string) => void;
}) {
  const t = COPY[lang];
  const excludedLabels = t.allergens.filter((a) => excludedAllergens.includes(a.id)).map((a) => a.label);
  return (
    <section className="discovery">
      <div className="section-heading">
        <div>
          <p className="eyebrow">{t.discoverEyebrow}</p>
          <h2>{t.discoverTitle}</h2>
        </div>
      </div>
      {excludedLabels.length > 0 && (
        <p className="panel-intro">
          {t.allergenLabel} {excludedLabels.join(lang === "ar" ? "، " : ", ")}
        </p>
      )}
      <div className="category-row">
        {t.categories.map((category, idx) => (
          <button
            type="button"
            className="category-chip"
            key={category}
            onClick={() => onBrowse(t.categorySlugs[idx])}
          >
            {category}
          </button>
        ))}
      </div>
    </section>
  );
}
