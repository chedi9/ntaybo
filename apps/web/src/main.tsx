import "@fontsource-variable/nunito-sans/wght.css";
import "@fontsource-variable/noto-sans-arabic/wght.css";
import { FormEvent, ReactNode, StrictMode, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { api, Candidate, IngredientItem, RecipeDetail, RecipeMatch } from "./lib/api";
import { Planner } from "./Planner";
import { Shopping } from "./Shopping";
import { ArchiveView } from "./Archive";
import { Alt, Icon, IconName, Lang, Num, otherLang } from "./ui";
import "./styles.css";

const COPY = {
  fr: {
    skip: "Aller au contenu",
    min: "min",
    navLabel: "Navigation principale",
    tabRecipes: "Recettes",
    tabPlanner: "Planificateur",
    tabShopping: "Courses",
    tabArchive: "Archives de recettes",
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
    filterDifficulty: "Difficulté",
    filterTime: "Temps maximum",
    filterCountry: "Pays d’origine",
    anyFilter: "Tous",
    originCountry: "Origine",
    editIngredients: "Modifier mes ingrédients",
    backCategories: "Retour aux catégories",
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
    addIngredientEmpty: (q: string) => `Aucun ingrédient trouvé pour « ${q} ».`,
    addIngredientPick: "Choisis un ingrédient :",
    easy: "Facile",
    medium: "Moyen",
    hard: "Difficile",
    toAdd: "À ajouter :",
    servings: "portions",
    decreaseServings: "Diminuer le nombre de portions",
    increaseServings: "Augmenter le nombre de portions",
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
    navLabel: "التنقّل الرئيسي",
    tabRecipes: "الوصفات",
    tabPlanner: "المخطّط",
    tabShopping: "المشتريات",
    tabArchive: "أرشيف الوصفات",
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
    filterDifficulty: "الصعوبة",
    filterTime: "أقصى وقت",
    filterCountry: "بلاد الأصل",
    anyFilter: "الكل",
    originCountry: "الأصل",
    editIngredients: "تعديل المكوّنات",
    backCategories: "الرجوع إلى الفئات",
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
    addIngredientEmpty: (q: string) => `لم نجد أي مكوّن لـ «${q}».`,
    addIngredientPick: "اختر مكوّناً:",
    easy: "سهل",
    medium: "متوسط",
    hard: "صعب",
    toAdd: "ناقصك:",
    servings: "حصص",
    decreaseServings: "تقليل عدد الحصص",
    increaseServings: "زيادة عدد الحصص",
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

const CATEGORY_ICONS: IconName[] = ["bolt", "pin", "wallet", "cupcake"];

function formatDifficulty(difficulty: string, lang: Lang): string {
  const t = COPY[lang];
  if (difficulty === "easy") return t.easy;
  if (difficulty === "medium") return t.medium;
  if (difficulty === "hard") return t.hard;
  return difficulty;
}


function formatIngredientUnit(quantity: number, unit: string, lang: Lang): string {
  const plural = quantity !== 1;
  const normalized = unit.trim().toLowerCase();
  const labels: Record<string, { fr: string; ar: string }> = {
    piece: { fr: plural ? "pièces" : "pièce", ar: plural ? "حبّات" : "حبّة" },
    pieces: { fr: plural ? "pièces" : "pièce", ar: plural ? "حبّات" : "حبّة" },
    pc: { fr: plural ? "pièces" : "pièce", ar: plural ? "حبّات" : "حبّة" },
    pcs: { fr: plural ? "pièces" : "pièce", ar: plural ? "حبّات" : "حبّة" },
    g: { fr: "g", ar: "غ" },
    kg: { fr: "kg", ar: "كغ" },
    ml: { fr: "ml", ar: "مل" },
    l: { fr: "L", ar: "ل" },
    bunch: { fr: plural ? "bottes" : "botte", ar: plural ? "حزم" : "حزمة" },
    tbsp: { fr: "c. à soupe", ar: plural ? "ملاعق كبيرة" : "ملعقة كبيرة" },
    tsp: { fr: "c. à café", ar: plural ? "ملاعق صغيرة" : "ملعقة صغيرة" },
    clove: { fr: plural ? "gousses" : "gousse", ar: plural ? "فصوص" : "فص" },
    cup: { fr: plural ? "tasses" : "tasse", ar: plural ? "أكواب" : "كوب" },
    slice: { fr: plural ? "tranches" : "tranche", ar: plural ? "شرائح" : "شريحة" },
    pinch: { fr: "pincée", ar: "رشة" },
  };
  const localized = labels[normalized];
  return localized ? localized[lang] : unit;
}

function TopBar({ lang, onToggleLang, onSignIn, authenticated }: { lang: Lang; onToggleLang: () => void; onSignIn: () => void; authenticated: boolean }) {
  const t = COPY[lang];
  return (
    <header className="topbar">
      <a className="brand" href="/" aria-label="Ntaybo">
        {/* Approved horizontal lockup, derived from "ntaybo logo/Primary Logo.png" (crop + transparent backdrop only) */}
        <img src="/brand/ntaybo-logo-horizontal.svg" alt="Ntaybo" width={900} height={367} />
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
        <button type="button" className="btn btn-secondary btn-sm" onClick={onSignIn}>
          {authenticated ? (lang === "ar" ? "لوحة الإدارة" : "Administration") : t.signIn}
        </button>
      </div>
    </header>
  );
}

type View = "recipes" | "planner" | "shopping" | "archive";
type Route = { view: View; recipeId: string | null; cooking: boolean };

const VALID_VIEWS: View[] = ["recipes", "planner", "shopping", "archive"];

function parseHash(rawHash: string): Route {
  const hash = rawHash.replace(/^#/, "");
  if (hash.startsWith("recipe/")) {
    const rest = hash.slice("recipe/".length);
    const isCook = rest.endsWith("/cook");
    const encodedId = isCook ? rest.slice(0, -"/cook".length) : rest;
    if (encodedId) {
      try {
        return { view: "recipes", recipeId: decodeURIComponent(encodedId), cooking: isCook };
      } catch {
        return { view: "recipes", recipeId: null, cooking: false };
      }
    }
  }
  if (VALID_VIEWS.includes(hash as View)) {
    return { view: hash as View, recipeId: null, cooking: false };
  }
  return { view: "recipes", recipeId: null, cooking: false };
}

function formatHash(route: Route): string {
  if (route.recipeId) {
    return `#recipe/${encodeURIComponent(route.recipeId)}${route.cooking ? "/cook" : ""}`;
  }
  return `#${route.view}`;
}

function Tabs({ lang, view, onChange }: { lang: Lang; view: View; onChange: (view: View) => void }) {
  const t = COPY[lang];
  const items: Array<{ id: View; label: string; icon: IconName }> = [
    { id: "recipes", label: t.tabRecipes, icon: "search" },
    { id: "planner", label: t.tabPlanner, icon: "calendar" },
    { id: "shopping", label: t.tabShopping, icon: "list" },
    { id: "archive", label: t.tabArchive, icon: "book" },
  ];
  return (
    <nav className="tabs" aria-label={t.navLabel}>
      {items.map((item) => (
        <button
          type="button"
          key={item.id}
          className="tab"
          aria-current={view === item.id ? "page" : undefined}
          onClick={() => onChange(item.id)}
        >
          <Icon name={item.icon} />
          {item.label}
        </button>
      ))}
    </nav>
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

function RecipeImage({
  src,
  alt,
  lang,
  className,
  source,
  license,
}: {
  src?: string | null;
  alt: string;
  lang: Lang;
  className: string;
  source?: string | null;
  license?: string | null;
}) {
  const [failed, setFailed] = useState(false);
  const pinterestPinId = typeof src === "string"
    ? src.match(/^https:\/\/(?:www\.)?pinterest\.com\/pin\/([0-9]+)\/?$/i)?.[1]
    : undefined;
  const safeSource = typeof source === "string" && /^https:\/\//i.test(source) ? source : null;
  const licenseUrl = typeof license === "string" ? license.match(/https:\/\/[^\s|]+$/)?.[0] : undefined;
  const licenseLabel = licenseUrl && license
    ? license.replace(licenseUrl, "").replace(/\s*\|\s*$/, "").trim()
    : license || "";

  let imageNode: ReactNode;
  if (pinterestPinId) {
    imageNode = (
      <div className={className + " recipe-image-pinterest-frame"}>
        <iframe
          title={alt + " — Pinterest"}
          src={"https://assets.pinterest.com/ext/embed.html?id=" + encodeURIComponent(pinterestPinId)}
          loading="lazy"
          referrerPolicy="strict-origin-when-cross-origin"
        />
      </div>
    );
  } else if (!src || failed) {
    const fallback = lang === "ar" ? "الصورة غير متاحة" : "Photo indisponible";
    imageNode = (
      <div className={"recipe-image-placeholder " + className} role="img" aria-label={alt + " — " + fallback}>
        <span>{fallback}</span>
      </div>
    );
  } else {
    imageNode = (
      <img
        className={className}
        src={src}
        alt={alt}
        loading="lazy"
        decoding="async"
        onError={() => setFailed(true)}
      />
    );
  }

  return (
    <>
      {imageNode}
      {safeSource && (
        <p className="recipe-image-credit">
          <a href={safeSource} target="_blank" rel="noopener noreferrer">
            {lang === "ar" ? "مصدر الصورة" : "Source de la photo"}
          </a>
          {licenseLabel && <span>{licenseLabel}</span>}
          {licenseUrl && (
            <a href={licenseUrl} target="_blank" rel="noopener noreferrer">
              {lang === "ar" ? "الرخصة" : "Licence"}
            </a>
          )}
        </p>
      )}
    </>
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
      <RecipeImage src={recipe.image_reference} alt={primaryTitle} lang={lang} className="recipe-card-image" source={recipe.image_source} license={recipe.image_license} />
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
  const [servings, setServings] = useState(recipe.default_servings);
  const quantityScale = servings / recipe.default_servings;
  const formatQuantity = (quantity: number) => Number((quantity * quantityScale).toFixed(2));

  return (
    <section className="detail-page">
      <button type="button" className="btn btn-text" onClick={onBack}>
        <Icon name="chevron" />
        {t.backResults}
      </button>
      <div className="detail-hero">
        <RecipeImage src={recipe.image_reference} alt={primaryTitle} lang={lang} className="recipe-detail-image" source={recipe.image_source} license={recipe.image_license} />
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
          <div className="card-heading-row">
            <h3>{t.ingredientsHeading}</h3>
            <div className="servings-control" role="group" aria-label={t.servings}>
              <button type="button" className="servings-button" onClick={() => setServings((value) => Math.max(1, value - 1))} disabled={servings <= 1} aria-label={t.decreaseServings}>−</button>
              <span className="servings-value"><Num>{servings}</Num> {t.servings}</span>
              <button type="button" className="servings-button" onClick={() => setServings((value) => Math.min(20, value + 1))} disabled={servings >= 20} aria-label={t.increaseServings}>+</button>
            </div>
          </div>
          <ul className="ingredient-list">
            {recipe.ingredients
              .filter(
                (item, idx, arr) =>
                  arr.findIndex(
                    (other) =>
                      other.ingredient_id === item.ingredient_id &&
                      other.quantity === item.quantity &&
                      other.unit === item.unit,
                  ) === idx,
              )
              .map((item, idx) => (
                <li key={`${item.ingredient_id}-${item.quantity}-${item.unit}-${idx}`}>
                  <span className="qty">
                    <Num>{formatQuantity(item.quantity)}</Num>{" "}
                    {formatIngredientUnit(formatQuantity(item.quantity), item.unit, lang)}
                  </span>
                  <strong>{lang === "ar" ? (item.name_ar || "مكوّن") : (item.name_fr || "Ingrédient")}</strong>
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


function AdminLoginDialog({ lang, onClose, onAuthenticated }: { lang: Lang; onClose: () => void; onAuthenticated: () => void }) {
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const copy = lang === "ar"
    ? { title: "دخول الإدارة", label: "كلمة المرور", submit: "دخول", cancel: "إلغاء", failed: "تعذّر تسجيل الدخول. تحقّق من كلمة المرور وحاول مجدداً." }
    : { title: "Accès administrateur", label: "Mot de passe", submit: "Se connecter", cancel: "Annuler", failed: "Connexion impossible. Vérifie le mot de passe et réessaie." };

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!password || busy) return;
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/v1/admin/login", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password }),
      });
      if (!response.ok) throw new Error("Login failed");
      const result = await response.json() as { authenticated?: boolean };
      if (!result.authenticated) throw new Error("Login failed");
      onAuthenticated();
      onClose();
    } catch {
      setError(copy.failed);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="admin-dialog-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section className="admin-dialog" role="dialog" aria-modal="true" aria-labelledby="admin-login-title" dir={lang === "ar" ? "rtl" : "ltr"}>
        <button type="button" className="admin-dialog-close" onClick={onClose} aria-label={copy.cancel}>×</button>
        <p className="eyebrow">Ntaybo</p>
        <h2 id="admin-login-title">{copy.title}</h2>
        <form onSubmit={submit}>
          <label className="field-label" htmlFor="admin-password">{copy.label}</label>
          <input id="admin-password" className="input" type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required autoFocus />
          {error && <p className="admin-login-error" role="alert">{error}</p>}
          <div className="admin-dialog-actions">
            <button type="button" className="btn btn-text" onClick={onClose}>{copy.cancel}</button>
            <button type="submit" className="btn btn-primary" disabled={busy || !password}>{busy ? "…" : copy.submit}</button>
          </div>
        </form>
      </section>
    </div>
  );
}

function App() {
  const initialRoute = parseHash(typeof window !== "undefined" ? window.location.hash : "");
  const [lang, setLang] = useState<Lang>("fr");
  const [view, setView] = useState<View>(initialRoute.view);
  const [text, setText] = useState("");
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [excludedAllergens, setExcludedAllergens] = useState<string[]>([]);
  const [manualQuery, setManualQuery] = useState("");
  const [manualMatches, setManualMatches] = useState<IngredientItem[]>([]);
  const [manualStatus, setManualStatus] = useState("");
  const [results, setResults] = useState<{ now: RecipeMatch[]; soon: RecipeMatch[] } | null>(null);
  const [resultsMode, setResultsMode] = useState<"match" | "browse">("match");
  const [difficultyFilter, setDifficultyFilter] = useState("");
  const [timeFilter, setTimeFilter] = useState("");
  const [countryFilter, setCountryFilter] = useState("");
  const [detail, setDetail] = useState<RecipeDetail | null>(null);
  const [cooking, setCooking] = useState(initialRoute.cooking);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [adminAuthenticated, setAdminAuthenticated] = useState(false);
  const [showAdminLogin, setShowAdminLogin] = useState(false);

  const t = COPY[lang];

  useEffect(() => {
    let active = true;
    fetch("/api/v1/admin/session", { credentials: "same-origin" })
      .then((response) => response.ok ? response.json() : { authenticated: false })
      .then((data: { authenticated?: boolean }) => { if (active) setAdminAuthenticated(Boolean(data.authenticated)); })
      .catch(() => { if (active) setAdminAuthenticated(false); });
    return () => { active = false; };
  }, []);
  const detailIdRef = useRef<string | null>(null);
  detailIdRef.current = detail?.id ?? null;
  const recipeErrorRef = useRef(t.recipeError);
  recipeErrorRef.current = t.recipeError;

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  }, [lang]);

  useEffect(() => {
    let active = true;
    async function syncFromHash() {
      const route = parseHash(window.location.hash);
      setView(route.view);
      setCooking(route.cooking);
      if (!route.recipeId) {
        setDetail(null);
        return;
      }
      if (detailIdRef.current === route.recipeId) return;
      setLoading(true);
      setError("");
      try {
        const fetched = await api.getRecipe(route.recipeId);
        if (active) setDetail(fetched);
      } catch {
        if (active) {
          setDetail(null);
          setCooking(false);
          setError(recipeErrorRef.current);
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    if (parseHash(window.location.hash).recipeId) {
      void syncFromHash();
    }
    window.addEventListener("hashchange", syncFromHash);
    return () => {
      active = false;
      window.removeEventListener("hashchange", syncFromHash);
    };
  }, []);

  function navigateView(nextView: View) {
    setView(nextView);
    setDetail(null);
    setCooking(false);
    const nextHash = formatHash({ view: nextView, recipeId: null, cooking: false });
    if (window.location.hash !== nextHash) {
      window.location.hash = nextHash;
    }
  }

  function toggleLang() {
    setLang((current) => (current === "fr" ? "ar" : "fr"));
  }

  async function parseIngredients(event: FormEvent) {
    event.preventDefault();
    if (!text.trim()) return;
    setLoading(true);
    setError("");
    setResults(null);
    setManualMatches([]);
    setManualStatus("");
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
        cuisine: r.cuisine,
        origin_country: r.origin_country,
        difficulty: r.difficulty,
        total_minutes: r.prep_minutes + r.cook_minutes,
        default_servings: r.default_servings,
        estimated_cost_tnd: r.estimated_cost_tnd,
        image_reference: r.image_reference,
        image_source: r.image_source,
        image_license: r.image_license,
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

  function selectManualIngredient(item: IngredientItem) {
    setCandidates((prev) =>
      prev.some((c) => c.ingredient_id === item.id)
        ? prev
        : [
            ...prev,
            {
              ingredient_id: item.id,
              confidence: 1,
              name_ar: item.name_ar,
              name_fr: item.name_fr,
            },
          ],
    );
    setSelected((prev) => (prev.includes(item.id) ? prev : [...prev, item.id]));
    setManualQuery("");
    setManualMatches([]);
    setManualStatus("");
  }

  async function addManualIngredient() {
    const query = manualQuery.trim();
    if (!query) return;
    setLoading(true);
    setError("");
    setManualStatus("");
    setManualMatches([]);
    try {
      const data = await api.searchIngredients(query);
      if (data.items.length === 0) {
        setManualStatus(t.addIngredientEmpty(query));
      } else if (data.items.length === 1) {
        selectManualIngredient(data.items[0]);
      } else {
        setManualMatches(data.items.slice(0, 6));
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
      const fetched = await api.getRecipe(id);
      setDetail(fetched);
      setCooking(false);
      const nextHash = formatHash({ view: "recipes", recipeId: id, cooking: false });
      if (window.location.hash !== nextHash) {
        window.location.hash = nextHash;
      }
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
        <CookingMode
          recipe={detail}
          lang={lang}
          onExit={() => {
            setCooking(false);
            window.location.hash = formatHash({ view: "recipes", recipeId: detail.id, cooking: false });
          }}
        />
      </main>
    );
  }

  if (detail) {
    return (
      <main className="page-shell" id="main" dir={dir} tabIndex={-1}>
        <a className="skip-link" href="#content">
          {t.skip}
        </a>
        <TopBar lang={lang} onToggleLang={toggleLang} onSignIn={() => setShowAdminLogin(true)} authenticated={adminAuthenticated} />
        <div id="content">
          <RecipeDetailView
            recipe={detail}
            lang={lang}
            onBack={() => {
              setDetail(null);
              window.location.hash = formatHash({ view, recipeId: null, cooking: false });
            }}
            onCook={() => {
              setCooking(true);
              window.location.hash = formatHash({ view: "recipes", recipeId: detail.id, cooking: true });
            }}
          />
        </div>
        <Footer />
        {showAdminLogin && <AdminLoginDialog lang={lang} onClose={() => setShowAdminLogin(false)} onAuthenticated={() => setAdminAuthenticated(true)} />}
      </main>
    );
  }

  const showGroupHeadings = resultsMode === "match";
  const allResultRecipes = results ? [...results.now, ...results.soon] : [];
  const countries = [...new Set(allResultRecipes.map((r) => r.origin_country).filter((x): x is string => !!x))].sort();
  const filterRecipes = (items: RecipeMatch[]) => items.filter((r) =>
    (!difficultyFilter || r.difficulty === difficultyFilter) &&
    (!timeFilter || r.total_minutes <= Number(timeFilter)) &&
    (!countryFilter || r.origin_country === countryFilter));
  const filteredNow = filterRecipes(results?.now ?? []);
  const filteredSoon = filterRecipes(results?.soon ?? []);

  return (
    <main className="page-shell" id="main" dir={dir} tabIndex={-1}>
      <a className="skip-link" href="#content">
        {t.skip}
      </a>
      <TopBar lang={lang} onToggleLang={toggleLang} onSignIn={() => setShowAdminLogin(true)} authenticated={adminAuthenticated} />
      <Tabs lang={lang} view={view} onChange={navigateView} />
      <div id="content">
        {view === "archive" ? (
          <ArchiveView lang={lang} />
        ) : view === "planner" ? (
          <Planner lang={lang} />
        ) : view === "shopping" ? (
          <Shopping lang={lang} onNavigate={navigateView} />
        ) : (
        <>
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
                  onChange={(e) => {
                    setManualQuery(e.target.value);
                    if (manualStatus) setManualStatus("");
                    if (manualMatches.length) setManualMatches([]);
                  }}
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
            {manualStatus && (
              <p className="field-hint" role="status" aria-live="polite" style={{ marginBlockStart: "var(--s-2)" }}>
                {manualStatus}
              </p>
            )}
            {manualMatches.length > 0 && (
              <div style={{ marginBlockStart: "var(--s-3)" }}>
                <p className="field-hint" style={{ marginBlockEnd: "var(--s-2)" }}>
                  {t.addIngredientPick}
                </p>
                <div className="pill-row">
                  {manualMatches.map((item) => (
                    <button
                      type="button"
                      key={item.id}
                      className="pill"
                      onClick={() => selectManualIngredient(item)}
                    >
                      <Icon name="plus" />
                      {lang === "ar" ? item.name_ar : item.name_fr}
                    </button>
                  ))}
                </div>
              </div>
            )}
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
                {resultsMode === "browse" ? t.backCategories : t.editIngredients}
              </button>
            </div>
            <div className="recipe-filters" role="group" aria-label={t.resultsTitle}>
              <label className="filter-field">{t.filterDifficulty}<select className="input" value={difficultyFilter} onChange={(e) => setDifficultyFilter(e.target.value)}><option value="">{t.anyFilter}</option><option value="easy">{t.easy}</option><option value="medium">{t.medium}</option><option value="hard">{t.hard}</option></select></label>
              <label className="filter-field">{t.filterTime}<select className="input" value={timeFilter} onChange={(e) => setTimeFilter(e.target.value)}><option value="">{t.anyFilter}</option><option value="15">15 {t.min}</option><option value="30">30 {t.min}</option><option value="60">60 {t.min}</option></select></label>
              <label className="filter-field">{t.filterCountry}<select className="input" value={countryFilter} onChange={(e) => setCountryFilter(e.target.value)}><option value="">{t.anyFilter}</option>{countries.map((country) => <option key={country} value={country}>{country}</option>)}</select></label>
            </div>
            {filteredNow.length === 0 && filteredSoon.length === 0 ? (
              <div className="empty-state">
                <span className="badge-icon">
                  <Icon name="search" />
                </span>
                <h3>{t.emptyTitle}</h3>
                <p>{t.emptyText}</p>
              </div>
            ) : (
              <>
                {filteredNow.length > 0 && (
                  <div className="result-group">
                    {showGroupHeadings && (
                      <h3 className="group-title">
                        <span className="status-pill status-ready">
                          <Icon name="checkCircle" />
                          {t.cookNow}
                        </span>
                        <span className="visually-hidden">({filteredNow.length})</span>
                      </h3>
                    )}
                    <div className="recipe-grid">
                      {filteredNow.map((recipe) => (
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
                {filteredSoon.length > 0 && (
                  <div className="result-group">
                    <h3 className="group-title">
                      <span className="status-pill status-almost">
                        <Icon name="clock" />
                        {t.almostReady}
                      </span>
                      <span className="visually-hidden">({filteredSoon.length})</span>
                    </h3>
                    <div className="recipe-grid">
                      {filteredSoon.map((recipe) => (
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
        </>
        )}
      </div>
      <Footer />
      {showAdminLogin && <AdminLoginDialog lang={lang} onClose={() => setShowAdminLogin(false)} onAuthenticated={() => setAdminAuthenticated(true)} />}
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
