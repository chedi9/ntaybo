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


const PIXABAY_CACHE_TTL_SECONDS = 86400;
const pixabaySearchMemoryCache = new Map<string, { expiresAt: number; payload: PixabaySearchPayload }>();
interface PixabaySearchPayload { totalHits?: number; hits?: Array<Record<string, unknown>>; }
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


type CommonsMetadataValue = { value?: unknown };
type CommonsImageInfo = {
  url?: string; thumburl?: string; mime?: string; size?: number; width?: number; height?: number;
  descriptionurl?: string; extmetadata?: Record<string, CommonsMetadataValue>;
};

function commonsText(value: unknown): string {
  if (typeof value !== "string") return "";
  return value.replace(/<[^>]*>/g, " ").replace(/&nbsp;/gi, " ").replace(/&amp;/gi, "&")
    .replace(/&quot;/gi, "\"").replace(/&#39;/gi, "'").replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">").replace(/\s+/g, " ").trim().slice(0, 1200);
}

function allowedCommonsLicense(name: string): boolean {
  return /^(?:CC0(?:\s+1\.0(?:\s+Universal)?)?|Public domain|CC BY(?:-SA)?\s+(?:1\.0|2\.0|2\.5|3\.0|4\.0))$/i.test(name.trim());
}

function safeCommonsImageUrl(value: string | undefined): boolean {
  if (!value) return false;
  try {
    const url = new URL(value);
    return url.protocol === "https:" && url.hostname === "upload.wikimedia.org" &&
      /\.(?:jpe?g|png|webp)$/i.test(url.pathname);
  } catch { return false; }
}

async function addImageReviewEvent(env: Env, recipeId: string, action: string, candidateId: number | null = null, details?: unknown): Promise<void> {
  await env.DB.prepare("INSERT INTO recipe_image_review_events (recipe_id, candidate_id, action, details_json) VALUES (?, ?, ?, ?) RETURNING id")
    .bind(recipeId, candidateId, action, details === undefined ? null : JSON.stringify(details)).first();
}

async function handleStartImageReview(request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);
  let body: Record<string, unknown>;
  try { body = await request.json() as Record<string, unknown>; } catch { return adminJsonResponse({ error: "Invalid JSON body." }, 400); }
  const rawIds = body.recipe_ids;
  if (!Array.isArray(rawIds) || rawIds.length < 1 || rawIds.length > 25 ||
      rawIds.some((id) => typeof id !== "string" || id.length > 100 || !/^[a-z0-9_-]+$/i.test(id))) {
    return adminJsonResponse({ error: "Select between 1 and 25 valid recipe IDs." }, 400);
  }
  const ids = [...new Set(rawIds as string[])];
  const marks = ids.map(() => "?").join(",");
  const rows = await env.DB.prepare("SELECT id FROM recipes WHERE id IN (" + marks + ") AND (image_reference IS NULL OR TRIM(image_reference) = '')")
    .bind(...ids).all<{ id: string }>();
  let queued = 0;
  for (const row of rows.results) {
    const inserted = await env.DB.prepare("INSERT INTO recipe_image_review_jobs (recipe_id, status) VALUES (?, 'queued') ON CONFLICT(recipe_id) DO NOTHING RETURNING recipe_id")
      .bind(row.id).first<{ recipe_id: string }>();
    if (inserted) { await addImageReviewEvent(env, row.id, "queued"); queued += 1; }
  }
  return adminJsonResponse({ queued, already_queued_or_not_eligible: ids.length - queued });
}

async function handleImageReviewJobs(request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  try {
    const [jobs, stats] = await Promise.all([
      env.DB.prepare("SELECT j.recipe_id, j.status, j.last_error, j.created_at, j.updated_at, r.title_fr, r.title_ar FROM recipe_image_review_jobs j JOIN recipes r ON r.id = j.recipe_id ORDER BY CASE j.status WHEN 'reviewing' THEN 0 WHEN 'queued' THEN 1 WHEN 'paused' THEN 2 WHEN 'error' THEN 3 ELSE 4 END, j.updated_at ASC LIMIT 100").all<Record<string, unknown>>(),
      env.DB.prepare("SELECT COUNT(*) AS total, SUM(CASE WHEN status = 'queued' THEN 1 ELSE 0 END) AS queued, SUM(CASE WHEN status = 'reviewing' THEN 1 ELSE 0 END) AS reviewing, SUM(CASE WHEN status = 'paused' THEN 1 ELSE 0 END) AS paused, SUM(CASE WHEN status = 'accepted' THEN 1 ELSE 0 END) AS accepted, SUM(CASE WHEN status = 'exhausted' THEN 1 ELSE 0 END) AS exhausted, SUM(CASE WHEN status = 'error' THEN 1 ELSE 0 END) AS error FROM recipe_image_review_jobs").first<Record<string, number | null>>(),
    ]);
    return adminJsonResponse({ stats: stats ?? {}, jobs: jobs.results });
  } catch {
    return adminJsonResponse({ error: "Unable to load image review jobs. Apply migration 0011 locally first." }, 503);
  }
}

async function discoverCommonsCandidates(recipeId: string, env: Env): Promise<void> {
  const recipe = await env.DB.prepare("SELECT id, title_fr, title_ar, cuisine FROM recipes WHERE id = ?")
    .bind(recipeId).first<{ id: string; title_fr: string; title_ar: string; cuisine: string }>();
  if (!recipe) throw new Error("Recipe not found.");
  const job = await env.DB.prepare("SELECT status, search_continuation FROM recipe_image_review_jobs WHERE recipe_id = ?")
    .bind(recipeId).first<{ status: string; search_continuation: string | null }>();
  if (!job) throw new Error("Review job not found.");
  if (job.status === "paused" || job.status === "accepted" || job.status === "exhausted") return;

  const profile = await getRecipeImageSearchProfile(recipeId, env);
  const searchQuery = recipeImageSearchTerms(profile, recipeId)[0].slice(0, 180);
  const api = new URL("https://commons.wikimedia.org/w/api.php");
  api.searchParams.set("action", "query");
  api.searchParams.set("generator", "search");
  api.searchParams.set("gsrsearch", searchQuery);
  api.searchParams.set("gsrnamespace", "6");
  api.searchParams.set("gsrlimit", "20");
  api.searchParams.set("prop", "imageinfo");
  api.searchParams.set("iiprop", "url|mime|size|extmetadata");
  api.searchParams.set("iiurlwidth", "900");
  api.searchParams.set("iiextmetadatafilter", "LicenseShortName|LicenseUrl|Artist|Credit|ImageDescription");
  api.searchParams.set("format", "json");
  api.searchParams.set("formatversion", "2");
  if (job.search_continuation) api.searchParams.set("gsrcontinue", job.search_continuation);
  await env.DB.prepare("UPDATE recipe_image_review_jobs SET status = 'searching', search_query = ?, last_error = NULL, updated_at = CURRENT_TIMESTAMP WHERE recipe_id = ?")
    .bind(searchQuery, recipeId).first();

  const response = await fetch(api.toString(), {
    headers: { "Accept": "application/json", "User-Agent": "NtayboRecipeImageReview/0.1 (https://github.com/chedi9/ntaybo)" },
  });
  if (!response.ok) throw new Error("Wikimedia Commons returned HTTP " + response.status + ".");
  const data = await response.json() as {
    query?: { pages?: Array<{ title?: string; imageinfo?: CommonsImageInfo[] }> };
    continue?: { gsrcontinue?: string };
  };
  let saved = 0;
  for (const page of data.query?.pages ?? []) {
    const info = page.imageinfo?.[0];
    if (!info || !safeCommonsImageUrl(info.url) || !safeCommonsImageUrl(info.thumburl) ||
        !info.descriptionurl?.startsWith("https://commons.wikimedia.org/wiki/File:") ||
        !["image/jpeg", "image/png", "image/webp"].includes(info.mime ?? "") ||
        (info.size ?? 0) > 20 * 1024 * 1024 || (info.width ?? 0) < 320 || (info.height ?? 0) < 240) continue;
    const meta = info.extmetadata ?? {};
    const licenseName = commonsText(meta.LicenseShortName?.value);
    const licenseUrl = commonsText(meta.LicenseUrl?.value);
    let licenseHost = "";
    try { licenseHost = new URL(licenseUrl).hostname; } catch { continue; }
    if (!allowedCommonsLicense(licenseName) || !["creativecommons.org", "www.creativecommons.org", "commons.wikimedia.org"].includes(licenseHost)) continue;
    const fileKey = (page.title ?? "").replace(/^File:/i, "").trim();
    if (!fileKey) continue;
    const description = commonsText(meta.ImageDescription?.value);
    const relevance = scoreRecipeImageCandidate(profile, page.title ?? "", description, recipeId);
    const inserted = await env.DB.prepare("INSERT OR IGNORE INTO recipe_image_review_candidates (recipe_id, provider_file_key, file_title, file_page_url, original_url, thumbnail_url, description, artist, credit, license_name, license_url, mime_type, width, height, relevance_score, match_reasons) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id")
      .bind(recipeId, fileKey, page.title ?? ("File:" + fileKey), info.descriptionurl, info.url, info.thumburl,
        description, commonsText(meta.Artist?.value), commonsText(meta.Credit?.value),
        licenseName, licenseUrl, info.mime ?? null, info.width ?? null, info.height ?? null, relevance.score, JSON.stringify(relevance.reasons))
      .first<{ id: number }>();
    if (inserted) {
      await addImageReviewEvent(env, recipeId, "candidate_discovered", inserted.id, { file_title: page.title, license_name: licenseName });
      saved += 1;
    }
  }
  const latestJob = await env.DB.prepare("SELECT status FROM recipe_image_review_jobs WHERE recipe_id = ?").bind(recipeId).first<{ status: string }>();
  if (latestJob?.status === "paused") return;
  const continuation = data.continue?.gsrcontinue ?? null;
  const pending = await env.DB.prepare("SELECT id FROM recipe_image_review_candidates WHERE recipe_id = ? AND review_status = 'pending' ORDER BY id ASC LIMIT 1")
    .bind(recipeId).first<{ id: number }>();
  const nextStatus = pending ? "reviewing" : continuation ? "queued" : "exhausted";
  await env.DB.prepare("UPDATE recipe_image_review_jobs SET status = ?, search_continuation = ?, updated_at = CURRENT_TIMESTAMP WHERE recipe_id = ?")
    .bind(nextStatus, continuation, recipeId).first();
  if (!pending && !continuation) await addImageReviewEvent(env, recipeId, "search_exhausted", null, { saved });
}


function safeExternalHttpsUrl(value: unknown): string | null {
  if (typeof value !== "string" || value.length > 2048) return null;
  try {
    const u = new URL(value);
    if (u.protocol !== "https:" || !u.hostname || ["localhost", "127.0.0.1", "::1"].includes(u.hostname)) return null;
    return u.toString();
  } catch { return null; }
}

function buildWikimediaThumbnailUrl(originalUrl: string): string | null {
  try {
    const source = new URL(originalUrl);
    if (source.protocol !== "https:" || source.hostname !== "upload.wikimedia.org") return null;
    const marker = "/wikipedia/commons/";
    const markerIndex = source.pathname.indexOf(marker);
    if (markerIndex < 0) return null;
    const relativePath = source.pathname.slice(markerIndex + marker.length);
    const filename = relativePath.slice(relativePath.lastIndexOf("/") + 1);
    if (!filename || !/\.(?:jpe?g|png|webp)$/i.test(filename)) return null;

    source.hostname = "thumb.wikimedia.org";
    source.pathname = source.pathname.slice(0, markerIndex + marker.length) +
      "thumb/" + relativePath + "/500px-" + filename;
    source.search = "";
    source.hash = "";
    return source.toString();
  } catch {
    return null;
  }
}

type RecipeImageSearchProfile = { titleFr: string; titleAr: string; cuisine: string; ingredients: Array<{ fr: string; ar: string; canonical: string }> };

async function getRecipeImageSearchProfile(recipeId: string, env: Env): Promise<RecipeImageSearchProfile> {
  const recipe = await env.DB.prepare("SELECT title_fr, title_ar, cuisine FROM recipes WHERE id = ?")
    .bind(recipeId).first<{ title_fr: string; title_ar: string; cuisine: string }>();
  if (!recipe) throw new Error("Recipe not found.");
  const rows = await env.DB.prepare(
    "SELECT i.name_fr AS fr, i.name_ar AS ar, i.canonical_name AS canonical FROM recipe_ingredients ri JOIN ingredients i ON i.id = ri.ingredient_id WHERE ri.recipe_id = ? AND ri.is_optional = 0 AND i.is_pantry_staple = 0 ORDER BY ri.sort_order ASC LIMIT 10"
  ).bind(recipeId).all<{ fr: string; ar: string; canonical: string }>();
  return {
    titleFr: typeof recipe.title_fr === "string" ? recipe.title_fr : "",
    titleAr: typeof recipe.title_ar === "string" ? recipe.title_ar : "",
    cuisine: typeof recipe.cuisine === "string" ? recipe.cuisine : "",
    ingredients: (rows.results ?? []).map((row) => ({
      fr: typeof row.fr === "string" ? row.fr : "",
      ar: typeof row.ar === "string" ? row.ar : "",
      canonical: typeof row.canonical === "string" ? row.canonical : ""
    }))
  };
}


