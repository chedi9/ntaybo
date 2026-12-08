import { FormEvent, StrictMode, useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { api, Candidate, RecipeDetail, RecipeMatch } from "./lib/api";
import "./styles.css";

type Lang = "fr" | "ar";
const LOGO = "https://raw.githubusercontent.com/chedi9/ntaybo/main/ntaybo%20logo/Primary%20Logo.png";

const COPY = {
  fr: {
    langSwitch: "العربية", eyebrow: "L'assistant cuisine du quotidien", heroTitle: "Faites plus avec ce que vous avez.", heroText: "Décrivez les ingrédients de votre cuisine. Ntaybo vous aide à trouver une recette adaptée, sans gaspiller.",
    ingredientsLabel: "Qu'avez-vous dans votre cuisine ?", placeholder: "Ex. tomates, pommes de terre, œufs, harissa…", inputHint: "Écrivez plusieurs ingrédients, en français ou en arabe.", analyze: "Analyser les ingrédients", analyzing: "Analyse en cours…",
    confirmTitle: "Vérifiez votre sélection", confirmText: "Ajoutez ou retirez des ingrédients avant de chercher.", selected: "sélectionné(s)", clear: "Tout effacer", addPlaceholder: "Rechercher un ingrédient…", add: "Ajouter", noSuggestion: "Aucun ingrédient trouvé. Essayez un autre terme.", allergenTitle: "Exclure les allergènes", find: "Trouver des recettes", searching: "Recherche…",
    discover: "À explorer", discoverText: "Des idées pour commencer", categories: ["Repas rapides", "Cuisine tunisienne", "Petit budget", "Desserts"], categorySlugs: ["quick_meals", "traditional", "budget_friendly", "desserts"],
    results: "Vos idées de repas", now: "Vous pouvez cuisiner maintenant", nowText: "Toutes les ingrédients nécessaires sont disponibles.", soon: "Presque prêt", soonText: "Il ne vous manque que quelques ingrédients.", edit: "Modifier les ingrédients", empty: "Aucune recette pour le moment", emptyText: "Ajoutez un ingrédient ou explorez une catégorie pour découvrir d'autres idées.",
    min: "min", servings: "portions", easy: "Facile", medium: "Moyen", hard: "Difficile", missing: "À ajouter", open: "Voir la recette", back: "Retour aux recettes", verified: "Recette vérifiée", ingredients: "Ingrédients", have: "Vous avez", need: "À prévoir", steps: "Préparation", optional: "facultatif", start: "Commencer à cuisiner", cookMode: "Mode cuisine", step: "Étape", previous: "Précédente", next: "Suivante", done: "Terminer", startTimer: "Lancer le minuteur", pauseTimer: "Pause", resetTimer: "Réinitialiser", timerFinished: "Temps écoulé", leave: "Quitter le mode cuisine", retry: "Réessayer", apiError: "Connexion impossible. Vérifiez votre connexion et réessayez.", matchError: "La recherche a échoué. Réessayez.", recipeError: "Cette recette ne peut pas être chargée.", noSteps: "Aucune étape disponible."
  },
  ar: {
    langSwitch: "Français", eyebrow: "مساعدك للطبخ كل يوم", heroTitle: "طيّب أكثر بالموجود عندك.", heroText: "اكتب المكوّنات اللي عندك في الكوجينة. نطيبو يعاونك تلقى وصفة مناسبة ومن غير تبذير.",
    ingredientsLabel: "شنوّة عندك في الكوجينة؟", placeholder: "مثال: طماطم، بطاطا، عظم، هريسة…", inputHint: "تنجم تكتب أكثر من مكوّن، بالعربي ولا بالفرنسي.", analyze: "حلّل المكوّنات", analyzing: "جاري التحليل…",
    confirmTitle: "ثبّت المكوّنات", confirmText: "زيد ولا انحّي المكوّنات قبل البحث.", selected: "مختار", clear: "امسح الكل", addPlaceholder: "قلّب على مكوّن…", add: "إضافة", noSuggestion: "ما لقيناش المكوّن. جرّب كلمة أخرى.", allergenTitle: "استبعاد مسبّبات الحساسية", find: "قلّب على وصفات", searching: "جاري البحث…",
    discover: "اكتشف", discoverText: "أفكار باش تبدأ", categories: ["وجبات سريعة", "مطبخ تونسي", "اقتصادي", "حلويات"], categorySlugs: ["quick_meals", "traditional", "budget_friendly", "desserts"],
    results: "أفكار لوجباتك", now: "تنجم تطيّب توّة", nowText: "المكوّنات اللازمة الكل موجودة عندك.", soon: "قريب تكمّل", soonText: "ناقصك كان شوية مكوّنات.", edit: "بدّل المكوّنات", empty: "ما لقيناش وصفات توّة", emptyText: "زيد مكوّن ولا اكتشف تصنيف آخر باش تلقى أفكار جديدة.",
    min: "دق", servings: "حصص", easy: "سهل", medium: "متوسط", hard: "صعيب", missing: "ناقصك", open: "شوف الوصفة", back: "الرجوع للوصفات", verified: "وصفة مراجعة", ingredients: "المكوّنات", have: "موجود عندك", need: "يلزمك", steps: "طريقة التحضير", optional: "اختياري", start: "ابدأ الطبخ", cookMode: "وضع الطبخ", step: "الخطوة", previous: "السابقة", next: "التالية", done: "كمّل", startTimer: "ابدأ المؤقّت", pauseTimer: "إيقاف مؤقّت", resetTimer: "إعادة", timerFinished: "وفّى الوقت", leave: "الخروج من وضع الطبخ", retry: "عاود", apiError: "ما نجّمش نتصلو بالخادم. تثبّت من الإنترنت وعاود.", matchError: "البحث ما نجحش. عاود المحاولة.", recipeError: "ما نجّمش نحمّلو الوصفة.", noSteps: "ما فماش خطوات متوفّرة."
  }
} as const;

function difficulty(value: string, lang: Lang) {
  const t = COPY[lang];
  return value === "easy" ? t.easy : value === "medium" ? t.medium : value === "hard" ? t.hard : value;
}

function Header({ lang, onLanguage }: { lang: Lang; onLanguage: () => void }) {
  return <header className="topbar">
    <a className="brand" href="#" aria-label="Ntaybo home"><img src={LOGO} alt="Ntaybo" /></a>
    <div className="header-right"><span className="header-note">Make every meal count.</span><button className="language-button" onClick={onLanguage}>{COPY[lang].langSwitch}</button></div>
  </header>;
}

function RecipeCard({ recipe, lang, onOpen, almost = false }: { recipe: RecipeMatch; lang: Lang; onOpen: (id: string) => void; almost?: boolean }) {
  const t = COPY[lang];
  const title = lang === "ar" ? recipe.title_ar : recipe.title_fr;
  const missing = recipe.missing_ingredients.map((x) => lang === "ar" ? x.name_ar : x.name_fr);
  return <article className="recipe-card">
    <div className="recipe-art" aria-hidden="true"><span className="art-orbit orbit-a" /><span className="art-orbit orbit-b" /><span className="art-label">NTAYBO</span><span className="art-index">{String(recipe.recipe_id).slice(-2).toUpperCase()}</span></div>
    <div className="recipe-card-body">
      <div className="recipe-card-top"><span className="recipe-type">{almost ? t.soon : t.now}</span><span className="difficulty">{difficulty(recipe.difficulty, lang)}</span></div>
      <h3>{title}</h3><p className="recipe-secondary" dir={lang === "ar" ? "ltr" : "rtl"}>{lang === "ar" ? recipe.title_fr : recipe.title_ar}</p>
      <p className="recipe-explanation">{recipe.explanation}</p>
      <div className="recipe-facts"><span>◷ {recipe.total_minutes} {t.min}</span><span>{recipe.default_servings} {t.servings}</span>{recipe.estimated_cost_tnd != null && <span>≈ {recipe.estimated_cost_tnd.toFixed(1)} TND</span>}</div>
      {missing.length > 0 && <p className="missing-line"><strong>{t.missing}:</strong> {missing.join("، ")}</p>}
      <button className="text-action" onClick={() => onOpen(recipe.recipe_id)}>{t.open}<span aria-hidden="true"> ↗</span></button>
    </div>
  </article>;
}

function RecipeDetailView({ recipe, lang, owned, onBack, onCook }: { recipe: RecipeDetail; lang: Lang; owned: string[]; onBack: () => void; onCook: () => void }) {
  const t = COPY[lang];
  const title = lang === "ar" ? recipe.title_ar : recipe.title_fr;
  const description = lang === "ar" ? recipe.description_ar : recipe.description_fr;
  const have = owned.length ? recipe.ingredients.filter((x) => owned.includes(x.ingredient_id)) : recipe.ingredients;
  const missing = owned.length ? recipe.ingredients.filter((x) => !owned.includes(x.ingredient_id) && !x.is_optional) : [];
  const renderIngredient = (item: RecipeDetail["ingredients"][number]) => <li key={item.ingredient_id}><span className="ingredient-amount">{item.quantity} {item.unit}</span><strong>{item.ingredient_id.replace("ing_", "").replaceAll("_", " ")}</strong>{item.is_optional && <small>{t.optional}</small>}</li>;
  return <section className="detail-page">
    <button className="back-button" onClick={onBack}>← {t.back}</button>
    <div className="detail-hero"><div className="detail-copy"><span className="eyebrow">{t.verified}</span><h1>{title}</h1><p className="detail-description">{description}</p><div className="detail-stats"><span>◷ {recipe.prep_minutes + recipe.cook_minutes} {t.min}</span><span>{recipe.default_servings} {t.servings}</span><span>{difficulty(recipe.difficulty, lang)}</span>{recipe.estimated_cost_tnd != null && <span>≈ {recipe.estimated_cost_tnd.toFixed(1)} TND</span>}</div></div><div className="detail-art" aria-hidden="true"><span>NTAYBO</span></div></div>
    <div className="detail-columns"><section className="detail-section"><h2>{t.ingredients}</h2>{have.length > 0 && <><h3 className="list-label have-label">{t.have}</h3><ul className="ingredient-list">{have.map(renderIngredient)}</ul></>}{missing.length > 0 && <><h3 className="list-label missing-label">{t.need}</h3><ul className="ingredient-list">{missing.map(renderIngredient)}</ul></>}{have.length === 0 && missing.length === 0 && <ul className="ingredient-list">{recipe.ingredients.map(renderIngredient)}</ul>}</section>
    <section className="detail-section"><h2>{t.steps}</h2><ol className="step-list">{recipe.steps.map((step) => <li key={step.step_number}><span className="step-number">{step.step_number}</span><div><p>{lang === "ar" ? step.instruction_ar : step.instruction_fr}</p>{step.duration_minutes != null && <small>◷ {step.duration_minutes} {t.min}</small>}</div></li>)}</ol></section></div>
    {recipe.videos?.some((v) => v.youtube_url || v.url) && <div className="video-note">Vidéo associée : <a href={recipe.videos.find((v) => v.youtube_url || v.url)?.youtube_url ?? recipe.videos.find((v) => v.url)?.url} target="_blank" rel="noreferrer">{recipe.videos.find((v) => v.title)?.title ?? "Voir la vidéo"}</a></div>}
    <div className="detail-footer"><div><span className="eyebrow">{t.cookMode}</span><h2>{lang === "ar" ? "كل شيء واضح؟ يلا نطيبو." : "Prêt à passer aux fourneaux ?"}</h2><p>{lang === "ar" ? "اتبع الخطوات وحدة بوحدة." : "Suivez les étapes à votre rythme."}</p></div><button className="primary-button" onClick={onCook}>{t.start} <span>→</span></button></div>
  </section>;
}

function CookingMode({ recipe, lang, onExit }: { recipe: RecipeDetail; lang: Lang; onExit: () => void }) {
  const t = COPY[lang]; const [step, setStep] = useState(0); const [seconds, setSeconds] = useState(0); const [running, setRunning] = useState(false);
  const current = recipe.steps[step];
  useEffect(() => { if (!running || seconds <= 0) return; const id = window.setInterval(() => setSeconds((s) => Math.max(0, s - 1)), 1000); return () => window.clearInterval(id); }, [running, seconds]);
  useEffect(() => { if (seconds === 0) setRunning(false); }, [seconds]);
  const startTimer = () => { if (!current?.duration_minutes) return; setSeconds(current.duration_minutes * 60); setRunning(true); };
  const mm = Math.floor(seconds / 60).toString().padStart(2, "0"); const ss = (seconds % 60).toString().padStart(2, "0");
  if (!current) return <section className="cook-screen"><button className="back-button" onClick={onExit}>{t.leave}</button><h1>{t.noSteps}</h1></section>;
  return <section className="cook-screen">
    <div className="cook-top"><button className="back-button" onClick={onExit}>← {t.leave}</button><span>{t.step} {step + 1} / {recipe.steps.length}</span></div>
    <div className="cook-progress" role="progressbar" aria-valuemin={0} aria-valuemax={recipe.steps.length} aria-valuenow={step + 1}><span style={{ width: `${((step + 1) / recipe.steps.length) * 100}%` }} /></div>
    <div className="cook-content"><span className="eyebrow">{t.cookMode}</span><div className="cook-number">{String(step + 1).padStart(2, "0")}</div><h1>{lang === "ar" ? current.instruction_ar : current.instruction_fr}</h1><p className="cook-secondary" dir={lang === "ar" ? "ltr" : "rtl"}>{lang === "ar" ? current.instruction_fr : current.instruction_ar}</p>
      {current.duration_minutes != null && <div className="timer-panel"><span className="timer-time">{seconds > 0 ? `${mm}:${ss}` : `${current.duration_minutes}:00`}</span><span className="timer-caption">{seconds === 0 ? t.startTimer : running ? t.pauseTimer : t.timerFinished}</span><div className="timer-actions"><button className="secondary-button" onClick={() => { if (seconds === 0) startTimer(); else setRunning((v) => !v); }}>{seconds === 0 ? t.startTimer : running ? t.pauseTimer : t.startTimer}</button><button className="quiet-button" onClick={() => { setRunning(false); setSeconds(0); }}>{t.resetTimer}</button></div></div>}
    </div>
    <div className="cook-controls"><button className="secondary-button" disabled={step === 0} onClick={() => { setStep((s) => s - 1); setRunning(false); setSeconds(0); }}>← {t.previous}</button>{step < recipe.steps.length - 1 ? <button className="primary-button" onClick={() => { setStep((s) => s + 1); setRunning(false); setSeconds(0); }}>{t.next} →</button> : <button className="primary-button" onClick={onExit}>{t.done} ✓</button>}</div>
  </section>;
}

function App() {
  const [lang, setLang] = useState<Lang>("fr"); const [text, setText] = useState(""); const [candidates, setCandidates] = useState<Candidate[]>([]); const [selected, setSelected] = useState<string[]>([]);
  const [manualQuery, setManualQuery] = useState(""); const [manualOptions, setManualOptions] = useState<Candidate[]>([]); const [excludedAllergens, setExcludedAllergens] = useState<string[]>([]);
  const [results, setResults] = useState<{ now: RecipeMatch[]; soon: RecipeMatch[] } | null>(null); const [detail, setDetail] = useState<RecipeDetail | null>(null); const [cooking, setCooking] = useState(false);
  const [loading, setLoading] = useState(false); const [error, setError] = useState(""); const [category, setCategory] = useState("");
  const t = COPY[lang];
  useEffect(() => { document.documentElement.lang = lang; document.documentElement.dir = lang === "ar" ? "rtl" : "ltr"; }, [lang]);
  const chosen = useMemo(() => candidates.filter((c) => selected.includes(c.ingredient_id)), [candidates, selected]);
  async function parseIngredients(event: FormEvent) {
    event.preventDefault(); if (!text.trim()) return; setLoading(true); setError(""); setResults(null);
    try { const data = await api.parseText(text); setCandidates(data.candidates); setSelected([]); if (!data.candidates.length) setError(t.noSuggestion); }
    catch { setError(t.apiError); } finally { setLoading(false); }
  }
  async function searchManual() {
    if (!manualQuery.trim()) return; setLoading(true); setError("");
    try { const data = await api.searchIngredients(manualQuery); setManualOptions(data.items.map((x) => ({ ingredient_id: x.id, confidence: 1, name_ar: x.name_ar, name_fr: x.name_fr }))); if (!data.items.length) setError(t.noSuggestion); }
    catch { setError(t.apiError); } finally { setLoading(false); }
  }
  function addCandidate(c: Candidate) { setCandidates((prev) => prev.some((x) => x.ingredient_id === c.ingredient_id) ? prev : [...prev, c]); setSelected((prev) => prev.includes(c.ingredient_id) ? prev : [...prev, c.ingredient_id]); setManualOptions([]); setManualQuery(""); }
  async function findRecipes() { if (!selected.length) return; setLoading(true); setError(""); setCategory(""); try { const data = await api.matchRecipes(selected, excludedAllergens); setResults({ now: data.you_can_cook_now, soon: data.almost_ready }); } catch { setError(t.matchError); } finally { setLoading(false); } }
  async function browseCategory(slug: string) { setLoading(true); setError(""); setCategory(slug); try { const data = await api.listRecipes(slug); const mapped: RecipeMatch[] = data.items.map((r) => ({ recipe_id: r.id, slug: r.slug, title_ar: r.title_ar, title_fr: r.title_fr, difficulty: r.difficulty, total_minutes: r.prep_minutes + r.cook_minutes, default_servings: r.default_servings, estimated_cost_tnd: r.estimated_cost_tnd, coverage: 1, missing_ingredients: [], explanation: "" })); setResults({ now: mapped, soon: [] }); } catch { setError(t.matchError); } finally { setLoading(false); } }
  async function openRecipe(id: string) { setLoading(true); setError(""); try { setDetail(await api.getRecipe(id)); } catch { setError(t.recipeError); } finally { setLoading(false); } }
  function toggleAllergen(id: string) { setExcludedAllergens((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]); }
  function clearIngredients() { setCandidates([]); setSelected([]); setText(""); setResults(null); setCategory(""); }
  if (cooking && detail) return <main className="app-shell"><CookingMode recipe={detail} lang={lang} onExit={() => setCooking(false)} /></main>;
  return <main className="app-shell">
    <Header lang={lang} onLanguage={() => setLang((v) => v === "fr" ? "ar" : "fr")} />
    {detail ? <RecipeDetailView recipe={detail} lang={lang} owned={selected} onBack={() => setDetail(null)} onCook={() => setCooking(true)} /> : <>
      <section className="hero">
        <div className="hero-copy"><span className="eyebrow">{t.eyebrow}</span><h1>{t.heroTitle}</h1><p>{t.heroText}</p>
          <form className="ingredient-form" onSubmit={parseIngredients}><label htmlFor="ingredient-entry">{t.ingredientsLabel}</label><textarea id="ingredient-entry" value={text} onChange={(e) => setText(e.target.value)} placeholder={t.placeholder} rows={3} /><span className="input-hint">{t.inputHint}</span><button className="primary-button" disabled={loading || !text.trim()}>{loading ? t.analyzing : t.analyze}<span>→</span></button></form>
        </div>
        <div className="hero-visual" aria-hidden="true"><div className="hero-sun" /><div className="hero-plate"><div className="plate-inner"><span className="plate-leaf leaf-one" /><span className="plate-leaf leaf-two" /><span className="plate-dot dot-one" /><span className="plate-dot dot-two" /><span className="plate-dot dot-three" /></div></div><div className="hero-note note-one">FRESH IDEAS</div><div className="hero-note note-two">LESS WASTE</div></div>
      </section>
      {error && <div className="alert" role="alert"><span>{error}</span><button onClick={() => setError("")} aria-label="Dismiss">×</button></div>}
      {candidates.length > 0 && <section className="selection-panel">
        <div className="section-heading"><div><span className="eyebrow">01 / {t.ingredients}</span><h2>{t.confirmTitle}</h2><p>{t.confirmText}</p></div><span className="selection-count">{selected.length} {t.selected}</span></div>
        <div className="ingredient-chips">{chosen.map((c) => <span className="ingredient-chip" key={c.ingredient_id}>{lang === "ar" ? c.name_ar : c.name_fr}<button onClick={() => setSelected((p) => p.filter((x) => x !== c.ingredient_id))} aria-label={`Remove ${c.name_fr}`}>×</button></span>)}</div>
        <div className="candidate-options">{candidates.filter((c) => !selected.includes(c.ingredient_id)).map((c) => <button className="suggestion-chip" key={c.ingredient_id} onClick={() => addCandidate(c)}>+ {lang === "ar" ? c.name_ar : c.name_fr}</button>)}</div>
        <div className="manual-add"><input value={manualQuery} onChange={(e) => setManualQuery(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); searchManual(); } }} placeholder={t.addPlaceholder} aria-label={t.addPlaceholder} /><button className="secondary-button" onClick={searchManual} disabled={loading || !manualQuery.trim()}>{t.add}</button></div>
        {manualOptions.length > 0 && <div className="manual-options" aria-label={t.addPlaceholder}>{manualOptions.map((c) => <button key={c.ingredient_id} onClick={() => addCandidate(c)}>{lang === "ar" ? c.name_ar : c.name_fr}<span>+</span></button>)}</div>}
        <div className="allergen-box"><h3>{t.allergenTitle}</h3><div className="allergen-list">{(lang === "ar" ? [{id:"eggs",label:"البيض"},{id:"fish",label:"الحوت"},{id:"dairy",label:"الحليب"},{id:"gluten",label:"الغلوتين"}] : [{id:"eggs",label:"Œufs"},{id:"fish",label:"Poisson"},{id:"dairy",label:"Lait"},{id:"gluten",label:"Gluten"}]).map((a) => <label className="allergen-option" key={a.id}><input type="checkbox" checked={excludedAllergens.includes(a.id)} onChange={() => toggleAllergen(a.id)} /><span>{a.label}</span></label>)}</div></div>
        <div className="selection-footer"><button className="quiet-button" onClick={clearIngredients}>{t.clear}</button><button className="primary-button" disabled={loading || !selected.length} onClick={findRecipes}>{loading ? t.searching : t.find}<span>→</span></button></div>
      </section>}
      {results && <section className="results-section"><div className="section-heading"><div><span className="eyebrow">02 / {t.results}</span><h2>{t.results}</h2></div><button className="quiet-button" onClick={() => { setResults(null); setCategory(""); }}>{t.edit}</button></div>
        {loading ? <div className="loading-state"><span className="loader" />{t.searching}</div> : results.now.length + results.soon.length === 0 ? <div className="empty-state"><div className="empty-mark">N</div><h3>{t.empty}</h3><p>{t.emptyText}</p><button className="secondary-button" onClick={clearIngredients}>{t.clear}</button></div> : <>
          {results.now.length > 0 && <div className="result-group"><div className="result-heading"><div><h3>{t.now}</h3><p>{t.nowText}</p></div><span>{results.now.length.toString().padStart(2,"0")}</span></div><div className="recipe-grid">{results.now.map((r) => <RecipeCard key={r.recipe_id} recipe={r} lang={lang} onOpen={openRecipe} />)}</div></div>}
          {results.soon.length > 0 && <div className="result-group"><div className="result-heading"><div><h3>{t.soon}</h3><p>{t.soonText}</p></div><span>{results.soon.length.toString().padStart(2,"0")}</span></div><div className="recipe-grid">{results.soon.map((r) => <RecipeCard key={r.recipe_id} recipe={r} lang={lang} onOpen={openRecipe} almost />)}</div></div>}
        </>}
      </section>}
      {!results && <section className="discovery-section"><div className="section-heading"><div><span className="eyebrow">03 / NTAYBO PICKS</span><h2>{t.discover}</h2><p>{t.discoverText}</p></div></div><div className="category-grid">{t.categories.map((c, i) => <button key={c} className={category === t.categorySlugs[i] ? "category-tile active" : "category-tile"} onClick={() => browseCategory(t.categorySlugs[i])} disabled={loading}><span className="category-number">0{i + 1}</span><strong>{c}</strong><span className="category-arrow">↗</span></button>)}</div></section>}
      <footer className="site-footer"><img src={LOGO} alt="" /><span>Make every meal count.</span><span>© Ntaybo</span></footer>
    </>}
    {loading && detail === null && !results && <div className="global-loading" role="status"><span className="loader" />{t.analyzing}</div>}
  </main>;
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
