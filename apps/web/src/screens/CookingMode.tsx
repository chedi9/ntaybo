import { useState } from "react";
import { COPY, type Lang } from "../i18n";
import type { RecipeDetail } from "../lib/api";

export function CookingMode({
  recipe,
  lang,
  onExit,
}: {
  recipe: RecipeDetail;
  lang: Lang;
  onExit: () => void;
}) {
  const t = COPY[lang];
  const [step, setStep] = useState(0);
  const current = recipe.steps[step];
  const primaryInstruction = lang === "ar" ? current.instruction_ar : current.instruction_fr;
  const secondaryInstruction = lang === "ar" ? current.instruction_fr : current.instruction_ar;

  return (
    <section className="cooking-mode">
      <div className="cooking-top">
        <button className="back-link" onClick={onExit}>
          {t.exitCooking}
        </button>
        <span>
          {step + 1} / {recipe.steps.length}
        </span>
      </div>
      <div className="progress-track">
        <span style={{ width: `${((step + 1) / recipe.steps.length) * 100}%` }} />
      </div>
      <div className="cooking-card">
        <p className="eyebrow">{lang === "ar" ? recipe.title_ar : recipe.title_fr}</p>
        <div className="cooking-step-number">{current.step_number}</div>
        <h2>{primaryInstruction}</h2>
        <p className="recipe-ar cooking-ar" dir={lang === "ar" ? "ltr" : "rtl"}>
          {secondaryInstruction}
        </p>
        {current.duration_minutes != null && (
          <div className="timer-hint">{t.timerHint(current.duration_minutes)}</div>
        )}
        <div className="cooking-actions">
          <button
            className="secondary-button"
            onClick={() => setStep((value) => Math.max(0, value - 1))}
            disabled={step === 0}
          >
            {t.prevStep}
          </button>
          {step < recipe.steps.length - 1 ? (
            <button className="primary-button" onClick={() => setStep((value) => value + 1)}>
              {t.nextStep}
            </button>
          ) : (
            <button className="primary-button" onClick={onExit}>
              {t.finishRecipe}
            </button>
          )}
        </div>
      </div>
    </section>
  );
}