type TunisianPhotoAlias = { match: string[]; english: string; french: string };
const TUNISIAN_RECIPE_PHOTO_ALIASES: TunisianPhotoAlias[] = [
 {match:["rec_lablabi_test","lablabi","لبلابي"],english:"Tunisian lablabi chickpea bread soup",french:"lablabi tunisien pois chiches pain"},
 {match:["rec_brik_thon","brik","brick","بريك"],english:"Tunisian brik tuna egg pastry",french:"brik tunisien thon oeuf"},
 {match:["rec_ojja_simple","ojja","ojja merguez","عجة"],english:"Tunisian ojja merguez tomato eggs",french:"ojja tunisienne merguez tomate oeufs"},
 {match:["rec_shakshouka_potato","shakshouka","chakchouka","شكشوكة"],english:"Tunisian chakchouka potatoes tomato eggs",french:"chakchouka tunisienne pomme de terre tomate"},
 {match:["rec_makrouna_harissa_ton","makrouna","makarouna","مقرونة"],english:"Tunisian makrouna pasta tomato harissa",french:"makrouna tunisienne sauce tomate harissa"},
 {match:["couscous","كسكسي"],english:"Tunisian couscous vegetables chickpeas",french:"couscous tunisien legumes pois chiches"},
 {match:["kafteji","كفتاجي"],english:"Tunisian kafteji fried vegetables egg",french:"kafteji tunisien legumes frits oeuf"},
 {match:["slata mechouia","salade mechouia","سلاطة مشوية"],english:"Tunisian slata mechouia grilled pepper tomato salad",french:"slata mechouia tunisienne salade poivrons grilles"},
 {match:["mloukhia","ملوخية"],english:"Tunisian mloukhia stew",french:"mloukhia tunisienne"},
 {match:["tajine tunisien","tajine","طاجين"],english:"Tunisian tajine potato parsley egg",french:"tajine tunisien pomme de terre persil"},
 {match:["rec_chorba_lentilles_test","chorba lentilles","chorba aux lentilles","chorba 3dess","شوربة عدس"],english:"Tunisian lentil chorba soup",french:"chorba tunisienne aux lentilles"},
 {match:["chorba","شربة"],english:"Tunisian chorba soup",french:"chorba tunisienne soupe"},
 {match:["fricasse","fricassé","فريكاسي"],english:"Tunisian fricassee sandwich tuna potato",french:"fricasse tunisien sandwich thon pomme de terre"},
 {match:["bambalouni","بمبلوني"],english:"Tunisian bambalouni doughnut",french:"bambalouni tunisien beignet"},
 {match:["chapati tunisien","chapati","شباتي"],english:"Tunisian chapati sandwich",french:"chapati tunisien sandwich"},
 {match:["kaak warka","كعك الورقة"],english:"Tunisian kaak warka almond pastry",french:"kaak warka tunisien amande"},
 {match:["assida zgougou","عصيدة الزقوقو"],english:"Tunisian assida zgougou dessert",french:"assida zgougou tunisienne dessert"},
 {match:["samsa tunisienne","samsa","سمسة"],english:"Tunisian samsa almond pastry",french:"samsa tunisienne amande"},
 {match:["salade tunisienne","slata tounsia","سلطة تونسية"],english:"Tunisian salad tomato cucumber pepper",french:"salade tunisienne tomate concombre poivron"},
 {match:["kamounia","كمونية"],english:"Tunisian kamounia cumin stew",french:"kamounia tunisienne cumin"},
 {match:["mosli","مرقة","marqa"],english:"Tunisian mosli roasted meat vegetables",french:"mosli tunisien viande legumes"}
];
function inferTunisianRecipePhotoAlias(profile: RecipeImageSearchProfile, recipeId: string): TunisianPhotoAlias | null {
 const value=normalizeText([recipeId,profile.titleFr,profile.titleAr].filter(Boolean).join(" "));
 return TUNISIAN_RECIPE_PHOTO_ALIASES.find(alias=>alias.match.some(term=>value.includes(normalizeText(term))))??null;
}
function buildPixabayRecipeQueries(profile: RecipeImageSearchProfile, recipeId: string): Array<{query:string;lang:"en"|"fr"}> {
 const alias=inferTunisianRecipePhotoAlias(profile,recipeId),titleFr=(profile.titleFr||"").trim();
 const cuisine=normalizeText(profile.cuisine||"");
 const ingredients=profile.ingredients.slice(0,2).map(item=>(item.fr||item.canonical||"").trim()).filter(Boolean).join(" ");
 const raw:Array<{query:string;lang:"en"|"fr"}>=[];
 if(alias){raw.push({query:alias.english,lang:"en"},{query:alias.french,lang:"fr"});}
 else if(titleFr){raw.push({query:titleFr+(cuisine.includes("tunis")?" Tunisian food":" food"),lang:"en"},{query:titleFr+" recette",lang:"fr"});}
 if(titleFr&&ingredients)raw.push({query:titleFr+" "+ingredients,lang:"fr"});
 const seen=new Set<string>();
 return raw.map(item=>({query:item.query.replace(/\s+/g," ").trim().slice(0,100),lang:item.lang}))
  .filter(item=>{const key=normalizeText(item.query);if(key.length<3||seen.has(key))return false;seen.add(key);return true;}).slice(0,3);
}

function recipeImageSearchTerms(profile: RecipeImageSearchProfile, recipeId: string): string[] {
  const aliases: Record<string, string> = {
    rec_shakshouka_potato: "Tunisian shakshuka potatoes tomato",
    rec_chicken_omelette_cheese: "chicken cheese omelette",
    rec_brik_thon: "Tunisian tuna brik egg pastry",
    rec_ojja_simple: "Tunisian ojja tomato eggs",
    rec_makrouna_harissa_ton: "Tunisian pasta harissa tuna",
    rec_lablabi_test: "Tunisian lablabi chickpea soup",
    rec_slata_mechouia_test: "Tunisian slata mechouia grilled vegetable salad",
    rec_couscous_legumes_test: "Tunisian couscous vegetables",
    rec_chorba_lentilles_test: "Tunisian lentil chorba soup",
    rec_tajine_tunisien_test: "Tunisian tajine potato tuna"
  };
  const clean = (value: unknown): string => typeof value === "string" ? value.trim() : "";
  const matchedAlias = inferTunisianRecipePhotoAlias(profile, recipeId);
  const alias = aliases[recipeId] || matchedAlias?.english || "";
  const frenchAlias = matchedAlias?.french || "";
  const ingredientTerms = profile.ingredients.slice(0, 4)
    .map(x => clean(x?.fr) || clean(x?.ar) || clean(x?.canonical))
    .filter(Boolean).join(" ");
  const terms: unknown[] = [
    [clean(profile.titleFr), clean(profile.cuisine)].filter(Boolean).join(" "),
    clean(profile.titleAr),
    alias,
    [alias || clean(profile.titleFr), ingredientTerms].filter(Boolean).join(" "),
    frenchAlias
  ];
  return [...new Set(terms.map(clean).filter(x => x.length >= 3))].slice(0, 5);
}

function isWrongChorbaVariant(recipeId: string, text: string): boolean {
  if (recipeId !== "rec_chorba_lentilles_test") return false;
  const normalized = normalizeText(text);
  const hasFrik = ["frik", "freekeh", "freek"].some(term => normalized.includes(term));
  const hasLentils = ["lentil", "lentils", "lentille", "lentilles", "3dess", "3des", "عدس"]
    .some(term => normalized.includes(term));
  return hasFrik && !hasLentils;
}

function scoreRecipeImageCandidate(profile: RecipeImageSearchProfile, title: string, description: string, recipeId: string): { score: number; reasons: string[] } {
  const haystack = normalizeText(title + " " + description);
  const aliases: Record<string, string> = {
    rec_shakshouka_potato: "Tunisian shakshuka potatoes tomato",
    rec_chicken_omelette_cheese: "chicken cheese omelette",
    rec_brik_thon: "Tunisian tuna brik egg pastry",
    rec_ojja_simple: "Tunisian ojja tomato eggs",
    rec_makrouna_harissa_ton: "Tunisian pasta harissa tuna"
  };
  let score = 0;
  const reasons: string[] = [];
  const tokens = (value: string) => normalizeText(value).split(" ").filter(x => x.length > 2 && !["the","and","with","aux","des","les","une","tunisian"].includes(x));
  const hayTokens = new Set(tokens(haystack));
  const titleTokens = new Set([...tokens(profile.titleFr), ...tokens(profile.titleAr)]);
  const matchedAlias = inferTunisianRecipePhotoAlias(profile, recipeId);
  const aliasText = [aliases[recipeId] || matchedAlias?.english || "", matchedAlias?.french || ""].join(" ");
  const aliasTokens = new Set(tokens(aliasText));
  const titleHits = [...titleTokens].filter(x => hayTokens.has(x)).length;
  const aliasHits = [...aliasTokens].filter(x => hayTokens.has(x)).length;
  score += Math.min(titleHits, 5) * 5 + Math.min(aliasHits, 5) * 5;
  if (titleHits >= 2) reasons.push("recipe-title terms: " + titleHits);
  if (aliasHits >= 2) reasons.push("dish-alias terms: " + aliasHits);
  let ingredientMatches = 0;
  for (const ingredient of profile.ingredients) {
    const names = [ingredient.fr, ingredient.ar, ingredient.canonical].map(normalizeText).filter(x => x.length >= 3);
    if (names.some(name => haystack.includes(name))) {
      ingredientMatches++;
      if (ingredientMatches <= 5) reasons.push("ingredient: " + (ingredient.fr || ingredient.ar));
    }
  }
  score += Math.min(ingredientMatches, 5) * 10;
  if (profile.cuisine && haystack.includes(normalizeText(profile.cuisine))) { score += 10; reasons.push("cuisine"); }
  if (recipeId === "rec_chorba_lentilles_test") {
    const hasLentils = ["lentil", "lentils", "lentille", "lentilles", "عدس", "3dess", "3des"]
      .some(term => haystack.includes(term));
    const isFrikVariant = ["frik", "freekeh", "freek"].some(term => haystack.includes(term));
    if (hasLentils) {
      score += 30;
      reasons.push("lentil-specific dish match");
    } else if (isFrikVariant) {
      score -= 35;
      reasons.push("different chorba variant: frik");
    } else {
      score -= 12;
      reasons.push("no lentil-specific terms");
    }
  }
  return { score: Math.max(0, Math.min(score, 100)), reasons };
}

async function discoverOpenverseCandidates(recipeId: string, env: Env): Promise<number> {
  const recipe = await env.DB.prepare("SELECT id, title_fr, title_ar, cuisine FROM recipes WHERE id = ?")
    .bind(recipeId).first<{ id: string; title_fr: string; title_ar: string; cuisine: string }>();
  if (!recipe) return 0;
  const profile = await getRecipeImageSearchProfile(recipeId, env);
  const terms = recipeImageSearchTerms(profile, recipe.id);
  let saved = 0;
  for (const term of terms) {
    const url = new URL("https://api.openverse.org/v1/images/");
    url.searchParams.set("q", term);
    url.searchParams.set("page_size", "15");
    url.searchParams.set("license", "cc0,by,by-sa,pdm");
    const response = await fetch(url.toString(), { headers: { "Accept": "application/json", "User-Agent": "NtayboRecipeImageReview/0.2 (https://github.com/chedi9/ntaybo)" } });
    if (!response.ok) throw new Error("Openverse returned HTTP " + response.status + ".");
    const data = await response.json() as { results?: Array<Record<string, unknown>> };
    for (const item of data.results ?? []) {
      const key = String(item.id ?? "");
      const page = safeExternalHttpsUrl(item.foreign_landing_url);
      const preview = safeExternalHttpsUrl(item.thumbnail);
      const original = safeExternalHttpsUrl(item.url);
      const license = String(item.license ?? "").toLowerCase();
      const version = String(item.license_version ?? "");
      if (!key || !page || !preview || !original || !["cc0", "by", "by-sa", "pdm"].includes(license)) continue;
      if (!["cc0", "pdm"].includes(license) && !/^[1-4](\.0)?$/.test(version)) continue;
      const licenseName = license === "pdm" ? "Public Domain Mark" : license.toUpperCase() + (version ? " " + version : "");
      const licenseUrl = safeExternalHttpsUrl(item.license_url);
      if (!licenseUrl) continue;
      const title = String(item.title ?? "Openverse image").slice(0, 500);
      const description = String(item.title ?? "").slice(0, 1000);
      const relevance = scoreRecipeImageCandidate(profile, title, description + " " + (Array.isArray(item.tags) ? item.tags.map((tag: unknown) => typeof tag === "string" ? tag : String((tag as Record<string, unknown>).name ?? "")).join(" ") : ""), recipeId);
      const inserted = await env.DB.prepare("INSERT OR IGNORE INTO recipe_image_review_external_candidates (recipe_id, provider, provider_file_key, file_title, file_page_url, original_url, thumbnail_url, description, artist, credit, license_name, license_url, mime_type, width, height, relevance_score, match_reasons, download_allowed) VALUES (?, 'openverse', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0) RETURNING id")
        .bind(recipeId, key, title, page, original, preview,
          description, String(item.creator ?? "").slice(0, 500),
          String(item.attribution ?? "").slice(0, 1000), licenseName, licenseUrl,
          typeof item.filetype === "string" ? item.filetype : null,
          Number.isFinite(Number(item.width)) ? Number(item.width) : null,
          Number.isFinite(Number(item.height)) ? Number(item.height) : null, relevance.score, JSON.stringify(relevance.reasons))
        .first<{ id: number }>();
      if (inserted) { await addImageReviewEvent(env, recipeId, "candidate_discovered", null, { provider: "openverse", candidate_id: inserted.id }); saved++; }
    }
  }
  return saved;
}

