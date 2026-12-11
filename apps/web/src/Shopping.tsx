import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, IngredientItem, RecipeDetail } from "./lib/api";
import { loadPlan, MEALS, DAYS, slotKey } from "./planStore";
import {
  asCategory, buildShoppingItems, CATEGORY_LABEL, CATEGORY_ORDER, CategoryId, formatQuantities, ShoppingItem,
} from "./shoppingList";
import { Alt, Icon, Lang, Num, otherLang } from "./ui";

const COPY = {
  fr: {
    title: "Liste de courses",
    intro: "Calculée à partir de ton planning, pour le nombre de personnes choisi. Coche ce que tu as déjà.",
    loading: "Calcul de la liste…",
    loadError: "Impossible de charger les recettes du planning.",
    retry: "Réessayer",
    emptyTitle: "Rien à acheter pour l'instant",
    emptyBody: "Ajoute des repas dans le planificateur et la liste se remplit toute seule.",
    goPlanner: "Ouvrir le planificateur",
    forPeople: (n: number) => `Pour ${n} ${n > 1 ? "personnes" : "personne"}`,
    meals: (n: number) => `${n} ${n > 1 ? "repas planifiés" : "repas planifié"}`,
    progress: (done: number, total: number) => `${done} sur ${total} cochés`,
    optional: "Inclure les ingrédients optionnels",
    pantry: "Basique",
    optionalTag: "Optionnel",
    have: "Je l'ai",
    haveLabel: (name: string) => `J'ai déjà ${name} à la maison`,
    haveTitle: (n: number) => `Déjà à la maison (${n})`,
    haveHint: "Ces articles ne sont ni comptés ni copiés. Ils restent mémorisés d'une semaine à l'autre.",
    need: "Remettre",
    needLabel: (name: string) => `Remettre ${name} dans la liste`,
    skipped: (n: number) => (n === 1 ? "1 repas du planning n'a pas pu être chargé et n'est pas compté." : `${n} repas du planning n'ont pas pu être chargés et ne sont pas comptés.`),
    manualTitle: "Ajouts manuels",
    manualLabel: "Ajouter un article",
    manualPlaceholder: "Ex. : pain, détergent…",
    add: "Ajouter",
    remove: (name: string) => `Retirer ${name}`,
    copy: "Copier la liste",
    copied: "Liste copiée.",
    copyFailed: "Copie impossible sur cet appareil.",
    share: "Partager",
    uncheckAll: "Tout décocher",
    noPrice: "Les prix par article ne sont pas disponibles : aucun total n'est affiché pour la liste.",
    header: "Ntaybo — Liste de courses",
  },
  ar: {
    title: "قائمة الشراء",
    intro: "محسوبة من جمعتك على حسب عدد الأشخاص. حدّد اللي عندك في الدار.",
    loading: "نحسبو في القائمة…",
    loadError: "ما نجّمناش نحمّلو وصفات المخطّط.",
    retry: "عاود جرّب",
    emptyTitle: "ما عندك شي تشريه توّا",
    emptyBody: "زيد أكلات في المخطّط والقائمة تتعمّر وحدها.",
    goPlanner: "ادخل للمخطّط",
    forPeople: (n: number) => `لـ ${n} ${n > 2 && n < 11 ? "أشخاص" : "شخص"}`,
    meals: (n: number) => `${n} ${n > 2 && n < 11 ? "أكلات مبرمجة" : "أكلة مبرمجة"}`,
    progress: (done: number, total: number) => `${done} من ${total} محدّدة`,
    optional: "زيد المكوّنات الاختيارية",
    pantry: "أساسي",
    optionalTag: "اختياري",
    have: "عندي",
    haveLabel: (name: string) => `عندي ${name} في الدار`,
    haveTitle: (n: number) => `عندي في الدار (${n})`,
    haveHint: "هذي المواد ما تتحسبش وما تتنسخش، وتبقى محفوظة من جمعة لجمعة.",
    need: "رجّعها",
    needLabel: (name: string) => `رجّع ${name} للقائمة`,
    skipped: (n: number) => (n === 1 ? "ما نجّمناش نحمّلو أكلة من المخطّط وما تحسبش." : `ما نجّمناش نحمّلو ${n} ${n > 2 && n < 11 ? "أكلات" : "أكلة"} من المخطّط وما تحسبوش.`),
    manualTitle: "إضافات يدوية",
    manualLabel: "زيد حاجة",
    manualPlaceholder: "مثلاً: خبز، صابون…",
    add: "زيد",
    remove: (name: string) => `حذف ${name}`,
    copy: "انسخ القائمة",
    copied: "القائمة تنسخت.",
    copyFailed: "ما نجّمناش ننسخو على هذا الجهاز.",
    share: "مشاركة",
    uncheckAll: "امسح كل التحديد",
    noPrice: "ما عندناش أسعار المواد، لهذا ما نعرضوش مجموع للقائمة.",
    header: "نطيبو — قائمة الشراء",
  },
};

