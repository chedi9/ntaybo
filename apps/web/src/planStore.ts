/* Shared storage for the weekly plan (guest mode, this browser only).
   Used by the planner and the shopping list so both read the same data.
   The shape is versioned so it can be migrated to an account later. */

export type Meal = "breakfast" | "lunch" | "dinner";
export const MEALS: Meal[] = ["breakfast", "lunch", "dinner"];
export const DAYS = 7;
export const SLOT_COUNT = DAYS * MEALS.length;
export const HOUSEHOLDS = [1, 2, 4] as const;
export const STORAGE_KEY = "ntaybo.mealplan.v2";
const LEGACY_STORAGE_KEY = "ntaybo.mealplan.v1";

export type PlanState = { servings: number; budget: string; slots: Record<string, string[]> };
export const EMPTY_PLAN: PlanState = { servings: 2, budget: "", slots: {} };

export const slotKey = (day: number, meal: Meal) => `${day}:${meal}`;

export function loadPlan(): PlanState {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY) ?? window.localStorage.getItem(LEGACY_STORAGE_KEY);
    if (!raw) return EMPTY_PLAN;
    const parsed = JSON.parse(raw) as Partial<PlanState>;
    const servings = HOUSEHOLDS.includes(parsed.servings as 1 | 2 | 4) ? (parsed.servings as number) : 2;
    const slots: Record<string, string[]> = {};
    for (const [key, value] of Object.entries(parsed.slots ?? {})) {
      if (!/^[0-6]:(breakfast|lunch|dinner)$/.test(key)) continue;
      const ids = typeof value === "string" ? [value] : Array.isArray(value) ? value : [];
      const clean = [...new Set(ids.filter((id): id is string => typeof id === "string" && id.length > 0))];
      if (clean.length) slots[key] = clean;
    }
    return { servings, budget: typeof parsed.budget === "string" ? parsed.budget : "", slots };
  } catch {
    return EMPTY_PLAN;
  }
}

export function savePlan(plan: PlanState): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(plan));
  } catch {
    /* storage can be blocked (private mode); the app still works for this visit */
  }
}