async function discoverLocCandidates(recipeId: string, env: Env): Promise<number> {
  const profile = await getRecipeImageSearchProfile(recipeId, env);
  const url = new URL("https://www.loc.gov/photos/");
  url.searchParams.set("q", recipeImageSearchTerms(profile, recipeId).slice(0, 2).join(" OR "));
  url.searchParams.set("fo", "json");
  url.searchParams.set("c", "20");
  const response = await fetch(url.toString(), { headers: { "Accept": "application/json", "User-Agent": "NtayboRecipeImageReview/0.2 (https://github.com/chedi9/ntaybo)" } });
  if (!response.ok) throw new Error("Library of Congress returned HTTP " + response.status + ".");
  const data = await response.json() as { results?: Array<Record<string, unknown>> };
  let saved = 0;
  for (const item of data.results ?? []) {
    const key = String(item.id ?? "");
    const page = safeExternalHttpsUrl(typeof item.id === "string" ? item.id.replace(/^http:/, "https:") : item.url);
    const preview = safeExternalHttpsUrl(item.image);
    if (!key || !page || !preview) continue;
    const rights = Array.isArray(item.rights) ? item.rights.map(String).join("; ") : String(item.rights ?? "");
    const title = String(item.title ?? "Library of Congress item").slice(0, 500);
    const description = String(item.description ?? "").slice(0, 1000);
    const relevance = scoreRecipeImageCandidate(profile, title, description, recipeId);
    const inserted = await env.DB.prepare("INSERT OR IGNORE INTO recipe_image_review_external_candidates (recipe_id, provider, provider_file_key, file_title, file_page_url, thumbnail_url, description, artist, credit, rights_statement, license_name, relevance_score, match_reasons, download_allowed) VALUES (?, 'library_of_congress', ?, ?, ?, ?, ?, ?, ?, ?, 'Rights require item-level verification', ?, ?, 0) RETURNING id")
      .bind(recipeId, key, title, page, preview,
        description, String(item.contributor ?? "").slice(0, 500),
        String(item.contributor ?? "").slice(0, 500), rights.slice(0, 1000), relevance.score, JSON.stringify(relevance.reasons))
      .first<{ id: number }>();
    if (inserted) { await addImageReviewEvent(env, recipeId, "candidate_discovered", null, { provider: "library_of_congress", candidate_id: inserted.id, rights_statement: rights.slice(0, 200) }); saved++; }
  }
  return saved;
}


function safeProviderImageUrl(provider: string, value: unknown): string | null {
  const safe = safeExternalHttpsUrl(value);
  if (!safe) return null;
  const host = new URL(safe).hostname.toLowerCase();
  const allowed: Record<string, (h: string) => boolean> = {
    pixabay: h => h === "images.pixabay.com" || h === "cdn.pixabay.com" || h === "pixabay.com",
    pexels: h => h === "images.pexels.com",
    flickr: h => h === "live.staticflickr.com" || /^farm[0-9]+\.staticflickr\.com$/.test(h),
  };
  return allowed[provider]?.(host) ? safe : null;
}


async function getCachedPixabaySearch(query:string,lang:"en"|"fr",page:number,apiKey:string,requestUrl:string):Promise<PixabaySearchPayload>{
 const key=[query,lang,page].join("|"),now=Date.now(),memory=pixabaySearchMemoryCache.get(key);
 if(memory&&memory.expiresAt>now)return memory.payload;
 pixabaySearchMemoryCache.delete(key);
 const cacheUrl=new URL("/_ntaybo_internal_cache/pixabay",requestUrl);
 cacheUrl.searchParams.set("q",query);cacheUrl.searchParams.set("lang",lang);cacheUrl.searchParams.set("page",String(page));
 const cacheKey=new Request(cacheUrl.toString(),{method:"GET"});
 try{const cached=await caches.default.match(cacheKey);if(cached){const payload=await cached.json() as PixabaySearchPayload;pixabaySearchMemoryCache.set(key,{expiresAt:now+86400000,payload});return payload;}}catch{/* local Wrangler uses the isolate fallback */}
 const endpoint=new URL("https://pixabay.com/api/");
 endpoint.searchParams.set("key",apiKey);endpoint.searchParams.set("q",query);endpoint.searchParams.set("lang",lang);
 endpoint.searchParams.set("image_type","photo");endpoint.searchParams.set("orientation","horizontal");endpoint.searchParams.set("category","food");
 endpoint.searchParams.set("min_width","1000");endpoint.searchParams.set("min_height","650");endpoint.searchParams.set("safesearch","true");
 endpoint.searchParams.set("order","popular");endpoint.searchParams.set("page",String(page));endpoint.searchParams.set("per_page","50");
 const response=await fetch(endpoint.toString(),{headers:{"Accept":"application/json","User-Agent":"NtayboRecipeImageReview/1.3 (https://github.com/chedi9/ntaybo)"},signal:AbortSignal.timeout(10000)});
 if(response.status===429)throw new Error("Pixabay rate limit reached. Search results are cached for 24 hours.");
 if(!response.ok)throw new Error("Pixabay returned HTTP "+response.status+".");
 const payload=await response.json() as PixabaySearchPayload;
 pixabaySearchMemoryCache.set(key,{expiresAt:now+86400000,payload});
 if(pixabaySearchMemoryCache.size>250){const oldest=pixabaySearchMemoryCache.keys().next().value;if(oldest)pixabaySearchMemoryCache.delete(oldest);}
 try{await caches.default.put(cacheKey,new Response(JSON.stringify(payload),{headers:{"Content-Type":"application/json","Cache-Control":"public, max-age=86400, s-maxage=86400"}}));}catch{/* in-isolate cache still applies locally */}
 return payload;
}

async function handlePixabayRecipeCandidates(recipeId:string,request:Request,env:Env):Promise<Response>{
 if(!(await isValidAdminSession(request,env.ADMIN_SESSION_SECRET!)))return adminJsonResponse({error:"Administrator authentication required."},401);
 if(!/^[a-z0-9_-]{1,100}$/i.test(recipeId))return adminJsonResponse({error:"Invalid recipe ID."},400);
 if(!env.PIXABAY_API_KEY)return adminJsonResponse({provider:"pixabay",configured:false,items:[],count:0,warning:"Pixabay is not configured. Add PIXABAY_API_KEY to apps/web/.dev.vars and restart Wrangler."});
 const url=new URL(request.url),rawPage=Number(url.searchParams.get("page")??"1"),page=Number.isInteger(rawPage)?Math.max(1,Math.min(10,rawPage)):1;
 try{
  const profile=await getRecipeImageSearchProfile(recipeId,env),queries=buildPixabayRecipeQueries(profile,recipeId);
  if(!queries.length)return adminJsonResponse({provider:"pixabay",configured:true,items:[],count:0,warning:"No useful photo search phrase could be built for this recipe."});
  const settled=await Promise.allSettled(queries.map(item=>getCachedPixabaySearch(item.query,item.lang,page,env.PIXABAY_API_KEY!,request.url)));
  const responses=settled.flatMap(item=>item.status==="fulfilled"?[item.value]:[]);
  const searchErrors=settled.flatMap(item=>item.status==="rejected"?[item.reason instanceof Error?item.reason.message.slice(0,160):"Pixabay search failed."]:[]);
  if(!responses.length)throw new Error(searchErrors[0]||"Pixabay did not return search results.");
  const byId=new Map<string,{item:Record<string,unknown>;rank:number;views:number}>();
  let rawResults=0,rejectedResults=0,resultCount=0,hasMore=false;
  for(const data of responses){
   resultCount+=Number(data.totalHits??0);if(Number(data.totalHits??0)>page*50)hasMore=true;
   for(const hit of data.hits??[]){
    rawResults++;
    const id=String(hit.id??""),pageUrl=safeExternalHttpsUrl(hit.pageURL);
    const originalUrl=safeProviderImageUrl("pixabay",hit.largeImageURL??hit.fullHDURL??hit.webformatURL);
    const previewUrl=safeProviderImageUrl("pixabay",hit.webformatURL??hit.previewURL);
    const width=Number(hit.imageWidth??0),height=Number(hit.imageHeight??0);
    if(!id||!pageUrl||!originalUrl||!previewUrl||String(hit.type??"")!=="photo"||!Number.isFinite(width)||!Number.isFinite(height)||width<1000||height<650){rejectedResults++;continue;}
    const tags=commonsText(hit.tags)||"Pixabay food photograph";
    if(isWrongChorbaVariant(recipeId,tags)){rejectedResults++;continue;}
    const relevance=scoreRecipeImageCandidate(profile,tags,"",recipeId);
    const views=Number(hit.views??0),likes=Number(hit.likes??0);
    const quality=Math.min(12,Math.round(width*height/500000)),popularity=Math.min(8,Math.round(Math.log10(Math.max(0,views)+1)*2));
    const rank=relevance.score*2+quality+popularity;
    const item={id,provider:"pixabay",image_url:previewUrl,thumbnail_url:previewUrl,original_url:originalUrl,page_url:pageUrl,
     title:tags.slice(0,240),description:tags.slice(0,700),creator:String(hit.user??"").slice(0,200),
     license_name:"Pixabay Content License",license_url:"https://pixabay.com/service/license-summary/",width,height,views,likes,relevance_score:relevance.score};
    const current=byId.get(id);if(!current||rank>current.rank)byId.set(id,{item,rank,views});
   }
  }
  const items=[...byId.values()].sort((a,b)=>b.rank-a.rank||b.views-a.views).slice(0,10).map(row=>row.item);
  return adminJsonResponse({provider:"pixabay",configured:true,page,items,count:items.length,raw_results:rawResults,rejected_results:rejectedResults,
   result_count:resultCount,has_more:hasMore,query_terms:queries.map(item=>item.query),search_errors:searchErrors,cache_ttl_seconds:86400,
   rights_note:"Pixabay API images may be previewed temporarily. Import selected photos locally before using them as recipe covers."});
 }catch(error){return adminJsonResponse({provider:"pixabay",error:error instanceof Error?error.message.slice(0,240):"Pixabay search failed."},502);}
}

async function handleAcceptPixabayRecipeImage(request:Request,env:Env):Promise<Response>{
 if(!(await isValidAdminSession(request,env.ADMIN_SESSION_SECRET!)))return adminJsonResponse({error:"Administrator authentication required."},401);
 if(!isSameOriginRequest(request))return adminJsonResponse({error:"Forbidden."},403);
 if(!env.PIXABAY_API_KEY)return adminJsonResponse({error:"PIXABAY_API_KEY is not configured in the local Worker."},503);
 let body:Record<string,unknown>;try{body=await request.json() as Record<string,unknown>;}catch{return adminJsonResponse({error:"Invalid JSON body."},400);}
 const recipeId=typeof body.recipe_id==="string"?body.recipe_id.trim():"",imageId=typeof body.image_id==="string"?body.image_id.trim():"";
 if(!/^[a-z0-9_-]{1,100}$/i.test(recipeId))return adminJsonResponse({error:"Invalid recipe ID."},400);
 if(!/^[1-9][0-9]{0,11}$/.test(imageId))return adminJsonResponse({error:"Invalid Pixabay image ID."},400);
 try{
  const recipe=await env.DB.prepare("SELECT id,image_reference FROM recipes WHERE id=?").bind(recipeId).first<{id:string;image_reference:string|null}>();
  if(!recipe)return adminJsonResponse({error:"Recipe not found."},404);
  if(recipe.image_reference&&recipe.image_reference.trim())return adminJsonResponse({error:"The local Pixabay import workflow only fills recipes without an existing cover."},409);
  const schema=await env.DB.prepare("PRAGMA table_info(recipe_image_review_multisource_candidates)").all<{name:string}>();
  const columns=new Set(schema.results.map(column=>column.name));
  if(!columns.has("download_allowed")||!columns.has("relevance_score")||!columns.has("review_status"))
   return adminJsonResponse({error:"Local image-review provider migrations are missing. Apply migrations 0011–0015 with --local before accepting Pixabay images."},503);
  const endpoint=new URL("https://pixabay.com/api/");endpoint.searchParams.set("key",env.PIXABAY_API_KEY);endpoint.searchParams.set("id",imageId);endpoint.searchParams.set("image_type","photo");
  const response=await fetch(endpoint.toString(),{headers:{"Accept":"application/json","User-Agent":"NtayboRecipeImageReview/1.3 (https://github.com/chedi9/ntaybo)"},signal:AbortSignal.timeout(10000)});
  if(!response.ok)return adminJsonResponse({error:"Pixabay could not re-verify this photo (HTTP "+response.status+")."},502);
  const data=await response.json() as PixabaySearchPayload,hit=(data.hits??[]).find(item=>String(item.id??"")===imageId);
  if(!hit||String(hit.type??"")!=="photo")return adminJsonResponse({error:"Pixabay no longer returns this exact photo."},404);
  const pageUrl=safeExternalHttpsUrl(hit.pageURL),originalUrl=safeProviderImageUrl("pixabay",hit.largeImageURL??hit.fullHDURL??hit.webformatURL);
  const previewUrl=safeProviderImageUrl("pixabay",hit.webformatURL??hit.previewURL),width=Number(hit.imageWidth??0),height=Number(hit.imageHeight??0);
  if(!pageUrl||!originalUrl||!previewUrl||width<1000||height<650)return adminJsonResponse({error:"Selected photo no longer meets the 1000×650 minimum or its source URL is invalid."},422);
  await env.DB.prepare("INSERT INTO recipe_image_review_jobs (recipe_id,status) VALUES (?,'reviewing') ON CONFLICT(recipe_id) DO NOTHING").bind(recipeId).first();
  const tags=commonsText(hit.tags)||"Pixabay food photograph",creator=commonsText(hit.user).slice(0,200);
  const profile=await getRecipeImageSearchProfile(recipeId,env),relevance=scoreRecipeImageCandidate(profile,tags,"",recipeId);
  const candidate=await env.DB.prepare(
   "INSERT INTO recipe_image_review_multisource_candidates (recipe_id,provider,provider_file_key,file_title,file_page_url,original_url,thumbnail_url,description,artist,credit,license_name,license_url,mime_type,width,height,download_allowed,review_status,relevance_score,match_reasons,decided_at) "+
   "VALUES (?,'pixabay',?,?,?,?,?,?,?,?,'Pixabay Content License','https://pixabay.com/service/license-summary/','image/jpeg',?,?,1,'accepted',?,?,CURRENT_TIMESTAMP) "+
   "ON CONFLICT(recipe_id,provider,provider_file_key) DO UPDATE SET file_title=excluded.file_title,file_page_url=excluded.file_page_url,original_url=excluded.original_url,thumbnail_url=excluded.thumbnail_url,description=excluded.description,artist=excluded.artist,credit=excluded.credit,width=excluded.width,height=excluded.height,download_allowed=1,review_status='accepted',relevance_score=excluded.relevance_score,match_reasons=excluded.match_reasons,decided_at=CURRENT_TIMESTAMP RETURNING id"
  ).bind(recipeId,imageId,tags,pageUrl,originalUrl,previewUrl,tags,creator,creator?"Photo by "+creator+" via Pixabay":"Pixabay contributor",width,height,relevance.score,JSON.stringify(relevance.reasons)).first<{id:number}>();
  if(!candidate)return adminJsonResponse({error:"Could not record the accepted Pixabay photo in the local review ledger."},500);
  await env.DB.prepare("INSERT INTO recipe_image_review_events (recipe_id,candidate_id,action,details_json) VALUES (?,NULL,'accepted',?)")
   .bind(recipeId,JSON.stringify({provider:"pixabay",multisource_candidate_id:candidate.id,provider_file_key:imageId,decision:"owner_selected_for_local_import"})).first();
  return adminJsonResponse({accepted:true,provider:"pixabay",candidate_id:candidate.id,recipe_id:recipeId,file_title:tags,source_page:pageUrl,
   import_command:"python kitchen-data-factory/scripts/ingest_accepted_multisource_recipe_photo.py import "+recipeId+" "+candidate.id+" pixabay",
   note:"Accepted for an explicit one-at-a-time local import. No remote image URL has been linked."});
 }catch(error){return adminJsonResponse({error:error instanceof Error?error.message.slice(0,240):"Pixabay acceptance failed."},502);}
}

