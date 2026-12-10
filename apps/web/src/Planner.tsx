import { useEffect, useMemo, useRef, useState } from "react";
import { api, RecipeDetail } from "./lib/api";
import { Alt, Icon, IconName, Lang, Num } from "./ui";

/* Weekly meal planner (guest mode).
   - No backend exists for plans yet (SDD §8.1, docs/DECISIONS.md open item), so the plan is kept
     in this browser only. The storage shape is versioned so it can be migrated to an account later.
   - Costs are estimates: recipe estimate x household servings / recipe servings, shown with their
     assumptions and flagged as partial when some recipes have no estimate. */

type Meal = "breakfast" | "lunch" | "dinner";
const MEALS: Meal[] = ["breakfast", "lunch", "dinner"];
const MEAL_ICON: Record<Meal, IconName> = { breakfast: "coffee", lunch: "sun", dinner: "moon" };
const DAYS = 7;
const SLOT_COUNT = DAYS * MEALS.length;
const HOUSEHOLDS = [1, 2, 4] as const;
const STORAGE_KEY = "ntaybo.mealplan.v1";

type PlanState = { servings: number; budget: string; slots: Record<string, string> };
const EMPTY_PLAN: PlanState = { servings: 2, budget: "", slots: {} };

const slotKey = (day: number, meal: Meal) => `${day}:${meal}`;

function loadPlan(): PlanState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return EMPTY_PLAN;
    const parsed = JSON.parse(raw) as Partial<PlanState>;
    const servings = HOUSEHOLDS.includes(parsed.servings as 1 | 2 | 4) ? (parsed.servings as number) : 2;
    const slots: Record<string, string> = {};
    for (const [key, value] of Object.entries(parsed.slots ?? {})) {
      if (typeof value === "string" && /^[0-6]:(breakfast|lunch|dinner)$/.test(key)) slots[key] = value;
    }
    return { servings, budget: typeof parsed.budget === "string" ? parsed.budget : "", slots };
  } catch {
    return EMPTY_PLAN;
  }
}

const COPY = {
  fr: {
    eyebrow: "Planificateur",
    title: "Ma semaine",
    intro: "Organise tes repas du lundi au dimanche. Change un repas sans toucher au reste.",
    household: "Foyer",
    householdOptions: { 1: "Seul(e)", 2: "Couple", 4: "Famille" } as Record<number, string>,
    servingsPerMeal: (n: number) => `${n} portion${n > 1 ? "s" : ""} par repas`,
    budgetLabel: "Budget de la semaine (TND)",
    budgetHint: "Facultatif",
    meals: { breakfast: "Petit-déjeuner", lunch: "Déjeuner", dinner: "Dîner" } as Record<Meal, string>,
    add: "Ajouter",
    change: "Changer",
    remove: "Retirer",
    unavailable: "Recette indisponible",
    plannedCount: (n: number) => `${n} / ${SLOT_COUNT} repas planifiés`,
    estimateTotal: "Coût estimé de la semaine",
    partial: (n: number) => `Total partiel : ${n} repas sans estimation.`,
    noMeals: "Ajoute un premier repas pour voir une estimation.",
    remaining: (v: string) => `Il reste ≈ ${v} TND sur ton budget`,
    over: (v: string) => `Dépassement d'environ ${v} TND`,
    assumptions:
      "Estimations indicatives : coût d'une recette × portions du foyer ÷ portions de la recette, d'après des prix moyens. Les prix réels varient.",
    clear: "Vider la semaine",
    clearConfirm: "Confirmer : tout effacer ?",
    pickerTitle: "Choisir une recette",
    pickerFor: (day: string, meal: string) => `${day} · ${meal}`,
    search: "Rechercher une recette",
    close: "Fermer",
    loading: "Chargement des recettes…",
    loadError: "Impossible de charger les recettes. Vérifie ta connexion puis réessaie.",
    retry: "Réessayer",
    noResults: "Aucune recette ne correspond.",
    selected: "Choisie",
    min: "min",
    dayCost: "Jour",
    addLabel: (meal: string, day: string) => `Ajouter : ${meal}, ${day}`,
    changeLabel: (title: string, meal: string, day: string) => `Changer ${title} (${meal}, ${day})`,
    removeLabel: (title: string, meal: string, day: string) => `Retirer ${title} (${meal}, ${day})`,
    locale: "fr-FR",
  },
  ar: {
    eyebrow: "المخطّط",
    title: "جمعتي",
    intro: "نظّم أكلاتك من الاثنين للأحد. بدّل أكلة وحدة من غير ما تلمس الباقي.",
    household: "العايلة",
    householdOptions: { 1: "وحدي", 2: "زوز", 4: "عايلة" } as Record<number, string>,
    servingsPerMeal: (n: number) => `${n} ${n > 1 ? "حصص" : "حصة"} في الأكلة`,
    budgetLabel: "ميزانية الجمعة (دينار)",
    budgetHint: "اختياري",
    meals: { breakfast: "فطور", lunch: "غداء", dinner: "عشاء" } as Record<Meal, string>,
    add: "زيد",
    change: "بدّل",
    remove: "انحّي",
    unavailable: "الوصفة غير متوفّرة",
    plannedCount: (n: number) => `${n} / ${SLOT_COUNT} أكلة مبرمجة`,
    estimateTotal: "الكلفة التقديرية للجمعة",
    partial: (n: number) => `المجموع ناقص: ${n} أكلات بلا تقدير.`,
    noMeals: "زيد أكلة أولى باش تشوف التقدير.",
    remaining: (v: string) => `باقي لك تقريباً ${v} دينار من الميزانية`,
    over: (v: string) => `تعدّيت الميزانية بحوالي ${v} دينار`,
    assumptions:
      "تقديرات للإرشاد فقط: كلفة الوصفة × حصص العايلة ÷ حصص الوصفة، على أساس أسعار متوسّطة. الأسعار الحقيقية تتبدّل.",
    clear: "فرّغ الجمعة",
    clearConfirm: "تأكيد: نمسح الكل؟",
    pickerTitle: "اختار وصفة",
    pickerFor: (day: string, meal: string) => `${day} · ${meal}`,
    search: "ابحث عن وصفة",
    close: "إغلاق",
    loading: "جاري تحميل الوصفات…",
    loadError: "تعذّر تحميل الوصفات. تثبّت من الاتصال وعاود.",
    retry: "عاود",
    noResults: "ما فمّا حتى وصفة مطابقة.",
    selected: "مختارة",
    min: "دق",
    dayCost: "اليوم",
    addLabel: (meal: string, day: string) => `زيد: ${meal}، ${day}`,
    changeLabel: (title: string, meal: string, day: string) => `بدّل ${title} (${meal}، ${day})`,
    removeLabel: (title: string, meal: string, day: string) => `انحّي ${title} (${meal}، ${day})`,
    locale: "ar-TN",
  },
} as const;

