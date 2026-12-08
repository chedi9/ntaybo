import { FormEvent, StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { api, Candidate, RecipeDetail, RecipeMatch } from "./lib/api";
import "./styles.css";

type Lang = "fr" | "ar";

const COPY = {
  fr: {
    langSwitch: "عربي",
    signIn: "Se connecter",
    eyebrow: "Ton assistant cuisine, version tunisienne",
    heroTitle1: "Qu'est-ce qu'on",
    heroTitleEm: "cuisine",
    heroTitle2: "aujourd'hui ?",
    heroText:
      "Écris ce que tu as dans ta cuisine, en français ou en arabe. On vérifie ensemble les ingrédients avant de chercher.",
    ingredientsLabel: "Mes ingrédients",
    placeholder: "Ex. J'ai des pommes de terre, des œufs et un peu de harissa…",
    analyzing: "Analyse…",
    findRecipes: "Trouver mes recettes →",
    apiError: "Impossible de contacter l'API. Réessaie dans un instant.",
    matchError: "La recherche de recettes a échoué. Réessaie dans un instant.",
    recipeError: "Impossible de charger cette recette.",
    step2: "Étape 2",
    confirmTitle: "On a bien compris ?",
    selectedCount: (n: number) => `${n} sélectionné${n > 1 ? "s" : ""}`,
    confirmIntro: "Décoche ce qui ne correspond pas, puis lance la recherche.",
    searching: "Recherche…",
    seeRecipes: "Voir les recettes →",
    resultsEyebrow: "Résultats",
    resultsTitle: "Ce que tu peux cuisiner",
    editIngredients: "Modifier mes ingrédients",
    emptyTitle: "Pas encore de recette",
    emptyText: "Essaie d'ajouter un ingrédient ou d'écrire une description différente.",
    almostReady: "Presque prêt",
    discoverEyebrow: "À découvrir",
    discoverTitle: "Selon ton envie",
    categories: ["Rapide", "Tunisien", "Petit budget", "Desserts"],
    categorySlugs: ["quick_meals", "traditional", "budget_friendly", "desserts"],
    allergenLabel: "Exclure des allergènes :",
    allergensHeading: "Allergènes",
    allergensNone: "Aucun allergène enregistré pour cette recette.",
    allergensUnknown: "Information sur les allergènes indisponible.",
    allergensCaution: "Vérifie toujours les étiquettes de tes produits.",
    allergensConflict: (list: string) => `Attention : cette recette contient un allergène que tu as exclu (${list}).`,
    searchAgain: "Ta sélection a changé. Relance la recherche.",
    allergens: [
      { id: "eggs", label: "Œufs" },
      { id: "fish", label: "Poisson" },
      { id: "dairy", label: "Lait" },
      { id: "gluten", label: "Gluten" },
    ],
    addIngredientPlaceholder: "Ajouter un ingrédient (ex. poivron)…",
    addIngredientBtn: "Ajouter",
    easy: "Facile",
    medium: "Moyen",
    hard: "Difficile",
    toAdd: "À ajouter :",
    servings: "portions",
    viewRecipe: "Voir la recette →",
    backResults: "← Retour aux résultats",
    verifiedRecipe: "Recette vérifiée",
    ingredientsHeading: "Ingrédients",
    prepHeading: "Préparation",
    optional: "optionnel",
    approxMin: (m: number) => `Environ ${m} min`,
    cookModeEyebrow: "Mode cuisine",
    cookModeTitle: "On cuisine ensemble, étape par étape.",
    cookModeText: "Garde l'écran ouvert et avance à ton rythme.",
    startCooking: "Commencer à cuisiner →",
    videoAvailable: "Vidéo disponible :",
    watchVideo: "Voir la vidéo",
    exitCooking: "← Quitter le mode cuisine",
    timerHint: (m: number) => `⏱ Environ ${m} minutes`,
    prevStep: "← Précédente",
    nextStep: "Étape suivante →",
    finishRecipe: "Terminer la recette ✓",
  },
  ar: {
    langSwitch: "FR",
    signIn: "تسجيل الدخول",
    eyebrow: "مساعدك في المطبخ، على الطريقة التونسية",
    heroTitle1: "شنوّة باش",
    heroTitleEm: "نطيبو",
    heroTitle2: "اليوم؟",
    heroText:
      "اكتب المكوّنات اللي عندك في الكوجينة بالعربي ولا بالفرنسي، ونثبّتو مع بعضنا قبل ما نطلّعو الوصفات.",
    ingredientsLabel: "مكوّناتي",
    placeholder: "مثال: عندي بطاطا وعظم وشوية هريسة…",
    analyzing: "جاري التحليل…",
    findRecipes: "ابحث عن الوصفات ←",
    apiError: "تعذّر الاتصال بالخادم. حاول مرة أخرى بعد لحظة.",
    matchError: "تعذّر البحث عن الوصفات. حاول مرة أخرى.",
    recipeError: "تعذّر تحميل هذه الوصفة.",
    step2: "المرحلة 2",
    confirmTitle: "فهمناك بالصحيح؟",
    selectedCount: (n: number) => `${n} مختار`,
    confirmIntro: "انحي اللي ما عندكش، وبعدها ابدأ البحث.",
    searching: "جاري البحث…",
    seeRecipes: "عرض الوصفات ←",
    resultsEyebrow: "النتائج",
    resultsTitle: "شنوّة تنجم تطيّب",
    editIngredients: "تعديل المكوّنات",
    emptyTitle: "ما فمّاش وصفة حالياً",
    emptyText: "جرّب تزيد مكوّن ولا تكتب وصف مختلف.",
    almostReady: "قريب برشا",
    discoverEyebrow: "اكتشف",
    discoverTitle: "حسب ذوقك",
    categories: ["سريع", "تونسي", "اقتصادي", "حلويات"],
    categorySlugs: ["quick_meals", "traditional", "budget_friendly", "desserts"],
    allergenLabel: "استبعاد الحساسية:",
    allergensHeading: "مسببات الحساسية",
    allergensNone: "ما فمّا حتى مسبب حساسية مسجّل في الوصفة هاذي.",
    allergensUnknown: "المعلومة على مسببات الحساسية موش متوفّرة.",
    allergensCaution: "ديما ثبّت في المكوّنات المكتوبة على المنتجات.",
    allergensConflict: (list: string) => `رد بالك: الوصفة فيها مسبب حساسية استبعدتو (${list}).`,
    searchAgain: "الاختيار تبدّل. عاود البحث.",
    allergens: [
      { id: "eggs", label: "عظم / بيض" },
      { id: "fish", label: "حوت / سمك" },
      { id: "dairy", label: "حليب / أجبان" },
      { id: "gluten", label: "غلوتين" },
    ],
    addIngredientPlaceholder: "زيد مكوّن (مثال: فلفل)…",
    addIngredientBtn: "إضافة",
    easy: "سهل",
    medium: "متوسط",
    hard: "صعب",
    toAdd: "ناقصك:",
    servings: "حصص",
    viewRecipe: "شوف الوصفة ←",
    backResults: "→ الرجوع للنتائج",
    verifiedRecipe: "وصفة مراجعة",
    ingredientsHeading: "المكوّنات",
    prepHeading: "طريقة التحضير",
    optional: "اختياري",
    approxMin: (m: number) => `حوالي ${m} دق`,
    cookModeEyebrow: "وضع الطبخ",
    cookModeTitle: "نطيبو مع بعضنا، خطوة بخطوة.",
    cookModeText: "خلّي الشاشة محلولة وامشي على راحتك.",
    startCooking: "ابدأ الطبخ ←",
    videoAvailable: "فيديو متوفّر:",
    watchVideo: "مشاهدة الفيديو",
    exitCooking: "→ الخروج من وضع الطبخ",
    timerHint: (m: number) => `⏱ حوالي ${m} دقائق`,
    prevStep: "→ السابقة",
    nextStep: "الخطوة التالية ←",
    finishRecipe: "إتمام الوصفة ✓",
  },
} as const;

function formatDifficulty(difficulty: string, lang: Lang): string {
  const t = COPY[lang];
  if (difficulty === "easy") return t.easy;
  if (difficulty === "medium") return t.medium;
  if (difficulty === "hard") return t.hard;
  return difficulty;
}

function RecipeCard({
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

function RecipeDetailView({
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

function CookingMode({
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

function App() {
  const [lang, setLang] = useState<Lang>("fr");
  const [text, setText] = useState("");
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [excludedAllergens, setExcludedAllergens] = useState<string[]>([]);
  const [manualQuery, setManualQuery] = useState("");
  const [results, setResults] = useState<{ now: RecipeMatch[]; soon: RecipeMatch[] } | null>(null);
  const [detail, setDetail] = useState<RecipeDetail | null>(null);
  const [cooking, setCooking] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [stale, setStale] = useState(false);

  const t = COPY[lang];

  // Results shown on screen must always reflect the current selection and exclusions.
  function invalidateResults() {
    if (results) setStale(true);
    setResults(null);
  }

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  }, [lang]);

  function toggleLang() {
    setLang((current) => (current === "fr" ? "ar" : "fr"));
  }

  async function parseIngredients(event: FormEvent) {
    event.preventDefault();
    if (!text.trim()) return;
    setLoading(true);
    setError("");
    setResults(null);
    setStale(false);
    try {
      const data = await api.parseText(text);
      setCandidates(data.candidates);
      setSelected(data.candidates.map((candidate) => candidate.ingredient_id));
    } catch {
      setError(t.apiError);
    } finally {
      setLoading(false);
    }
  }

  async function findRecipes() {
    if (!selected.length) return;
    setLoading(true);
    setError("");
    setStale(false);
    try {
      const data = await api.matchRecipes(selected, excludedAllergens);
      setResults({ now: data.you_can_cook_now, soon: data.almost_ready });
    } catch {
      setError(t.matchError);
    } finally {
      setLoading(false);
    }
  }

  async function browseCategory(slug: string) {
    setLoading(true);
    setError("");
    try {
      const data = await api.listRecipes(slug);
      const mapped: RecipeMatch[] = data.items.map((r) => ({
        recipe_id: r.id,
        slug: r.slug,
        title_ar: r.title_ar,
        title_fr: r.title_fr,
        difficulty: r.difficulty,
        total_minutes: r.prep_minutes + r.cook_minutes,
        default_servings: r.default_servings,
        estimated_cost_tnd: r.estimated_cost_tnd,
        coverage: 1,
        missing_ingredients: [],
        explanation: "",
      }));
      setResults({ now: mapped, soon: [] });
    } catch {
      setError(t.matchError);
    } finally {
      setLoading(false);
    }
  }

  async function addManualIngredient() {
    if (!manualQuery.trim()) return;
    setLoading(true);
    setError("");
    try {
      const data = await api.searchIngredients(manualQuery.trim());
      if (data.items.length > 0) {
        const first = data.items[0];
        setCandidates((prev) =>
          prev.some((c) => c.ingredient_id === first.id)
            ? prev
            : [
                ...prev,
                {
                  ingredient_id: first.id,
                  confidence: 1,
                  name_ar: first.name_ar,
                  name_fr: first.name_fr,
                },
              ],
        );
        setSelected((prev) => (prev.includes(first.id) ? prev : [...prev, first.id]));
        if (!selected.includes(first.id)) invalidateResults();
        setManualQuery("");
      }
    } catch {
      setError(t.apiError);
    } finally {
      setLoading(false);
    }
  }

  function toggleAllergen(id: string) {
    invalidateResults();
    setExcludedAllergens((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  }

  async function openRecipe(id: string) {
    setLoading(true);
    setError("");
    try {
      setDetail(await api.getRecipe(id));
    } catch {
      setError(t.recipeError);
    } finally {
      setLoading(false);
    }
  }

  function toggleCandidate(id: string) {
    invalidateResults();
    setSelected((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  }

  const topbar = (
    <nav className="topbar">
      <div className="brand">
        <span className="brand-mark">✦</span> ntaybo
      </div>
      <div className="nav-actions">
        <button type="button" className="language" onClick={toggleLang}>
          {t.langSwitch}
        </button>
        <button type="button" className="ghost-button">
          {t.signIn}
        </button>
      </div>
    </nav>
  );

  if (cooking && detail) {
    return (
      <main className="page-shell" dir={lang === "ar" ? "rtl" : "ltr"}>
        <CookingMode recipe={detail} lang={lang} onExit={() => setCooking(false)} />
      </main>
    );
  }

  if (detail) {
    return (
      <main className="page-shell" dir={lang === "ar" ? "rtl" : "ltr"}>
        {topbar}
        <RecipeDetailView
          recipe={detail}
          lang={lang}
          excludedAllergens={excludedAllergens}
          onBack={() => setDetail(null)}
          onCook={() => setCooking(true)}
        />
      </main>
    );
  }

  return (
    <main className="page-shell" dir={lang === "ar" ? "rtl" : "ltr"}>
      {topbar}
      <section className="hero compact-hero">
        <div className="hero-copy">
          <p className="eyebrow">{t.eyebrow}</p>
          <h1>
            {t.heroTitle1}
            <br />
            <em>{t.heroTitleEm}</em> {t.heroTitle2}
          </h1>
          <p className="hero-text">{t.heroText}</p>
          <form className="ingredient-form" onSubmit={parseIngredients}>
            <label htmlFor="ingredients">{t.ingredientsLabel}</label>
            <textarea
              id="ingredients"
              value={text}
              onChange={(event) => setText(event.target.value)}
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
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      {candidates.length > 0 && (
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
                onClick={() => toggleCandidate(candidate.ingredient_id)}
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
          <div className="candidate-grid" style={{ marginTop: "0.75rem" }}>
            <input
              type="text"
              value={manualQuery}
              onChange={(e) => setManualQuery(e.target.value)}
              placeholder={t.addIngredientPlaceholder}
              style={{ flex: 1, minWidth: "180px", padding: "0.5rem 0.75rem", borderRadius: "8px", border: "1px solid #d7d0c3" }}
            />
            <button type="button" className="secondary-button" onClick={addManualIngredient} disabled={loading || !manualQuery.trim()}>
              {t.addIngredientBtn}
            </button>
          </div>
          <div style={{ margin: "0.9rem 0" }}>
            <p className="panel-intro" style={{ marginBottom: "0.4rem" }}>{t.allergenLabel}</p>
            <div className="category-row">
              {t.allergens.map((a) => (
                <button
                  type="button"
                  key={a.id}
                  className={`category-chip ${excludedAllergens.includes(a.id) ? "selected" : ""}`}
                  aria-pressed={excludedAllergens.includes(a.id)}
                  disabled={loading}
                  onClick={() => toggleAllergen(a.id)}
                >
                  {excludedAllergens.includes(a.id) ? "✓ " : ""}{a.label}
                </button>
              ))}
            </div>
          </div>
          {stale && <p className="panel-intro" role="status">{t.searchAgain}</p>}
          <button
            className="primary-button"
            onClick={findRecipes}
            disabled={loading || !selected.length}
          >
            {loading ? t.searching : t.seeRecipes}
          </button>
        </section>
      )}
      {results && (
        <section className="results">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t.resultsEyebrow}</p>
              <h2>{t.resultsTitle}</h2>
            </div>
            <button className="see-all" onClick={() => setResults(null)}>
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
                  <RecipeCard recipe={recipe} lang={lang} key={recipe.recipe_id} onOpen={openRecipe} />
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
                        onOpen={openRecipe}
                      />
                    ))}
                  </div>
                </>
              )}
            </>
          )}
        </section>
      )}
      {!candidates.length && !results && (
        <section className="discovery">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{t.discoverEyebrow}</p>
              <h2>{t.discoverTitle}</h2>
            </div>
          </div>
          <div className="category-row">
            {t.categories.map((category, idx) => (
              <button
                type="button"
                className="category-chip"
                key={category}
                onClick={() => browseCategory(t.categorySlugs[idx])}
              >
                {category}
              </button>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
