import "@fontsource-variable/nunito-sans/wght.css";
import "@fontsource-variable/noto-sans-arabic/wght.css";
import { FormEvent, ReactNode, StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { api, Candidate, RecipeDetail, RecipeMatch } from "./lib/api";
import "./styles.css";

type Lang = "fr" | "ar";

const COPY = {
  fr: {
    skip: "Aller au contenu",
    min: "min",
    langSwitch: "عربي",
    langSwitchLabel: "Passer en arabe",
    signIn: "Se connecter",
    eyebrow: "Ton assistant cuisine, version tunisienne",
    heroTitle1: "Qu'est-ce qu'on",
    heroTitleEm: "cuisine",
    heroTitle2: "aujourd'hui ?",
    heroText:
      "Écris ce que tu as dans ta cuisine, en français ou en arabe. On vérifie ensemble les ingrédients avant de chercher.",
    howSteps: ["Écris ce que tu as", "Confirme les ingrédients", "Choisis une recette"],
    ingredientsLabel: "Mes ingrédients",
    placeholder: "Ex. J'ai des pommes de terre, des œufs et un peu de harissa…",
    analyzing: "Analyse…",
    findRecipes: "Trouver mes recettes",
    apiError: "Impossible de contacter l'API. Réessaie dans un instant.",
    matchError: "La recherche de recettes a échoué. Réessaie dans un instant.",
    recipeError: "Impossible de charger cette recette.",
    stepWord: "Étape",
    confirmTitle: "On a bien compris ?",
    selectedCount: (n: number) => `${n} sélectionné${n > 1 ? "s" : ""}`,
    confirmIntro: "Décoche ce qui ne correspond pas, puis lance la recherche.",
    searching: "Recherche…",
    seeRecipes: "Voir les recettes",
    resultsEyebrow: "Résultats",
    resultsTitle: "Ce que tu peux cuisiner",
    editIngredients: "Modifier mes ingrédients",
    emptyTitle: "Pas encore de recette",
    emptyText: "Essaie d'ajouter un ingrédient ou d'écrire une description différente.",
    cookNow: "Tu peux cuisiner maintenant",
    almostReady: "Presque prêt",
    coverage: (pct: number) => `${pct} % des ingrédients`,
    discoverEyebrow: "À découvrir",
    discoverTitle: "Selon ton envie",
    categories: ["Rapide", "Tunisien", "Petit budget", "Desserts"],
    categorySlugs: ["quick_meals", "traditional", "budget_friendly", "desserts"],
    allergenLabel: "Exclure des allergènes",
    allergens: [
      { id: "eggs", label: "Œufs" },
      { id: "fish", label: "Poisson" },
      { id: "dairy", label: "Lait" },
      { id: "gluten", label: "Gluten" },
    ],
    addIngredientLabel: "Ajouter un ingrédient",
    addIngredientPlaceholder: "Ex. poivron",
    addIngredientBtn: "Ajouter",
    easy: "Facile",
    medium: "Moyen",
    hard: "Difficile",
    toAdd: "À ajouter :",
    servings: "portions",
    viewRecipe: "Voir la recette",
    backResults: "Retour aux résultats",
    verifiedRecipe: "Recette vérifiée",
    ingredientsHeading: "Ingrédients",
    prepHeading: "Préparation",
    optional: "optionnel",
    approxMin: (m: number) => `Environ ${m} min`,
    cookModeEyebrow: "Mode cuisine",
    cookModeTitle: "On cuisine ensemble, étape par étape.",
    cookModeText: "Garde l'écran ouvert et avance à ton rythme.",
    startCooking: "Commencer à cuisiner",
    videoAvailable: "Vidéo disponible :",
    watchVideo: "Voir la vidéo",
    exitCooking: "Quitter le mode cuisine",
    timerHint: (m: number) => `Environ ${m} minutes`,
    prevStep: "Précédente",
    nextStep: "Étape suivante",
    finishRecipe: "Terminer la recette",
    footerNote: "Prix estimés, à titre indicatif.",
  },
  ar: {
    skip: "انتقل إلى المحتوى",
    min: "دق",
    langSwitch: "FR",
    langSwitchLabel: "التبديل إلى الفرنسية",
    signIn: "تسجيل الدخول",
    eyebrow: "مساعدك في المطبخ، على الطريقة التونسية",
    heroTitle1: "شنوّة باش",
    heroTitleEm: "نطيبو",
    heroTitle2: "اليوم؟",
    heroText:
      "اكتب المكوّنات اللي عندك في الكوجينة بالعربي ولا بالفرنسي، ونثبّتو مع بعضنا قبل ما نطلّعو الوصفات.",
    howSteps: ["اكتب شنوّة عندك", "ثبّت المكوّنات", "اختار وصفة"],
    ingredientsLabel: "مكوّناتي",
    placeholder: "مثال: عندي بطاطا وعظم وشوية هريسة…",
    analyzing: "جاري التحليل…",
    findRecipes: "ابحث عن الوصفات",
    apiError: "تعذّر الاتصال بالخادم. حاول مرة أخرى بعد لحظة.",
    matchError: "تعذّر البحث عن الوصفات. حاول مرة أخرى.",
    recipeError: "تعذّر تحميل هذه الوصفة.",
    stepWord: "المرحلة",
    confirmTitle: "فهمناك بالصحيح؟",
    selectedCount: (n: number) => `${n} مختار`,
    confirmIntro: "انحي اللي ما عندكش، وبعدها ابدأ البحث.",
    searching: "جاري البحث…",
    seeRecipes: "عرض الوصفات",
    resultsEyebrow: "النتائج",
    resultsTitle: "شنوّة تنجم تطيّب",
    editIngredients: "تعديل المكوّنات",
    emptyTitle: "ما فمّاش وصفة حالياً",
    emptyText: "جرّب تزيد مكوّن ولا تكتب وصف مختلف.",
    cookNow: "تنجم تطيّب توّا",
    almostReady: "قريب برشا",
    coverage: (pct: number) => `${pct}% من المكوّنات`,
    discoverEyebrow: "اكتشف",
    discoverTitle: "حسب ذوقك",
    categories: ["سريع", "تونسي", "اقتصادي", "حلويات"],
    categorySlugs: ["quick_meals", "traditional", "budget_friendly", "desserts"],
    allergenLabel: "استبعاد الحساسية",
    allergens: [
      { id: "eggs", label: "عظم / بيض" },
      { id: "fish", label: "حوت / سمك" },
      { id: "dairy", label: "حليب / أجبان" },
      { id: "gluten", label: "غلوتين" },
    ],
    addIngredientLabel: "زيد مكوّن",
    addIngredientPlaceholder: "مثال: فلفل",
    addIngredientBtn: "إضافة",
    easy: "سهل",
    medium: "متوسط",
    hard: "صعب",
    toAdd: "ناقصك:",
    servings: "حصص",
    viewRecipe: "شوف الوصفة",
    backResults: "الرجوع للنتائج",
    verifiedRecipe: "وصفة مراجعة",
    ingredientsHeading: "المكوّنات",
    prepHeading: "طريقة التحضير",
    optional: "اختياري",
    approxMin: (m: number) => `حوالي ${m} دق`,
    cookModeEyebrow: "وضع الطبخ",
    cookModeTitle: "نطيبو مع بعضنا، خطوة بخطوة.",
    cookModeText: "خلّي الشاشة محلولة وامشي على راحتك.",
    startCooking: "ابدأ الطبخ",
    videoAvailable: "فيديو متوفّر:",
    watchVideo: "مشاهدة الفيديو",
    exitCooking: "الخروج من وضع الطبخ",
    timerHint: (m: number) => `حوالي ${m} دقائق`,
    prevStep: "السابقة",
    nextStep: "الخطوة التالية",
    finishRecipe: "إتمام الوصفة",
    footerNote: "الأسعار تقديرية، للإرشاد فقط.",
  },
} as const;

/* One consistent outline icon family: 24px grid, 2px stroke, round caps and joins. */
type IconName =
  | "arrow" | "chevron" | "check" | "plus" | "clock" | "users" | "level" | "wallet"
  | "globe" | "search" | "alert" | "checkCircle" | "play" | "pin" | "bolt" | "cupcake";

const ICON_PATHS: Record<IconName, ReactNode> = {
  arrow: <path d="M5 12h14M13 6l6 6-6 6" />,
  chevron: <path d="M15 6l-6 6 6 6" />,
  check: <path d="M5 12.5l4.5 4.5L19 7.5" />,
  plus: <path d="M12 5v14M5 12h14" />,
  clock: (<><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>),
  users: (<><circle cx="9.5" cy="8" r="3.2" /><path d="M3.5 20v-1.5A3.5 3.5 0 0 1 7 15h5a3.5 3.5 0 0 1 3.5 3.5V20" /><path d="M16 5.3a3.2 3.2 0 0 1 0 5.4M20.5 20v-1.2a3.2 3.2 0 0 0-2.4-3.1" /></>),
  level: <path d="M6 20v-5M12 20V10M18 20V4" />,
  wallet: (<><rect x="3" y="6" width="18" height="13" rx="3" /><path d="M21 12.5h-4.5a1.5 1.5 0 0 0 0 3H21M6 6l9-2.5V6" /></>),
  globe: (<><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" /></>),
  search: (<><circle cx="11" cy="11" r="6.5" /><path d="M16 16l4.5 4.5" /></>),
  alert: (<><circle cx="12" cy="12" r="9" /><path d="M12 7.5v5.5M12 16.5h.01" /></>),
  checkCircle: (<><circle cx="12" cy="12" r="9" /><path d="M8.5 12.5l2.5 2.5 4.5-5" /></>),
  play: (<><circle cx="12" cy="12" r="9" /><path d="M10 8.5v7l6-3.5z" /></>),
  pin: (<><path d="M12 21s6.5-5.6 6.5-11a6.5 6.5 0 1 0-13 0c0 5.4 6.5 11 6.5 11z" /><circle cx="12" cy="10" r="2.3" /></>),
  bolt: <path d="M13 3L5.5 13.5H12L11 21l7.5-10.5H12z" />,
  cupcake: (<><path d="M6.5 13h11l-1.2 7H7.7zM10 14.5l.4 4M14 14.5l-.4 4" /><path d="M6 13a3 3 0 0 1 1.3-2.5A4.7 4.7 0 0 1 12 6a4.7 4.7 0 0 1 4.700 4.500A3 3 0 0 1 18 13M12 6V4" /></>),
};

const DIRECTIONAL: IconName[] = ["arrow", "chevron"];

function Icon({ name }: { name: IconName }) {
  return (
    <svg
      className={`icon${DIRECTIONAL.includes(name) ? " icon-dir" : ""}`}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {ICON_PATHS[name]}
    </svg>
  );
}

const CATEGORY_ICONS: IconName[] = ["bolt", "pin", "wallet", "cupcake"];

function formatDifficulty(difficulty: string, lang: Lang): string {
  const t = COPY[lang];
  if (difficulty === "easy") return t.easy;
  if (difficulty === "medium") return t.medium;
  if (difficulty === "hard") return t.hard;
  return difficulty;
}

function otherLang(lang: Lang): Lang {
  return lang === "ar" ? "fr" : "ar";
}

/* The "other" language shown as a secondary line. It is an inline, bidi-isolated run so the
   block itself keeps the page's start alignment instead of jumping to the opposite edge. */
function Alt({ lang, children }: { lang: Lang; children: ReactNode }) {
  return (
    <span lang={otherLang(lang)} dir={lang === "ar" ? "ltr" : "rtl"}>
      {children}
    </span>
  );
}

/* Numbers + units keep their own order inside RTL text ("30 min", "≈ 6.5 TND"). */
function Num({ children }: { children: ReactNode }) {
  return <bdi dir="ltr">{children}</bdi>;
}

function TopBar({ lang, onToggleLang }: { lang: Lang; onToggleLang: () => void }) {
  const t = COPY[lang];
  return (
    <header className="topbar">
      <a className="brand" href="/" aria-label="Ntaybo">
        {/* Approved horizontal lockup, derived from "ntaybo logo/Primary Logo.png" (crop + transparent backdrop only) */}
        <img src="/brand/ntaybo-logo-horizontal.png" alt="Ntaybo" width={900} height={367} />
      </a>
      <div className="nav-actions">
        <button
          type="button"
          className="btn btn-text"
          onClick={onToggleLang}
          aria-label={t.langSwitchLabel}
          lang={otherLang(lang)}
        >
          <Icon name="globe" />
          {t.langSwitch}
        </button>
        <button type="button" className="btn btn-secondary btn-sm">
          {t.signIn}
        </button>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="footer">
      <span lang="en" dir="ltr">
        <strong>Ntaybo</strong> — Make every meal count.
      </span>
    </footer>
  );
}

function RecipeCard({
  recipe,
  lang,
  showCoverage,
  onOpen,
}: {
  recipe: RecipeMatch;
  lang: Lang;
  showCoverage: boolean;
  onOpen: (id: string) => void;
}) {
  const t = COPY[lang];
  const primaryTitle = lang === "ar" ? recipe.title_ar : recipe.title_fr;
  const secondaryTitle = lang === "ar" ? recipe.title_fr : recipe.title_ar;
  const pct = Math.round(recipe.coverage * 100);

  return (
    <article className="recipe-card">
      <div className="meta-row">
        <span className="meta-chip">
          <Icon name="clock" />
          <Num>
            {recipe.total_minutes} {t.min}
          </Num>
        </span>
        <span className="meta-chip">
          <Icon name="level" />
          {formatDifficulty(recipe.difficulty, lang)}
        </span>
        <span className="meta-chip">
          <Icon name="users" />
          {recipe.default_servings} {t.servings}
        </span>
        {recipe.estimated_cost_tnd != null && (
          <span className="meta-chip">
            <Icon name="wallet" />
            <Num>≈ {recipe.estimated_cost_tnd.toFixed(1)} TND</Num>
          </span>
        )}
      </div>
      <div>
        <h3>{primaryTitle}</h3>
        <p className="recipe-sub">
          <Alt lang={lang}>{secondaryTitle}</Alt>
        </p>
      </div>
      {recipe.explanation && (
        <p className="recipe-explanation" dir="auto">
          {recipe.explanation}
        </p>
      )}
      {showCoverage && (
        <div className="coverage">
          <div className="coverage-label">
            <span>{t.coverage(pct)}</span>
          </div>
          <div
            className="meter"
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={pct}
            aria-label={t.coverage(pct)}
          >
            <span style={{ inlineSize: `${pct}%` }} />
          </div>
        </div>
      )}
      {recipe.missing_ingredients.length > 0 && (
        <div className="missing">
          <span>{t.toAdd}</span>
          {recipe.missing_ingredients.map((item) => (
            <span className="chip-missing" key={item.ingredient_id}>
              <Icon name="plus" />
              {lang === "ar" ? item.name_ar : item.name_fr}
            </span>
          ))}
        </div>
      )}
      <button type="button" className="btn btn-secondary btn-sm" onClick={() => onOpen(recipe.recipe_id)}>
        {t.viewRecipe}
        <Icon name="arrow" />
      </button>
    </article>
  );
}

function RecipeDetailView({
  recipe,
  lang,
  onBack,
  onCook,
}: {
  recipe: RecipeDetail;
  lang: Lang;
  onBack: () => void;
  onCook: () => void;
}) {
  const t = COPY[lang];
  const primaryTitle = lang === "ar" ? recipe.title_ar : recipe.title_fr;
  const secondaryTitle = lang === "ar" ? recipe.title_fr : recipe.title_ar;
  const description = lang === "ar" ? recipe.description_ar : recipe.description_fr;
  const video = recipe.videos?.[0];
  const videoUrl = video?.youtube_url ?? video?.url;

  return (
    <section className="detail-page">
      <button type="button" className="btn btn-text" onClick={onBack}>
        <Icon name="chevron" />
        {t.backResults}
      </button>
      <div className="detail-hero">
        <p className="verified">
          <Icon name="checkCircle" />
          {t.verifiedRecipe} · {recipe.source_name ?? "Ntaybo"}
        </p>
        <h2>{primaryTitle}</h2>
        <p className="recipe-sub">
          <Alt lang={lang}>{secondaryTitle}</Alt>
        </p>
        <p className="detail-description">{description}</p>
        <div className="detail-stats">
          <span className="meta-chip">
            <Icon name="clock" />
            <Num>
              {recipe.prep_minutes + recipe.cook_minutes} {t.min}
            </Num>
          </span>
          <span className="meta-chip">
            <Icon name="users" />
            {recipe.default_servings} {t.servings}
          </span>
          <span className="meta-chip">
            <Icon name="level" />
            {formatDifficulty(recipe.difficulty, lang)}
          </span>
          {recipe.estimated_cost_tnd != null && (
            <span className="meta-chip">
              <Icon name="wallet" />
              <Num>≈ {recipe.estimated_cost_tnd.toFixed(1)} TND</Num>
            </span>
          )}
        </div>
        {recipe.estimated_cost_tnd != null && recipe.cost_note && (
          <p className="cost-note" dir="auto">
            {recipe.cost_note}
          </p>
        )}
      </div>
      <div className="detail-columns">
        <div className="card">
          <h3>{t.ingredientsHeading}</h3>
          <ul className="ingredient-list">
            {recipe.ingredients.map((item) => (
              <li key={`${item.ingredient_id}-${item.quantity}`}>
                <span className="qty">
                  <Num>
                    {item.quantity} {item.unit}
                  </Num>
                </span>
                <strong>{item.ingredient_id.replace("ing_", "").replaceAll("_", " ")}</strong>
                {item.is_optional ? <span className="tag-optional">{t.optional}</span> : <span />}
              </li>
            ))}
          </ul>
        </div>
        <div className="card">
          <h3>{t.prepHeading}</h3>
          <ol className="step-list">
            {recipe.steps.map((step) => (
              <li key={step.step_number}>
                <span className="step-number">{step.step_number}</span>
                <div>
                  <p>{lang === "ar" ? step.instruction_ar : step.instruction_fr}</p>
                  {step.duration_minutes != null && (
                    <small>
                      <Icon name="clock" />
                      {t.approxMin(step.duration_minutes)}
                    </small>
                  )}
                </div>
              </li>
            ))}
          </ol>
        </div>
      </div>
      <div className="cook-callout on-dark">
        <div>
          <p className="eyebrow">{t.cookModeEyebrow}</p>
          <h3>{t.cookModeTitle}</h3>
          <p>{t.cookModeText}</p>
        </div>
        <button type="button" className="btn btn-primary btn-lg" onClick={onCook}>
          {t.startCooking}
          <Icon name="arrow" />
        </button>
      </div>
      {video && (
        <div className="video-note">
          <Icon name="play" />
          <span>
            {t.videoAvailable} {video.title ?? t.watchVideo}
          </span>
          {videoUrl && (
            <a href={videoUrl} target="_blank" rel="noopener noreferrer">
              {t.watchVideo}
            </a>
          )}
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

  if (!current) {
    return (
      <section className="cooking-mode">
        <button type="button" className="btn btn-text" onClick={onExit}>
          <Icon name="chevron" />
          {t.exitCooking}
        </button>
      </section>
    );
  }

  const primaryInstruction = lang === "ar" ? current.instruction_ar : current.instruction_fr;
  const secondaryInstruction = lang === "ar" ? current.instruction_fr : current.instruction_ar;

  return (
    <section className="cooking-mode">
      <div className="cooking-top">
        <button type="button" className="btn btn-text" onClick={onExit}>
          <Icon name="chevron" />
          {t.exitCooking}
        </button>
        <span className="cooking-count" aria-live="polite">
          {step + 1} / {recipe.steps.length}
        </span>
      </div>
      <div
        className="progress-track"
        role="progressbar"
        aria-valuemin={1}
        aria-valuemax={recipe.steps.length}
        aria-valuenow={step + 1}
        aria-label={lang === "ar" ? recipe.title_ar : recipe.title_fr}
      >
        <span style={{ inlineSize: `${((step + 1) / recipe.steps.length) * 100}%` }} />
      </div>
      <div className="cooking-card">
        <p className="eyebrow">{lang === "ar" ? recipe.title_ar : recipe.title_fr}</p>
        <div className="cooking-step-number">{current.step_number}</div>
        <h2>{primaryInstruction}</h2>
        <p className="cooking-ar">
          <Alt lang={lang}>{secondaryInstruction}</Alt>
        </p>
        {current.duration_minutes != null && (
          <div className="timer-hint">
            <Icon name="clock" />
            {t.timerHint(current.duration_minutes)}
          </div>
        )}
        <div className="cooking-actions">
          <button
            type="button"
            className="btn btn-secondary btn-lg"
            onClick={() => setStep((value) => Math.max(0, value - 1))}
            disabled={step === 0}
          >
            <Icon name="chevron" />
            {t.prevStep}
          </button>
          {step < recipe.steps.length - 1 ? (
            <button type="button" className="btn btn-primary btn-lg" onClick={() => setStep((value) => value + 1)}>
              {t.nextStep}
              <Icon name="arrow" />
            </button>
          ) : (
            <button type="button" className="btn btn-primary btn-lg" onClick={onExit}>
              {t.finishRecipe}
              <Icon name="check" />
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
  const [resultsMode, setResultsMode] = useState<"match" | "browse">("match");
  const [detail, setDetail] = useState<RecipeDetail | null>(null);
  const [cooking, setCooking] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const t = COPY[lang];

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
    try {
      const data = await api.matchRecipes(selected, excludedAllergens);
      setResultsMode("match");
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
      setResultsMode("browse");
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
        setManualQuery("");
      }
    } catch {
      setError(t.apiError);
    } finally {
      setLoading(false);
    }
  }

  function toggleAllergen(id: string) {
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
    setSelected((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  }

  const dir = lang === "ar" ? "rtl" : "ltr";

  if (cooking && detail) {
    return (
      <main className="page-shell" id="main" dir={dir} tabIndex={-1}>
        <CookingMode recipe={detail} lang={lang} onExit={() => setCooking(false)} />
      </main>
    );
  }

  if (detail) {
    return (
      <main className="page-shell" id="main" dir={dir} tabIndex={-1}>
        <a className="skip-link" href="#content">
          {t.skip}
        </a>
        <TopBar lang={lang} onToggleLang={toggleLang} />
        <div id="content">
          <RecipeDetailView
            recipe={detail}
            lang={lang}
            onBack={() => setDetail(null)}
            onCook={() => setCooking(true)}
          />
        </div>
        <Footer />
      </main>
    );
  }

  const showGroupHeadings = resultsMode === "match";

  return (
    <main className="page-shell" id="main" dir={dir} tabIndex={-1}>
      <a className="skip-link" href="#content">
        {t.skip}
      </a>
      <TopBar lang={lang} onToggleLang={toggleLang} />
      <div id="content">
        <section className="hero" aria-labelledby="hero-title">
          <div className="hero-copy">
            <p className="eyebrow">{t.eyebrow}</p>
            <h1 id="hero-title">
              {t.heroTitle1} <em>{t.heroTitleEm}</em> {t.heroTitle2}
            </h1>
            <p className="hero-text">{t.heroText}</p>
          </div>
          <form className="ingredient-form" onSubmit={parseIngredients}>
            <label className="field-label" htmlFor="ingredients">
              {t.ingredientsLabel}
            </label>
            <textarea
              id="ingredients"
              className="textarea"
              value={text}
              onChange={(event) => setText(event.target.value)}
              placeholder={t.placeholder}
              rows={4}
            />
            <button className="btn btn-primary btn-lg btn-block" disabled={loading || !text.trim()}>
              {loading ? t.analyzing : t.findRecipes}
              {!loading && <Icon name="arrow" />}
            </button>
          </form>
          <ol className="steps" aria-hidden="false">
            {t.howSteps.map((label) => (
              <li key={label}>{label}</li>
            ))}
          </ol>
        </section>

        {error && (
          <div className="error-banner" role="alert">
            <Icon name="alert" />
            <span>{error}</span>
          </div>
        )}

        {candidates.length > 0 && (
          <section className="panel" aria-labelledby="confirm-title">
            <div className="panel-head">
              <div>
                <p className="step-tag">
                  <b>2</b>
                  {t.stepWord}
                </p>
                <h2 id="confirm-title">{t.confirmTitle}</h2>
              </div>
              <span className="count-badge" aria-live="polite">
                <Icon name="check" />
                {t.selectedCount(selected.length)}
              </span>
            </div>
            <p className="panel-intro">{t.confirmIntro}</p>
            <div className="chip-grid">
              {candidates.map((candidate) => {
                const isSelected = selected.includes(candidate.ingredient_id);
                return (
                  <button
                    type="button"
                    className={`candidate${isSelected ? " selected" : ""}`}
                    key={candidate.ingredient_id}
                    aria-pressed={isSelected}
                    onClick={() => toggleCandidate(candidate.ingredient_id)}
                  >
                    <span className="tick">
                      <Icon name="check" />
                    </span>
                    <span>
                      <strong>{lang === "ar" ? candidate.name_ar : candidate.name_fr}</strong>
                      <small>
                        <Alt lang={lang}>{lang === "ar" ? candidate.name_fr : candidate.name_ar}</Alt>
                      </small>
                    </span>
                  </button>
                );
              })}
            </div>
            <div className="add-row">
              <div className="field">
                <label className="field-label" htmlFor="manual-ingredient">
                  {t.addIngredientLabel}
                </label>
                <input
                  id="manual-ingredient"
                  className="input"
                  type="text"
                  value={manualQuery}
                  onChange={(e) => setManualQuery(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      addManualIngredient();
                    }
                  }}
                  placeholder={t.addIngredientPlaceholder}
                />
              </div>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={addManualIngredient}
                disabled={loading || !manualQuery.trim()}
              >
                <Icon name="plus" />
                {t.addIngredientBtn}
              </button>
            </div>
            <fieldset className="allergens">
              <legend>{t.allergenLabel}</legend>
              <div className="pill-row">
                {t.allergens.map((a) => {
                  const on = excludedAllergens.includes(a.id);
                  return (
                    <button
                      type="button"
                      key={a.id}
                      className="pill"
                      aria-pressed={on}
                      onClick={() => toggleAllergen(a.id)}
                    >
                      {on && <Icon name="check" />}
                      {a.label}
                    </button>
                  );
                })}
              </div>
            </fieldset>
            <button
              type="button"
              className="btn btn-primary btn-lg"
              onClick={findRecipes}
              disabled={loading || !selected.length}
            >
              {loading ? t.searching : t.seeRecipes}
              {!loading && <Icon name="arrow" />}
            </button>
          </section>
        )}

        {results && (
          <section className="section" aria-labelledby="results-title">
            <div className="section-heading">
              <div>
                <p className="eyebrow">{t.resultsEyebrow}</p>
                <h2 id="results-title">{t.resultsTitle}</h2>
              </div>
              <button type="button" className="btn btn-text" onClick={() => setResults(null)}>
                <Icon name="chevron" />
                {t.editIngredients}
              </button>
            </div>
            {results.now.length === 0 && results.soon.length === 0 ? (
              <div className="empty-state">
                <span className="badge-icon">
                  <Icon name="search" />
                </span>
                <h3>{t.emptyTitle}</h3>
                <p>{t.emptyText}</p>
              </div>
            ) : (
              <>
                {results.now.length > 0 && (
                  <div className="result-group">
                    {showGroupHeadings && (
                      <h3 className="group-title">
                        <span className="status-pill status-ready">
                          <Icon name="checkCircle" />
                          {t.cookNow}
                        </span>
                        <span className="visually-hidden">({results.now.length})</span>
                      </h3>
                    )}
                    <div className="recipe-grid">
                      {results.now.map((recipe) => (
                        <RecipeCard
                          recipe={recipe}
                          lang={lang}
                          key={recipe.recipe_id}
                          showCoverage={showGroupHeadings}
                          onOpen={openRecipe}
                        />
                      ))}
                    </div>
                  </div>
                )}
                {results.soon.length > 0 && (
                  <div className="result-group">
                    <h3 className="group-title">
                      <span className="status-pill status-almost">
                        <Icon name="clock" />
                        {t.almostReady}
                      </span>
                      <span className="visually-hidden">({results.soon.length})</span>
                    </h3>
                    <div className="recipe-grid">
                      {results.soon.map((recipe) => (
                        <RecipeCard
                          recipe={recipe}
                          lang={lang}
                          key={recipe.recipe_id}
                          showCoverage
                          onOpen={openRecipe}
                        />
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </section>
        )}

        {!candidates.length && !results && (
          <section className="section" aria-labelledby="discover-title">
            <div className="section-heading">
              <div>
                <p className="eyebrow">{t.discoverEyebrow}</p>
                <h2 id="discover-title">{t.discoverTitle}</h2>
              </div>
            </div>
            <div className="category-grid">
              {t.categories.map((category, idx) => (
                <button
                  type="button"
                  className="category-card"
                  key={category}
                  onClick={() => browseCategory(t.categorySlugs[idx])}
                >
                  <span className="badge-icon">
                    <Icon name={CATEGORY_ICONS[idx]} />
                  </span>
                  {category}
                </button>
              ))}
            </div>
          </section>
        )}
      </div>
      <Footer />
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