async function saveMultiSourceCandidate(
  env: Env, recipeId: string, provider: "pixabay" | "pexels" | "flickr",
  item: { key: string; title: string; page: string; original: string; thumbnail: string;
    description: string; artist: string; credit: string; license: string; licenseUrl: string;
    mime: string | null; width: number | null; height: number | null },
  profile: RecipeImageSearchProfile
): Promise<boolean> {
  if (!item.key || !item.page || !safeProviderImageUrl(provider, item.original) ||
      !safeProviderImageUrl(provider, item.thumbnail) || !item.licenseUrl) return false;
  const relevance = scoreRecipeImageCandidate(profile, item.title, item.description, recipeId);
  const inserted = await env.DB.prepare(
    "INSERT OR IGNORE INTO recipe_image_review_multisource_candidates (recipe_id, provider, provider_file_key, file_title, file_page_url, original_url, thumbnail_url, description, artist, credit, license_name, license_url, mime_type, width, height, relevance_score, match_reasons, download_allowed) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1) RETURNING id"
  ).bind(recipeId, provider, item.key, item.title.slice(0, 500), item.page, item.original,
    item.thumbnail, item.description.slice(0, 1200), item.artist.slice(0, 500), item.credit.slice(0, 1000),
    item.license, item.licenseUrl, item.mime, item.width, item.height, relevance.score,
    JSON.stringify(relevance.reasons)).first<{ id: number }>();
  if (inserted) {
    await addImageReviewEvent(env, recipeId, "candidate_discovered", null,
      { provider, multisource_candidate_id: inserted.id, license: item.license });
  }
  return Boolean(inserted);
}

async function discoverPixabayCandidates(recipeId: string, env: Env): Promise<number> {
  if (!env.PIXABAY_API_KEY) return 0;
  const profile = await getRecipeImageSearchProfile(recipeId, env);
  const terms = recipeImageSearchTerms(profile, recipeId);
  let saved = 0;
  for (const term of terms.slice(0, 2)) {
    const url = new URL("https://pixabay.com/api/");
    url.searchParams.set("key", env.PIXABAY_API_KEY);
    url.searchParams.set("q", term);
    url.searchParams.set("image_type", "photo");
    url.searchParams.set("safesearch", "true");
    url.searchParams.set("per_page", "12");
    const response = await fetch(url.toString(), { headers: { Accept: "application/json" }, signal: AbortSignal.timeout(10000) });
    if (!response.ok) throw new Error("Pixabay returned HTTP " + response.status + ".");
    const data = await response.json() as { hits?: Array<Record<string, unknown>> };
    for (const hit of data.hits ?? []) {
      const id = String(hit.id ?? "");
      const page = safeExternalHttpsUrl(hit.pageURL);
      const original = safeProviderImageUrl("pixabay", hit.largeImageURL ?? hit.fullHDURL ?? hit.webformatURL);
      const thumbnail = safeProviderImageUrl("pixabay", hit.webformatURL ?? hit.previewURL);
      if (!id || !page || !original || !thumbnail) continue;
      if (await saveMultiSourceCandidate(env, recipeId, "pixabay", {
        key: id, title: String(hit.tags ?? "Pixabay food photograph"), page, original, thumbnail,
        description: String(hit.tags ?? ""), artist: String(hit.user ?? ""),
        credit: "Photo by " + String(hit.user ?? "Pixabay contributor") + " on Pixabay",
        license: "Pixabay Content License", licenseUrl: "https://pixabay.com/service/license-summary/",
        mime: "image/jpeg",
        width: Number.isFinite(Number(hit.imageWidth)) ? Number(hit.imageWidth) : null,
        height: Number.isFinite(Number(hit.imageHeight)) ? Number(hit.imageHeight) : null,
      }, profile)) saved++;
    }
  }
  return saved;
}

async function discoverPexelsCandidates(recipeId: string, env: Env): Promise<number> {
  if (!env.PEXELS_API_KEY) return 0;
  const profile = await getRecipeImageSearchProfile(recipeId, env);
  const terms = recipeImageSearchTerms(profile, recipeId);
  let saved = 0;
  for (const term of terms.slice(0, 2)) {
    const url = new URL("https://api.pexels.com/v1/search");
    url.searchParams.set("query", term);
    url.searchParams.set("per_page", "12");
    const response = await fetch(url.toString(), {
      headers: { Authorization: env.PEXELS_API_KEY, Accept: "application/json" },
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) throw new Error("Pexels returned HTTP " + response.status + ".");
    const data = await response.json() as { photos?: Array<Record<string, unknown>> };
    for (const photo of data.photos ?? []) {
      const src = photo.src && typeof photo.src === "object" ? photo.src as Record<string, unknown> : {};
      const id = String(photo.id ?? "");
      const page = safeExternalHttpsUrl(photo.url);
      const original = safeProviderImageUrl("pexels", src.original ?? src.large2x);
      const thumbnail = safeProviderImageUrl("pexels", src.medium ?? src.small);
      if (!id || !page || !original || !thumbnail) continue;
      const photographer = String(photo.photographer ?? "");
      if (await saveMultiSourceCandidate(env, recipeId, "pexels", {
        key: id, title: String(photo.alt ?? "Pexels food photograph"), page, original, thumbnail,
        description: String(photo.alt ?? ""), artist: photographer,
        credit: "Photo by " + photographer + " on Pexels",
        license: "Pexels License", licenseUrl: "https://www.pexels.com/license/",
        mime: "image/jpeg",
        width: Number.isFinite(Number(photo.width)) ? Number(photo.width) : null,
        height: Number.isFinite(Number(photo.height)) ? Number(photo.height) : null,
      }, profile)) saved++;
    }
  }
  return saved;
}

const FLICKR_LICENSES: Record<string, { name: string; url: string }> = {
  "4": { name: "CC BY 2.0", url: "https://creativecommons.org/licenses/by/2.0/" },
  "5": { name: "CC BY-SA 2.0", url: "https://creativecommons.org/licenses/by-sa/2.0/" },
  "9": { name: "CC0 1.0", url: "https://creativecommons.org/publicdomain/zero/1.0/" },
  "10": { name: "Public Domain Mark 1.0", url: "https://creativecommons.org/publicdomain/mark/1.0/" },
  "11": { name: "CC BY 4.0", url: "https://creativecommons.org/licenses/by/4.0/" },
  "12": { name: "CC BY-SA 4.0", url: "https://creativecommons.org/licenses/by-sa/4.0/" },
};

async function discoverFlickrCandidates(recipeId: string, env: Env): Promise<number> {
  if (!env.FLICKR_API_KEY) return 0;
  const profile = await getRecipeImageSearchProfile(recipeId, env);
  const terms = recipeImageSearchTerms(profile, recipeId);
  let saved = 0;
  for (const term of terms.slice(0, 2)) {
    const url = new URL("https://www.flickr.com/services/rest/");
    url.searchParams.set("method", "flickr.photos.search");
    url.searchParams.set("api_key", env.FLICKR_API_KEY);
    url.searchParams.set("text", term);
    url.searchParams.set("license", Object.keys(FLICKR_LICENSES).join(","));
    url.searchParams.set("extras", "owner_name,license,url_o,url_l,description");
    url.searchParams.set("per_page", "12");
    url.searchParams.set("format", "json");
    url.searchParams.set("nojsoncallback", "1");
    const response = await fetch(url.toString(), { headers: { Accept: "application/json" }, signal: AbortSignal.timeout(10000) });
    if (!response.ok) throw new Error("Flickr returned HTTP " + response.status + ".");
    const data = await response.json() as { photos?: { photo?: Array<Record<string, unknown>> } };
    for (const photo of data.photos?.photo ?? []) {
      const id = String(photo.id ?? "");
      const license = FLICKR_LICENSES[String(photo.license ?? "")];
      const owner = String(photo.owner ?? "");
      const artist = String(photo.ownername ?? "");
      const page = safeExternalHttpsUrl("https://www.flickr.com/photos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(id));
      const original = safeProviderImageUrl("flickr", photo.url_o ?? photo.url_l);
      const thumbnail = safeProviderImageUrl("flickr", photo.url_l ?? photo.url_o);
      if (!id || !license || !page || !original || !thumbnail) continue;
      const descValue = photo.description && typeof photo.description === "object"
        ? (photo.description as Record<string, unknown>)._content : photo.description;
      if (await saveMultiSourceCandidate(env, recipeId, "flickr", {
        key: id, title: String(photo.title ?? "Flickr food photograph"), page, original, thumbnail,
        description: String(descValue ?? ""), artist, credit: "Photo by " + (artist || owner) + " on Flickr",
        license: license.name, licenseUrl: license.url,
        mime: /\.png(?:$|\?)/i.test(original) ? "image/png" : "image/jpeg",
        width: Number.isFinite(Number(photo.width_o)) ? Number(photo.width_o) : null,
        height: Number.isFinite(Number(photo.height_o)) ? Number(photo.height_o) : null,
      }, profile)) saved++;
    }
  }
  return saved;
}

async function handleCurrentImageCandidate(recipeId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  try {
    let job = await env.DB.prepare("SELECT status, last_error FROM recipe_image_review_jobs WHERE recipe_id = ?")
      .bind(recipeId).first<{ status: string; last_error: string | null }>();
    if (!job) return adminJsonResponse({ error: "Review job not found." }, 404);
    let candidate = await env.DB.prepare("SELECT *, 'wikimedia_commons' AS provider FROM recipe_image_review_candidates WHERE recipe_id = ? AND review_status = 'pending' ORDER BY relevance_score DESC, id ASC LIMIT 1")
      .bind(recipeId).first<Record<string, unknown>>();
    if (!candidate) candidate = await env.DB.prepare("SELECT * FROM recipe_image_review_external_candidates WHERE recipe_id = ? AND review_status = 'pending' ORDER BY relevance_score DESC, id ASC LIMIT 1")
      .bind(recipeId).first<Record<string, unknown>>();
    if (!candidate) candidate = await env.DB.prepare("SELECT * FROM recipe_image_review_multisource_candidates WHERE recipe_id = ? AND review_status = 'pending' ORDER BY relevance_score DESC, id ASC LIMIT 1")
      .bind(recipeId).first<Record<string, unknown>>();
    if (job.status !== "paused" && job.status !== "accepted") {
      const providerSearchDone = await env.DB.prepare("SELECT id FROM recipe_image_review_events WHERE recipe_id = ? AND action = 'candidate_discovered' AND details_json LIKE '%provider_search_complete%' LIMIT 1")
        .bind(recipeId).first<{ id: number }>();
      if (!providerSearchDone) {
        const providerResults: Record<string, unknown> = {};
        const runProvider = async (name: string, task: () => Promise<unknown>) => {
          try { providerResults[name] = { status: "ok", result: await task() }; }
          catch (error) {
            const message = error instanceof Error ? error.message.slice(0, 240) : "Provider request failed.";
            providerResults[name] = { status: "unavailable", error: message };
            await addImageReviewEvent(env, recipeId, "error", null, { provider: name, message, isolated: true });
          }
        };
        await runProvider("wikimedia_commons", async () => {
          if (job!.status !== "exhausted") await discoverCommonsCandidates(recipeId, env);
          return "completed";
        });
        await runProvider("openverse", () => discoverOpenverseCandidates(recipeId, env));
        // LOC currently returns 403 from the Worker edge. Keep it isolated and
        // record the failure rather than blocking the other providers.
        await runProvider("library_of_congress", () => discoverLocCandidates(recipeId, env));
        await runProvider("pixabay", () => env.PIXABAY_API_KEY ? discoverPixabayCandidates(recipeId, env) : Promise.resolve("not configured"));
        await runProvider("pexels", () => env.PEXELS_API_KEY ? discoverPexelsCandidates(recipeId, env) : Promise.resolve("not configured"));
        await runProvider("flickr", () => env.FLICKR_API_KEY ? discoverFlickrCandidates(recipeId, env) : Promise.resolve("not configured"));
        const pendingAfterSearch = await env.DB.prepare(
          "SELECT (SELECT COUNT(*) FROM recipe_image_review_candidates WHERE recipe_id = ? AND review_status = 'pending') + (SELECT COUNT(*) FROM recipe_image_review_external_candidates WHERE recipe_id = ? AND review_status = 'pending') + (SELECT COUNT(*) FROM recipe_image_review_multisource_candidates WHERE recipe_id = ? AND review_status = 'pending') AS total"
        ).bind(recipeId, recipeId, recipeId).first<{ total: number }>();
        await env.DB.prepare("UPDATE recipe_image_review_jobs SET status = ?, last_error = NULL, updated_at = CURRENT_TIMESTAMP WHERE recipe_id = ? AND status <> 'paused'")
          .bind((pendingAfterSearch?.total ?? 0) > 0 ? "reviewing" : "exhausted", recipeId).first();
        await addImageReviewEvent(env, recipeId, "candidate_discovered", null, { provider_search_complete: true, provider_results: providerResults });
      }
      job = await env.DB.prepare("SELECT status, last_error FROM recipe_image_review_jobs WHERE recipe_id = ?")
        .bind(recipeId).first<{ status: string; last_error: string | null }>();
      candidate = await env.DB.prepare("SELECT *, 'wikimedia_commons' AS provider FROM recipe_image_review_candidates WHERE recipe_id = ? AND review_status = 'pending' ORDER BY id ASC LIMIT 1")
        .bind(recipeId).first<Record<string, unknown>>();
      if (!candidate) candidate = await env.DB.prepare("SELECT * FROM recipe_image_review_external_candidates WHERE recipe_id = ? AND review_status = 'pending' ORDER BY id ASC LIMIT 1")
        .bind(recipeId).first<Record<string, unknown>>();
      if (!candidate) candidate = await env.DB.prepare("SELECT * FROM recipe_image_review_multisource_candidates WHERE recipe_id = ? AND review_status = 'pending' ORDER BY relevance_score DESC, id ASC LIMIT 1")
        .bind(recipeId).first<Record<string, unknown>>();
    }
    const [history, count] = await Promise.all([
      env.DB.prepare("SELECT id, candidate_id, action, details_json, created_at FROM recipe_image_review_events WHERE recipe_id = ? ORDER BY id DESC LIMIT 50")
        .bind(recipeId).all<Record<string, unknown>>(),
      env.DB.prepare("SELECT (SELECT COUNT(*) FROM recipe_image_review_candidates WHERE recipe_id = ?) + (SELECT COUNT(*) FROM recipe_image_review_external_candidates WHERE recipe_id = ?) + (SELECT COUNT(*) FROM recipe_image_review_multisource_candidates WHERE recipe_id = ?) AS total, (SELECT COUNT(*) FROM recipe_image_review_candidates WHERE recipe_id = ? AND review_status = 'rejected') + (SELECT COUNT(*) FROM recipe_image_review_external_candidates WHERE recipe_id = ? AND review_status = 'rejected') + (SELECT COUNT(*) FROM recipe_image_review_multisource_candidates WHERE recipe_id = ? AND review_status = 'rejected') AS rejected")
        .bind(recipeId, recipeId, recipeId, recipeId, recipeId, recipeId).first<{ total: number; rejected: number | null }>(),
    ]);
    return adminJsonResponse({ job, candidate, history: history.results, candidate_stats: count ?? { total: 0, rejected: 0 } });
  } catch (error) {
    const message = error instanceof Error ? error.message.slice(0, 300) : "Candidate discovery failed.";
    await env.DB.prepare("UPDATE recipe_image_review_jobs SET status = 'error', last_error = ?, updated_at = CURRENT_TIMESTAMP WHERE recipe_id = ?")
      .bind(message, recipeId).first();
    await addImageReviewEvent(env, recipeId, "error", null, { message });
    return adminJsonResponse({ error: message }, 502);
  }
}

async function handleImageCandidateDecision(recipeId: string, candidateId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId) || !/^\d{1,12}$/.test(candidateId)) return adminJsonResponse({ error: "Invalid candidate reference." }, 400);
  let body: Record<string, unknown>;
  try { body = await request.json() as Record<string, unknown>; } catch { return adminJsonResponse({ error: "Invalid JSON body." }, 400); }
  const decision = body.decision;
  if (decision !== "accept" && decision !== "reject") return adminJsonResponse({ error: "Decision must be accept or reject." }, 400);
  const status = decision === "accept" ? "accepted" : "rejected";
  const provider = String(body.provider ?? "wikimedia_commons");
  if (!["wikimedia_commons", "openverse", "library_of_congress", "pinterest", "pixabay", "pexels", "flickr"].includes(provider)) return adminJsonResponse({ error: "Unsupported provider." }, 400);
  let candidate: { id: number } | null = null;
  if (provider === "wikimedia_commons") {
    candidate = await env.DB.prepare("UPDATE recipe_image_review_candidates SET review_status = ?, decided_at = CURRENT_TIMESTAMP WHERE id = ? AND recipe_id = ? AND review_status = 'pending' RETURNING id")
      .bind(status, Number(candidateId), recipeId).first<{ id: number }>();
  } else if (["pixabay", "pexels", "flickr"].includes(provider)) {
    candidate = await env.DB.prepare("UPDATE recipe_image_review_multisource_candidates SET review_status = ?, decided_at = CURRENT_TIMESTAMP WHERE id = ? AND recipe_id = ? AND provider = ? AND review_status = 'pending' AND (? = 'reject' OR (license_name IS NOT NULL AND license_url IS NOT NULL AND download_allowed = 1)) RETURNING id")
      .bind(status, Number(candidateId), recipeId, provider, decision).first<{ id: number }>();
  } else {
    if (provider === "pinterest" && decision === "accept") return adminJsonResponse({ error: "Pinterest is reference-only. Find the original source and verify its license before acceptance." }, 409);
    candidate = await env.DB.prepare("UPDATE recipe_image_review_external_candidates SET review_status = ?, decided_at = CURRENT_TIMESTAMP WHERE id = ? AND recipe_id = ? AND provider = ? AND review_status = 'pending' AND (? = 'reject' OR (license_name IS NOT NULL AND license_url IS NOT NULL)) RETURNING id")
      .bind(status, Number(candidateId), recipeId, provider, decision).first<{ id: number }>();
  }
  if (!candidate) return adminJsonResponse({ error: "Candidate is no longer pending or does not have sufficient rights metadata for acceptance." }, 409);
  await addImageReviewEvent(env, recipeId, status, provider === "wikimedia_commons" ? candidate.id : null, { decision, provider, external_candidate_id: provider === "wikimedia_commons" ? null : candidate.id });
  if (decision === "accept") {
    await env.DB.prepare("UPDATE recipe_image_review_jobs SET status = 'accepted', updated_at = CURRENT_TIMESTAMP WHERE recipe_id = ?")
      .bind(recipeId).first();
  } else {
    await env.DB.prepare("UPDATE recipe_image_review_jobs SET status = 'reviewing', updated_at = CURRENT_TIMESTAMP WHERE recipe_id = ? AND status <> 'paused'")
      .bind(recipeId).first();
  }
  return adminJsonResponse({ saved: true, decision, candidate_id: candidate.id, image_linked: false });
}


