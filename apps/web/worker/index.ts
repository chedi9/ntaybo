import type { Env } from "./env";

interface IngredientRow {
  id: string;
  canonical_name: string;
  name_ar: string;
  name_fr: string;
  category: string;
  default_unit: string;
  is_pantry_staple: number;
}

interface AliasRow {
  ingredient_id: string;
  alias: string;
  normalized_alias: string;
}

interface IngredientAllergenRow {
  ingredient_id: string;
  allergen_id: string;
}

interface RecipeRow {
  id: string;
  slug: string;
  title_ar: string;
  title_fr: string;
  description_ar: string;
  description_fr: string;
  cuisine: string;
  origin_country: string | null;
  difficulty: "easy" | "medium" | "hard";
  prep_minutes: number;
  cook_minutes: number;
  default_servings: number;
  estimated_cost_tnd: number | null;
  cost_note: string | null;
  image_reference: string | null;
  image_source: string | null;
  image_license: string | null;
  source_name: string;
  review_status: string;
}

interface RecipeIngredientRow {
  recipe_id: string;
  ingredient_id: string;
  quantity: number | null;
  unit: string | null;
  is_optional: number;
  sort_order: number;
  name_ar?: string | null;
  name_fr?: string | null;
}

interface RecipeStepRow {
  recipe_id: string;
  step_number: number;
  instruction_ar: string;
  instruction_fr: string;
  duration_minutes: number | null;
  image_reference: string | null;
}

interface RecipeCategoryRow {
  recipe_id: string;
  category_id: string;
}

interface RecipeVideoRow {
  recipe_id: string;
  title: string;
  canonical_url: string;
}

const CORS_HEADERS: Record<string, string> = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
};

function jsonResponse(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      ...CORS_HEADERS,
    },
  });
}


const ADMIN_COOKIE = "ntaybo_admin_session";
const ADMIN_SESSION_SECONDS = 8 * 60 * 60;
const encoder = new TextEncoder();

// Per-isolate defense-in-depth only; production needs a distributed edge rate limit.
const failedAdminLogins = new Map<string, { count: number; windowStarted: number; blockedUntil: number }>();

