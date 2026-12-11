import { useEffect, useState } from "react";
import { Icon, Lang } from "./ui";

type ArchiveItem = {
  id: string;
  original_title: string;
  source_name: string;
  source_url: string | null;
  source_license: string;
  original_language: string | null;
  mapped_ingredient_count: number;
};

type ArchiveDetail = ArchiveItem & {
  ingredients: unknown[];
  steps: unknown[];
};

type ArchiveResponse = {
  total: number;
  limit: number;
  offset: number;
  items: ArchiveItem[];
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
    let active = true;
    setLoading(true);
    setError("");
    fetch(`/api/v1/archive/recipes?limit=24&offset=${offset}&q=${encodeURIComponent(submittedQuery)}`)
      .then(async (response) => {
        if (!response.ok) throw new Error("Archive request failed");
        return response.json() as Promise<ArchiveResponse>;
      })
      .then((result) => { if (active) setData(result); })
      .catch(() => { if (active) setError(ar ? "تعذّر تحميل الأرشيف." : "Impossible de charger les archives."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [offset, submittedQuery, ar]);

  async function openItem(id: string) {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`/api/v1/archive/recipes/${encodeURIComponent(id)}`);
      if (!response.ok) throw new Error("Archive recipe request failed");
      setDetail(await response.json() as ArchiveDetail);
    } catch {
      setError(ar ? "تعذّر تحميل الوصفة." : "Impossible de charger cette recette.");
    } finally {
      setLoading(false);
    }
  }

  const sourceLink = (url: string | null) => {
    if (!url) return null;
    try {
      const parsed = new URL(url);
      return parsed.protocol === "https:" ? parsed.href : null;
    } catch {
      return null;
    }
  };

  if (detail) {
    const href = sourceLink(detail.source_url);
    return (
      <section className="archive-view" aria-labelledby="archive-detail-title">
        <button type="button" className="btn btn-text" onClick={() => setDetail(null)}>
          <Icon name="chevron" /> {ar ? "العودة إلى الأرشيف" : "Retour aux archives"}
        </button>
        <div className="archive-warning">
          <strong>{ar ? "وصفة تاريخية — النص الأصلي" : "Recette historique — texte original"}</strong>
          <p>{ar
            ? "هذه الوصفة غير مترجمة أو مراجعة مهنياً. تحقّق من المكوّنات وطرق الحفظ والطهي والحساسية قبل الاستعمال."
            : "Cette recette n'est pas traduite ni vérifiée professionnellement. Vérifiez les ingrédients, la conservation, la cuisson et les allergènes avant utilisation."}</p>
        </div>
        <article className="archive-detail card">
          <p className="eyebrow">{detail.source_name} · {detail.original_language || "Langue inconnue"}</p>
          <h2 id="archive-detail-title" dir="auto">{detail.original_title}</h2>
          <p className="archive-meta">{ar ? "مكوّنات مرتبطة بالفهرس" : "Ingrédients reliés au catalogue"}: {detail.mapped_ingredient_count}</p>
          <h3>{ar ? "المكوّنات" : "Ingrédients"}</h3>
          <ul className="archive-lines">
            {detail.ingredients.map((item, index) => <li key={index} dir="auto">{displayLine(item, "ingredient")}</li>)}
          </ul>
          <h3>{ar ? "طريقة التحضير الأصلية" : "Instructions originales"}</h3>
          <ol className="archive-lines archive-steps">
            {detail.steps.map((item, index) => <li key={index} dir="auto">{displayLine(item, "step")}</li>)}
          </ol>
          <p className="archive-source">
            {ar ? "المصدر" : "Source"}: {detail.source_name} · {detail.source_license}
            {href && <> · <a href={href} target="_blank" rel="noopener noreferrer">{ar ? "فتح المصدر" : "Consulter la source"}</a></>}
          </p>
        </article>
      </section>
    );
  }

  return (
    <section className="archive-view" aria-labelledby="archive-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">{ar ? "مجموعة تاريخية" : "Collection historique"}</p>
          <h1 id="archive-title">{ar ? "أرشيف الوصفات" : "Archives de recettes"}</h1>
          <p className="archive-intro">{ar
            ? "وصفات تاريخية بلغتها الأصلية، منفصلة عن اقتراحات الطبخ الحديثة."
            : "Des recettes historiques dans leur langue d'origine, séparées des recommandations de cuisine actuelles."}</p>
        </div>
        {data && <span className="archive-count">{data.total.toLocaleString(ar ? "ar-TN" : "fr-FR")}</span>}
      </div>
      <div className="archive-warning">
        <strong>{ar ? "تنبيه قبل الاستعمال" : "À lire avant utilisation"}</strong>
        <p>{ar
          ? "المحتوى تاريخي وغير مترجم أو مُراجع مهنياً. لا توجد ضمانات بشأن الحساسية أو التغذية أو سلامة الأغذية. تحقّق دائماً من المكوّنات ودرجات الطهي وطرق الحفظ."
          : "Contenu historique, non traduit et non vérifié professionnellement. Aucune garantie concernant les allergènes, la nutrition ou la sécurité alimentaire. Vérifiez toujours les ingrédients, températures de cuisson et méthodes de conservation."}</p>
      </div>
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
            <p className="eyebrow">{item.source_name} · {item.original_language || "—"}</p>
            <h2 dir="auto">{item.original_title}</h2>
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
