import { defineConfig } from "vite";
import type { Plugin } from "vite";
import react from "@vitejs/plugin-react";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";

function localArchivePreview(): Plugin {
  return {
    name: "ntaybo-local-archive-preview",
    apply: "serve",
    configureServer(server) {
      const previewPath = resolve(server.config.root, "../../kitchen-data-factory/data/imports/local_recipe_preview_2000.json");
      const recordsPromise = readFile(previewPath, "utf-8")
        .then((raw) => JSON.parse(raw) as Array<Record<string, unknown>>)
        .catch((error: unknown) => {
          if (error instanceof Error && "code" in error && error.code === "ENOENT") {
            return null;
          }
          throw error;
        });
      server.middlewares.use((request, response, next) => {
        const url = new URL(request.url ?? "/", "http://localhost");
        const prefix = "/__dev/archive/recipes";
        if (request.method !== "GET" || (url.pathname !== prefix && !url.pathname.startsWith(`${prefix}/`))) {
          next();
          return;
        }
        void recordsPromise.then((records) => {
          response.setHeader("Content-Type", "application/json; charset=utf-8");
          response.setHeader("Cache-Control", "no-store");
          if (records === null) {
            response.statusCode = 404;
            response.end(JSON.stringify({
              error: "Local archive preview data is not present in this checkout.",
              hint: "Generate kitchen-data-factory/data/imports/local_recipe_preview_2000.json or use the normal API routes.",
            }));
            return;
          }
          const id = decodeURIComponent(url.pathname.slice(prefix.length).replace(/^\//, ""));
          if (id) {
            const record = records.find((item) => item.id === id);
            response.statusCode = record ? 200 : 404;
            response.end(JSON.stringify(record ?? { error: "Preview recipe not found." }));
            return;
          }
          const rawLimit = Number(url.searchParams.get("limit") ?? 24);
          const rawOffset = Number(url.searchParams.get("offset") ?? 0);
          const limit = Number.isFinite(rawLimit) ? Math.max(1, Math.min(50, Math.trunc(rawLimit))) : 24;
          const offset = Number.isFinite(rawOffset) ? Math.max(0, Math.min(records.length, Math.trunc(rawOffset))) : 0;
          const query = (url.searchParams.get("q") ?? "").trim().toLocaleLowerCase();
          const lang = url.searchParams.get("lang") ?? "fr";
          const items = records
            .filter((item) => !query || String(item.original_title ?? "").toLocaleLowerCase().includes(query))
            .sort((a, b) => String(a.original_title ?? "").localeCompare(String(b.original_title ?? "")))
            .slice(offset, offset + limit)
            .map(({ id, original_title, title_fr, title_ar, source_name, source_url, source_license, original_language, mapped_ingredient_count }) =>
              ({ id, original_title, title_fr, title_ar, source_name, source_url, source_license, original_language, mapped_ingredient_count }));
          response.statusCode = 200;
          response.end(JSON.stringify({
            total: records.filter((item) => !query || String(item.original_title ?? "").toLocaleLowerCase().includes(query)).length,
            limit, offset, items, language: lang,
            preview: true,
            preview_note: lang === "ar"
              ? "معاينة محلية فقط: 59 وصفة تونسية معتمدة و1,941 وصفة تاريخية ضمن الملكية العامة. هذه ليست مجموعة الإطلاق المعاصرة المنتظرة."
              : "Prévisualisation locale : 59 recettes tunisiennes approuvées et 1 941 recettes historiques du domaine public. Ce n’est pas encore la collection contemporaine prévue.",
          }));
        }).catch((error: unknown) => {
          response.statusCode = 500;
          response.setHeader("Content-Type", "application/json; charset=utf-8");
          response.end(JSON.stringify({ error: error instanceof Error ? error.message : "Could not load local archive preview." }));
        });
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), localArchivePreview()],
  server: {
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