async function handleOpenverseGallery(recipeId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  const job = await env.DB.prepare("SELECT recipe_id FROM recipe_image_review_jobs WHERE recipe_id = ?")
    .bind(recipeId).first<{ recipe_id: string }>();
  if (!job) return adminJsonResponse({ error: "Start a review job for this recipe first." }, 404);

  const url = new URL(request.url);
  const rawPage = Number(url.searchParams.get("page") ?? "1");
  const page = Number.isInteger(rawPage) ? Math.max(1, Math.min(100, rawPage)) : 1;
  try {
    const schema = await env.DB.prepare("PRAGMA table_info(recipe_image_review_external_candidates)").all<{ name: string }>();
    const columns = new Set(schema.results.map((column) => column.name));
    if (!columns.has("relevance_score") || !columns.has("match_reasons")) {
      return adminJsonResponse({ error: "Local image-review migrations are incomplete. Run npx wrangler d1 migrations apply ntaybo-db --local from apps/web, then restart the local Worker." }, 503);
    }
    const profile = await getRecipeImageSearchProfile(recipeId, env);
    const terms = recipeImageSearchTerms(profile, recipeId);
    const query = terms[2] || terms[0] || profile.titleFr || profile.titleAr;
    if (!query) return adminJsonResponse({ error: "No search terms are available for this recipe." }, 422);
    const api = new URL("https://api.openverse.org/v1/images/");
    api.searchParams.set("q", query);
    api.searchParams.set("page", String(page));
    api.searchParams.set("page_size", "12");
    api.searchParams.set("license", "cc0,by,by-sa,pdm");
    let response: Response | null = null;
    let lastFetchError: unknown = null;
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        response = await fetch(api.toString(), {
          headers: { "Accept": "application/json", "User-Agent": "NtayboRecipeImageReview/0.4 (https://github.com/chedi9/ntaybo)" },
          signal: AbortSignal.timeout(10000)
        });
        if (response.ok) break;
        if (![429, 500, 502, 503, 504].includes(response.status) || attempt === 1) {
          throw new Error("Openverse returned HTTP " + response.status + ".");
        }
        lastFetchError = new Error("Openverse returned HTTP " + response.status + ".");
      } catch (error) {
        lastFetchError = error;
        if (attempt === 1 || (error instanceof Error && /^Openverse returned HTTP (?!429|500|502|503|504)/.test(error.message))) throw error;
      }
      await new Promise(resolve => setTimeout(resolve, 350));
    }
    if (!response?.ok) throw lastFetchError instanceof Error ? lastFetchError : new Error("Openverse did not respond.");
    let data: { result_count?: number; page_count?: number; results?: Array<Record<string, unknown>> };
    try {
      data = await response.json() as typeof data;
    } catch {
      throw new Error("Openverse returned invalid JSON.");
    }
    const items: Array<Record<string, unknown>> = [];
    for (const item of data.results ?? []) {
      const key = String(item.id ?? "");
      const sourcePage = safeExternalHttpsUrl(item.foreign_landing_url);
      const thumbnail = safeExternalHttpsUrl(item.thumbnail);
      const original = safeExternalHttpsUrl(item.url);
      const license = String(item.license ?? "").toLowerCase();
      const version = String(item.license_version ?? "");
      if (!key || !sourcePage || !thumbnail || !original || !["cc0", "by", "by-sa", "pdm"].includes(license)) continue;
      if (!["cc0", "pdm"].includes(license) && !/^[1-4](\.0)?$/.test(version)) continue;
      const licenseUrl = safeExternalHttpsUrl(item.license_url);
      if (!licenseUrl) continue;
      const licenseName = license === "pdm" ? "Public Domain Mark" : license.toUpperCase() + (version ? " " + version : "");
      const title = String(item.title ?? "Openverse image").slice(0, 500);
      const description = title;
      const tags = Array.isArray(item.tags) ? item.tags.map((tag: unknown) =>
        typeof tag === "string" ? tag : String((tag as Record<string, unknown>)?.name ?? "")
      ).join(" ") : "";
      const relevance = scoreRecipeImageCandidate(profile, title, description + " " + tags, recipeId);
      const inserted = await env.DB.prepare("INSERT OR IGNORE INTO recipe_image_review_external_candidates (recipe_id, provider, provider_file_key, file_title, file_page_url, original_url, thumbnail_url, description, artist, credit, license_name, license_url, mime_type, width, height, relevance_score, match_reasons, download_allowed) VALUES (?, 'openverse', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0) RETURNING id")
        .bind(recipeId, key, title, sourcePage, original, thumbnail, description,
          String(item.creator ?? "").slice(0, 500), String(item.attribution ?? "").slice(0, 1000),
          licenseName, licenseUrl, typeof item.filetype === "string" ? item.filetype : null,
          Number.isFinite(Number(item.width)) ? Number(item.width) : null,
          Number.isFinite(Number(item.height)) ? Number(item.height) : null,
          relevance.score, JSON.stringify(relevance.reasons))
        .first<{ id: number }>();
      const existing = inserted ?? await env.DB.prepare("SELECT id FROM recipe_image_review_external_candidates WHERE recipe_id = ? AND provider = 'openverse' AND provider_file_key = ?")
        .bind(recipeId, key).first<{ id: number }>();
      if (!existing) continue;
      const candidate = await env.DB.prepare("SELECT id, provider, file_title, file_page_url, original_url, thumbnail_url, artist, credit, license_name, license_url, relevance_score, match_reasons, review_status FROM recipe_image_review_external_candidates WHERE id = ? AND recipe_id = ?")
        .bind(existing.id, recipeId).first<Record<string, unknown>>();
      if (candidate) items.push(candidate);
    }
    await addImageReviewEvent(env, recipeId, "candidate_discovered", null, {
      provider: "openverse", operation: "gallery_loaded", query, page, returned: items.length,
      note: "Openverse discovery only; image reuse still requires per-image rights and visual review."
    });
    return adminJsonResponse({ provider: "openverse", query, page, page_count: data.page_count ?? null, result_count: data.result_count ?? null, items });
  } catch (error) {
    const message = error instanceof Error ? error.message.slice(0, 240) : "Openverse gallery failed.";
    const upstream = /Openverse|fetch|timed out|timeout|JSON/i.test(message);
    return adminJsonResponse({ error: message, stage: upstream ? "provider" : "storage" }, upstream ? 502 : 500);
  }
}

