#!/usr/bin/env python3
"""Harvest complete, English Wikibooks Cookbook recipes and prepare 2,000 D1 records.

This copies full recipe methods under Wikibooks' CC BY-SA 4.0 terms, retaining a
source-page link and recipe-level revision metadata. It does not invent missing steps.
"""
from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "kitchen-data-factory/data/imports/wikibooks_recipes_2000"
API = "https://en.wikibooks.org/w/api.php"
LICENSE = "CC-BY-SA-4.0"
DATASET_URL = "https://en.wikibooks.org/wiki/Cookbook:Recipes"

# Requested cuisines first; within a cuisine, favor recipes Wikibooks has updated
# recently. This is a cuisine-priority strategy, not a claim about search rankings.
PRIORITY = [
    "tunisian recipes", "korean recipes", "north african recipes", "asian recipes",
    "japanese recipes", "chinese recipes", "thai recipes", "vietnamese recipes",
    "filipino recipes", "indonesian recipes", "indian recipes", "south asian recipes",
    "southeast asian recipes", "middle eastern recipes", "mexican recipes",
    "italian recipes", "mediterranean recipes", "french recipes", "american recipes",
]
INGREDIENT_HEADINGS = {"ingredients", "ingredient list", "what you need"}
METHOD_HEADINGS = {"procedure", "directions", "method", "instructions", "preparation", "steps"}
HEAD_RE = re.compile(r"^\s*(={2,})\s*(.*?)\s*\1\s*$")
STEP_RE = re.compile(r"^\s*(?:#{1,4}\s*|\d{1,3}[.)]\s*)(\S.*)$")


