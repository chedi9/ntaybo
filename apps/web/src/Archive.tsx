import { useEffect, useState } from "react";
import { Icon, Lang } from "./ui";

type ArchiveItem = {
  id: string;
  original_title: string;
  title_fr: string | null;
  title_ar: string | null;
  source_name: string;
  source_url: string | null;
  source_license: string;
  original_language: string | null;
  mapped_ingredient_count: number;
};

type ArchiveDetail = ArchiveItem & {
  description_fr: string | null;
  description_ar: string | null;
  translation_status: string;
  ingredients_fr: unknown[];
  ingredients_ar: unknown[];
  steps_fr: unknown[];
  steps_ar: unknown[];
  ingredients: unknown[];
  steps: unknown[];
  metadata?: {
    cuisine?: string;
    course?: string | null;
    total_minutes?: number | null;
    servings?: number | null;
    source_page_title?: string;
  };
};

type ArchiveResponse = {
  total: number;
  limit: number;
  offset: number;
  items: ArchiveItem[];
  preview?: boolean;
  preview_note?: string;
};

function displayLine(value: unknown, kind: "ingredient" | "step"): string {
  if (typeof value === "string") return value;
  if (!value || typeof value !== "object") return String(value ?? "");
  const item = value as Record<string, unknown>;
  const keys = kind === "step"
    ? ["instruction_original", "instruction", "text", "description", "original_text", "raw_text"]
    : ["original_text", "raw_text", "ingredient", "name", "text", "description"];
  const main = keys.map((key) => item[key]).find((entry) => typeof entry === "string" && entry.trim());
  const quantity = [item.quantity, item.amount].find((entry) => entry !== undefined && entry !== null && entry !== "");
  const unit = typeof item.unit === "string" ? item.unit : "";
  const prefix = [quantity, unit].filter(Boolean).join(" ");
  if (typeof main === "string") return [prefix, main].filter(Boolean).join(" ");
  return Object.entries(item)
    .filter(([, entry]) => typeof entry === "string" || typeof entry === "number")
    .map(([key, entry]) => `${key}: ${entry}`)
    .join(" · ");
}