async function handleMultiSourceImageGallery(recipeId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  const job = await env.DB.prepare("SELECT recipe_id FROM recipe_image_review_jobs WHERE recipe_id = ?").bind(recipeId).first<{ recipe_id: string }>();
  if (!job) return adminJsonResponse({ error: "Start a review job for this recipe first." }, 404);
  const url = new URL(request.url);
  const rawOffset = Number(url.searchParams.get("offset") ?? "0");
  const rawLimit = Number(url.searchParams.get("limit") ?? "18");
  const offset = Number.isFinite(rawOffset) ? Math.max(0, Math.min(500, Math.trunc(rawOffset))) : 0;
  const limit = Number.isFinite(rawLimit) ? Math.max(1, Math.min(36, Math.trunc(rawLimit))) : 18;
  const provider = url.searchParams.get("provider") ?? "all";
  const valid = ["all", "wikimedia_commons", "openverse", "library_of_congress", "pixabay", "pexels", "flickr"];
  if (!valid.includes(provider)) return adminJsonResponse({ error: "Unsupported provider filter." }, 400);
  try {
    const [commons, external, multi] = await Promise.all([
      provider === "all" || provider === "wikimedia_commons"
        ? env.DB.prepare("SELECT *, 'wikimedia_commons' AS provider FROM recipe_image_review_candidates WHERE recipe_id = ? AND review_status = 'pending' ORDER BY relevance_score DESC, id ASC LIMIT 100").bind(recipeId).all<Record<string, unknown>>()
        : Promise.resolve({ results: [] as Record<string, unknown>[] }),
      env.DB.prepare("SELECT * FROM recipe_image_review_external_candidates WHERE recipe_id = ? AND review_status = 'pending' AND (? = 'all' OR provider = ?) ORDER BY relevance_score DESC, id ASC LIMIT 100")
        .bind(recipeId, provider, provider).all<Record<string, unknown>>(),
      env.DB.prepare("SELECT * FROM recipe_image_review_multisource_candidates WHERE recipe_id = ? AND review_status = 'pending' AND (? = 'all' OR provider = ?) ORDER BY relevance_score DESC, id ASC LIMIT 100")
        .bind(recipeId, provider, provider).all<Record<string, unknown>>(),
    ]);
    const items = [...commons.results, ...external.results, ...multi.results]
      .sort((a, b) => Number(b.relevance_score ?? 0) - Number(a.relevance_score ?? 0) || Number(a.id ?? 0) - Number(b.id ?? 0));
    return adminJsonResponse({ provider, offset, limit, total: items.length, items: items.slice(offset, offset + limit) });
  } catch {
    return adminJsonResponse({ error: "Unable to load the multi-source image gallery. Apply migration 0015 locally first." }, 503);
  }
}

async function handlePinterestLiveSearch(recipeId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  try {
    const profile = await getRecipeImageSearchProfile(recipeId, env);
    const terms = recipeImageSearchTerms(profile, recipeId);
    const ingredientQuery = profile.ingredients.slice(0, 4).map(x => x.fr || x.ar).filter(Boolean).join(" ");
    const query = [terms[3] || terms[2] || terms[0] || profile.titleFr, ingredientQuery, "Tunisian recipe food photography"]
      .filter(Boolean).join(" ").slice(0, 240);
    if (!query.trim()) return adminJsonResponse({ error: "No searchable recipe title is available." }, 404);
    const searchUrl = "https://www.pinterest.com/search/pins/?q=" + encodeURIComponent(query);
    return adminJsonResponse({ provider: "pinterest", query, search_url: searchUrl });
  } catch {
    return adminJsonResponse({ error: "Recipe not found or Pinterest search could not be prepared." }, 404);
  }
}


async function handleOpenverseLiveCandidates(recipeId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);

  const url = new URL(request.url);
  const rawPage = Number(url.searchParams.get("page") ?? "1");
  const page = Number.isInteger(rawPage) ? Math.max(1, Math.min(100, rawPage)) : 1;

  try {
    const profile = await getRecipeImageSearchProfile(recipeId, env);
    const terms = recipeImageSearchTerms(profile, recipeId);
    // Start with the curated dish alias. Ingredient-heavy phrases can suppress
    // valid matches, so also search the simple title and ingredient-rich variant.
    const searchQueries = [...new Set([
      terms[2],
      terms[4],
      terms[0],
      terms[3],
      profile.titleAr
    ].filter((term): term is string => typeof term === "string" && term.trim().length >= 3))]
      .map(term => term.trim().slice(0, 160)).slice(0, 5);
    if (!searchQueries.length) return adminJsonResponse({ error: "This recipe has no searchable title." }, 422);

    const settledResponses = await Promise.allSettled(searchQueries.map(async (query) => {
      const endpoint = new URL("https://api.openverse.org/v1/images/");
      endpoint.searchParams.set("q", query);
      endpoint.searchParams.set("page", String(page));
      endpoint.searchParams.set("page_size", "20");
      endpoint.searchParams.set("license", "cc0,by,by-sa,pdm");
      const response = await fetch(endpoint.toString(), {
        headers: {
          "Accept": "application/json",
          "User-Agent": "NtayboRecipeImageReview/1.2 (https://github.com/chedi9/ntaybo)"
        },
        signal: AbortSignal.timeout(10000)
      });
      if (response.status === 429) throw new Error("Openverse rate limit reached. Try again shortly.");
      if (!response.ok) throw new Error("Openverse returned HTTP " + response.status + ".");
      const data = await response.json() as {
        result_count?: number;
        page_count?: number;
        results?: Array<Record<string, unknown>>;
      };
      return { query, data };
    }));

    const responses = settledResponses.flatMap((result) => result.status === "fulfilled" ? [result.value] : []);
    const searchErrors = settledResponses.flatMap((result) => result.status === "rejected"
      ? [result.reason instanceof Error ? result.reason.message.slice(0, 160) : "Search phrase failed."]
      : []);
    if (!responses.length) throw new Error(searchErrors[0] || "Openverse did not return search results.");

    const byId = new Map<string, Record<string, unknown>>();
    let pageCount = 0;
    let totalMatches = 0;
    let rawResults = 0;
    let rejectedResults = 0;

    for (const { data } of responses) {
      pageCount = Math.max(pageCount, Number(data.page_count ?? 0));
      totalMatches += Number(data.result_count ?? 0);
      for (const item of data.results ?? []) {
        rawResults += 1;
        const id = typeof item.id === "string" ? item.id : "";
        const sourceUrl = safeExternalHttpsUrl(item.foreign_landing_url);
        // Openverse's /thumb/ proxy can return HTTP 424 for some providers
        // (notably certain Wikimedia source widths). Use the provider's direct
        // media URL for the browser preview; keep thumbnail only as metadata.
        const rawThumbnailUrl = safeExternalHttpsUrl(item.thumbnail);
        // Do not pass Openverse's own /thumb/ relay to the browser: it can
        // return 424 JSON/HTML which Chromium correctly blocks as an image.
        const thumbnailUrl = rawThumbnailUrl && !(
          new URL(rawThumbnailUrl).hostname === "api.openverse.org" &&
          /\/thumb\/?$/.test(new URL(rawThumbnailUrl).pathname)
        ) ? rawThumbnailUrl : null;
        const originalUrl = safeExternalHttpsUrl(item.url);
        // Openverse's thumbnail relay can fail with 424 for Wikimedia media.
        // Build a native Wikimedia thumbnail URL from the verified original
        // upload path; use it for gallery previews while keeping the original
        // media URL for attribution/revalidation.
        const wikimediaThumbnail = originalUrl ? buildWikimediaThumbnailUrl(originalUrl) : null;
        const previewUrl = wikimediaThumbnail || originalUrl;
        const license = String(item.license ?? "").toLowerCase();
        const version = String(item.license_version ?? "");
        const licenseUrl = safeExternalHttpsUrl(item.license_url);

        if (!id || !sourceUrl || !originalUrl || !licenseUrl ||
            !["cc0", "pdm", "by", "by-sa"].includes(license)) {
          rejectedResults += 1;
          continue;
        }
        if (!["cc0", "pdm"].includes(license) && !/^[1-4](\.0)?$/.test(version)) {
          rejectedResults += 1;
          continue;
        }

        const title = commonsText(item.title) || "Openverse image";
        const creator = commonsText(item.creator).slice(0, 300);
        const attribution = commonsText(item.attribution).slice(0, 700);
        const tags = Array.isArray(item.tags) ? item.tags.map((tag: unknown) =>
          typeof tag === "string" ? tag : commonsText((tag as Record<string, unknown>)?.name)
        ).join(" ") : "";
        if (isWrongChorbaVariant(recipeId, [title, attribution, tags].join(" "))) {
          rejectedResults += 1;
          continue;
        }
        const relevance = scoreRecipeImageCandidate(profile, title, [attribution, tags].join(" "), recipeId);
        const licenseName = license === "pdm"
          ? "Public Domain Mark"
          : license.toUpperCase() + (version ? " " + version : "");

        if (!byId.has(id)) {
          byId.set(id, {
            id,
            provider: "openverse",
            image_url: previewUrl,
            thumbnail_url: wikimediaThumbnail || thumbnailUrl,
            original_url: originalUrl,
            source_url: sourceUrl,
            title: title.slice(0, 240),
            creator,
            attribution,
            license_name: licenseName,
            license_url: licenseUrl,
            relevance_score: relevance.score
          });
        }
      }
    }

    const items = [...byId.values()]
      .sort((a, b) => Number(b.relevance_score ?? 0) - Number(a.relevance_score ?? 0))
      .slice(0, 10);

    return adminJsonResponse({
      provider: "openverse",
      query: searchQueries[0],
      queries_used: responses.map(result => result.query),
      search_errors: searchErrors,
      page,
      page_count: pageCount,
      result_count: totalMatches,
      raw_results: rawResults,
      rejected_results: rejectedResults,
      count: items.length,
      items,
      rights_note: "Only CC0, Public Domain Mark, CC BY and CC BY-SA results are shown. Verify each source page before use."
    });
  } catch (error) {
    const message = error instanceof Error ? error.message.slice(0, 240) : "Openverse search failed.";
    return adminJsonResponse({ error: message }, 502);
  }
}

async function handleWikimediaCommonsCandidates(recipeId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);

  const url = new URL(request.url);
  const rawPage = Number(url.searchParams.get("page") ?? "1");
  const page = Number.isInteger(rawPage) ? Math.max(1, Math.min(20, rawPage)) : 1;

  try {
    const profile = await getRecipeImageSearchProfile(recipeId, env);
    const terms = recipeImageSearchTerms(profile, recipeId);
    const searchQueries = [...new Set([
      terms[2],
      terms[4],
      terms[0],
      terms[3],
      profile.titleAr
    ].filter((term): term is string => typeof term === "string" && term.trim().length >= 3))]
      .map(term => term.trim().slice(0, 160)).slice(0, 4);
    if (!searchQueries.length) return adminJsonResponse({ error: "This recipe has no searchable title." }, 422);

    const settledResponses = await Promise.allSettled(searchQueries.map(async (query) => {
      const endpoint = new URL("https://commons.wikimedia.org/w/api.php");
      endpoint.searchParams.set("action", "query");
      endpoint.searchParams.set("generator", "search");
      endpoint.searchParams.set("gsrsearch", query);
      endpoint.searchParams.set("gsrnamespace", "6");
      endpoint.searchParams.set("gsrlimit", "20");
      endpoint.searchParams.set("gsroffset", String((page - 1) * 20));
      endpoint.searchParams.set("prop", "imageinfo");
      endpoint.searchParams.set("iiprop", "url|mime|size|extmetadata");
      endpoint.searchParams.set("iiurlwidth", "600");
      endpoint.searchParams.set("iiextmetadatafilter", "LicenseShortName|LicenseUrl|Artist|Credit|ImageDescription");
      endpoint.searchParams.set("iiextmetadatalanguage", "en");
      endpoint.searchParams.set("format", "json");
      endpoint.searchParams.set("formatversion", "2");

      const response = await fetch(endpoint.toString(), {
        headers: {
          "Accept": "application/json",
          "User-Agent": "NtayboRecipeImageGallery/1.0 (https://github.com/chedi9/ntaybo)"
        },
        signal: AbortSignal.timeout(12000)
      });
      if (response.status === 429) throw new Error("Wikimedia Commons rate limit reached. Try again shortly.");
      if (!response.ok) throw new Error("Wikimedia Commons returned HTTP " + response.status + ".");
      const data = await response.json() as {
        query?: { pages?: Array<{ title?: string; imageinfo?: CommonsImageInfo[] }> };
      };
      return { query, pages: data.query?.pages ?? [] };
    }));

    const responses = settledResponses.flatMap(result => result.status === "fulfilled" ? [result.value] : []);
    const searchErrors = settledResponses.flatMap(result => result.status === "rejected"
      ? [result.reason instanceof Error ? result.reason.message.slice(0, 160) : "Commons search phrase failed."]
      : []);
    if (!responses.length) throw new Error(searchErrors[0] || "Wikimedia Commons did not return search results.");

    const byTitle = new Map<string, { item: Record<string, unknown>; rank: number }>();
    let rawResults = 0;
    let rejectedResults = 0;
    let hasMore = false;

    for (const response of responses) {
      if (response.pages.length >= 20) hasMore = true;
      for (const pageItem of response.pages) {
        rawResults += 1;
        const fileTitle = typeof pageItem.title === "string" ? pageItem.title.trim() : "";
        const info = pageItem.imageinfo?.[0];
        const imageUrl = info?.url;
        const sourceUrl = info?.descriptionurl;
        const thumbnailUrl = info?.thumburl;
        if (!fileTitle.startsWith("File:") || !info || !safeCommonsImageUrl(imageUrl) ||
            !safeCommonsImageUrl(thumbnailUrl) || !sourceUrl ||
            !sourceUrl.startsWith("https://commons.wikimedia.org/wiki/File:") ||
            !["image/jpeg", "image/png", "image/webp"].includes(info.mime ?? "") ||
            (info.size ?? 0) > 20 * 1024 * 1024 || (info.width ?? 0) < 320 || (info.height ?? 0) < 240) {
          rejectedResults += 1;
          continue;
        }

        const metadata = info.extmetadata ?? {};
        const licenseName = commonsText(metadata.LicenseShortName?.value);
        const licenseUrlRaw = commonsText(metadata.LicenseUrl?.value);
        let licenseHost = "";
        try { const parsedLicenseUrl = new URL(licenseUrlRaw); if (parsedLicenseUrl.protocol === "https:") licenseHost = parsedLicenseUrl.hostname.toLowerCase(); } catch { /* no reusable licence URL */ }
        const licenseUrl = ["creativecommons.org", "www.creativecommons.org", "commons.wikimedia.org"].includes(licenseHost)
          ? licenseUrlRaw : "";
        if (!allowedCommonsLicense(licenseName) || !licenseUrl) {
          rejectedResults += 1;
          continue;
        }

        const description = commonsText(metadata.ImageDescription?.value);
        const creator = commonsText(metadata.Artist?.value).slice(0, 400);
        const credit = commonsText(metadata.Credit?.value).slice(0, 500);
        const matchText = [fileTitle, description, creator, credit].join(" ");
        if (isWrongChorbaVariant(recipeId, matchText)) {
          rejectedResults += 1;
          continue;
        }

        const previewUrl = buildWikimediaThumbnailUrl(imageUrl!) || thumbnailUrl;
        if (!previewUrl) {
          rejectedResults += 1;
          continue;
        }
        const relevance = scoreRecipeImageCandidate(profile, fileTitle, [description, creator, credit].join(" "), recipeId);
        const item = {
          id: fileTitle,
          provider: "wikimedia_commons",
          file_title: fileTitle,
          image_url: previewUrl,
          thumbnail_url: thumbnailUrl,
          original_url: imageUrl,
          source_url: sourceUrl,
          title: fileTitle.replace(/^File:/i, "").replace(/_/g, " ").slice(0, 240),
          description,
          creator,
          credit,
          license_name: licenseName,
          license_url: licenseUrl,
          width: info.width ?? null,
          height: info.height ?? null,
          relevance_score: relevance.score
        };
        const key = fileTitle.toLocaleLowerCase();
        const rank = relevance.score * 1000000 + Math.min(999999, (info.width ?? 0) * (info.height ?? 0));
        const existing = byTitle.get(key);
        if (!existing || rank > existing.rank) byTitle.set(key, { item, rank });
      }
    }

    const items = [...byTitle.values()]
      .sort((a, b) => b.rank - a.rank)
      .slice(0, 10)
      .map(entry => entry.item);

    return adminJsonResponse({
      provider: "wikimedia_commons",
      query: searchQueries[0],
      queries_used: responses.map(result => result.query),
      search_errors: searchErrors,
      page,
      has_more: hasMore,
      result_count: rawResults,
      raw_results: rawResults,
      rejected_results: rejectedResults,
      count: items.length,
      items,
      rights_note: "Only CC0, public-domain, CC BY and CC BY-SA items with a Commons file page and machine-readable licence metadata are shown. Open the file page and verify the details before use."
    });
  } catch (error) {
    const message = error instanceof Error ? error.message.slice(0, 240) : "Wikimedia Commons search failed.";
    return adminJsonResponse({ error: message }, 502);
  }
}

