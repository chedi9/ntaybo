import { FormEvent, useEffect, useState } from "react";
import { Confirmation } from "./components/Confirmation";
import { Discovery } from "./components/Discovery";
import { Hero } from "./components/Hero";
import { Results } from "./components/Results";
import { COPY, type Lang } from "./i18n";
import { api, type Candidate, type RecipeDetail, type RecipeMatch } from "./lib/api";
import { CookingMode } from "./screens/CookingMode";
import { RecipeDetailView } from "./screens/RecipeDetailView";

export function App() {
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
      const data = await api.listRecipes(slug, excludedAllergens);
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
      <Hero lang={lang} text={text} loading={loading} onTextChange={setText} onSubmit={parseIngredients} />
      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      {candidates.length > 0 && (
        <Confirmation
          lang={lang}
          candidates={candidates}
          selected={selected}
          excludedAllergens={excludedAllergens}
          manualQuery={manualQuery}
          loading={loading}
          stale={stale}
          onToggleCandidate={toggleCandidate}
          onManualQueryChange={setManualQuery}
          onAddManual={addManualIngredient}
          onToggleAllergen={toggleAllergen}
          onSearch={findRecipes}
        />
      )}
      {results && (
        <Results lang={lang} results={results} onEdit={() => setResults(null)} onOpen={openRecipe} />
      )}
      {!candidates.length && !results && <Discovery lang={lang} excludedAllergens={excludedAllergens} onBrowse={browseCategory} />}
    </main>
  );
}
