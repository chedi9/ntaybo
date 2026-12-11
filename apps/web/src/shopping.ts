import type { RecipeDetail } from "./lib/api";
import type { Lang } from "./ui";

/* Shopping-list aggregation (SDD §8.3).
   Rules:
   - Each planned meal contributes its recipe scaled to the household: qty x servings / recipe servings.
     A recipe planned several times counts several times.
   - Only conversions that are always exact are merged: g/kg and ml/cl/dl/l.
   - Everything else (pieces, spoons, bunches...) stays in its own unit. If one ingredient appears in
     two incompatible units it keeps both quantities on one row instead of guessing a conversion.
   - Countable units are rounded UP: you cannot buy 1.3 cloves of garlic.
   - Optional ingredients are left out unless asked for. */

export type Quantity = { unit: string; amount: number };
export type ShoppingItem = { ingredientId: string; quantities: Quantity[]; optionalOnly: boolean };

const MASS_G: Record<string, number> = { g: 1, gr: 1, gramme: 1, grammes: 1, kg: 1000, kilo: 1000, kilos: 1000 };
const VOLUME_ML: Record<string, number> = { ml: 1, cl: 10, dl: 100, l: 1000, litre: 1000, litres: 1000 };
const COUNTABLE = new Set(["piece", "pieces", "pcs", "clove", "cloves", "bunch", "bunches", ""]);

export function normalizeUnit(unit: string | undefined, amount: number): Quantity {
  const u = (unit ?? "").trim().toLowerCase();
  if (u in MASS_G) return { unit: "g", amount: amount * MASS_G[u] };
  if (u in VOLUME_ML) return { unit: "ml", amount: amount * VOLUME_ML[u] };
  if (u === "pieces" || u === "pcs") return { unit: "piece", amount };
  if (u === "cloves") return { unit: "clove", amount };
  if (u === "bunches") return { unit: "bunch", amount };
  return { unit: u, amount };
}

export function buildShoppingItems(input: {
  slotRecipeIds: string[];
  recipes: Map<string, RecipeDetail>;
  servings: number;
  includeOptional: boolean;
}): { items: ShoppingItem[]; skippedMeals: number } {
  const acc = new Map<string, { quantities: Map<string, number>; optionalOnly: boolean }>();
  let skippedMeals = 0;

  for (const recipeId of input.slotRecipeIds) {
    const recipe = input.recipes.get(recipeId);
    if (!recipe) {
      skippedMeals += 1;
      continue;
    }
    const factor = input.servings / Math.max(recipe.default_servings, 1);
    for (const line of recipe.ingredients ?? []) {
      if (line.is_optional && !input.includeOptional) continue;
      if (!Number.isFinite(line.quantity) || line.quantity <= 0) continue;
      const q = normalizeUnit(line.unit, line.quantity * factor);
      const entry = acc.get(line.ingredient_id) ?? { quantities: new Map<string, number>(), optionalOnly: true };
      entry.quantities.set(q.unit, (entry.quantities.get(q.unit) ?? 0) + q.amount);
      if (!line.is_optional) entry.optionalOnly = false;
      acc.set(line.ingredient_id, entry);
    }
  }

  const items: ShoppingItem[] = [...acc.entries()].map(([ingredientId, entry]) => ({
    ingredientId,
    optionalOnly: entry.optionalOnly,
    quantities: [...entry.quantities.entries()]
      .map(([unit, amount]) => ({ unit, amount }))
      .sort((a, b) => a.unit.localeCompare(b.unit)),
  }));
  return { items, skippedMeals };
}

const trim = (n: number) => Number(n.toFixed(2)).toString();

const UNIT_LABEL: Record<Lang, Record<string, string>> = {
  fr: { g: "g", kg: "kg", ml: "ml", l: "l", piece: "pcs", tbsp: "c. à soupe", tsp: "c. à café", bunch: "botte", clove: "gousse", pinch: "pincée" },
  ar: { g: "غ", kg: "كغ", ml: "مل", l: "ل", piece: "حبة", tbsp: "ملعقة كبيرة", tsp: "ملعقة صغيرة", bunch: "حزمة", clove: "فص", pinch: "رشّة" },
};

export function formatQuantity(q: Quantity, lang: Lang): string {
  let { unit, amount } = q;
  if (unit === "g" && amount >= 1000) { unit = "kg"; amount /= 1000; }
  else if (unit === "ml" && amount >= 1000) { unit = "l"; amount /= 1000; }
  const value = COUNTABLE.has(unit) ? Math.ceil(amount - 1e-9) : Number(amount.toFixed(2));
  const label = UNIT_LABEL[lang][unit] ?? unit;
  return `${trim(value)}${label ? ` ${label}` : ""}`;
}

export const formatQuantities = (quantities: Quantity[], lang: Lang) =>
  quantities.map((q) => formatQuantity(q, lang)).join(" + ");

export const CATEGORY_ORDER = [
  "vegetables", "fruits", "meat", "fish", "seafood", "dairy_eggs", "grains", "legumes",
  "nuts", "spices", "sauces", "pantry", "alcohol", "other",
] as const;
export type CategoryId = (typeof CATEGORY_ORDER)[number];

export const CATEGORY_LABEL: Record<Lang, Record<CategoryId, string>> = {
  fr: {
    vegetables: "Légumes", fruits: "Fruits", meat: "Viandes", fish: "Poissons", seafood: "Fruits de mer",
    dairy_eggs: "Produits laitiers et œufs", grains: "Céréales et pâtes", legumes: "Légumineuses",
    nuts: "Fruits secs", spices: "Épices", sauces: "Sauces et condiments", pantry: "Épicerie",
    alcohol: "Boissons alcoolisées", other: "Autres",
  },
  ar: {
    vegetables: "خضر", fruits: "غلال", meat: "لحوم", fish: "حوت", seafood: "مأكولات بحرية",
    dairy_eggs: "ألبان وبيض", grains: "حبوب وعجين", legumes: "قطاني", nuts: "غلال جافة",
    spices: "بهارات", sauces: "صلصات وتوابل", pantry: "مواد غذائية", alcohol: "مشروبات كحولية", other: "أخرى",
  },
};

export const asCategory = (value: string | undefined): CategoryId =>
  (CATEGORY_ORDER as readonly string[]).includes(value ?? "") ? (value as CategoryId) : "other";