async function handleSetWikimediaCommonsRecipeImage(request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);

  let body: Record<string, unknown>;
  try { body = await request.json() as Record<string, unknown>; }
  catch { return adminJsonResponse({ error: "Invalid JSON body." }, 400); }

  const recipeId = typeof body.recipe_id === "string" ? body.recipe_id.trim() : "";
  const fileTitle = typeof body.file_title === "string" ? body.file_title.trim().slice(0, 255) : "";
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  if (!/^File:.{1,240}$/i.test(fileTitle) || /[\r\n]/.test(fileTitle)) {
    return adminJsonResponse({ error: "Invalid Wikimedia Commons file title." }, 400);
  }

  try {
    const endpoint = new URL("https://commons.wikimedia.org/w/api.php");
    endpoint.searchParams.set("action", "query");
    endpoint.searchParams.set("titles", fileTitle);
    endpoint.searchParams.set("prop", "imageinfo");
    endpoint.searchParams.set("iiprop", "url|mime|size|extmetadata");
    endpoint.searchParams.set("iiurlwidth", "600");
    endpoint.searchParams.set("iiextmetadatafilter", "LicenseShortName|LicenseUrl|Artist|Credit|ImageDescription");
    endpoint.searchParams.set("iiextmetadatalanguage", "en");
    endpoint.searchParams.set("format", "json");
    endpoint.searchParams.set("formatversion", "2");

    const response = await fetch(endpoint.toString(), {
      headers: {
        "Accept": "application/json",
        "User-Agent": "NtayboRecipeImageGallery/1.0 (https://github.com/chedi9/ntaybo)"
      },
      signal: AbortSignal.timeout(12000)
    });
    if (!response.ok) return adminJsonResponse({ error: "Wikimedia Commons could not verify this file (HTTP " + response.status + ")." }, 502);

    const data = await response.json() as {
      query?: { pages?: Array<{ title?: string; missing?: boolean; imageinfo?: CommonsImageInfo[] }> };
    };
    const page = data.query?.pages?.[0];
    const info = page?.imageinfo?.[0];
    const sourceUrl = info?.descriptionurl;
    const imageUrl = info?.url;
    if (!page || page.missing || page.title?.toLocaleLowerCase() !== fileTitle.toLocaleLowerCase() ||
        !info || !safeCommonsImageUrl(imageUrl) || !sourceUrl ||
        !sourceUrl.startsWith("https://commons.wikimedia.org/wiki/File:") ||
        !["image/jpeg", "image/png", "image/webp"].includes(info.mime ?? "") ||
        (info.size ?? 0) > 20 * 1024 * 1024 || (info.width ?? 0) < 320 || (info.height ?? 0) < 240) {
      return adminJsonResponse({ error: "This file is no longer available or does not meet the image quality checks." }, 422);
    }

    const metadata = info.extmetadata ?? {};
    const licenseName = commonsText(metadata.LicenseShortName?.value);
    const licenseUrl = commonsText(metadata.LicenseUrl?.value);
    let licenseHost = "";
    try { const parsedLicenseUrl = new URL(licenseUrl); if (parsedLicenseUrl.protocol === "https:") licenseHost = parsedLicenseUrl.hostname.toLowerCase(); } catch { /* invalid licence URL */ }
    if (!allowedCommonsLicense(licenseName) ||
        !["creativecommons.org", "www.creativecommons.org", "commons.wikimedia.org"].includes(licenseHost)) {
      return adminJsonResponse({ error: "The Commons file does not have a supported reusable licence with a valid licence URL." }, 422);
    }

    const creator = commonsText(metadata.Artist?.value).slice(0, 400);
    const sourceCredit = commonsText(metadata.Credit?.value).slice(0, 500);
    const attribution = [
      licenseName,
      creator ? "Creator: " + creator : "Creator not specified on the file page",
      sourceCredit ? "Credit: " + sourceCredit : "",
      licenseUrl
    ].filter(Boolean).join(" | ").slice(0, 1800);

    const existing = await env.DB.prepare("SELECT image_reference FROM recipes WHERE id = ?")
      .bind(recipeId).first<{ image_reference: string | null }>();
    if (!existing) return adminJsonResponse({ error: "Recipe not found." }, 404);
    if (existing.image_reference && existing.image_reference.trim() && body.replace_existing !== true) {
      return adminJsonResponse({ error: "This recipe already has an image. Confirm replacement before continuing." }, 409);
    }

    const updated = await env.DB.prepare(
      "UPDATE recipes SET image_reference = ?, image_source = ?, image_license = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? RETURNING id"
    ).bind(imageUrl, sourceUrl, attribution, recipeId).first<{ id: string }>();
    if (!updated) return adminJsonResponse({ error: "The recipe image could not be updated." }, 500);

    return adminJsonResponse({
      saved: true,
      recipe_id: updated.id,
      image_reference: imageUrl,
      image_source: sourceUrl,
      image_license: attribution,
      provider: "wikimedia_commons",
      downloaded: false
    });
  } catch (error) {
    const message = error instanceof Error ? error.message.slice(0, 240) : "Wikimedia Commons image verification failed.";
    return adminJsonResponse({ error: message }, 502);
  }
}

async function handleSetOpenverseRecipeImage(request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);

  let body: Record<string, unknown>;
  try { body = await request.json() as Record<string, unknown>; }
  catch { return adminJsonResponse({ error: "Invalid JSON body." }, 400); }

  const recipeId = typeof body.recipe_id === "string" ? body.recipe_id.trim() : "";
  const imageId = typeof body.image_id === "string" ? body.image_id.trim() : "";
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(imageId)) {
    return adminJsonResponse({ error: "Invalid Openverse image reference." }, 400);
  }

  try {
    const response = await fetch("https://api.openverse.org/v1/images/" + encodeURIComponent(imageId) + "/", {
      headers: {
        "Accept": "application/json",
        "User-Agent": "NtayboRecipeImageReview/1.0 (https://github.com/chedi9/ntaybo)"
      },
      signal: AbortSignal.timeout(10000)
    });
    if (!response.ok) return adminJsonResponse({ error: "Openverse could not verify this image (HTTP " + response.status + ")." }, 502);

    const item = await response.json() as Record<string, unknown>;
    const imageUrl = safeExternalHttpsUrl(item.url);
    const sourceUrl = safeExternalHttpsUrl(item.foreign_landing_url);
    const licenseUrl = safeExternalHttpsUrl(item.license_url);
    const license = String(item.license ?? "").toLowerCase();
    const version = String(item.license_version ?? "");
    if (!imageUrl || !sourceUrl || !licenseUrl || !["cc0", "pdm", "by", "by-sa"].includes(license)) {
      return adminJsonResponse({ error: "This image does not have a supported reusable licence and a verified source page." }, 422);
    }
    if (!["cc0", "pdm"].includes(license) && !/^[1-4](\.0)?$/.test(version)) {
      return adminJsonResponse({ error: "The image's Creative Commons licence version could not be verified." }, 422);
    }

    const licenseName = license === "pdm"
      ? "Public Domain Mark"
      : license.toUpperCase() + (version ? " " + version : "");
    const creator = commonsText(item.creator).slice(0, 300);
    const attribution = commonsText(item.attribution).slice(0, 700);
    const credit = [
      licenseName,
      creator ? "Creator: " + creator : "Creator not specified",
      attribution ? "Attribution: " + attribution : "",
      licenseUrl
    ].filter(Boolean).join(" | ").slice(0, 1800);

    const existing = await env.DB.prepare("SELECT image_reference FROM recipes WHERE id = ?")
      .bind(recipeId).first<{ image_reference: string | null }>();
    if (!existing) return adminJsonResponse({ error: "Recipe not found." }, 404);
    if (existing.image_reference && existing.image_reference.trim() && body.replace_existing !== true) {
      return adminJsonResponse({ error: "This recipe already has an image. Confirm replacement before continuing." }, 409);
    }

    const updated = await env.DB.prepare(
      "UPDATE recipes SET image_reference = ?, image_source = ?, image_license = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? RETURNING id"
    ).bind(imageUrl, sourceUrl, credit, recipeId).first<{ id: string }>();
    if (!updated) return adminJsonResponse({ error: "The recipe image could not be updated." }, 500);

    return adminJsonResponse({
      saved: true,
      recipe_id: updated.id,
      image_reference: imageUrl,
      image_source: sourceUrl,
      image_license: credit,
      provider: "openverse",
      downloaded: false
    });
  } catch (error) {
    const message = error instanceof Error ? error.message.slice(0, 240) : "Openverse image verification failed.";
    return adminJsonResponse({ error: message }, 502);
  }
}

async function handlePinterestPartnerCandidates(recipeId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  if (env.PINTEREST_PARTNER_SEARCH_ENABLED !== "true") {
    return adminJsonResponse({
      provider: "pinterest",
      configured: false,
      count: 0,
      items: [],
      bookmark: null,
      warning: "Pinterest Partner Search is disabled until Pinterest approves the app and grants access."
    });
  }
  if (!env.PINTEREST_ACCESS_TOKEN) {
    return adminJsonResponse({ error: "Pinterest API token is not configured. Add PINTEREST_ACCESS_TOKEN to apps/web/.dev.vars, then restart Wrangler." }, 503);
  }

  const requestUrl = new URL(request.url);
  const allowedCountries = ["AU", "CA", "GB", "IE", "NZ", "US"];
  const countryCode = (requestUrl.searchParams.get("country_code") || "US").toUpperCase();
  if (!allowedCountries.includes(countryCode)) {
    return adminJsonResponse({ error: "Pinterest Partner Search does not support that country. Choose AU, CA, GB, IE, NZ or US; Tunisia is not currently supported by this endpoint." }, 400);
  }
  const bookmark = requestUrl.searchParams.get("bookmark") || "";
  if (bookmark.length > 4000) return adminJsonResponse({ error: "Invalid Pinterest pagination cursor." }, 400);

  let query = "";
  try {
    const profile = await getRecipeImageSearchProfile(recipeId, env);
    const terms = recipeImageSearchTerms(profile, recipeId);
    query = (terms[3] || terms[2] || terms[0] || profile.titleFr || profile.titleAr || "").trim().slice(0, 240);
  } catch {
    return adminJsonResponse({ error: "Recipe not found or its search terms could not be prepared." }, 404);
  }
  if (!query) return adminJsonResponse({ error: "This recipe has no searchable title." }, 400);

  const endpoint = new URL("https://api.pinterest.com/v5/search/partner/pins");
  endpoint.searchParams.set("term", query);
  endpoint.searchParams.set("country_code", countryCode);
  endpoint.searchParams.set("limit", "10");
  if (bookmark) endpoint.searchParams.set("bookmark", bookmark);

  try {
    const response = await fetch(endpoint.toString(), {
      headers: {
        "Authorization": "Bearer " + env.PINTEREST_ACCESS_TOKEN,
        "Accept": "application/json"
      }
    });
    if (response.status === 401) {
      return adminJsonResponse({ error: "Pinterest rejected this access token. It may be expired, revoked, malformed, or issued for another app. Verify it in Pinterest Developer Tools." }, 502);
    }
    if (response.status === 403) {
      return adminJsonResponse({ error: "Pinterest denied Search Partner Pins access. The app must be approved for this beta endpoint and the token must include boards:read and pins:read." }, 403);
    }
    if (response.status === 429) return adminJsonResponse({ error: "Pinterest rate limit reached. Wait briefly, then try again." }, 429);
    if (!response.ok) return adminJsonResponse({ error: "Pinterest Partner Search returned HTTP " + response.status + "." }, 502);

    const data = await response.json() as {
      bookmark?: string | null;
      items?: Array<{
        id?: string;
        title?: string;
        description?: string;
        alt_text?: string;
        link?: string;
        media?: {
          media_type?: string;
          images?: Record<string, { url?: string; width?: number; height?: number }>;
        };
      }>;
    };

    const items = (data.items ?? []).flatMap((pin) => {
      const id = typeof pin.id === "string" ? pin.id : "";
      if (!id || !/^\d{5,30}$/.test(id) || pin.media?.media_type !== "image") return [];
      const images = Object.values(pin.media.images ?? {})
        .filter((item) => typeof item.url === "string" && Number.isFinite(item.width ?? 0))
        .sort((a, b) => Number(b.width ?? 0) - Number(a.width ?? 0));
      const imageUrl = images.find((item) => {
        try {
          const parsed = new URL(item.url!);
          return parsed.protocol === "https:" && parsed.hostname === "i.pinimg.com";
        } catch { return false; }
      })?.url;
      if (!imageUrl) return [];
      return [{
        id,
        pin_url: "https://www.pinterest.com/pin/" + id + "/",
        image_url: imageUrl,
        title: (pin.title || pin.alt_text || "Pinterest Pin").slice(0, 240),
        description: (pin.description || "").slice(0, 500),
        source_link: "https://www.pinterest.com/pin/" + id + "/",
        outbound_link: typeof pin.link === "string" && /^https:\/\//i.test(pin.link) ? pin.link : null
      }];
    });

    return adminJsonResponse({
      provider: "pinterest",
      query,
      country_code: countryCode,
      count: items.length,
      items,
      bookmark: typeof data.bookmark === "string" && data.bookmark.length <= 4000 ? data.bookmark : null,
      rights_note: "Preview and official Pin embed only. A Pin is not a license to download or republish its image."
    });
  } catch {
    return adminJsonResponse({ error: "Could not contact Pinterest Partner Search. Check the local connection and try again." }, 502);
  }
}