export function ArchiveView({ lang }: { lang: Lang }) {
  const ar = lang === "ar";
  const [query, setQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState<ArchiveResponse | null>(null);
  const [detail, setDetail] = useState<ArchiveDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    const archiveEndpoint = import.meta.env.DEV ? "/__dev/archive/recipes" : "/api/v1/archive/recipes";
    fetch(`${archiveEndpoint}?limit=24&offset=${offset}&lang=${lang}&q=${encodeURIComponent(submittedQuery)}`, {
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) throw new Error("Archive request failed");
        return response.json() as Promise<ArchiveResponse>;
      })
      .then((result) => {
        if (!controller.signal.aborted) setData(result);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        if (!controller.signal.aborted) setError(ar ? "تعذّر تحميل الأرشيف." : "Impossible de charger les archives.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => {
      controller.abort();
    };
  }, [offset, submittedQuery, lang, ar]);

  async function openItem(id: string) {
    setLoading(true);
    setError("");
    try {
      const archiveEndpoint = import.meta.env.DEV ? "/__dev/archive/recipes" : "/api/v1/archive/recipes";
      const response = await fetch(`${archiveEndpoint}/${encodeURIComponent(id)}`);
      if (!response.ok) throw new Error("Archive recipe request failed");
      setDetail(await response.json() as ArchiveDetail);
    } catch {
      setError(ar ? "تعذّر تحميل الوصفة." : "Impossible de charger cette recette.");
    } finally {
      setLoading(false);
    }
  }

  if (detail) {
    const wikibooksRecipe = detail.source_license === "CC-BY-SA-4.0" && detail.steps.length > 0;
    const localizedTitle = ar ? detail.title_ar : detail.title_fr;
    const localizedDescription = ar ? detail.description_ar : detail.description_fr;
    const localizedIngredients = ar ? detail.ingredients_ar : detail.ingredients_fr;
    const localizedSteps = ar ? detail.steps_ar : detail.steps_fr;
    const hasTranslation = detail.translation_status === "reviewed" && Boolean(localizedTitle);
    const shownIngredients = hasTranslation && localizedIngredients.length ? localizedIngredients : detail.ingredients;
    const shownSteps = hasTranslation && localizedSteps.length ? localizedSteps : detail.steps;
    return (
      <section className="archive-view" aria-labelledby="archive-detail-title">
        <button type="button" className="btn btn-text" onClick={() => setDetail(null)}>
          <Icon name="chevron" /> {ar ? "العودة إلى الأرشيف" : "Retour aux archives"}
        </button>
        <div className="archive-warning">
          <strong>{wikibooksRecipe
            ? (ar ? "وصفة كاملة من ويكي الكتب" : "Recette complète de Wikibooks")
            : hasTranslation && detail.source_license !== "public-domain"
            ? (ar ? "وصفة تونسية معتمدة" : "Recette tunisienne approuvée")
            : hasTranslation
            ? (ar ? "ترجمة مراجعة — وصفة تاريخية" : "Traduction vérifiée — recette historique")
            : (ar ? "وصفة تاريخية — النص الأصلي" : "Recette historique — texte original")}</strong>
          <p>{ar
            ? wikibooksRecipe
              ? "المكوّنات وطريقة التحضير الكاملة من مجتمع ويكي الكتب، بترخيص المشاركة بالمثل. تحقّق من السلامة والحساسية قبل الطهي."
              : "تحقّق من المكوّنات وطرق الحفظ والطهي والحساسية قبل الاستعمال."
            : wikibooksRecipe
              ? "Ingrédients et méthode complète issus de la communauté Wikibooks, sous licence partage dans les mêmes conditions. Vérifiez allergènes et sécurité avant cuisson."
              : "Vérifiez les ingrédients, la conservation, la cuisson et les allergènes avant utilisation."}</p>
        </div>
        <article className="archive-detail card">
          <p className="eyebrow">{detail.source_name} · {detail.original_language || "Langue inconnue"}</p>
          <h2 id="archive-detail-title" dir="auto">{hasTranslation ? localizedTitle : detail.original_title}</h2>
          {hasTranslation && localizedDescription && <p>{localizedDescription}</p>}
          {detail.metadata && <p className="archive-meta">
            {[detail.metadata.cuisine, detail.metadata.course,
              detail.metadata.total_minutes ? `${detail.metadata.total_minutes} ${ar ? "دقيقة" : "min"}` : null,
              detail.metadata.servings ? `${detail.metadata.servings} ${ar ? "حصص" : "portions"}` : null]
              .filter(Boolean).join(" · ")}
          </p>}
          <p className="archive-meta">{ar ? "مكوّنات مرتبطة بالفهرس" : "Ingrédients reliés au catalogue"}: {detail.mapped_ingredient_count}</p>
          <h3>{ar ? "المكوّنات" : "Ingrédients"}</h3>
          <ul className="archive-lines">
            {shownIngredients.map((item, index) => <li key={index} dir="auto">{displayLine(item, "ingredient")}</li>)}
          </ul>
          {detail.steps.length > 0 && <>
            <h3>{ar ? "طريقة التحضير الأصلية" : "Instructions originales"}</h3>
            <ol className="archive-lines archive-steps">
              {shownSteps.map((item, index) => <li key={index} dir="auto">{displayLine(item, "step")}</li>)}
            </ol>
          </>}
          <p className="archive-source">
            {ar ? "المصدر والترخيص" : "Source et licence"}: {detail.source_name} · {detail.source_license}
            {detail.metadata?.source_page_title && <> · {detail.metadata.source_page_title}</>}
            {detail.source_url && <><br />{ar ? "مرجع المصدر" : "Référence source"}: <span dir="ltr">{detail.source_url}</span></>}
            {wikibooksRecipe && <> · Creative Commons Attribution-ShareAlike 4.0</>}
          </p>
        </article>
      </section>
    );
  }

  return (
    <section className="archive-view" aria-labelledby="archive-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">{ar ? "مجموعة وصفات" : "Collection de recettes"}</p>
          <h1 id="archive-title">{ar ? "أرشيف الوصفات" : "Archives de recettes"}</h1>
          <p className="archive-intro">{ar
            ? "وصفات من مصادر مختلفة مع روابط ونَسب واضح للمصدر. قد تعرض بعض البطاقات المكوّنات فقط؛ اتبع الرابط لطريقة التحضير الكاملة."
            : "Recettes de différentes sources avec attribution et liens. Certaines fiches affichent uniquement les ingrédients ; suivez leur lien pour consulter la méthode complète."}</p>
        </div>
        {data && <span className="archive-count">{data.total.toLocaleString(ar ? "ar-TN" : "fr-FR")}</span>}
      </div>
      <div className="archive-warning">
        <strong>{ar ? "تنبيه قبل الاستعمال" : "À lire avant utilisation"}</strong>
        <p>{ar
            ? "تضم المجموعة وصفات تونسية معتمدة ووصفات تاريخية غير مراجعة. تحقّق من المصدر والمكوّنات والحساسية وسلامة الطهي قبل الاستعمال."
            : "La collection mêle des recettes tunisiennes approuvées et des recettes historiques non vérifiées. Vérifiez les sources, allergènes et consignes de sécurité alimentaire avant utilisation."}</p>
      </div>
      {data?.preview && data.preview_note && <div className="archive-warning" role="status">{data.preview_note}</div>}
      <form className="archive-search" onSubmit={(event) => { event.preventDefault(); setOffset(0); setSubmittedQuery(query.trim()); }}>
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder={ar ? "ابحث في العناوين الأصلية" : "Rechercher dans les titres originaux"}
          aria-label={ar ? "بحث في الأرشيف" : "Rechercher dans les archives"}
        />
        <button type="submit" className="btn btn-primary">{ar ? "بحث" : "Rechercher"}</button>
      </form>
      {error && <p className="error-banner" role="alert">{error}</p>}
      {loading && <p className="archive-status" aria-live="polite">{ar ? "جاري التحميل…" : "Chargement…"}</p>}
      {!loading && data?.items.length === 0 && <p className="archive-status">{ar ? "لا توجد نتائج." : "Aucun résultat."}</p>}
      <div className="archive-grid">
        {data?.items.map((item) => (
          <article className="archive-card" key={item.id}>
          <p className="eyebrow">{item.source_name} · {item.source_license} · {item.original_language || "—"}</p>
            <h2 dir="auto">{(ar ? item.title_ar : item.title_fr) || item.original_title}</h2>
            <p className="archive-meta">{ar ? "مكوّنات مرتبطة" : "Ingrédients reliés"}: {item.mapped_ingredient_count}</p>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => openItem(item.id)}>
              {ar ? "قراءة الوصفة" : "Lire la recette"} <Icon name="arrow" />
            </button>
          </article>
        ))}
      </div>
      {data && (
        <div className="archive-pagination">
          <button type="button" className="btn btn-secondary" disabled={offset === 0 || loading} onClick={() => setOffset(Math.max(0, offset - 24))}>
            {ar ? "السابق" : "Précédent"}
          </button>
          <span>{offset + 1}–{Math.min(offset + data.items.length, data.total)} / {data.total}</span>
          <button type="button" className="btn btn-secondary" disabled={offset + 24 >= data.total || loading} onClick={() => setOffset(offset + 24)}>
            {ar ? "التالي" : "Suivant"}
          </button>
        </div>
      )}
    </section>
  );
}
