// Keep browser requests same-origin. Vite proxies /api to FastAPI during local
// development, and the deployed Worker serves the same routes in production.
const DEFAULT_API_BASE_URL = "";
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL).replace(/\/$/, "");
export type IngredientItem = { id: string; canonical_name: string; name_ar: string; name_fr: string; category: string; default_unit: string; is_pantry_staple: boolean };
export type Candidate = { ingredient_id: string; confidence: number; name_ar: string; name_fr: string; matched_text?: string };
export type RecipeMatch = { recipe_id: string; slug: string; title_ar: string; title_fr: string; cuisine?: string; origin_country?: string | null; difficulty: string; total_minutes: number; default_servings: number; estimated_cost_tnd?: number; image_reference?: string | null; image_source?: string | null; image_license?: string | null; coverage: number; missing_ingredients: Array<{ ingredient_id: string; name_ar: string; name_fr: string }>; explanation: string };
export type RecipeDetail = { id: string; slug: string; title_ar: string; title_fr: string; description_ar: string; description_fr: string; cuisine?: string; origin_country?: string | null; difficulty: string; prep_minutes: number; cook_minutes: number; default_servings: number; estimated_cost_tnd?: number; cost_note?: string; image_reference?: string | null; image_source?: string | null; image_license?: string | null; source_name?: string; ingredients: Array<{ ingredient_id: string; name_ar?: string; name_fr?: string; quantity: number; unit: string; is_optional?: boolean }>; steps: Array<{ step_number: number; instruction_ar: string; instruction_fr: string; duration_minutes?: number; image_reference?: string | null }>; videos?: Array<{ title?: string; url?: string; youtube_url?: string }> };
async function request<T>(path: string, init?: RequestInit): Promise<T> { const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) } }); if (!response.ok) throw new Error(`API error ${response.status}`); return response.json() as Promise<T>; }
export const api = {
  health: () => request<{ status: string; service: string; database?: string }>("/api/v1/health"),
  searchIngredients: (q?: string, category?: string) => {
    const params = new URLSearchParams();
    if (q?.trim()) params.set("q", q.trim());
    if (category?.trim()) params.set("category", category.trim());
    const qs = params.toString();
    return request<{ count: number; items: IngredientItem[] }>(`/api/v1/ingredients${qs ? `?${qs}` : ""}`);
  },
  parseText: (text: string) => request<{ candidates: Candidate[] }>("/api/v1/ingredients/parse-text", { method: "POST", body: JSON.stringify({ text }) }),
  matchRecipes: (ingredient_ids: string[], excluded_allergens: string[] = []) =>
    request<{ you_can_cook_now: RecipeMatch[]; almost_ready: RecipeMatch[] }>("/api/v1/recipes/match", {
      method: "POST",
      body: JSON.stringify({ ingredient_ids, excluded_allergens, max_missing: 3 }),
    }),
  listRecipes: (category?: string) => {
    const qs = category ? `?category=${encodeURIComponent(category)}` : "";
    return request<{ count: number; items: RecipeDetail[] }>(`/api/v1/recipes${qs}`);
  },
  getRecipesBatch: (ids: string[]) =>
    request<{ count: number; items: RecipeDetail[] }>(`/api/v1/recipes/batch?ids=${ids.map(encodeURIComponent).join(",")}`),
  getRecipe: (id: string) => request<RecipeDetail>(`/api/v1/recipes/${encodeURIComponent(id)}`),
};