async function handleSetPinterestRecipeImage(request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);
  let body: Record<string, unknown>;
  try { body = await request.json() as Record<string, unknown>; } catch { return adminJsonResponse({ error: "Invalid JSON body." }, 400); }

  const recipeId = typeof body.recipe_id === "string" ? body.recipe_id.trim() : "";
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);

  const pinUrl = typeof body.pin_url === "string" ? body.pin_url.trim() : "";
  let parsed: URL;
  try { parsed = new URL(pinUrl); } catch { return adminJsonResponse({ error: "Enter a valid Pinterest Pin URL." }, 400); }
  if (parsed.protocol !== "https:" || !["pinterest.com", "www.pinterest.com"].includes(parsed.hostname.toLowerCase())) {
    return adminJsonResponse({ error: "Only HTTPS Pinterest Pin URLs are accepted." }, 400);
  }
  const pinMatch = parsed.pathname.match(/^\/pin\/([0-9]+)\/?$/);
  if (!pinMatch) return adminJsonResponse({ error: "The URL must point to a public Pinterest Pin (/pin/{id}/)." }, 400);
  const normalizedPinUrl = "https://www.pinterest.com/pin/" + pinMatch[1] + "/";

  const existing = await env.DB.prepare("SELECT image_reference FROM recipes WHERE id = ?")
    .bind(recipeId).first<{ image_reference: string | null }>();
  if (!existing) return adminJsonResponse({ error: "Recipe not found." }, 404);
  if (existing.image_reference && existing.image_reference.trim() && body.replace_existing !== true) {
    return adminJsonResponse({ error: "This recipe already has an image. Confirm replacement before continuing." }, 409);
  }

  const imageSource = normalizedPinUrl;
  const imageLicense = "Official Pinterest Pin embed only; original creator rights remain unchanged. No standalone reuse permission is granted.";
  const updated = await env.DB.prepare(
    "UPDATE recipes SET image_reference = ?, image_source = ?, image_license = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? RETURNING id"
  ).bind(normalizedPinUrl, imageSource, imageLicense, recipeId).first<{ id: string }>();
  if (!updated) return adminJsonResponse({ error: "The recipe image could not be updated." }, 500);
  return adminJsonResponse({
    saved: true,
    recipe_id: updated.id,
    image_reference: normalizedPinUrl,
    image_source: imageSource,
    image_license: imageLicense,
    mode: "official_pinterest_embed",
    downloaded: false
  });
}

async function handlePinterestResearch(recipeId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  const profile = await getRecipeImageSearchProfile(recipeId, env);
  const terms = recipeImageSearchTerms(profile, recipeId);
  const ingredientQuery = profile.ingredients.slice(0, 4).map(x => x.fr || x.ar).filter(Boolean).join(" ");
  const query = [terms[2] || profile.titleFr, ingredientQuery, "recipe food photography"].filter(Boolean).join(" ").slice(0, 240);
  const searchUrl = "https://www.pinterest.com/search/pins/?q=" + encodeURIComponent(query);
  await addImageReviewEvent(env, recipeId, "candidate_discovered", null, {
    provider: "pinterest", action: "research_search_opened", query, search_url: searchUrl,
    note: "Pinterest search results are visual research leads only; pin content is not a reuse license."
  });
  return adminJsonResponse({ provider: "pinterest", query, search_url: searchUrl, rights_note: "Pinterest results are research leads only. Verify the original publisher and reuse license before using any image." });
}

async function handlePinterestReference(recipeId: string, request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  let body: Record<string, unknown>;
  try { body = await request.json() as Record<string, unknown>; } catch { return adminJsonResponse({ error: "Invalid JSON body." }, 400); }
  const pinUrl = typeof body.pin_url === "string" ? body.pin_url.trim() : "";
  let parsed: URL;
  try { parsed = new URL(pinUrl); } catch { return adminJsonResponse({ error: "Enter a valid Pinterest pin URL." }, 400); }
  if (parsed.protocol !== "https:" || !["pinterest.com", "www.pinterest.com"].includes(parsed.hostname) || !/^\/pin\/[0-9]+\/?$/.test(parsed.pathname)) {
    return adminJsonResponse({ error: "Only full pinterest.com/pin/{id} URLs are accepted. Short links are not resolved." }, 400);
  }
  const job = await env.DB.prepare("SELECT recipe_id FROM recipe_image_review_jobs WHERE recipe_id = ?").bind(recipeId).first<{ recipe_id: string }>();
  if (!job) return adminJsonResponse({ error: "Start a review job for this recipe first." }, 404);
  const normalized = "https://www.pinterest.com" + parsed.pathname;
  const inserted = await env.DB.prepare("INSERT OR IGNORE INTO recipe_image_review_external_candidates (recipe_id, provider, provider_file_key, file_title, file_page_url, description, rights_statement, license_name, download_allowed) VALUES (?, 'pinterest', ?, 'Pinterest pin reference', ?, 'Reference only. Locate and verify the original publisher and license.', 'Pinterest does not establish image reuse rights.', 'Rights not verified', 0) RETURNING id")
    .bind(recipeId, normalized, normalized).first<{ id: number }>();
  if (!inserted) return adminJsonResponse({ error: "This Pinterest reference is already in the review queue." }, 409);
  await addImageReviewEvent(env, recipeId, "candidate_discovered", null, { provider: "pinterest", external_candidate_id: inserted.id, reference_only: true });
  await env.DB.prepare("UPDATE recipe_image_review_jobs SET status = 'reviewing', updated_at = CURRENT_TIMESTAMP WHERE recipe_id = ? AND status <> 'paused'").bind(recipeId).first();
  return adminJsonResponse({ saved: true, candidate_id: inserted.id, provider: "pinterest", pin_url: normalized, download_allowed: false, rights_verified: false });
}

async function handleImageReviewJobControl(recipeId: string, action: "pause" | "resume", request: Request, env: Env): Promise<Response> {
  if (!(await isValidAdminSession(request, env.ADMIN_SESSION_SECRET!))) return adminJsonResponse({ error: "Administrator authentication required." }, 401);
  if (!isSameOriginRequest(request)) return adminJsonResponse({ error: "Forbidden." }, 403);
  if (!/^[a-z0-9_-]{1,100}$/i.test(recipeId)) return adminJsonResponse({ error: "Invalid recipe ID." }, 400);
  const allowedFrom = action === "pause" ? ["queued", "searching", "reviewing", "error"] : ["paused", "error"];
  const to = action === "pause" ? "paused" : "queued";
  const sql = "UPDATE recipe_image_review_jobs SET status = ?, last_error = NULL, updated_at = CURRENT_TIMESTAMP WHERE recipe_id = ? AND status IN (" +
    allowedFrom.map(() => "?").join(",") + ") RETURNING recipe_id";
  const updated = await env.DB.prepare(sql).bind(to, recipeId, ...allowedFrom).first<{ recipe_id: string }>();
  if (!updated) return adminJsonResponse({ error: "Job cannot be changed from its current state." }, 409);
  await addImageReviewEvent(env, recipeId, action === "pause" ? "paused" : "resumed");
  return adminJsonResponse({ saved: true, recipe_id: recipeId, status: to });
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

  if (path === "/api/v1/admin/image-review/start" && request.method === "POST") return handleStartImageReview(request, env);
  if (path === "/api/v1/admin/image-review/jobs" && request.method === "GET") return handleImageReviewJobs(request, env);
  const openverseGalleryMatch = path.match(/^\/api\/v1\/admin\/image-review\/([a-z0-9_-]{1,100})\/openverse-gallery$/i);
  if (openverseGalleryMatch && request.method === "GET") return handleOpenverseGallery(openverseGalleryMatch[1], request, env);
  const galleryMatch = path.match(/^\/api\/v1\/admin\/image-review\/([a-z0-9_-]{1,100})\/gallery$/i);
  if (galleryMatch && request.method === "GET") return handleMultiSourceImageGallery(galleryMatch[1], request, env);
  const currentMatch = path.match(/^\/api\/v1\/admin\/image-review\/([a-z0-9_-]{1,100})\/current$/i);
  if (currentMatch && request.method === "GET") return handleCurrentImageCandidate(currentMatch[1], request, env);
  const decisionMatch = path.match(/^\/api\/v1\/admin\/image-review\/([a-z0-9_-]{1,100})\/candidates\/(\d{1,12})\/decision$/i);
  if (decisionMatch && request.method === "POST") return handleImageCandidateDecision(decisionMatch[1], decisionMatch[2], request, env);
  const commonsCandidatesMatch = path.match(/^\/api\/v1\/admin\/wikimedia-commons\/candidates\/([a-z0-9_-]{1,100})$/i);
  if (commonsCandidatesMatch && request.method === "GET") return handleWikimediaCommonsCandidates(commonsCandidatesMatch[1], request, env);
  if (path === "/api/v1/admin/wikimedia-commons/live-image" && request.method === "POST") return handleSetWikimediaCommonsRecipeImage(request, env);
  const openverseCandidatesMatch = path.match(/^\/api\/v1\/admin\/openverse\/candidates\/([a-z0-9_-]{1,100})$/i);
  if (openverseCandidatesMatch && request.method === "GET") return handleOpenverseLiveCandidates(openverseCandidatesMatch[1], request, env);
  if (path === "/api/v1/admin/openverse/live-image" && request.method === "POST") return handleSetOpenverseRecipeImage(request, env);
  const pixabayCandidatesMatch = path.match(/^\/api\/v1\/admin\/pixabay\/candidates\/([a-z0-9_-]{1,100})$/i);
  if (pixabayCandidatesMatch && request.method === "GET") return handlePixabayRecipeCandidates(pixabayCandidatesMatch[1], request, env);
  if (path === "/api/v1/admin/pixabay/accept" && request.method === "POST") return handleAcceptPixabayRecipeImage(request, env);
  const pinterestCandidatesMatch = path.match(/^\/api\/v1\/admin\/pinterest\/candidates\/([a-z0-9_-]{1,100})$/i);
  if (pinterestCandidatesMatch && request.method === "GET") return handlePinterestPartnerCandidates(pinterestCandidatesMatch[1], request, env);
  const pinterestLiveSearchMatch = path.match(/^\/api\/v1\/admin\/pinterest\/search\/([a-z0-9_-]{1,100})$/i);
  if (pinterestLiveSearchMatch && request.method === "GET") return handlePinterestLiveSearch(pinterestLiveSearchMatch[1], request, env);
  if (path === "/api/v1/admin/pinterest/live-image" && request.method === "POST") return handleSetPinterestRecipeImage(request, env);
  const pinterestResearchMatch = path.match(/^\/api\/v1\/admin\/image-review\/([a-z0-9_-]{1,100})\/pinterest-research$/i);
  if (pinterestResearchMatch && request.method === "POST") return handlePinterestResearch(pinterestResearchMatch[1], request, env);
  const pinterestMatch = path.match(/^\/api\/v1\/admin\/image-review\/([a-z0-9_-]{1,100})\/pinterest-reference$/i);
  if (pinterestMatch && request.method === "POST") return handlePinterestReference(pinterestMatch[1], request, env);
  const controlMatch = path.match(/^\/api\/v1\/admin\/image-review\/([a-z0-9_-]{1,100})\/(pause|resume)$/i);
  if (controlMatch && request.method === "POST") return handleImageReviewJobControl(controlMatch[1], controlMatch[2] as "pause" | "resume", request, env);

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

    if (url.pathname === "/admin" || url.pathname === "/admin/") {
      const assetUrl = new URL(request.url);
      assetUrl.pathname = "/admin-pinterest.html";
      return env.ASSETS.fetch(new Request(assetUrl.toString(), { method: "GET", headers: request.headers }));
    }
    if (url.pathname === "/admin/multisource" || url.pathname === "/admin/multisource/") {
      const assetUrl = new URL(request.url);
      assetUrl.pathname = "/admin.html";
      return env.ASSETS.fetch(new Request(assetUrl.toString(), { method: "GET", headers: request.headers }));
    }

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