const money = (value: number) => value.toFixed(1);

export function Planner({ lang }: { lang: Lang }) {
  const t = COPY[lang];
  const [plan, setPlan] = useState<PlanState>(loadPlan);
  const [recipes, setRecipes] = useState<RecipeDetail[] | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [picker, setPicker] = useState<{ day: number; meal: Meal } | null>(null);
  const [query, setQuery] = useState("");
  const [confirmClear, setConfirmClear] = useState(false);
  const dialogRef = useRef<HTMLDialogElement>(null);

  const dayNames = useMemo(() => {
    const fmt = new Intl.DateTimeFormat(t.locale, { weekday: "long" });
    // 1 Jan 2024 is a Monday; Tunisia's week runs Monday to Sunday.
    return Array.from({ length: DAYS }, (_, i) => fmt.format(new Date(2024, 0, 1 + i)));
  }, [t.locale]);

  function loadRecipes() {
    setLoadError(false);
    api
      .listRecipes()
      .then((data) => setRecipes(data.items))
      .catch(() => setLoadError(true));
  }

  useEffect(loadRecipes, []);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(plan));
    } catch {
      /* storage can be blocked (private mode); the planner still works for this visit */
    }
  }, [plan]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (picker && !dialog.open) dialog.showModal();
    if (!picker && dialog.open) dialog.close();
  }, [picker]);

  useEffect(() => {
    if (!confirmClear) return;
    const timer = window.setTimeout(() => setConfirmClear(false), 4000);
    return () => window.clearTimeout(timer);
  }, [confirmClear]);

  const byId = useMemo(() => new Map((recipes ?? []).map((r) => [r.id, r])), [recipes]);

  const costOf = (recipe: RecipeDetail): number | null =>
    recipe.estimated_cost_tnd != null
      ? (recipe.estimated_cost_tnd * plan.servings) / Math.max(recipe.default_servings, 1)
      : null;

  const title = (r: RecipeDetail) => (lang === "ar" ? r.title_ar : r.title_fr);
  const altTitle = (r: RecipeDetail) => (lang === "ar" ? r.title_fr : r.title_ar);

  // Totals: only recipes that are resolved count; unknown costs make the total "partial".
  const stats = useMemo(() => {
    let planned = 0;
    let total = 0;
    let withoutEstimate = 0;
    const perDay = Array<number>(DAYS).fill(0);
    const perDayUnknown = Array<number>(DAYS).fill(0);
    for (let d = 0; d < DAYS; d++) {
      for (const meal of MEALS) {
        const id = plan.slots[slotKey(d, meal)];
        if (!id) continue;
        planned += 1;
        const recipe = byId.get(id);
        const cost = recipe?.estimated_cost_tnd != null
          ? (recipe.estimated_cost_tnd * plan.servings) / Math.max(recipe.default_servings, 1)
          : null;
        if (cost == null) {
          withoutEstimate += 1;
          perDayUnknown[d] += 1;
        } else {
          total += cost;
          perDay[d] += cost;
        }
      }
    }
    return { planned, total, withoutEstimate, perDay, perDayUnknown };
  }, [plan, byId]);

  const budget = Number.parseFloat(plan.budget.replace(",", "."));
  const hasBudget = Number.isFinite(budget) && budget > 0;
  const difference = hasBudget ? budget - stats.total : 0;
  const pct = hasBudget ? Math.min(100, Math.round((stats.total / budget) * 100)) : 0;

  function choose(recipeId: string) {
    if (!picker) return;
    setPlan((p) => ({ ...p, slots: { ...p.slots, [slotKey(picker.day, picker.meal)]: recipeId } }));
    setPicker(null);
    setQuery("");
  }

  function removeSlot(day: number, meal: Meal) {
    setPlan((p) => {
      const slots = { ...p.slots };
      delete slots[slotKey(day, meal)];
      return { ...p, slots };
    });
  }

  function openPicker(day: number, meal: Meal) {
    setQuery("");
    setPicker({ day, meal });
  }

  const filtered = (recipes ?? []).filter((r) => {
    const q = query.trim().toLowerCase();
    return !q || r.title_fr.toLowerCase().includes(q) || r.title_ar.toLowerCase().includes(q);
  });
  const currentId = picker ? plan.slots[slotKey(picker.day, picker.meal)] : undefined;

  return (
    <section className="planner" aria-labelledby="planner-title">
      <div className="section-heading planner-heading">
        <div>
          <p className="eyebrow">{t.eyebrow}</p>
          <h2 id="planner-title">{t.title}</h2>
          <p className="panel-intro">{t.intro}</p>
        </div>
        <button
          type="button"
          className="btn btn-text"
          disabled={stats.planned === 0}
          onClick={() => {
            if (!confirmClear) return setConfirmClear(true);
            setPlan((p) => ({ ...p, slots: {} }));
            setConfirmClear(false);
          }}
          aria-live="polite"
        >
          <Icon name={confirmClear ? "alert" : "x"} />
          {confirmClear ? t.clearConfirm : t.clear}
        </button>
      </div>

      {loadError && (
        <div className="error-banner" role="alert">
          <Icon name="alert" />
          <span>{t.loadError}</span>
          <button type="button" className="btn btn-secondary btn-sm" onClick={loadRecipes}>
            {t.retry}
          </button>
        </div>
      )}

      <div className="planner-controls">
        <div className="control-card" role="group" aria-labelledby="household-label">
          <p className="field-label" id="household-label">
            {t.household}
          </p>
          <div className="pill-row">
            {HOUSEHOLDS.map((n) => (
              <button
                type="button"
                key={n}
                className="pill"
                aria-pressed={plan.servings === n}
                onClick={() => setPlan((p) => ({ ...p, servings: n }))}
              >
                {plan.servings === n && <Icon name="check" />}
                {t.householdOptions[n]}
              </button>
            ))}
          </div>
          <p className="field-hint">{t.servingsPerMeal(plan.servings)}</p>
        </div>
        <div className="control-card">
          <label className="field-label" htmlFor="budget">
            {t.budgetLabel}
          </label>
          <input
            id="budget"
            className="input"
            type="number"
            inputMode="decimal"
            min={0}
            step="1"
            value={plan.budget}
            onChange={(e) => setPlan((p) => ({ ...p, budget: e.target.value }))}
          />
          <p className="field-hint">{t.budgetHint}</p>
        </div>
        <div className="control-card summary-card">
          <p className="field-label">{t.estimateTotal}</p>
          <p className="summary-total">
            <Num>≈ {money(stats.total)} TND</Num>
          </p>
          <p className="field-hint">{t.plannedCount(stats.planned)}</p>
          {hasBudget && (
            <>
              <div
                className="meter"
                role="progressbar"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={pct}
                aria-label={t.estimateTotal}
              >
                <span style={{ inlineSize: `${pct}%` }} />
              </div>
              <p className={`budget-line${difference < 0 ? " is-over" : ""}`}>
                <Icon name={difference < 0 ? "alert" : "checkCircle"} />
                {difference < 0 ? t.over(money(-difference)) : t.remaining(money(difference))}
              </p>
            </>
          )}
          {stats.planned === 0 && <p className="field-hint">{t.noMeals}</p>}
          {stats.withoutEstimate > 0 && <p className="field-hint">{t.partial(stats.withoutEstimate)}</p>}
        </div>
      </div>
      <p className="assumptions">
        <Icon name="calendar" />
        {t.assumptions}
      </p>

      <ol className="plan-grid">
        {dayNames.map((dayName, d) => (
          <li className="day-card" key={d}>
            <header className="day-head">
              <h3>{dayName}</h3>
              {stats.perDay[d] > 0 && (
                <span className="day-cost">
                  <Num>≈ {money(stats.perDay[d])} TND</Num>
                  {stats.perDayUnknown[d] > 0 ? " +" : ""}
                </span>
              )}
            </header>
            <ul className="slot-list">
              {MEALS.map((meal) => {
                const id = plan.slots[slotKey(d, meal)];
                const recipe = id ? byId.get(id) : undefined;
                const mealLabel = t.meals[meal];
                if (!id) {
                  return (
                    <li key={meal}>
                      <button
                        type="button"
                        className="slot slot-empty"
                        onClick={() => openPicker(d, meal)}
                        aria-label={t.addLabel(mealLabel, dayName)}
                      >
                        <span className="slot-meal">
                          <Icon name={MEAL_ICON[meal]} />
                          {mealLabel}
                        </span>
                        <span className="slot-add">
                          <Icon name="plus" />
                          {t.add}
                        </span>
                      </button>
                    </li>
                  );
                }
                const name = recipe ? title(recipe) : t.unavailable;
                const cost = recipe ? costOf(recipe) : null;
                return (
                  <li key={meal} className="slot slot-filled">
                    <p className="slot-meal">
                      <Icon name={MEAL_ICON[meal]} />
                      {mealLabel}
                    </p>
                    <p className="slot-title">{recipes === null && !loadError ? "…" : name}</p>
                    {recipe && (
                      <p className="slot-meta">
                        <Num>
                          {recipe.prep_minutes + recipe.cook_minutes} {t.min}
                        </Num>
                        {cost != null && (
                          <>
                            {" · "}
                            <Num>≈ {money(cost)} TND</Num>
                          </>
                        )}
                      </p>
                    )}
                    <div className="slot-actions">
                      {recipe && (
                        <button
                          type="button"
                          className="btn-text btn-xs"
                          onClick={() => openPicker(d, meal)}
                          aria-label={t.changeLabel(name, mealLabel, dayName)}
                        >
                          <Icon name="swap" />
                          {t.change}
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn-text btn-xs"
                        onClick={() => removeSlot(d, meal)}
                        aria-label={t.removeLabel(name, mealLabel, dayName)}
                      >
                        <Icon name="x" />
                        {t.remove}
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          </li>
        ))}
      </ol>

      <dialog
        ref={dialogRef}
        className="sheet"
        aria-labelledby="picker-title"
        dir={lang === "ar" ? "rtl" : "ltr"}
        lang={lang}
        onClose={() => setPicker(null)}
        onClick={(e) => {
          if (e.target === dialogRef.current) setPicker(null);
        }}
      >
        {picker && (
          <div className="sheet-body">
            <div className="sheet-head">
              <div>
                <h2 id="picker-title">{t.pickerTitle}</h2>
                <p className="field-hint">{t.pickerFor(dayNames[picker.day], t.meals[picker.meal])}</p>
              </div>
              <button type="button" className="icon-btn" onClick={() => setPicker(null)} aria-label={t.close}>
                <Icon name="x" />
              </button>
            </div>
            <label className="visually-hidden" htmlFor="picker-search">
              {t.search}
            </label>
            <input
              id="picker-search"
              className="input"
              type="search"
              placeholder={t.search}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <div className="sheet-list">
              {recipes === null && !loadError && <p className="field-hint">{t.loading}</p>}
              {loadError && <p className="field-hint">{t.loadError}</p>}
              {recipes !== null && filtered.length === 0 && <p className="field-hint">{t.noResults}</p>}
              <ul>
                {filtered.map((r) => {
                  const cost = costOf(r);
                  const isCurrent = r.id === currentId;
                  return (
                    <li key={r.id}>
                      <button
                        type="button"
                        className={`pick-row${isCurrent ? " selected" : ""}`}
                        aria-pressed={isCurrent}
                        onClick={() => choose(r.id)}
                      >
                        <span className="pick-main">
                          <strong>{title(r)}</strong>
                          <small>
                            <Alt lang={lang}>{altTitle(r)}</Alt>
                          </small>
                        </span>
                        <span className="pick-meta">
                          <Num>
                            {r.prep_minutes + r.cook_minutes} {t.min}
                          </Num>
                          {cost != null && (
                            <Num>
                              ≈ {money(cost)} TND
                            </Num>
                          )}
                          {isCurrent && (
                            <span className="count-badge">
                              <Icon name="check" />
                              {t.selected}
                            </span>
                          )}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          </div>
        )}
      </dialog>
    </section>
  );
}