def api(params: dict[str, Any]) -> dict[str, Any]:
    params = {**params, "format": "json", "formatversion": 2}
    request = urllib.request.Request(
        API + "?" + urllib.parse.urlencode(params),
        headers={"User-Agent": "Ntaybo open recipe importer/1.0 (recipe archive; contact: project owner)"},
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise
            time.sleep(2 ** attempt)
        except (TimeoutError, urllib.error.URLError):
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("MediaWiki API retries exhausted")


def category_pages() -> list[dict[str, Any]]:
    pages: list[dict[str, Any]] = []
    continuation: dict[str, Any] = {}
    while True:
        result = api({
            "action": "query", "list": "categorymembers", "cmtitle": "Category:Recipes",
            "cmtype": "page", "cmlimit": "500", **continuation,
        })
        pages.extend(result.get("query", {}).get("categorymembers", []))
        continuation = result.get("continue", {})
        if not continuation:
            break
    # Avoid non-cookbook pages and namespace/user pages, which are not recipe entries.
    return [p for p in pages if p.get("ns") == 0 and str(p.get("title", "")).startswith("Cookbook:")]


def fetch_details(pages: list[dict[str, Any]], batch_size: int) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    ids = [int(p["pageid"]) for p in pages]
    for start in range(0, len(ids), batch_size):
        result = api({
            "action": "query", "pageids": "|".join(map(str, ids[start:start + batch_size])),
            "prop": "extracts|categories|revisions", "explaintext": 1,
            "exsectionformat": "wiki", "cllimit": "max", "rvprop": "ids|timestamp",
        })
        for page in result.get("query", {}).get("pages", []):
            if page.get("missing") or not page.get("extract"):
                continue
            cats = [c["title"].removeprefix("Category:") for c in page.get("categories", [])]
            revision = (page.get("revisions") or [{}])[0]
            parsed = parse_recipe(page["extract"])
            if not parsed:
                continue
            title = page["title"]
            slug = urllib.parse.quote(title.replace(" ", "_"), safe="_():,.-")
            found.append({
                "page_id": page["pageid"], "revision_id": revision.get("revid"),
                "timestamp": revision.get("timestamp", ""), "page_title": title,
                "title": title.removeprefix("Cookbook:").strip(),
                "url": f"https://en.wikibooks.org/wiki/{slug}",
                "categories": cats, **parsed,
            })
        completed = min(start + batch_size, len(ids))
        if completed == len(ids) or completed % (batch_size * 10) == 0:
            print(f"Fetched {completed}/{len(ids)} pages; {len(found)} have complete methods.", flush=True)
        # Respect Wikimedia's public API and keep requests comfortably below its limits.
        time.sleep(0.12)
    return found


def section_ranges(text: str) -> list[tuple[int, str, list[str]]]:
    lines = text.replace("\r", "").splitlines()
    headings: list[tuple[int, int, str]] = []
    for i, line in enumerate(lines):
        match = HEAD_RE.match(line)
        if match:
            headings.append((i, len(match.group(1)), re.sub(r"\s+", " ", match.group(2)).strip().casefold()))
    sections = []
    for ix, (line_no, level, title) in enumerate(headings):
        end = headings[ix + 1][0] if ix + 1 < len(headings) else len(lines)
        sections.append((level, title, lines[line_no + 1:end]))
    return sections


def clean_line(line: str) -> str:
    value = re.sub(r"^\s*(?:[*#:;]+|\d{1,3}[.)])\s*", "", line).strip()
    value = re.sub(r"\s+", " ", value)
    return value.strip(" •\t")


def parse_recipe(text: str) -> dict[str, list[str]] | None:
    sections = section_ranges(text)
    ingredient_lines: list[str] = []
    method_lines: list[str] = []
    in_ingredients = False
    in_method = False
    for level, title, body in sections:
        if level == 2 and (title in INGREDIENT_HEADINGS or title.startswith("ingredients ")):
            in_ingredients = True
            in_method = False
            ingredient_lines.extend(body)
        elif level == 2 and (title in METHOD_HEADINGS or title.startswith("directions ")):
            in_ingredients = False
            in_method = True
            method_lines.extend(body)
        elif level == 2:
            in_ingredients = False
            in_method = False
        elif in_ingredients:
            ingredient_lines.extend(body)
        elif in_method:
            # Keep subheadings/components and their numbered steps in the method.
            method_lines.extend(body)
    ingredients = [clean_line(line) for line in ingredient_lines if clean_line(line)]
    ingredients = [line for line in ingredients if not line.startswith(("[edit", "edit source", "servings", "difficulty", "="))]

    steps: list[str] = []
    for line in method_lines:
        match = STEP_RE.match(line)
        if match:
            step = clean_line(match.group(1))
            if len(step) > 8:
                steps.append(step)
    # Some Wikibooks pages use a bulleted procedure; keep only substantive lines.
    if len(steps) < 2:
        steps = [clean_line(line) for line in method_lines
                 if re.match(r"^\s*[*#]\s*\S", line) and len(clean_line(line)) > 20]
    if len(ingredients) < 3 or len(steps) < 2:
        return None
    first_heading = next((i for i, line in enumerate(text.splitlines()) if HEAD_RE.match(line)), 0)
    context = " ".join(line.strip() for line in text.splitlines()[:first_heading] if line.strip())[:1200]
    return {"ingredients": ingredients, "steps": steps, "context": context}


def cuisine_rank(recipe: dict[str, Any]) -> tuple[int, str, str]:
    categories = " ".join(recipe["categories"]).casefold()
    culture_text = " ".join((recipe["title"], categories, recipe.get("context", ""))).casefold()
    if "tunisian" in culture_text or "tunisia" in culture_text:
        return -1, recipe["timestamp"], recipe["title"].casefold()
    for index, name in enumerate(PRIORITY):
        if name.removesuffix(" recipes") in culture_text:
            return index, recipe["timestamp"], recipe["title"].casefold()
    return len(PRIORITY), recipe["timestamp"], recipe["title"].casefold()


def selection_key(recipe: dict[str, Any]) -> tuple[int, tuple[int, ...], str]:
    priority, timestamp, title = cuisine_rank(recipe)
    return priority, tuple(-ord(char) for char in timestamp), title


def recipe_cuisine(recipe: dict[str, Any]) -> str:
    categories = " ".join(recipe["categories"]).casefold()
    context = " ".join((recipe["title"], categories, recipe.get("context", ""))).casefold()
    for token in ("tunisian", "korean", "north african", "japanese", "chinese", "thai",
                  "vietnamese", "filipino", "indonesian", "indian", "asian",
                  "middle eastern", "mexican", "italian", "mediterranean", "french", "american"):
        if token in context:
            return token.title()
    return "other"


def q(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def prepare(recipes: list[dict[str, Any]], target: int, batch_size: int) -> dict[str, Any]:
    selected = sorted(recipes, key=selection_key)[:target]
    if len(selected) != target:
        raise SystemExit(f"Found only {len(selected)} complete, English Wikibooks recipes; need {target}.")
    OUT.mkdir(parents=True, exist_ok=True)
    batch_dir = OUT / "sql_batches"
    batch_dir.mkdir(exist_ok=True)
    for old in batch_dir.glob("*.sql"):
        old.unlink()
    counts: Counter[str] = Counter()
    jsonl = OUT / "recipes.jsonl"
    with jsonl.open("w", encoding="utf-8") as data:
        for recipe in selected:
            cuisine = recipe_cuisine(recipe)
            counts[cuisine] += 1
            item = {
                "id": f"wikibooks-{recipe['page_id']}",
                "original_title": recipe["title"],
                "source_name": "Wikibooks Cookbook contributors",
                "source_url": recipe["url"],
                "source_license": LICENSE,
                "original_language": "en",
                "mapped_ingredient_count": 0,
                "ingredients": recipe["ingredients"],
                "steps": [{"step_number": i + 1, "instruction_original": step} for i, step in enumerate(recipe["steps"])],
                "metadata": {
                    "cuisine": cuisine, "source_page_title": recipe["page_title"],
                    "source_context": recipe.get("context", ""),
                    "page_id": recipe["page_id"], "revision_id": recipe["revision_id"],
                    "revision_timestamp": recipe["timestamp"], "categories": recipe["categories"],
                    "license": LICENSE, "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                    "attribution": "Wikibooks Cookbook contributors",
                    "attribution_source": DATASET_URL,
                },
            }
            data.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")

    for start in range(0, len(selected), batch_size):
        statements = ["BEGIN TRANSACTION;"]
        for recipe in selected[start:start + batch_size]:
            cuisine = recipe_cuisine(recipe)
            rid = f"wikibooks-{recipe['page_id']}"
            ingredients = json.dumps(recipe["ingredients"], ensure_ascii=False)
            steps = json.dumps([{"step_number": i + 1, "instruction_original": s} for i, s in enumerate(recipe["steps"])], ensure_ascii=False)
            metadata = json.dumps({
                "cuisine": cuisine, "source_page_title": recipe["page_title"],
                "source_context": recipe.get("context", ""),
                "page_id": recipe["page_id"], "revision_id": recipe["revision_id"],
                "revision_timestamp": recipe["timestamp"], "categories": recipe["categories"],
                "license": LICENSE, "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                "attribution": "Wikibooks Cookbook contributors", "attribution_source": DATASET_URL,
            }, ensure_ascii=False)
            values = [rid, recipe["title"], "Wikibooks Cookbook contributors", recipe["url"], LICENSE, "en", 0,
                      ingredients, steps, metadata, "pending_review", "wikibooks_full_recipe", "public"]
            sql_values = ",".join(str(v) if isinstance(v, int) else q(v) for v in values)
            statements.append("INSERT INTO archive_recipes (id,original_title,source_name,source_url,source_license,original_language,mapped_ingredient_count,ingredients_json,steps_json,metadata_json,review_status,import_status,visibility_status) VALUES (" + sql_values + ") ON CONFLICT(id) DO NOTHING;")
        statements.append("COMMIT;")
        (batch_dir / f"batch_{start // batch_size + 1:03d}.sql").write_text("\n".join(statements) + "\n", encoding="utf-8")

    manifest = {
        "target_rows": target, "prepared_rows": len(selected), "complete_method_required": True,
        "source": "English Wikibooks Cookbook", "source_index": DATASET_URL,
        "license": LICENSE, "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "attribution": "Wikibooks Cookbook contributors; each record links its exact source page and revision.",
        "steps_minimum": 2, "ingredients_minimum": 3, "cuisine_counts": dict(counts.most_common()),
        "selection": "requested cuisines first, then most recently edited complete recipes",
        "review_status": "pending_review", "import_status": "wikibooks_full_recipe",
        "share_alike": "Redistributed recipe text and adaptations remain CC BY-SA 4.0.",
        "jsonl": str(jsonl.relative_to(ROOT)), "sql_batches": str(batch_dir.relative_to(ROOT)),
        "batch_size": batch_size,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=int, default=2000)
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--fetch-batch-size", type=int, default=20)
    args = parser.parse_args()
    pages = category_pages()
    print(f"Found {len(pages)} English Cookbook pages; fetching full pages and revision metadata.", flush=True)
    recipes = fetch_details(pages, args.fetch_batch_size)
    manifest = prepare(recipes, args.target, args.batch_size)
    print(json.dumps({"prepared": manifest["prepared_rows"], "cuisine_counts": manifest["cuisine_counts"],
                      "jsonl": manifest["jsonl"], "sql_batches": manifest["sql_batches"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
