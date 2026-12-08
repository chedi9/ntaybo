import type { FormEvent } from "react";
import { COPY, type Lang } from "../i18n";

export function Hero({
  lang,
  text,
  loading,
  onTextChange,
  onSubmit,
}: {
  lang: Lang;
  text: string;
  loading: boolean;
  onTextChange: (value: string) => void;
  onSubmit: (event: FormEvent) => void;
}) {
  const t = COPY[lang];
  return (
    <section className="hero compact-hero">
      <div className="hero-copy">
        <p className="eyebrow">{t.eyebrow}</p>
        <h1>
          {t.heroTitle1}
          <br />
          <em>{t.heroTitleEm}</em> {t.heroTitle2}
        </h1>
        <p className="hero-text">{t.heroText}</p>
        <form className="ingredient-form" onSubmit={onSubmit}>
          <label htmlFor="ingredients">{t.ingredientsLabel}</label>
          <textarea
            id="ingredients"
            value={text}
            onChange={(event) => onTextChange(event.target.value)}
            placeholder={t.placeholder}
            rows={3}
          />
          <button className="primary-button" disabled={loading || !text.trim()}>
            {loading ? t.analyzing : t.findRecipes}
          </button>
        </form>
      </div>
      <div className="hero-orbit" aria-hidden="true">
        <div className="dish">🍲</div>
        <span className="floating-card card-one">🍅 {lang === "ar" ? "طماطم" : "tomate"}</span>
        <span className="floating-card card-two">🌶️ {lang === "ar" ? "هريسة" : "harissa"}</span>
        <span className="floating-card card-three">🥚 {lang === "ar" ? "عظم" : "œuf"}</span>
      </div>
    </section>
  );
}