function base64UrlEncode(bytes: Uint8Array): string {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

function base64UrlDecode(value: string): Uint8Array {
  const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
  const padded = normalized + "=".repeat((4 - (normalized.length % 4)) % 4);
  const binary = atob(padded);
  return Uint8Array.from(binary, (char) => char.charCodeAt(0));
}

function constantTimeEqual(left: string, right: string): boolean {
  const a = encoder.encode(left);
  const b = encoder.encode(right);
  let difference = a.length ^ b.length;
  const length = Math.max(a.length, b.length);
  for (let i = 0; i < length; i += 1) difference |= (a[i] ?? 0) ^ (b[i] ?? 0);
  return difference === 0;
}

async function getSessionKey(secret: string): Promise<CryptoKey> {
  return crypto.subtle.importKey("raw", encoder.encode(secret),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
}

async function createAdminSession(secret: string): Promise<string> {
  const now = Math.floor(Date.now() / 1000);
  const payload = base64UrlEncode(encoder.encode(JSON.stringify({ iat: now, exp: now + ADMIN_SESSION_SECONDS })));
  const signature = new Uint8Array(await crypto.subtle.sign("HMAC", await getSessionKey(secret), encoder.encode(payload)));
  return payload + "." + base64UrlEncode(signature);
}

async function isValidAdminSession(request: Request, secret: string): Promise<boolean> {
  const cookieHeader = request.headers.get("Cookie") ?? "";
  const token = cookieHeader.split(";").map((part) => part.trim())
    .find((part) => part.startsWith(ADMIN_COOKIE + "="))?.slice(ADMIN_COOKIE.length + 1);
  if (!token || token.length > 2048) return false;
  const [payload, signature, extra] = token.split(".");
  if (!payload || !signature || extra !== undefined) return false;
  try {
    const decoded = JSON.parse(new TextDecoder().decode(base64UrlDecode(payload))) as { iat?: unknown; exp?: unknown };
    const now = Math.floor(Date.now() / 1000);
    if (typeof decoded.iat !== "number" || typeof decoded.exp !== "number" ||
        decoded.iat > now + 60 || decoded.exp <= now ||
        decoded.exp - decoded.iat !== ADMIN_SESSION_SECONDS) return false;
    return await crypto.subtle.verify("HMAC", await getSessionKey(secret),
      base64UrlDecode(signature), encoder.encode(payload));
  } catch {
    return false;
  }
}

function adminJsonResponse(data: unknown, status = 200, headers?: HeadersInit): Response {
  const responseHeaders = new Headers(headers);
  responseHeaders.set("Content-Type", "application/json; charset=utf-8");
  responseHeaders.set("Cache-Control", "no-store");
  responseHeaders.set("X-Content-Type-Options", "nosniff");
  return new Response(JSON.stringify(data), { status, headers: responseHeaders });
}

function adminCookie(value: string, maxAge: number): string {
  return ADMIN_COOKIE + "=" + value + "; Path=/api/v1/admin; Max-Age=" + maxAge +
    "; HttpOnly; Secure; SameSite=Strict";
}

function isSameOriginRequest(request: Request): boolean {
  const origin = request.headers.get("Origin");
  if (!origin) return false;
  try {
    return new URL(origin).origin === new URL(request.url).origin;
  } catch {
    return false;
  }
}

async function readAdminLoginBody(request: Request): Promise<string | null> {
  const declaredLength = Number(request.headers.get("Content-Length") ?? "0");
  if (declaredLength > 4096) return null;
  try {
    const raw = await request.text();
    if (raw.length > 4096) return null;
    const body: unknown = JSON.parse(raw);
    if (!body || typeof body !== "object" || Array.isArray(body)) return null;
    const password = (body as Record<string, unknown>).password;
    return typeof password === "string" && password.length > 0 && password.length <= 1024 ? password : null;
  } catch {
    return null;
  }
}

function adminLoginAllowed(ip: string): boolean {
  const now = Date.now();
  const state = failedAdminLogins.get(ip);
  if (!state) return true;
  if (state.blockedUntil > now) return false;
  if (now - state.windowStarted > 15 * 60 * 1000) failedAdminLogins.delete(ip);
  return true;
}

function recordFailedAdminLogin(ip: string): void {
  const now = Date.now();
  const current = failedAdminLogins.get(ip);
  const state = !current || now - current.windowStarted > 15 * 60 * 1000
    ? { count: 0, windowStarted: now, blockedUntil: 0 } : current;
  state.count += 1;
  if (state.count >= 5) state.blockedUntil = now + 15 * 60 * 1000;
  failedAdminLogins.set(ip, state);
}


async function handleAdminRecipeImageQueue(request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) {
    return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  }

  const url = new URL(request.url);
  const rawLimit = Number(url.searchParams.get("limit") ?? "25");
  const rawOffset = Number(url.searchParams.get("offset") ?? "0");
  const limit = Number.isFinite(rawLimit) ? Math.max(1, Math.min(50, Math.trunc(rawLimit))) : 25;
  const offset = Number.isFinite(rawOffset) ? Math.max(0, Math.min(100000, Math.trunc(rawOffset))) : 0;
  const query = (url.searchParams.get("q") ?? "").trim().slice(0, 100);
  const imageStatus = url.searchParams.get("image_status") ?? "missing";

  if (!["all", "missing", "has-image"].includes(imageStatus)) {
    return adminJsonResponse({ error: "Invalid image_status filter." }, 400);
  }

  const imageCondition = imageStatus === "missing"
    ? "(image_reference IS NULL OR TRIM(image_reference) = '')"
    : imageStatus === "has-image"
      ? "(image_reference IS NOT NULL AND TRIM(image_reference) <> '')"
      : "1 = 1";
  const searchCondition = query
    ? " AND (instr(LOWER(id), LOWER(?)) > 0 OR instr(LOWER(slug), LOWER(?)) > 0 OR instr(LOWER(title_fr), LOWER(?)) > 0 OR instr(title_ar, ?) > 0)"
    : "";
  const searchParams = query ? [query, query, query, query] : [];

  try {
    const [stats, count, rows] = await Promise.all([
      env.DB.prepare(
        "SELECT COUNT(*) AS total, " +
        "SUM(CASE WHEN image_reference IS NOT NULL AND TRIM(image_reference) <> '' THEN 1 ELSE 0 END) AS with_image, " +
        "SUM(CASE WHEN image_reference IS NULL OR TRIM(image_reference) = '' THEN 1 ELSE 0 END) AS without_image " +
        "FROM recipes"
      ).first<{ total: number; with_image: number | null; without_image: number | null }>(),
      env.DB.prepare(
        `SELECT COUNT(*) AS total FROM recipes WHERE ${imageCondition}${searchCondition}`
      ).bind(...searchParams).first<{ total: number }>(),
      env.DB.prepare(
        "SELECT id, slug, title_ar, title_fr, review_status, image_reference, image_source, image_license " +
        `FROM recipes WHERE ${imageCondition}${searchCondition} ` +
        "ORDER BY CASE WHEN image_reference IS NULL OR TRIM(image_reference) = '' THEN 0 ELSE 1 END, updated_at DESC, id ASC " +
        "LIMIT ? OFFSET ?"
      ).bind(...searchParams, limit, offset).all<{
        id: string;
        slug: string;
        title_ar: string;
        title_fr: string;
        review_status: string;
        image_reference: string | null;
        image_source: string | null;
        image_license: string | null;
      }>(),
    ]);

    return adminJsonResponse({
      stats: {
        total: stats?.total ?? 0,
        with_image: stats?.with_image ?? 0,
        without_image: stats?.without_image ?? 0,
      },
      count: count?.total ?? 0,
      limit,
      offset,
      image_status: imageStatus,
      query,
      items: rows.results,
    });
  } catch {
    return adminJsonResponse({ error: "Unable to load the recipe image queue." }, 500);
  }
}

async function handleAdminAuth(request: Request, env: Env): Promise<Response> {
  const path = new URL(request.url).pathname;
  if (!env.ADMIN_PASSWORD || !env.ADMIN_SESSION_SECRET || env.ADMIN_SESSION_SECRET.length < 32) {
    return adminJsonResponse({ error: "Admin authentication is not configured." }, 503);
  }

  if (path === "/api/v1/admin/login" && request.method === "POST") {
    if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);
    const ip = request.headers.get("CF-Connecting-IP") ?? "unknown";
    if (!adminLoginAllowed(ip)) return adminJsonResponse({ error: "Too many attempts. Try again later." }, 429);
    const password = await readAdminLoginBody(request);
    if (password === null || !constantTimeEqual(password, env.ADMIN_PASSWORD)) {
      recordFailedAdminLogin(ip);
      return adminJsonResponse({ error: "Invalid credentials." }, 401);
    }
    failedAdminLogins.delete(ip);
    const token = await createAdminSession(env.ADMIN_SESSION_SECRET);
    return adminJsonResponse({ authenticated: true, expires_in: ADMIN_SESSION_SECONDS }, 200,
      { "Set-Cookie": adminCookie(token, ADMIN_SESSION_SECONDS) });
  }

  if (path === "/api/v1/admin/logout" && request.method === "POST") {
    if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);
    return adminJsonResponse({ authenticated: false }, 200, { "Set-Cookie": adminCookie("", 0) });
  }

  if (path === "/api/v1/admin/session" && request.method === "GET") {
    return adminJsonResponse({ authenticated: await isValidAdminSession(request, env.ADMIN_SESSION_SECRET) });
  }

  if (path === "/api/v1/admin/recipes/image-queue" && request.method === "GET") {
    return handleAdminRecipeImageQueue(request, env);
  }

  return adminJsonResponse({ error: "Not found." }, 404);
}