const STORAGE_KEY = "ntaybo.shopping.v1";
type Manual = { id: string; text: string; checked: boolean };
type Saved = { checked: string[]; have: string[]; manual: Manual[]; includeOptional: boolean };

function loadSaved(): Saved {
  try {
    const parsed = JSON.parse(window.localStorage.getItem(STORAGE_KEY) ?? "null") as Partial<Saved> | null;
    return {
      checked: Array.isArray(parsed?.checked) ? parsed!.checked.filter((x) => typeof x === "string") : [],
      have: Array.isArray(parsed?.have) ? parsed!.have.filter((x) => typeof x === "string") : [],
      manual: Array.isArray(parsed?.manual)
        ? parsed!.manual.filter((m) => m && typeof m.id === "string" && typeof m.text === "string").map((m) => ({ id: m.id, text: m.text, checked: !!m.checked }))
        : [],
      includeOptional: !!parsed?.includeOptional,
    };
  } catch {
    return { checked: [], have: [], manual: [], includeOptional: false };
  }
}

const fallbackName = (id: string) => id.replace(/^ing_/, "").replace(/_/g, " ");

export function Shopping({ lang, onNavigate }: { lang: Lang; onNavigate: (view: "planner") => void }) {
  const t = COPY[lang];
  const [plan] = useState(loadPlan);
  const [saved, setSaved] = useState(loadSaved);
  const [recipes, setRecipes] = useState<Map<string, RecipeDetail> | null>(null);
  const [ingredients, setIngredients] = useState<Map<string, IngredientItem>>(new Map());
  const [error, setError] = useState(false);
  const [draft, setDraft] = useState("");
  const [status, setStatus] = useState("");
  const statusTimer = useRef<number | undefined>(undefined);

  const slotRecipeIds = useMemo(() => {
    const ids: string[] = [];
    for (let d = 0; d < DAYS; d += 1) for (const m of MEALS) {
      const id = plan.slots[slotKey(d, m)];
      if (id) ids.push(id);
    }
    return ids;
  }, [plan]);

  const load = useCallback(async () => {
    setError(false);
    setRecipes(null);
    if (!slotRecipeIds.length) { setRecipes(new Map()); return; }
    try {
      const unique = [...new Set(slotRecipeIds)];
      const [ing, batch] = await Promise.all([api.searchIngredients(), api.getRecipesBatch(unique)]);
      setIngredients(new Map(ing.items.map((i) => [i.id, i])));
      setRecipes(new Map(batch.items.map((r: RecipeDetail) => [r.id, r])));
    } catch {
      setError(true);
    }
  }, [slotRecipeIds]);

  useEffect(() => { void load(); }, [load]);

  useEffect(() => {
    try { window.localStorage.setItem(STORAGE_KEY, JSON.stringify(saved)); } catch { /* storage blocked */ }
  }, [saved]);

  const { items: allItems, skippedMeals } = useMemo(
    () => buildShoppingItems({ slotRecipeIds, recipes: recipes ?? new Map(), servings: plan.servings, includeOptional: saved.includeOptional }),
    [slotRecipeIds, recipes, plan.servings, saved.includeOptional],
  );

  const haveSet = useMemo(() => new Set(saved.have), [saved.have]);
  const items = useMemo(() => allItems.filter((i) => !haveSet.has(i.ingredientId)), [allItems, haveSet]);
  const haveItems = useMemo(() => allItems.filter((i) => haveSet.has(i.ingredientId)), [allItems, haveSet]);

  const nameOf = useCallback((id: string) => {
    const ing = ingredients.get(id);
    return (lang === "ar" ? ing?.name_ar : ing?.name_fr) || ing?.name_fr || fallbackName(id);
  }, [ingredients, lang]);

  const groups = useMemo(() => {
    const by = new Map<CategoryId, ShoppingItem[]>();
    for (const item of items) {
      const cat = asCategory(ingredients.get(item.ingredientId)?.category);
      by.set(cat, [...(by.get(cat) ?? []), item]);
    }
    return CATEGORY_ORDER.filter((c) => by.has(c)).map((c) => ({
      category: c,
      items: by.get(c)!.sort((a, b) => nameOf(a.ingredientId).localeCompare(nameOf(b.ingredientId), lang)),
    }));
  }, [items, ingredients, nameOf, lang]);

  const checkedSet = useMemo(() => new Set(saved.checked), [saved.checked]);
  const total = items.length + saved.manual.length;
  const done = items.filter((i) => checkedSet.has(i.ingredientId)).length + saved.manual.filter((m) => m.checked).length;

  const setHave = (id: string, have: boolean) =>
    setSaved((s) => ({
      ...s,
      have: have ? [...new Set([...s.have, id])] : s.have.filter((x) => x !== id),
      checked: s.checked.filter((x) => x !== id),
    }));
  const toggle = (id: string) =>
    setSaved((s) => ({ ...s, checked: s.checked.includes(id) ? s.checked.filter((x) => x !== id) : [...s.checked, id] }));
  const toggleManual = (id: string) =>
    setSaved((s) => ({ ...s, manual: s.manual.map((m) => (m.id === id ? { ...m, checked: !m.checked } : m)) }));
  const removeManual = (id: string) => setSaved((s) => ({ ...s, manual: s.manual.filter((m) => m.id !== id) }));

  const addManual = (e: FormEvent) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text) return;
    setSaved((s) => ({ ...s, manual: [...s.manual, { id: `m${Date.now()}${s.manual.length}`, text, checked: false }] }));
    setDraft("");
  };

  const say = (message: string) => {
    setStatus(message);
    window.clearTimeout(statusTimer.current);
    statusTimer.current = window.setTimeout(() => setStatus(""), 3500);
  };

  const plainText = () => {
    const lines = [t.header, ""];
    for (const g of groups) {
      const open = g.items.filter((i) => !checkedSet.has(i.ingredientId));
      if (!open.length) continue;
      lines.push(CATEGORY_LABEL[lang][g.category]);
      for (const i of open) lines.push(`- ${nameOf(i.ingredientId)} : ${formatQuantities(i.quantities, lang)}`);
      lines.push("");
    }
    const manual = saved.manual.filter((m) => !m.checked);
    if (manual.length) { lines.push(t.manualTitle); for (const m of manual) lines.push(`- ${m.text}`); }
    return lines.join("\n").trim();
  };

  const copy = async () => {
    try { await navigator.clipboard.writeText(plainText()); say(t.copied); } catch { say(t.copyFailed); }
  };
  const share = async () => {
    try { await navigator.share({ title: t.title, text: plainText() }); } catch { /* cancelled */ }
  };

  if (!recipes && !error) return <section className="panel" aria-busy="true"><p className="panel-intro">{t.loading}</p></section>;
  if (error) {
    return (
      <section className="panel">
        <p className="error-banner" role="alert"><Icon name="alert" />{t.loadError}</p>
        <button type="button" className="btn btn-secondary" onClick={() => void load()}>{t.retry}</button>
      </section>
    );
  }

  if (!slotRecipeIds.length) {
    return (
      <section className="panel">
        <div className="empty-state">
          <Icon name="list" />
          <h2>{t.emptyTitle}</h2>
          <p>{t.emptyBody}</p>
          <button type="button" className="btn btn-primary" onClick={() => onNavigate("planner")}>{t.goPlanner}<Icon name="arrow" /></button>
        </div>
      </section>
    );
  }

  const canShare = typeof navigator !== "undefined" && typeof navigator.share === "function";

  return (
    <section className="panel shopping" aria-labelledby="shopping-title">
      <div className="panel-head">
        <h2 id="shopping-title">{t.title}</h2>
        <p className="shopping-facts">{t.forPeople(plan.servings)} · {t.meals(slotRecipeIds.length)}</p>
      </div>
      <p className="panel-intro">{t.intro}</p>

      {skippedMeals > 0 && <p className="error-banner" role="status"><Icon name="alert" />{t.skipped(skippedMeals)}</p>}

      <div className="shopping-tools">
        <label className="check-line">
          <input type="checkbox" checked={saved.includeOptional} onChange={(e) => setSaved((s) => ({ ...s, includeOptional: e.target.checked }))} />
          {t.optional}
        </label>
        <div className="shopping-actions">
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => void copy()}><Icon name="copy" />{t.copy}</button>
          {canShare && <button type="button" className="btn btn-secondary btn-sm" onClick={() => void share()}><Icon name="share" />{t.share}</button>}
          <button type="button" className="btn btn-text btn-sm" disabled={!done} onClick={() => setSaved((s) => ({ ...s, checked: [], manual: s.manual.map((m) => ({ ...m, checked: false })) }))}>{t.uncheckAll}</button>
        </div>
      </div>
      <p className="sr-only" role="status" aria-live="polite">{status}</p>
      {status && <p className="shopping-status" aria-hidden="true">{status}</p>}

      <div className="shopping-progress">
        <div className="meter" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={done} aria-label={t.progress(done, total)}>
          <span style={{ width: total ? `${(done / total) * 100}%` : "0%" }} />
        </div>
        <p>{t.progress(done, total)}</p>
      </div>

      {groups.map((g) => (
        <div className="shop-group" key={g.category}>
          <h3>{CATEGORY_LABEL[lang][g.category]}</h3>
          <ul className="shop-list">
            {g.items.map((i) => {
              const ing = ingredients.get(i.ingredientId);
              const id = `shop-${i.ingredientId}`;
              const other = otherLang(lang);
              const alt = other === "ar" ? ing?.name_ar : ing?.name_fr;
              return (
                <li key={i.ingredientId} className={checkedSet.has(i.ingredientId) ? "is-done" : undefined}>
                  <input id={id} type="checkbox" checked={checkedSet.has(i.ingredientId)} onChange={() => toggle(i.ingredientId)} />
                  <label htmlFor={id}>
                    <span className="shop-name">
                      {nameOf(i.ingredientId)}
                      {alt && <small><Alt lang={other}>{alt}</Alt></small>}
                    </span>
                    <span className="shop-tags">
                      {ing?.is_pantry_staple && <em>{t.pantry}</em>}
                      {i.optionalOnly && <em>{t.optionalTag}</em>}
                    </span>
                    <span className="shop-qty"><Num>{formatQuantities(i.quantities, lang)}</Num></span>
                  </label>
                  <button type="button" className="btn btn-text btn-xs" aria-label={t.haveLabel(nameOf(i.ingredientId))} onClick={() => setHave(i.ingredientId, true)}>{t.have}</button>
                </li>
              );
            })}
          </ul>
        </div>
      ))}

      {haveItems.length > 0 && (
        <details className="shop-group shop-have">
          <summary>{t.haveTitle(haveItems.length)}</summary>
          <p className="panel-intro">{t.haveHint}</p>
          <ul className="shop-list">
            {haveItems.map((i) => (
              <li key={i.ingredientId}>
                <span className="shop-name">{nameOf(i.ingredientId)}</span>
                <span className="shop-qty"><Num>{formatQuantities(i.quantities, lang)}</Num></span>
                <button type="button" className="btn btn-text btn-xs" aria-label={t.needLabel(nameOf(i.ingredientId))} onClick={() => setHave(i.ingredientId, false)}>{t.need}</button>
              </li>
            ))}
          </ul>
        </details>
      )}

      <div className="shop-group">
        <h3>{t.manualTitle}</h3>
        <ul className="shop-list">
          {saved.manual.map((m) => (
            <li key={m.id} className={m.checked ? "is-done" : undefined}>
              <input id={`shop-${m.id}`} type="checkbox" checked={m.checked} onChange={() => toggleManual(m.id)} />
              <label htmlFor={`shop-${m.id}`}><span className="shop-name" dir="auto">{m.text}</span></label>
              <button type="button" className="icon-btn" aria-label={t.remove(m.text)} onClick={() => removeManual(m.id)}><Icon name="x" /></button>
            </li>
          ))}
        </ul>
        <form className="manual-form" onSubmit={addManual}>
          <label className="sr-only" htmlFor="manual-item">{t.manualLabel}</label>
          <input id="manual-item" type="text" value={draft} maxLength={80} placeholder={t.manualPlaceholder} onChange={(e) => setDraft(e.target.value)} />
          <button type="submit" className="btn btn-primary btn-sm" disabled={!draft.trim()}><Icon name="plus" />{t.add}</button>
        </form>
      </div>

      <p className="assumptions">{t.noPrice}</p>
    </section>
  );
}
