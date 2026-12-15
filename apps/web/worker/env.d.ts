export interface D1PreparedStatement {
  bind(...values: unknown[]): D1PreparedStatement;
  all<T = Record<string, unknown>>(): Promise<{ results: T[]; success: boolean }>;
  first<T = Record<string, unknown>>(): Promise<T | null>;
}

export interface D1Database {
  prepare(query: string): D1PreparedStatement;
}

export interface AssetsFetcher {
  fetch(request: Request): Promise<Response>;
}

export interface Env {
  DB: D1Database;
  ASSETS: AssetsFetcher;
  ADMIN_PASSWORD?: string;
  ADMIN_SESSION_SECRET?: string;
  PIXABAY_API_KEY?: string;
  PEXELS_API_KEY?: string;
  FLICKR_API_KEY?: string;
  PINTEREST_ACCESS_TOKEN?: string;
  PINTEREST_PARTNER_SEARCH_ENABLED?: string;
}