export function normalizeText(text: string): string {
  return text
    .trim()
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[أإآ]/g, "ا")
    .replace(/ة/g, "ه")
    .replace(/ى/g, "ي")
    .replace(/[^\p{L}\p{N}\s_]/gu, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function validateCategory(raw: string | null): string | null {
  if (raw === null) return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;
  if (trimmed.length > 64 || !/^[a-z0-9_-]+$/i.test(trimmed)) {
    throw new Error("Invalid category parameter.");
  }
  return trimmed;
}

function validateQuery(raw: string | null): string | null {
  if (raw === null) return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;
  if (trimmed.length > 100) {
    throw new Error("Query parameter 'q' must be at most 100 characters.");
  }
  return normalizeText(trimmed);
}

async function parseJsonBody(request: Request): Promise<Record<string, unknown>> {
  try {
    const body = await request.json();
    if (!body || typeof body !== "object" || Array.isArray(body)) {
      throw new Error("Request body must be a JSON object.");
    }
    return body as Record<string, unknown>;
  } catch {
    throw new Error("Invalid JSON request body.");
  }
}

async function handleHealth(env: Env): Promise<Response> {
  try {
    await env.DB.prepare("SELECT 1 AS ok").first();
    return jsonResponse({
      status: "ok",
      service: "ntaybo-worker-api",
      database: "ok",
    });
  } catch {
    return jsonResponse(
      {
        status: "error",
        service: "ntaybo-worker-api",
        database: "unavailable",
      },
      503,
    );
  }
}

async function handleListIngredients(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  let category: string | null = null;
  let normQ: string | null = null;

  try {
    category = validateCategory(url.searchParams.get("category"));
    normQ = validateQuery(url.searchParams.get("q"));
  } catch (err) {
    return jsonResponse(
      { error: err instanceof Error ? err.message : "Invalid query parameters." },
      400,
    );
  }

  const conditions: string[] = [];
  const params: unknown[] = [];

  if (category) {
    conditions.push("i.category = ?");
    params.push(category);
  }

  if (normQ) {
    const likePattern = `%${normQ}%`;
    conditions.push(
      "(" +
        "LOWER(i.canonical_name) LIKE ? OR " +
        "i.name_ar LIKE ? OR " +
        "LOWER(i.name_fr) LIKE ? OR " +
        "EXISTS (" +
        "SELECT 1 FROM ingredient_aliases a " +
        "WHERE a.ingredient_id = i.id AND a.normalized_alias LIKE ?" +
        ")" +
      ")",
    );
    params.push(likePattern, likePattern, likePattern, likePattern);
  }

  const whereClause = conditions.length > 0 ? `WHERE ${conditions.join(" AND ")}` : "";
  const sql =
    "SELECT i.id, i.canonical_name, i.name_ar, i.name_fr, i.category, i.default_unit, i.is_pantry_staple " +
    `FROM ingredients i ${whereClause} ` +
    "ORDER BY i.canonical_name ASC";

  const { results } = await env.DB.prepare(sql)
    .bind(...params)
    .all<IngredientRow>();

  const items = results.map((row) => ({
    id: row.id,
    canonical_name: row.canonical_name,
    name_ar: row.name_ar,
    name_fr: row.name_fr,
    category: row.category,
    default_unit: row.default_unit,
    is_pantry_staple: Boolean(row.is_pantry_staple),
  }));

  return jsonResponse({ count: items.length, items });
}

async function handleIngredientCategories(env: Env): Promise<Response> {
  const { results } = await env.DB.prepare(
    "SELECT DISTINCT category FROM ingredients ORDER BY category ASC",
  ).all<{ category: string }>();

  return jsonResponse({ categories: results.map((r) => r.category) });
}

async function handleParseText(request: Request, env: Env): Promise<Response> {
  let body: Record<string, unknown>;
  try {
    body = await parseJsonBody(request);
  } catch (err) {
    return jsonResponse({ error: err instanceof Error ? err.message : "Invalid request." }, 400);
  }

  const rawText = typeof body.text === "string" ? body.text.trim() : "";
  if (rawText.length < 1 || rawText.length > 500) {
    return jsonResponse({ error: "Field 'text' must be between 1 and 500 characters." }, 422);
  }

  const [{ results: ingredients }, { results: aliases }] = await Promise.all([
    env.DB.prepare(
      "SELECT id, canonical_name, name_ar, name_fr, category, default_unit, is_pantry_staple FROM ingredients",
    ).all<IngredientRow>(),
    env.DB.prepare("SELECT ingredient_id, alias, normalized_alias FROM ingredient_aliases").all<AliasRow>(),
  ]);

  const ingMap = new Map(ingredients.map((ing) => [ing.id, ing]));
  const sortedAliases = [...aliases].sort(
    (a, b) => b.normalized_alias.length - a.normalized_alias.length,
  );

  const normInput = ` ${normalizeText(rawText)} `;
  const seenIds = new Set<string>();
  const candidates: Array<{
    ingredient_id: string;
    canonical_name: string;
    name_ar: string;
    name_fr: string;
    matched_alias: string;
    confidence: number;
  }> = [];

  for (const entry of sortedAliases) {
    if (seenIds.has(entry.ingredient_id) || !entry.normalized_alias) {
      continue;
    }
    const ing = ingMap.get(entry.ingredient_id);
    if (!ing) continue;

    const pattern = new RegExp(`(?:^|\\s|و)${escapeRegExp(entry.normalized_alias)}(?:\\s|$)`);
    if (pattern.test(normInput)) {
      seenIds.add(entry.ingredient_id);
      candidates.push({
        ingredient_id: ing.id,
        canonical_name: ing.canonical_name,
        name_ar: ing.name_ar,
        name_fr: ing.name_fr,
        matched_alias: entry.alias,
        confidence: entry.normalized_alias.length >= 3 ? 0.95 : 0.8,
      });
    }
  }

  return jsonResponse({
    input_text: rawText,
    candidates,
    requires_confirmation: true,
  });
}

async function handleMatchRecipes(request: Request, env: Env): Promise<Response> {
  let body: Record<string, unknown>;
  try {
    body = await parseJsonBody(request);
  } catch (err) {
    return jsonResponse({ error: err instanceof Error ? err.message : "Invalid request." }, 400);
  }

  const ingredientIds = Array.isArray(body.ingredient_ids)
    ? body.ingredient_ids.filter((v): v is string => typeof v === "string")
    : [];
  const excludedAllergens = Array.isArray(body.excluded_allergens)
    ? body.excluded_allergens
        .filter((v): v is string => typeof v === "string")
        .map((v) => v.toLowerCase())
    : [];
  const maxTotalMinutes =
    typeof body.max_total_minutes === "number" && body.max_total_minutes >= 1
      ? body.max_total_minutes
      : null;
  const difficulty =
    body.difficulty === "easy" || body.difficulty === "medium" || body.difficulty === "hard"
      ? body.difficulty
      : null;
  const maxMissingRaw = typeof body.max_missing === "number" ? body.max_missing : 2;
  const maxMissing = Math.max(0, Math.min(5, Math.trunc(maxMissingRaw)));

  const [
    { results: ingredients },
    { results: ingAllergens },
    { results: recipes },
    { results: recipeIngredients },
  ] = await Promise.all([
    env.DB.prepare(
      "SELECT id, canonical_name, name_ar, name_fr, category, default_unit, is_pantry_staple FROM ingredients",
    ).all<IngredientRow>(),
    env.DB.prepare("SELECT ingredient_id, allergen_id FROM ingredient_allergens").all<IngredientAllergenRow>(),
    env.DB.prepare(
      "SELECT id, slug, title_ar, title_fr, description_ar, description_fr, cuisine, difficulty, " +
        "origin_country, prep_minutes, cook_minutes, default_servings, estimated_cost_tnd, cost_note, image_reference, image_source, image_license, source_name, review_status " +
        "FROM recipes WHERE review_status = 'approved'",
    ).all<RecipeRow>(),
    env.DB.prepare(
      "SELECT DISTINCT recipe_id, ingredient_id, quantity, unit, is_optional, sort_order " +
        "FROM recipe_ingredients ORDER BY sort_order ASC",
    ).all<RecipeIngredientRow>(),
  ]);

  const available = new Set(ingredientIds);
  const excluded = new Set(excludedAllergens);
  const ingMap = new Map(ingredients.map((i) => [i.id, i]));

  const allergensByIng = new Map<string, string[]>();
  for (const row of ingAllergens) {
    const list = allergensByIng.get(row.ingredient_id) ?? [];
    list.push(row.allergen_id.toLowerCase());
    allergensByIng.set(row.ingredient_id, list);
  }

  const ingredientsByRecipe = new Map<string, RecipeIngredientRow[]>();
  for (const row of recipeIngredients) {
    const list = ingredientsByRecipe.get(row.recipe_id) ?? [];
    list.push(row);
    ingredientsByRecipe.set(row.recipe_id, list);
  }

  type MatchEntry = {
    recipe_id: string;
    slug: string;
    title_ar: string;
    title_fr: string;
    cuisine: string;
    origin_country: string | null;
    difficulty: string;
    prep_minutes: number;
    cook_minutes: number;
    total_minutes: number;
    default_servings: number;
    estimated_cost_tnd: number | null;
    image_reference: string | null;
    image_source: string | null;
    image_license: string | null;
    allergens: string[];
    coverage: number;
    missing_ingredients: Array<{ ingredient_id: string; name_ar: string; name_fr: string }>;
    explanation: string;
  };

  const youCanCookNow: MatchEntry[] = [];
  const almostReady: MatchEntry[] = [];

  for (const recipe of recipes) {
    const totalMinutes = recipe.prep_minutes + recipe.cook_minutes;
    if (maxTotalMinutes !== null && totalMinutes > maxTotalMinutes) continue;
    if (difficulty !== null && recipe.difficulty !== difficulty) continue;

    const items = ingredientsByRecipe.get(recipe.id) ?? [];
    const recipeAllergens = new Set<string>();
    for (const item of items) {
      for (const a of allergensByIng.get(item.ingredient_id) ?? []) {
        recipeAllergens.add(a);
      }
    }

    // Strict allergy exclusion BEFORE ranking
    if ([...excluded].some((a) => recipeAllergens.has(a))) {
      continue;
    }

    const required = items.filter((i) => !i.is_optional);
    if (required.length === 0) continue;

    const missing = required
      .filter((i) => !available.has(i.ingredient_id))
      .map((i) => {
        const ing = ingMap.get(i.ingredient_id);
        return {
          ingredient_id: i.ingredient_id,
          name_ar: ing?.name_ar ?? i.ingredient_id,
          name_fr: ing?.name_fr ?? i.ingredient_id,
        };
      });

    const matchedCount = required.length - missing.length;
    const coverage = Math.round((matchedCount / required.length) * 100) / 100;

    if (matchedCount === 0 && missing.length > maxMissing) continue;

    const entry: MatchEntry = {
      recipe_id: recipe.id,
      slug: recipe.slug,
      title_ar: recipe.title_ar,
      title_fr: recipe.title_fr,
      cuisine: recipe.cuisine,
      origin_country: recipe.origin_country,
      difficulty: recipe.difficulty,
      prep_minutes: recipe.prep_minutes,
      cook_minutes: recipe.cook_minutes,
      total_minutes: totalMinutes,
      default_servings: recipe.default_servings,
      estimated_cost_tnd: recipe.estimated_cost_tnd,
      image_reference: recipe.image_reference,
      image_source: recipe.image_source,
      image_license: recipe.image_license,
      allergens: [...recipeAllergens].sort(),
      coverage,
      missing_ingredients: missing,
      explanation:
        missing.length === 0
          ? "You have all required ingredients."
          : `Missing ${missing.length} required ingredient(s).`,
    };

    if (missing.length === 0) {
      youCanCookNow.push(entry);
    } else if (missing.length <= maxMissing) {
      almostReady.push(entry);
    }
  }

  youCanCookNow.sort(
    (a, b) => a.total_minutes - b.total_minutes || a.recipe_id.localeCompare(b.recipe_id),
  );
  almostReady.sort(
    (a, b) =>
      a.missing_ingredients.length - b.missing_ingredients.length ||
      b.coverage - a.coverage ||
      a.total_minutes - b.total_minutes,
  );

  return jsonResponse({
    you_can_cook_now: youCanCookNow,
    almost_ready: almostReady,
  });
}

async function handleListRecipes(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  let category: string | null = null;
  try {
    category = validateCategory(url.searchParams.get("category"));
  } catch (err) {
    return jsonResponse(
      { error: err instanceof Error ? err.message : "Invalid category parameter." },
      400,
    );
  }

  const sql = category
    ? "SELECT r.* FROM recipes r " +
      "INNER JOIN recipe_category_links c ON c.recipe_id = r.id " +
      "WHERE r.review_status = 'approved' AND c.category_id = ? " +
      "ORDER BY r.id ASC"
    : "SELECT * FROM recipes WHERE review_status = 'approved' ORDER BY id ASC";

  const stmt = category ? env.DB.prepare(sql).bind(category) : env.DB.prepare(sql);
  const { results } = await stmt.all<RecipeRow>();
  return jsonResponse({ count: results.length, items: results });
}

/* Lean batch read for the shopping list: only what quantity maths needs, one round trip.
   Unknown or unapproved ids are simply absent from `items` (the client counts them as unavailable). */
async function handleBatchRecipes(request: Request, env: Env): Promise<Response> {
  const raw = new URL(request.url).searchParams.get("ids") ?? "";
  const ids = [...new Set(raw.split(",").map((x) => x.trim()).filter(Boolean))];
  if (ids.length === 0) return jsonResponse({ count: 0, items: [] });
  if (ids.length > 50) return jsonResponse({ error: "At most 50 recipe IDs per request." }, 400);
  if (ids.some((id) => id.length > 100 || !/^[a-z0-9_-]+$/i.test(id))) {
    return jsonResponse({ error: "Invalid recipe ID." }, 400);
  }

  const marks = ids.map(() => "?").join(",");
  const [{ results: recipes }, { results: lines }] = await Promise.all([
    env.DB.prepare(
      `SELECT id, slug, title_ar, title_fr, default_servings FROM recipes WHERE review_status = 'approved' AND id IN (${marks})`,
    )
      .bind(...ids)
      .all<RecipeRow>(),
    env.DB.prepare(
      `SELECT DISTINCT recipe_id, ingredient_id, quantity, unit, is_optional, sort_order FROM recipe_ingredients WHERE recipe_id IN (${marks}) ORDER BY recipe_id ASC, sort_order ASC`,
    )
      .bind(...ids)
      .all<RecipeIngredientRow & { recipe_id: string }>(),
  ]);

  const items = recipes.map((r) => ({
    ...r,
    ingredients: lines
      .filter((l) => l.recipe_id === r.id)
      .map((l) => ({ ingredient_id: l.ingredient_id, quantity: l.quantity, unit: l.unit, is_optional: Boolean(l.is_optional) })),
  }));
  return jsonResponse({ count: items.length, items });
}

async function handleGetRecipe(recipeId: string, env: Env): Promise<Response> {
  const trimmedId = recipeId.trim();
  if (!trimmedId || trimmedId.length > 100 || !/^[a-z0-9_-]+$/i.test(trimmedId)) {
    return jsonResponse({ error: "Invalid recipe ID." }, 400);
  }

  const recipe = await env.DB.prepare(
    "SELECT id, slug, title_ar, title_fr, description_ar, description_fr, cuisine, difficulty, origin_country, " +
      "prep_minutes, cook_minutes, default_servings, estimated_cost_tnd, cost_note, image_reference, image_source, image_license, source_name, review_status " +
      "FROM recipes WHERE id = ? AND review_status = 'approved'",
  )
    .bind(trimmedId)
    .first<RecipeRow>();

  if (!recipe) {
    return jsonResponse({ error: "Recipe not found" }, 404);
  }

  const [
    { results: ingredients },
    { results: steps },
    { results: categories },
    { results: videos },
  ] = await Promise.all([
    env.DB.prepare(
      "SELECT DISTINCT ri.ingredient_id, ri.quantity, ri.unit, ri.is_optional, ri.sort_order, i.name_ar, i.name_fr " +
        "FROM recipe_ingredients ri LEFT JOIN ingredients i ON i.id = ri.ingredient_id " +
        "WHERE ri.recipe_id = ? ORDER BY ri.sort_order ASC",
    )
      .bind(trimmedId)
      .all<RecipeIngredientRow>(),
    env.DB.prepare(
      "SELECT step_number, instruction_ar, instruction_fr, duration_minutes, image_reference FROM recipe_steps WHERE recipe_id = ? ORDER BY step_number ASC",
    )
      .bind(trimmedId)
      .all<RecipeStepRow>(),
    env.DB.prepare("SELECT category_id FROM recipe_category_links WHERE recipe_id = ? ORDER BY category_id ASC")
      .bind(trimmedId)
      .all<RecipeCategoryRow>(),
    env.DB.prepare(
      "SELECT title, canonical_url FROM recipe_videos WHERE recipe_id = ? AND is_active = 1",
    )
      .bind(trimmedId)
      .all<RecipeVideoRow>(),
  ]);

  return jsonResponse({
    ...recipe,
    categories: categories.map((c) => c.category_id),
    ingredients: ingredients.map((i) => ({
      ingredient_id: i.ingredient_id,
      quantity: i.quantity,
      unit: i.unit,
      is_optional: Boolean(i.is_optional),
      name_ar: i.name_ar ?? i.ingredient_id,
      name_fr: i.name_fr ?? i.ingredient_id,
    })),
    steps,
    videos: videos.map((v) => ({ title: v.title, url: v.canonical_url })),
  });
}


interface ArchiveRecipeRow {
  id: string;
  original_title: string;
  title_fr: string | null;
  title_ar: string | null;
  description_fr: string | null;
  description_ar: string | null;
  ingredients_fr_json: string | null;
  ingredients_ar_json: string | null;
  steps_fr_json: string | null;
  steps_ar_json: string | null;
  translation_status: string;
  source_name: string;
  source_url: string | null;
  source_license: string;
  original_language: string | null;
  mapped_ingredient_count: number;
  ingredients_json: string;
  steps_json: string;
  metadata_json?: string;
  visibility_status: string;
}

function parseArchiveJson(value: string): unknown[] {
  try {
    const parsed: unknown = JSON.parse(value);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

async function handleListArchiveRecipes(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  const rawLimit = Number(url.searchParams.get("limit") ?? "24");
  const rawOffset = Number(url.searchParams.get("offset") ?? "0");
  const limit = Number.isFinite(rawLimit) ? Math.max(1, Math.min(50, Math.trunc(rawLimit))) : 24;
  const offset = Number.isFinite(rawOffset) ? Math.max(0, Math.min(100000, Math.trunc(rawOffset))) : 0;
  const query = (url.searchParams.get("q") ?? "").trim().slice(0, 100);
  const lang = url.searchParams.get("lang") === "ar" ? "ar" : "fr";
  const where = "visibility_status = 'public' AND (source_license = 'public-domain' OR (source_license = 'CC-BY-SA-4.0' AND import_status = 'wikibooks_full_recipe'))";
  const localizedTitle = lang === "ar" ? "title_ar" : "title_fr";
  const searchClause = query ? ` AND (original_title LIKE ? OR ${localizedTitle} LIKE ?)` : "";
  const countStmt = env.DB.prepare(
    `SELECT COUNT(*) AS total FROM archive_recipes WHERE ${where}${searchClause}`,
  );
  const listStmt = env.DB.prepare(
    `SELECT id, original_title, title_fr, title_ar, source_name, source_url, source_license, original_language, mapped_ingredient_count ` +
      `FROM archive_recipes WHERE ${where}${searchClause} ORDER BY COALESCE(${localizedTitle}, original_title) COLLATE NOCASE ASC LIMIT ? OFFSET ?`,
  );
  const [countRow, rows] = await Promise.all([
    (query ? countStmt.bind(`%${query}%`, `%${query}%`) : countStmt).first<{ total: number }>(),
    (query ? listStmt.bind(`%${query}%`, `%${query}%`, limit, offset) : listStmt.bind(limit, offset)).all<ArchiveRecipeRow>(),
  ]);
  return jsonResponse({
    total: countRow?.total ?? 0,
    limit,
    offset,
    items: rows.results,
    language: lang,
  });
}

async function handleGetArchiveRecipe(recipeId: string, env: Env): Promise<Response> {
  const id = recipeId.trim();
  if (!id || id.length > 160 || !/^[a-z0-9_-]+$/i.test(id)) {
    return jsonResponse({ error: "Invalid archive recipe ID." }, 400);
  }
  const row = await env.DB.prepare(
    "SELECT id, original_title, title_fr, title_ar, description_fr, description_ar, " +
      "ingredients_fr_json, ingredients_ar_json, steps_fr_json, steps_ar_json, translation_status, " +
      "source_name, source_url, source_license, original_language, mapped_ingredient_count, ingredients_json, steps_json, metadata_json " +
      "FROM archive_recipes WHERE id = ? AND visibility_status = 'public' AND (source_license = 'public-domain' OR (source_license = 'CC-BY-SA-4.0' AND import_status = 'wikibooks_full_recipe'))",
  ).bind(id).first<ArchiveRecipeRow>();
  if (!row) return jsonResponse({ error: "Archive recipe not found." }, 404);
  return jsonResponse({
    id: row.id,
    original_title: row.original_title,
    title_fr: row.title_fr,
    title_ar: row.title_ar,
    description_fr: row.description_fr,
    description_ar: row.description_ar,
    translation_status: row.translation_status,
    source_name: row.source_name,
    source_url: row.source_url,
    source_license: row.source_license,
    original_language: row.original_language,
    mapped_ingredient_count: row.mapped_ingredient_count,
    metadata: (() => { try { return JSON.parse(row.metadata_json ?? "{}"); } catch { return {}; } })(),
    ingredients_fr: parseArchiveJson(row.ingredients_fr_json ?? "[]"),
    ingredients_ar: parseArchiveJson(row.ingredients_ar_json ?? "[]"),
    steps_fr: parseArchiveJson(row.steps_fr_json ?? "[]"),
    steps_ar: parseArchiveJson(row.steps_ar_json ?? "[]"),
    ingredients: parseArchiveJson(row.ingredients_json),
    steps: parseArchiveJson(row.steps_json),
  });
}

async function handleRecipeCategories(env: Env): Promise<Response> {
  const { results } = await env.DB.prepare(
    "SELECT DISTINCT category_id FROM recipe_category_links ORDER BY category_id ASC",
  ).all<{ category_id: string }>();

  return jsonResponse({ categories: results.map((r) => r.category_id) });
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);

    if (url.pathname.startsWith("/api/v1/admin/")) {
      return handleAdminAuth(request, env);
    }

    if (url.pathname.startsWith("/api/")) {
      if (request.method === "OPTIONS") {
        return new Response(null, { status: 204, headers: CORS_HEADERS });
      }

      if (url.pathname === "/api/v1/health" && request.method === "GET") {
        return handleHealth(env);
      }
      if (url.pathname === "/api/v1/ingredients" && request.method === "GET") {
        return handleListIngredients(request, env);
      }
      if (url.pathname === "/api/v1/ingredients/categories" && request.method === "GET") {
        return handleIngredientCategories(env);
      }
      if (url.pathname === "/api/v1/ingredients/parse-text" && request.method === "POST") {
        return handleParseText(request, env);
      }
      if (url.pathname === "/api/v1/archive/recipes" && request.method === "GET") {
        return handleListArchiveRecipes(request, env);
      }
      if (url.pathname.startsWith("/api/v1/archive/recipes/") && request.method === "GET") {
        const recipeId = decodeURIComponent(url.pathname.slice("/api/v1/archive/recipes/".length));
        return handleGetArchiveRecipe(recipeId, env);
      }
      if (url.pathname === "/api/v1/recipes/match" && request.method === "POST") {
        return handleMatchRecipes(request, env);
      }
      if (url.pathname === "/api/v1/recipes" && request.method === "GET") {
        return handleListRecipes(request, env);
      }
      if (url.pathname === "/api/v1/categories" && request.method === "GET") {
        return handleRecipeCategories(env);
      }
      if (url.pathname === "/api/v1/recipes/batch" && request.method === "GET") {
        return handleBatchRecipes(request, env);
      }
      if (url.pathname.startsWith("/api/v1/recipes/") && request.method === "GET") {
        const recipeId = decodeURIComponent(url.pathname.slice("/api/v1/recipes/".length));
        return handleGetRecipe(recipeId, env);
      }

      return jsonResponse({ error: "Not found." }, 404);
    }

    return env.ASSETS.fetch(request);
  },
};
