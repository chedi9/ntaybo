#!/usr/bin/env python3
"""Ntaybo Multi-Source Recipe Harvester v3

Version 3: adds safe flattened ZIP extraction, Markdown archive support, and import diagnostics.\n\nA terminal UI (TUI) for collecting recipes from multiple sources and importing
those records into Ntaybo's existing JSON data files.

Sources included:
  1. TheMealDB free V1 API
  2. Open Recipe Corpus API
  3. Recipe webpages exposing Schema.org Recipe JSON-LD
  4. Local Ntaybo-compatible JSON / JSONL files
  5. Remote ZIP / JSON / JSONL / NDJSON / CSV datasets, with adapters for
     Open Recipe Archive, Open Recipe Corpus bulk export, and UniTools

Install:
    python -m pip install requests rich

Run from the Ntaybo repository root:
    python ntaybo_multisource_harvester.py

The tool writes atomically, creates timestamped backups before modifying data,
keeps source attribution, avoids cross-source duplicate titles, and can download
recipe images into the project's data/recipe_images folder.
"""
from __future__ import annotations

import hashlib
import json
import csv
import zipfile
import ast
import os
import re
import shutil
import string
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote, urlparse, unquote

try:
    import requests
except ImportError:
    print("Missing dependency: requests\nInstall with: python -m pip install requests rich")
    raise SystemExit(1)

try:
    from rich import box
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import BarColumn, DownloadColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn
    from rich.prompt import Confirm, IntPrompt, Prompt
    from rich.table import Table
    from rich.text import Text
except ImportError:
    print("Missing dependency: rich\nInstall with: python -m pip install requests rich")
    raise SystemExit(1)

APP_NAME = "NTAYBO // RECIPE DATA FACTORY"
MEALDB_BASE = "https://www.themealdb.com/api/json/v1/1"
ORC_BASE = "https://recipes.airon.app"
USER_AGENT = "NtayboRecipeHarvester/3.0 (local development importer)"
REQUEST_TIMEOUT = (10, 35)
IMAGE_MAX_BYTES = 15 * 1024 * 1024
SAVE_EVERY = 20
MAX_REMOTE_DATASET_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB per download
MAX_ZIP_EXPANDED_BYTES = 4 * 1024 * 1024 * 1024  # 4 GB per archive

console = Console(highlight=False)


def normalized_text(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.casefold()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def slugify(value: Any) -> str:
    value = normalized_text(value).replace(" ", "-").strip("-")
    return value or "recipe"


def stable_id(prefix: str, source: str, source_id: Any) -> str:
    raw = f"{source}:{source_id}".encode("utf-8", errors="ignore")
    digest = hashlib.sha1(raw).hexdigest()[:12]
    return f"{prefix}_{slugify(source)}_{digest}"


def parse_quantity_measure(raw: str) -> tuple[float | None, str | None]:
    """Parse common recipe measures without guessing when the amount is unclear."""
    text = str(raw or "").strip()
    if not text:
        return None, None
    text = text.replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4")
    text = text.replace("⅓", "1/3").replace("⅔", "2/3")
    patterns = [
        r"^(\d+)\s+(\d+)\s*/\s*(\d+)\s*(.*)$",  # 1 1/2 cups
        r"^(\d+)\s*/\s*(\d+)\s*(.*)$",          # 1/2 cup
        r"^(\d+(?:\.\d+)?)\s*(.*)$",              # 2.5 cups
    ]
    for index, pattern in enumerate(patterns):
        match = re.match(pattern, text)
        if not match:
            continue
        try:
            if index == 0:
                denominator = float(match.group(3))
                if denominator == 0:
                    return None, text
                qty = float(match.group(1)) + float(match.group(2)) / denominator
                unit = match.group(4).strip()
            elif index == 1:
                denominator = float(match.group(2))
                if denominator == 0:
                    return None, text
                qty = float(match.group(1)) / denominator
                unit = match.group(3).strip()
            else:
                qty = float(match.group(1))
                unit = match.group(2).strip()
            return qty, (unit or "unit")
        except (ValueError, ZeroDivisionError):
            return None, text
    return None, text



def parse_duration_minutes(value: Any) -> int | None:
    """Parse numeric minutes, common unit strings, or ISO-8601 durations. Zero is valid."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return int(number) if number >= 0 and number.is_integer() else None
    text = str(value).strip()
    if not text:
        return None
    iso = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?", text, re.I)
    if iso:
        days, hours, minutes, seconds = iso.groups()
        total = int(days or 0) * 1440 + int(hours or 0) * 60 + int(minutes or 0) + round(float(seconds or 0) / 60)
        return total
    composite = re.fullmatch(r"\s*(?:(\d+(?:\.\d+)?)\s*(?:days?|d)\s*)?(?:(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\s*)?(?:(\d+(?:\.\d+)?)\s*(?:minutes?|mins?|m))?\s*", text, re.I)
    if composite and any(part is not None for part in composite.groups()):
        days, hours, minutes = composite.groups()
        return int(round(float(days or 0) * 1440 + float(hours or 0) * 60 + float(minutes or 0)))
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        number = float(text)
        return int(number) if number >= 0 and number.is_integer() else None
    return None


def is_placeholder_instruction(value: Any) -> bool:
    """Identify obvious importer placeholders without rejecting short real instructions."""
    text = normalized_text(value)
    if not text:
        return True
    return bool(re.fullmatch(r"(?:step|instruction|direction|method|preparation)\s*\d*", text))


def clean_instruction_list(values: Iterable[Any]) -> list[str]:
    cleaned: list[str] = []
    for value in values:
        text = str(value or '').strip()
        text = re.sub(r"^\s*(?:step|instruction)\s*\d+\s*[:.)-]?\s*", "", text, flags=re.I) if is_placeholder_instruction(text) else text
        if text and not is_placeholder_instruction(text):
            cleaned.append(text)
    return cleaned


def split_instructions(instructions: Any) -> list[str]:
    raw = str(instructions or "").replace("\r", "\n").strip()
    if not raw:
        return []
    # Prefer source paragraph/line boundaries; sentence splitting is a fallback.
    chunks = [part.strip(" \t-•") for part in re.split(r"\n+", raw) if part.strip()]
    if len(chunks) <= 1:
        chunks = [part.strip() for part in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", raw) if part.strip()]
    return chunks or [raw]


def discover_project_root() -> Path:
    """Find the repo root even if this script is launched from a subfolder."""
    candidates: list[Path] = []
    for start in (Path.cwd(), Path(__file__).resolve().parent):
        candidates.extend([start, *start.parents])
    seen: set[Path] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        recipe_file = candidate / "kitchen-data-factory" / "data" / "recipes" / "sample_recipes.json"
        ingredient_file = candidate / "kitchen-data-factory" / "data" / "ingredients" / "tunisian_ingredients.json"
        if recipe_file.exists() or ingredient_file.exists() or (candidate / "kitchen-data-factory").exists():
            return candidate
    return Path.cwd()


@dataclass
class Paths:
    root: Path
    recipes: Path
    ingredients: Path
    images: Path
    backups: Path

    @classmethod
    def from_root(cls, root: Path) -> "Paths":
        data = root / "kitchen-data-factory" / "data"
        return cls(
            root=root,
            recipes=data / "recipes" / "sample_recipes.json",
            ingredients=data / "ingredients" / "tunisian_ingredients.json",
            images=data / "recipe_images",
            backups=data / "backups" / "recipe_imports",
        )


def read_json_list(path: Path, label: str) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        raise ValueError(f"Could not read {label}: {path}\n{exc}") from exc
    if not isinstance(value, list):
        raise ValueError(f"Expected a JSON array in {path}")
    return [item for item in value if isinstance(item, dict)]


def atomic_write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp_path.replace(path)


def make_backup(paths: Paths) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = paths.backups / stamp
    folder.mkdir(parents=True, exist_ok=True)
    copied = 0
    for source in (paths.recipes, paths.ingredients):
        if source.exists():
            shutil.copy2(source, folder / source.name)
            copied += 1
    (folder / "BACKUP_INFO.txt").write_text(
        f"Created: {datetime.now().isoformat(timespec='seconds')}\n"
        f"Project: {paths.root}\nFiles copied: {copied}\n",
        encoding="utf-8",
    )
    return folder


class HttpClient:
    def __init__(self, min_interval: float = 0.0) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
        self.min_interval = min_interval
        self.last_request = 0.0

    def get_json(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        for attempt in range(4):
            wait = self.min_interval - (time.monotonic() - self.last_request)
            if wait > 0:
                time.sleep(wait)
            try:
                response = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
                self.last_request = time.monotonic()
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After", "2")
                    try:
                        delay = min(30.0, max(1.0, float(retry_after)))
                    except ValueError:
                        delay = 3.0
                    if attempt < 3:
                        time.sleep(delay)
                        continue
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict):
                    raise ValueError("API returned an unexpected JSON structure")
                return payload
            except (requests.RequestException, ValueError) as exc:
                if attempt == 3:
                    raise RuntimeError(f"Request failed: {url}\n{exc}") from exc
                time.sleep(min(2 ** attempt, 8))
        return {}


class MealDBSource:
    key = "themealdb"
    label = "TheMealDB"

    def __init__(self) -> None:
        self.http = HttpClient(min_interval=0.25)

    def fetch(self, scope: dict[str, Any], log) -> Iterable[dict[str, Any]]:
        mode = scope.get("mode", "all")
        if mode == "search":
            query = scope.get("query", "").strip()
            if not query:
                raise ValueError("TheMealDB search mode needs a search term.")
            payload = self.http.get_json(f"{MEALDB_BASE}/search.php", {"s": query})
            for item in payload.get("meals") or []:
                yield item
        elif mode == "ingredient":
            ingredient = scope.get("ingredient", "").strip()
            if not ingredient:
                raise ValueError("TheMealDB ingredient mode needs an ingredient.")
            payload = self.http.get_json(f"{MEALDB_BASE}/filter.php", {"i": ingredient})
            meals = payload.get("meals") or []
            log(f"TheMealDB returned {len(meals)} matching meal IDs; looking up full details.")
            for stub in meals:
                meal_id = stub.get("idMeal")
                if meal_id:
                    detail = self.http.get_json(f"{MEALDB_BASE}/lookup.php", {"i": meal_id})
                    for meal in detail.get("meals") or []:
                        yield meal
        else:
            letters = list(string.ascii_lowercase) if mode == "all" else list(scope.get("letters", "ab"))
            for letter in letters:
                log(f"TheMealDB: scanning letter '{letter}'")
                payload = self.http.get_json(f"{MEALDB_BASE}/search.php", {"f": letter})
                for meal in payload.get("meals") or []:
                    yield meal


class OpenRecipeCorpusSource:
    key = "open_recipe_corpus"
    label = "Open Recipe Corpus"

    def __init__(self) -> None:
        # Public API ceiling: 10 requests per 10 seconds. One request/second is conservative.
        self.http = HttpClient(min_interval=1.05)

    def fetch(self, scope: dict[str, Any], log) -> Iterable[dict[str, Any]]:
        params: dict[str, Any] = {"lang": scope.get("language", "en"), "limit": 50}
        query = str(scope.get("query", "")).strip()
        if query:
            params["q"] = query
        max_records = int(scope.get("max_recipes", 100))
        cursor: str | None = None
        seen = 0
        while True:
            if cursor:
                params["cursor"] = cursor
            else:
                params.pop("cursor", None)
            payload = self.http.get_json(f"{ORC_BASE}/v1/recipes", params)
            results = payload.get("recipes") or payload.get("results") or payload.get("items") or []
            if isinstance(payload.get("data"), dict):
                nested = payload["data"]
                results = nested.get("recipes") or nested.get("results") or results
            if not isinstance(results, list):
                raise RuntimeError("Open Recipe Corpus returned an unrecognised recipe list format.")
            if not results:
                break
            for brief in results:
                recipe_id = brief.get("id")
                if not recipe_id:
                    continue
                detail_payload = self.http.get_json(f"{ORC_BASE}/v1/recipes/{quote(str(recipe_id), safe='')}"
                                                    , {"lang": params["lang"]})
                full = detail_payload.get("recipe") or detail_payload.get("data") or detail_payload
                if isinstance(full, dict) and full.get("id"):
                    yield full
                    seen += 1
                    if max_records > 0 and seen >= max_records:
                        return
            cursor = payload.get("next_cursor")
            if isinstance(payload.get("pagination"), dict):
                cursor = payload["pagination"].get("next_cursor", cursor)
            if not cursor:
                break
            log(f"Open Recipe Corpus: fetched {seen} full recipes; continuing next page.")


class JSONLDScriptParser(HTMLParser):
    """Extract JSON-LD script bodies without requiring BeautifulSoup."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_jsonld = False
        self.parts: list[str] = []
        self.documents: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() == "script":
            attrs_map = {str(k).lower(): str(v or "") for k, v in attrs}
            if "ld+json" in attrs_map.get("type", "").lower():
                self.in_jsonld = True
                self.parts = []

    def handle_data(self, data: str) -> None:
        if self.in_jsonld:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self.in_jsonld:
            self.documents.append("".join(self.parts))
            self.parts = []
            self.in_jsonld = False


def _is_recipe_node(node: Any) -> bool:
    if not isinstance(node, dict):
        return False
    value = node.get("@type", [])
    types = value if isinstance(value, list) else [value]
    return any(str(item).rstrip("/").split("/")[-1].casefold() == "recipe" for item in types)


def _walk_recipe_nodes(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, list):
        for item in value:
            yield from _walk_recipe_nodes(item)
    elif isinstance(value, dict):
        if _is_recipe_node(value):
            yield value
        for key in ("@graph", "mainEntity", "mainEntityOfPage", "itemListElement"):
            if key in value:
                yield from _walk_recipe_nodes(value[key])


def _jsonld_instruction_text(value: Any) -> list[str]:
    output: list[str] = []
    if isinstance(value, str):
        return split_instructions(value)
    if isinstance(value, list):
        for part in value:
            output.extend(_jsonld_instruction_text(part))
    elif isinstance(value, dict):
        text = value.get("text") or value.get("name")
        if text:
            output.extend(split_instructions(text))
        else:
            output.extend(_jsonld_instruction_text(value.get("itemListElement") or value.get("steps") or []))
    return output


def _duration_minutes(value: Any) -> int | None:
    """Convert ISO-8601 or numeric duration values; zero is a valid duration."""
    return parse_duration_minutes(value)


def _split_jsonld_ingredient(raw: str) -> tuple[str, float | None, str | None]:
    """Best-effort split of strings like '2 tsp cumin' into amount/unit/name."""
    text = str(raw or "").strip()
    if not text:
        return "", None, None
    amount_match = re.match(r"^(\d+\s+\d+\s*/\s*\d+|\d+\s*/\s*\d+|\d+(?:\.\d+)?)\s+(.+)$", text)
    if not amount_match:
        return text, None, None
    amount_text, rest = amount_match.groups()
    qty, _ = parse_quantity_measure(amount_text)
    unit_names = {
        "tsp", "teaspoon", "teaspoons", "tbsp", "tablespoon", "tablespoons", "cup", "cups",
        "g", "gram", "grams", "kg", "ml", "l", "oz", "ounce", "ounces", "lb", "lbs",
        "pound", "pounds", "clove", "cloves", "pinch", "pinches", "slice", "slices",
        "can", "cans", "package", "packages", "bunch", "bunches", "piece", "pieces",
        "large", "medium", "small", "whole", "sprig", "sprigs",
    }
    first, separator, remainder = rest.partition(" ")
    if separator and first.casefold().rstrip(".") in unit_names:
        return remainder.strip(" ,"), qty, first
    return rest.strip(" ,"), qty, "unit"


def build_jsonld_record(node: dict[str, Any], page_url: str, ingredient_state) -> dict[str, Any] | None:
    title = str(node.get("name") or "").strip()
    if not title:
        return None
    ingredients, by_id, by_name = ingredient_state
    rows: list[dict[str, Any]] = []
    raw_ingredients = node.get("recipeIngredient") or []
    if isinstance(raw_ingredients, str):
        raw_ingredients = [raw_ingredients]
    for raw in raw_ingredients:
        name, qty, unit = _split_jsonld_ingredient(str(raw))
        if not name:
            continue
        ing_id = ensure_ingredient(name, ingredients, by_id, by_name, "Recipe website JSON-LD")
        if not ing_id:
            continue
        rows.append({"ingredient_id": ing_id, "quantity": qty, "unit": unit, "is_optional": False,
                     "source_text": str(raw)})
    if not rows:
        return None
    steps_text = clean_instruction_list(_jsonld_instruction_text(node.get("recipeInstructions") or []))
    steps = [{"step_number": i, "instruction_ar": text, "instruction_fr": text, "instruction_en": text,
              "duration_minutes": None, "translation_status": "source_fallback"}
             for i, text in enumerate(steps_text, 1)]
    image = node.get("image")
    if isinstance(image, list):
        image = next((x for x in image if isinstance(x, str)), image[0] if image else None)
    if isinstance(image, dict):
        image = image.get("url") or image.get("contentUrl")
    if isinstance(image, str) and image.startswith("/"):
        parsed = urlparse(page_url)
        image = f"{parsed.scheme}://{parsed.netloc}{image}"
    publisher = node.get("publisher") or {}
    if isinstance(publisher, dict):
        publisher = publisher.get("name")
    authors = node.get("author") or []
    if isinstance(authors, dict):
        authors = [authors.get("name") or str(authors)]
    elif isinstance(authors, str):
        authors = [authors]
    yield_value = node.get("recipeYield")
    servings = None
    if isinstance(yield_value, list):
        yield_value = yield_value[0] if yield_value else None
    if isinstance(yield_value, (int, float)):
        servings = yield_value
    elif isinstance(yield_value, str):
        m = re.search(r"\d+(?:\.\d+)?", yield_value)
        if m:
            try:
                servings = float(m.group())
                if servings.is_integer():
                    servings = int(servings)
            except ValueError:
                pass
    cuisine = node.get("recipeCuisine") or "International"
    if isinstance(cuisine, list):
        cuisine = cuisine[0] if cuisine else "International"
    category = node.get("recipeCategory") or "world"
    if isinstance(category, list):
        category = category[0] if category else "world"
    keywords = node.get("keywords") or []
    if isinstance(keywords, str):
        keywords = [x.strip() for x in keywords.split(",") if x.strip()]
    recipe_id = stable_id("rec", "recipe_jsonld", f"{page_url}#{node.get('@id') or title}")
    return {
        "id": recipe_id, "slug": slugify(f"{title}-{recipe_id}"),
        "title_ar": title, "title_fr": title, "title_en": title,
        "description_ar": str(node.get("description") or ""),
        "description_fr": str(node.get("description") or ""),
        "description_en": str(node.get("description") or ""),
        "content_language": "und", "translation_status": "source_fallback",
        "cuisine": str(cuisine), "categories": [slugify(category)],
        "difficulty": "medium" if len(steps) > 5 else "easy",
        "prep_minutes": _duration_minutes(node.get("prepTime")),
        "cook_minutes": _duration_minutes(node.get("cookTime")),
        "default_servings": servings,
        "estimated_cost_tnd": None, "cost_note": "Not provided by source.",
        "diet_tags": keywords, "source_name": "Recipe website JSON-LD",
        "source_id": page_url, "source_url": page_url,
        "source_records": [{"source": "Recipe website JSON-LD", "source_id": page_url, "url": page_url}],
        "attribution": {"source": "Recipe website JSON-LD", "url": page_url,
                        "publisher": publisher, "authors": authors,
                        "license": node.get("license"),
                        "rights_status": "review_required"},
        "license": node.get("license"), "review_status": "rights_review_required",
        "image_url": image if isinstance(image, str) else None,
        "image_license": None, "image_path": None,
        "videos": [], "ingredients": rows, "steps": steps,
    }


class RecipePageSource:
    key = "recipe_pages"
    label = "Recipe websites (Schema.org JSON-LD)"

    def fetch(self, scope: dict[str, Any], log) -> Iterable[dict[str, Any]]:
        target = str(scope.get("target") or "").strip()
        if not target:
            raise ValueError("Enter a recipe page URL or a .txt file containing URLs.")
        target_path = Path(target).expanduser()
        if target_path.is_file():
            urls = [line.strip() for line in target_path.read_text(encoding="utf-8-sig").splitlines()
                    if line.strip() and not line.strip().startswith("#")]
        else:
            urls = [target]
        for url in urls:
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                log(f"Skipped invalid URL: {url}")
                continue
            log(f"Reading recipe metadata: {url}")
            if Path(parsed.path).suffix.lower() in {".zip", ".json", ".jsonl", ".ndjson", ".csv"}:
                log(f"[yellow]This is a dataset file, not a recipe webpage. Use MAIN MENU option 6 (Remote dataset URLs): {url}[/]")
                continue
            try:
                response = requests.get(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"},
                                        timeout=REQUEST_TIMEOUT, stream=True)
                response.raise_for_status()
                content_type = response.headers.get("Content-Type", "").lower()
                if "html" not in content_type:
                    log(f"Skipped non-HTML page: {url} — use MAIN MENU option 6 (Remote dataset URLs) for ZIP/JSON/JSONL/CSV files.")
                    continue
                chunks: list[bytes] = []
                size = 0
                for chunk in response.iter_content(64 * 1024):
                    if not chunk:
                        continue
                    size += len(chunk)
                    if size > 8 * 1024 * 1024:
                        raise ValueError("Page is larger than the 8 MB import limit.")
                    chunks.append(chunk)
                encoding = response.encoding or "utf-8"
                html = b"".join(chunks).decode(encoding, errors="replace")
                parser = JSONLDScriptParser()
                parser.feed(html)
                found = 0
                for raw_json in parser.documents:
                    try:
                        payload = json.loads(raw_json.strip().replace("\u0000", ""))
                    except json.JSONDecodeError as exc:
                        log(f"Invalid JSON-LD block at {url}: {exc}")
                        continue
                    for recipe in _walk_recipe_nodes(payload):
                        item = dict(recipe)
                        item["_page_url"] = url
                        yield item
                        found += 1
                if not found:
                    log(f"No Schema.org Recipe data found: {url}")
            except Exception as exc:
                log(f"[red]Could not import page {url}:[/] {exc}")


class RemoteDatasetSource:
    """Download and parse public recipe datasets (ZIP, JSON, JSONL and CSV)."""
    key = "remote_datasets"
    label = "Remote recipe datasets (ZIP / JSON / JSONL / CSV)"

    def _read_targets(self, target: str) -> list[str]:
        target_path = Path(target).expanduser()
        if target_path.is_file():
            return [
                line.strip() for line in target_path.read_text(encoding="utf-8-sig").splitlines()
                if line.strip() and not line.lstrip().startswith("#")
            ]
        return [target] if target.startswith(("http://", "https://")) else []

    def _download(self, url: str, cache_dir: Path, log) -> Path:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"Invalid dataset URL: {url}")
        path_name = Path(unquote(parsed.path)).name or "dataset.download"
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", path_name).strip("._") or "dataset.download"
        suffix = Path(safe_name).suffix.lower()
        url_hash = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
        destination = cache_dir / f"{url_hash}_{safe_name}"
        if destination.exists() and destination.stat().st_size > 0:
            log(f"Using cached dataset: {destination.name}")
            return destination
        log(f"Downloading dataset: {url}")
        response = requests.get(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
                                timeout=REQUEST_TIMEOUT, stream=True)
        response.raise_for_status()
        total = int(response.headers.get("Content-Length") or 0)
        if total > MAX_REMOTE_DATASET_BYTES:
            raise ValueError(f"Dataset is larger than the 2 GB download limit: {url}")
        if not suffix:
            content_type = response.headers.get("Content-Type", "").lower()
            inferred = ".zip" if "zip" in content_type else ".jsonl" if "ndjson" in content_type else ".json" if "json" in content_type else ".csv" if "csv" in content_type else ".bin"
            destination = destination.with_suffix(inferred)
        temporary = destination.with_suffix(destination.suffix + ".part")
        received = 0
        try:
            with temporary.open("wb") as stream:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if not chunk:
                        continue
                    received += len(chunk)
                    if received > MAX_REMOTE_DATASET_BYTES:
                        raise ValueError("Dataset exceeded the 2 GB download limit.")
                    stream.write(chunk)
            temporary.replace(destination)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        log(f"Downloaded {destination.name} ({received / (1024 * 1024):.1f} MB)")
        return destination

    def _extract_zip(self, archive_path: Path, cache_dir: Path, log) -> list[Path]:
        """Extract only supported recipe data files using short, flattened safe paths.

        Flattening avoids Windows MAX_PATH failures caused by deeply nested archive
        directories. Original member paths are retained in a sidecar manifest.
        """
        extract_dir = cache_dir / (archive_path.stem[:24] + "_flat")
        extract_dir.mkdir(parents=True, exist_ok=True)
        extracted: list[Path] = []
        manifest_path = extract_dir / "EXTRACTION_MANIFEST.csv"
        expanded = 0
        supported = {".json", ".jsonl", ".ndjson", ".csv", ".md", ".markdown"}
        manifest_rows = []
        with zipfile.ZipFile(archive_path) as archive:
            members = archive.infolist()
            with Progress(SpinnerColumn(), TextColumn("[bold]Inspecting ZIP archive"),
                          BarColumn(), TaskProgressColumn(), TimeElapsedColumn(),
                          console=console) as progress:
                task = progress.add_task("ZIP members", total=len(members))
                for index, member in enumerate(members):
                    try:
                        if member.is_dir():
                            continue
                        normalized = member.filename.replace("\\", "/")
                        parts = [part for part in normalized.split("/") if part not in ("", ".")]
                        if normalized.startswith("/") or any(part == ".." for part in parts):
                            log(f"Blocked unsafe ZIP path: {member.filename}")
                            continue
                        member_path = Path(parts[-1]) if parts else Path("")
                        if not parts or member_path.name.startswith(".") or "__MACOSX" in parts:
                            continue
                        if member_path.suffix.lower() not in supported:
                            continue
                        expanded += member.file_size
                        if expanded > MAX_ZIP_EXPANDED_BYTES:
                            raise ValueError("ZIP archive exceeds the 4 GB expanded-size safety limit.")
                        # Unique short filename; never recreate untrusted nested paths.
                        digest = hashlib.sha1(member.filename.encode("utf-8", errors="replace")).hexdigest()[:10]
                        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", member_path.name)[:80]
                        destination = extract_dir / f"{index:07d}_{digest}_{safe_name}"
                        with archive.open(member) as src, destination.open("wb") as dst:
                            shutil.copyfileobj(src, dst)
                        extracted.append(destination)
                        manifest_rows.append({"stored_file": destination.name, "archive_member": member.filename,
                                              "size_bytes": member.file_size})
                    finally:
                        progress.advance(task)
        if manifest_rows:
            with manifest_path.open("w", newline="", encoding="utf-8-sig") as stream:
                writer = csv.DictWriter(stream, fieldnames=["stored_file", "archive_member", "size_bytes"])
                writer.writeheader()
                writer.writerows(manifest_rows)
        log(f"Extracted {len(extracted):,} supported files from {archive_path.name} into short paths")
        return extracted

    @staticmethod
    def _json_records(path: Path) -> Iterable[dict[str, Any]]:
        suffix = path.suffix.lower()
        if suffix in {".jsonl", ".ndjson"}:
            with path.open("r", encoding="utf-8-sig", errors="replace") as stream:
                for line_no, line in enumerate(stream, 1):
                    if not line.strip():
                        continue
                    try:
                        item = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(item, dict):
                        yield item
            return
        if suffix == ".json":
            try:
                value = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
            except (json.JSONDecodeError, OSError):
                return
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        yield item
            elif isinstance(value, dict):
                # Preserve dataset-level licensing and country lookup metadata.
                dataset_license = value.get("license") or value.get("licence")
                dataset_homepage = value.get("homepage") or value.get("landingPage")
                dataset_attribution = value.get("attribution")
                country_map = {}
                for country in value.get("countries") or []:
                    if isinstance(country, dict) and country.get("code"):
                        country_name = country.get("name") or {}
                        cuisine_name = country.get("cuisine") or {}
                        country_map[str(country["code"])] = (
                            cuisine_name.get("en") if isinstance(cuisine_name, dict) else None
                        ) or (country_name.get("en") if isinstance(country_name, dict) else None) or str(country.get("slug") or country["code"])
                # Recognised common container keys; otherwise treat the object as one record.
                for key in ("recipes", "meals", "data", "items", "results"):
                    nested = value.get(key)
                    if isinstance(nested, list):
                        for item in nested:
                            if isinstance(item, dict):
                                item = dict(item)
                                if dataset_license:
                                    item.setdefault("_dataset_license", dataset_license)
                                if dataset_homepage:
                                    item.setdefault("_dataset_homepage", dataset_homepage)
                                if dataset_attribution:
                                    item.setdefault("_dataset_attribution", dataset_attribution)
                                if isinstance(item.get("country"), str) and item["country"] in country_map:
                                    item.setdefault("_country_name", country_map[item["country"]])
                                yield item
                        return
                    if isinstance(nested, dict):
                        for inner_key in ("recipes", "items", "results"):
                            rows = nested.get(inner_key)
                            if isinstance(rows, list):
                                for item in rows:
                                    if isinstance(item, dict):
                                        yield item
                                return
                yield value

    @staticmethod
    def _csv_records(path: Path) -> Iterable[dict[str, Any]]:
        with path.open("r", encoding="utf-8-sig", newline="", errors="replace") as stream:
            sample = stream.read(8192)
            stream.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            except csv.Error:
                dialect = csv.excel
            reader = csv.DictReader(stream, dialect=dialect)
            for row in reader:
                if row and any(value not in (None, "") for value in row.values()):
                    yield {str(k).strip(): v for k, v in row.items() if k is not None}

    def fetch(self, scope: dict[str, Any], log) -> Iterable[dict[str, Any]]:
        target = str(scope.get("target") or "").strip()
        if not target:
            raise ValueError("Configure a remote dataset URL or a .txt file with one dataset URL per line.")
        urls = self._read_targets(target)
        if not urls:
            raise ValueError("No valid HTTP(S) dataset URLs found in the URL list.")
        cache_dir = Path(scope.get("cache_dir") or (Path.cwd() / "ntaybo_dataset_cache")).expanduser()
        cache_dir.mkdir(parents=True, exist_ok=True)
        downloads: list[tuple[Path, str]] = []
        for url in urls:
            try:
                downloads.append((self._download(url, cache_dir, log), url))
            except Exception as exc:
                log(f"[red]Dataset download failed:[/] {url} — {exc}")

        data_files: list[tuple[Path, str]] = []
        for downloaded, source_url in downloads:
            if downloaded.suffix.lower() == ".zip":
                try:
                    data_files.extend((item, source_url) for item in self._extract_zip(downloaded, cache_dir, log))
                except Exception as exc:
                    log(f"[red]Could not extract {downloaded.name}:[/] {exc}")
            elif downloaded.suffix.lower() in {".json", ".jsonl", ".ndjson", ".csv", ".md", ".markdown"}:
                data_files.append((downloaded, source_url))
            else:
                log(f"[yellow]Unsupported dataset format:[/] {downloaded.name}")

        # Special case: Open Recipe Corpus exports metadata and translated text separately.
        # Ingredient amounts are positionally aligned with ingredient names by record ID.
        orc_meta_files = [(p, u) for p, u in data_files if "/data/recipes.jsonl" in urlparse(u).path and "open-recipe-corpus" in u]
        orc_text_files_all = [(p, u) for p, u in data_files if "/data/text/" in urlparse(u).path and "open-recipe-corpus" in u]
        # Load non-English first and English last: English overwrites a Polish fallback
        # for matching IDs, while Polish-only recipes are still retained.
        orc_text_files = sorted(
            orc_text_files_all,
            key=lambda pair: "/text/en.jsonl" in urlparse(pair[1]).path,
        )
        handled: set[Path] = set()
        if orc_meta_files and orc_text_files:
            text_by_id: dict[str, dict[str, Any]] = {}
            for text_path, text_url in orc_text_files:
                lang_match = re.search(r"/text/([a-z]{2})\.jsonl$", urlparse(text_url).path)
                detected_lang = lang_match.group(1) if lang_match else "und"
                for text_item in self._json_records(text_path):
                    if text_item.get("id"):
                        text_item["_detected_lang"] = detected_lang
                        text_by_id[str(text_item["id"])] = text_item
            # Do not separately import other language versions as duplicate recipes.
            handled.update(path for path, _ in orc_text_files_all)
            for meta_path, meta_url in orc_meta_files:
                for meta in self._json_records(meta_path):
                    recipe_id = str(meta.get("id") or "")
                    text_item = text_by_id.get(recipe_id)
                    if not recipe_id or not text_item:
                        continue
                    amounts = meta.get("ingredients") or []
                    names = text_item.get("ingredients") or []
                    merged_ingredients = []
                    aligned_amounts = len(amounts) == len(names)
                    if amounts and names and not aligned_amounts:
                        log(f"[yellow]ORC ingredient alignment warning for {recipe_id}: "
                            f"{len(names)} names vs {len(amounts)} amount rows; quantities left blank to avoid misassignment.[/]")
                    for index, name_row in enumerate(names):
                        if isinstance(name_row, dict):
                            name = name_row.get("name") or ""
                            note = name_row.get("note")
                        else:
                            name, note = str(name_row), None
                        amount_row = amounts[index] if aligned_amounts and isinstance(amounts[index], dict) else {}
                        if name:
                            merged_ingredients.append({"name": name, "qty": amount_row.get("qty"),
                                                       "unit": amount_row.get("unit"), "note": note})
                    provenance = meta.get("provenance") or {}
                    photo = meta.get("photo") or {}
                    yield {
                        "_remote_kind": "orc", "_dataset_label": "Open Recipe Corpus (bulk export)",
                        "id": recipe_id, "name": text_item.get("name") or "",
                        "summary": text_item.get("summary") or "", "ingredients": merged_ingredients,
                        "steps": text_item.get("steps") or [], "time_min": meta.get("time_min") or {},
                        "servings": meta.get("servings"), "category": meta.get("category"),
                        "dish_type": meta.get("dish_type"), "cuisine": meta.get("cuisine"),
                        "tags": meta.get("tags") or [], "allergens": meta.get("allergens") or [],
                        "lang": text_item.get("lang") or text_item.get("_detected_lang") or "und",
                        "machine_translated": text_item.get("machine_translated", False),
                        "translated_from": text_item.get("translated_from"),
                        "photo": photo,
                        "attribution": {"source": provenance.get("source"),
                                        "url": provenance.get("url") or provenance.get("source_url"),
                                        "license": provenance.get("license") or provenance.get("source_license") or "CC-BY-SA-4.0",
                                        "source_license": provenance.get("source_license"),
                                        "credit_line": provenance.get("attribution"),
                                        "revision": provenance.get("revision"),
                                        "changes": provenance.get("changes")},
                        "_source_url": meta_url,
                    }
                handled.add(meta_path)
            log(f"Merged Open Recipe Corpus metadata and text files using recipe IDs.")

        for path, source_url in data_files:
            if path in handled:
                continue
            log(f"Parsing dataset file: {path.name}")
            suffix = path.suffix.lower()
            try:
                if suffix == ".csv":
                    iterator = self._csv_records(path)
                elif suffix in {".md", ".markdown"}:
                    body = path.read_text(encoding="utf-8-sig", errors="replace")
                    title_match = re.search(r"(?m)^#\s+(.+?)\s*$", body)
                    title = title_match.group(1).strip() if title_match else path.stem
                    ingredients, steps = _parse_archive_markdown(body)
                    iterator = iter([{
                        "title": title, "slug": path.stem, "body": body,
                        "collection": "Open Recipe Archive", "ingredients": ingredients,
                        "steps": steps, "id": path.stem,
                    }])
                else:
                    iterator = self._json_records(path)
                count = 0
                for raw in iterator:
                    count += 1
                    raw["_dataset_file"] = path.name
                    raw["_dataset_source_url"] = source_url
                    raw["_dataset_label"] = self._dataset_label(source_url, path)
                    yield raw
                log(f"Read {count:,} records from {path.name}")
            except Exception as exc:
                log(f"[red]Could not parse {path.name}:[/] {exc}")

    @staticmethod
    def _dataset_label(source_url: str, path: Path) -> str:
        host = urlparse(source_url).netloc or "Local archive"
        if "open-recipe-archive" in source_url or "open-recipe-archive" in str(path):
            return "Open Recipe Archive"
        if "open-recipe-corpus" in source_url:
            return "Open Recipe Corpus (bulk export)"
        if "unitools" in source_url:
            return "UniTools World Recipes"
        if "zenodo.org/records/15169428" in source_url:
            return "Culinary Recipes Dataset (Zenodo)"
        return f"Remote dataset ({host})"


class LocalFileSource:
    key = "local_file"
    label = "Local JSON / JSONL"

    def fetch(self, scope: dict[str, Any], log) -> Iterable[dict[str, Any]]:
        file_path = Path(scope.get("path", "")).expanduser()
        if not file_path.is_file():
            raise FileNotFoundError(f"Local recipe file not found: {file_path}")
        suffix = file_path.suffix.lower()
        log(f"Reading local source: {file_path}")
        if suffix in {".jsonl", ".ndjson"}:
            with file_path.open("r", encoding="utf-8-sig") as stream:
                for line_no, line in enumerate(stream, 1):
                    if not line.strip():
                        continue
                    try:
                        item = json.loads(line)
                    except json.JSONDecodeError as exc:
                        log(f"Skipped malformed JSONL line {line_no}: {exc}")
                        continue
                    if isinstance(item, dict):
                        yield item
        else:
            value = json.loads(file_path.read_text(encoding="utf-8-sig"))
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        yield item
            elif isinstance(value, dict):
                items = value.get("recipes") or value.get("meals") or value.get("data") or []
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict):
                            yield item
                else:
                    raise ValueError("JSON object must contain a recipes/meals/data array.")
            else:
                raise ValueError("Expected a JSON array or object in local file.")


def ensure_ingredient(
    raw_name: str,
    ingredients: list[dict[str, Any]],
    by_id: dict[str, dict[str, Any]],
    by_name: dict[str, str],
    source_key: str,
) -> str:
    name = str(raw_name or "").strip()
    norm = normalized_text(name)
    if not norm:
        return ""
    known = by_name.get(norm)
    if known:
        return known
    ingredient_id = "ing_" + re.sub(r"[^a-z0-9]+", "_", norm).strip("_")
    if ingredient_id in by_id and normalized_text(by_id[ingredient_id].get("canonical_name", "")) != norm:
        ingredient_id = f"{ingredient_id}_{hashlib.sha1(norm.encode()).hexdigest()[:5]}"
    new_item = {
        "id": ingredient_id,
        "canonical_name": norm.replace(" ", "_"),
        "name_ar": name,
        "name_fr": name,
        "name_en": name,
        "category": "world_pantry",
        "default_unit": "unit",
        "is_pantry_staple": False,
        "allergens": [],
        "aliases": [name],
        "source": source_key,
        "translation_status": "source_fallback",
    }
    ingredients.append(new_item)
    by_id[ingredient_id] = new_item
    by_name[norm] = ingredient_id
    return ingredient_id


def build_mealdb_record(meal: dict[str, Any], ingredient_state) -> dict[str, Any] | None:
    source_id = str(meal.get("idMeal") or "").strip()
    title = str(meal.get("strMeal") or "Untitled recipe").strip()
    if not source_id:
        return None
    rec_ingredients: list[dict[str, Any]] = []
    ingredients, by_id, by_name = ingredient_state
    for index in range(1, 21):
        name = str(meal.get(f"strIngredient{index}") or "").strip()
        if not name:
            continue
        ing_id = ensure_ingredient(name, ingredients, by_id, by_name, "TheMealDB")
        if not ing_id:
            continue
        qty, unit = parse_quantity_measure(str(meal.get(f"strMeasure{index}") or ""))
        rec_ingredients.append({"ingredient_id": ing_id, "quantity": qty, "unit": unit,
                                "is_optional": False, "source_text": str(meal.get(f"strMeasure{index}") or "").strip()})
    if not rec_ingredients:
        return None
    instructions = clean_instruction_list(split_instructions(meal.get("strInstructions")))
    steps = [
        {"step_number": i, "instruction_ar": text, "instruction_fr": text, "instruction_en": text,
         "duration_minutes": None, "translation_status": "source_fallback"}
        for i, text in enumerate(instructions, 1)
    ]
    area = str(meal.get("strArea") or "International").strip()
    category = slugify(meal.get("strCategory") or "world")
    thumb = str(meal.get("strMealThumb") or "").strip()
    source_url = str(meal.get("strSource") or f"https://www.themealdb.com/meal/{source_id}").strip()
    videos = []
    if meal.get("strYoutube"):
        videos.append({"title": title, "url": meal["strYoutube"]})
    rec_id = f"rec_mealdb_{source_id}"
    return {
        "id": rec_id,
        "slug": slugify(f"{title}-{source_id}"),
        "title_ar": title, "title_fr": title, "title_en": title,
        "description_ar": f"{area} recipe: {title}.",
        "description_fr": f"Recette ({area}) : {title}.",
        "description_en": f"{area} recipe: {title}.",
        "content_language": "en",
        "translation_status": "source_fallback",
        "cuisine": area,
        "categories": [category, slugify(area)],
        "difficulty": "medium" if len(steps) > 5 else "easy",
        "prep_minutes": None, "cook_minutes": None,
        "default_servings": None,
        "estimated_cost_tnd": None,
        "cost_note": "Not provided by source.",
        "diet_tags": [],
        "source_name": "TheMealDB",
        "source_id": source_id,
        "source_url": source_url,
        "source_records": [{"source": "TheMealDB", "source_id": source_id, "url": source_url}],
        "attribution": {"source": "TheMealDB", "url": source_url, "note": "Imported from TheMealDB API."},
        "review_status": "source_imported_review",
        "image_url": thumb or None,
        "image_path": None,
        "videos": videos,
        "ingredients": rec_ingredients,
        "steps": steps,
    }


def build_orc_record(item: dict[str, Any], ingredient_state) -> dict[str, Any] | None:
    source_id = str(item.get("id") or "").strip()
    title = str(item.get("name") or item.get("title") or "Untitled recipe").strip()
    if not source_id:
        return None
    ingredients, by_id, by_name = ingredient_state
    rec_ingredients: list[dict[str, Any]] = []
    for raw in item.get("ingredients") or []:
        if isinstance(raw, str):
            name, qty, unit = raw, None, None
        elif isinstance(raw, dict):
            name = str(raw.get("name") or "").strip()
            qty = raw.get("qty", raw.get("quantity"))
            unit = raw.get("unit")
        else:
            continue
        if not name:
            continue
        ing_id = ensure_ingredient(name, ingredients, by_id, by_name, "Open Recipe Corpus")
        if not ing_id:
            continue
        source_amount = qty
        try:
            qty = float(qty) if qty is not None and str(qty).strip() else None
        except (TypeError, ValueError):
            if unit in (None, "") and source_amount not in (None, ""):
                unit = str(source_amount).strip()  # qualitative amount such as “to taste”
            qty = None
        rec_ingredients.append({"ingredient_id": ing_id, "quantity": qty, "unit": unit,
                                "is_optional": False, "source_text": str(source_amount or "")})
    if not rec_ingredients:
        return None
    raw_steps = item.get("steps") or []
    if isinstance(raw_steps, str):
        raw_steps = split_instructions(raw_steps)
    steps: list[dict[str, Any]] = []
    for raw_step in raw_steps:
        text = str(raw_step.get("text") if isinstance(raw_step, dict) else raw_step or "").strip()
        if text and not is_placeholder_instruction(text):
            steps.append({"step_number": len(steps) + 1, "instruction_ar": text, "instruction_fr": text,
                          "instruction_en": text, "duration_minutes": None,
                          "translation_status": "source_fallback"})
    cuisine = str(item.get("cuisine") or "International")
    category = str(item.get("category") or "world")
    time_data = item.get("time_min") or {}
    attribution = item.get("attribution") or {}
    source_url = str(attribution.get("url") or item.get("url") or f"{ORC_BASE}/v1/recipes/{quote(source_id, safe='')}")
    photo = item.get("photo") or {}
    photo_url = photo.get("url") if isinstance(photo, dict) else None
    machine_translated = bool(item.get("machine_translated"))
    content_language = str(item.get("lang") or item.get("source_lang") or "en")
    return {
        "id": stable_id("rec", "open_recipe_corpus", source_id),
        "slug": slugify(f"{title}-{source_id}"),
        "title_ar": title, "title_fr": title, "title_en": title,
        "description_ar": str(item.get("summary") or ""),
        "description_fr": str(item.get("summary") or ""),
        "description_en": str(item.get("summary") or ""),
        "content_language": content_language,
        "translation_status": "machine_translated" if machine_translated else "source_fallback",
        "machine_translated": machine_translated,
        "translated_from": item.get("translated_from"),
        "cuisine": cuisine,
        "categories": [slugify(category), slugify(item.get("dish_type") or "main")],
        "difficulty": "medium" if len(steps) > 5 else "easy",
        "prep_minutes": parse_duration_minutes(time_data.get("prep")),
        "cook_minutes": parse_duration_minutes(time_data.get("cook")),
        "default_servings": item.get("servings"),
        "estimated_cost_tnd": None,
        "cost_note": "Not provided by source.",
        "diet_tags": item.get("tags") or [],
        "allergens": item.get("allergens") or [],
        "source_name": "Open Recipe Corpus",
        "source_id": source_id,
        "source_url": source_url,
        "source_records": [{"source": "Open Recipe Corpus", "source_id": source_id, "url": source_url}],
        "attribution": attribution,
        "license": (attribution.get("license") or attribution.get("source_license") or "CC-BY-SA-4.0"),
        "review_status": "source_imported_review",
        "image_url": photo_url,
        "image_is_ai_generated": bool(photo.get("ai_generated")) if isinstance(photo, dict) else False,
        "image_license": photo.get("license") if isinstance(photo, dict) else None,
        "image_path": None,
        "videos": [],
        "ingredients": rec_ingredients,
        "steps": steps,
    }


def build_local_record(item: dict[str, Any]) -> dict[str, Any] | None:
    """Accept Ntaybo-shaped records without mutating their content."""
    if not item.get("id") or not isinstance(item.get("ingredients"), list):
        return None
    cloned = json.loads(json.dumps(item, ensure_ascii=False))
    cloned.setdefault("source_name", "Local JSON/JSONL")
    cloned.setdefault("source_id", str(cloned["id"]))
    cloned.setdefault("source_records", [{"source": "Local JSON/JSONL", "source_id": str(cloned["id"])}])
    cloned.setdefault("image_path", None)
    return cloned


def _pick_language(value: Any) -> Any:
    if isinstance(value, dict):
        return value.get("en") or value.get("fr") or value.get("ar") or value.get("ru") or next(iter(value.values()), "")
    return value


def _normalise_text_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        result = []
        for item in value:
            if isinstance(item, dict):
                text = item.get("text") or item.get("name") or item.get("instruction") or item.get("step") or item.get("ingredient")
                if text is None:
                    text = item
            else:
                text = item
            text = _pick_language(text)
            if text is not None and str(text).strip():
                result.append(text if isinstance(text, dict) else str(text).strip())
        return result
    if isinstance(value, dict):
        return _normalise_text_list(value.get("itemListElement") or value.get("text") or value.get("name"))
    text = str(value).strip()
    if not text:
        return []
    try:
        parsed = json.loads(text)
        if isinstance(parsed, (list, dict)):
            return _normalise_text_list(parsed)
    except json.JSONDecodeError:
        try:
            parsed = ast.literal_eval(text)
            if isinstance(parsed, (list, dict, tuple)):
                return _normalise_text_list(list(parsed) if isinstance(parsed, tuple) else parsed)
        except (ValueError, SyntaxError):
            pass
    if re.search(r"(?:^|\s)\d+[.)]\s+", text) and "\n" not in text:
        numbered = re.split(r"(?<!\d)\s+(?=\d+[.)]\s+)", text)
        if len(numbered) > 1:
            return [part.strip(" \t-*•") for part in numbered if part.strip()]
    # Only split on actual line breaks here. Semicolons and pipes may be meaningful prose.
    return [part.strip(" \t-*•") for part in re.split(r"\r?\n+", text) if part.strip()]


def _parse_archive_markdown(body: str) -> tuple[list[str], list[str]]:
    ingredients: list[str] = []
    steps: list[str] = []
    section = ""
    for raw_line in str(body or "").replace("\r", "\n").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        heading = re.match(r"^#{1,6}\s+(.+?)\s*#*$", line)
        if heading:
            name = normalized_text(heading.group(1))
            if any(token in name for token in ("ingredient", "you will need", "what you need")):
                section = "ingredients"
            elif any(token in name for token in ("direction", "instruction", "method", "preparation", "how to make", "procedure", "cooking")):
                section = "steps"
            else:
                section = "other"
            continue
        cleaned = re.sub(r"^\s*(?:[-*+•]|\d+[.)])\s*", "", line).strip()
        cleaned = re.sub(r"\[(.*?)\]\([^)]*\)", r"\1", cleaned)
        if section == "ingredients":
            ingredients.append(cleaned)
        elif section == "steps":
            steps.append(cleaned)
    # If section headings are absent, cautiously recover numbered instructions and bullet ingredients.
    if not ingredients and not steps:
        for line in str(body or "").splitlines():
            stripped = line.strip()
            if re.match(r"^[-*+•]\s+", stripped):
                ingredients.append(re.sub(r"^[-*+•]\s+", "", stripped))
            elif re.match(r"^\d+[.)]\s+", stripped):
                steps.append(re.sub(r"^\d+[.)]\s+", "", stripped))
    return ingredients, steps


def build_remote_dataset_record(item: dict[str, Any], ingredient_state) -> dict[str, Any] | None:
    """Convert supported remote dataset schemas to the Ntaybo recipe contract."""
    if item.get("_remote_kind") == "orc":
        return build_orc_record(item, ingredient_state)

    dataset = str(item.get("_dataset_label") or "Remote recipe dataset")
    # Historical Open Recipe Archive: recipe text is stored in a Markdown body.
    is_archive = dataset == "Open Recipe Archive" or (item.get("body") and item.get("collection"))
    if is_archive:
        raw_ingredients, raw_steps = _parse_archive_markdown(str(item.get("body") or ""))
        source_id = str(item.get("slug") or item.get("id") or item.get("title") or "")
        title = str(item.get("title") or "").strip()
    else:
        title = ""
        for key in ("name", "title", "recipe_name", "recipe_title", "dish_name", "dish", "Dish_Title", "strMeal", "Name", "Title"):
            if item.get(key) not in (None, ""):
                title = str(_pick_language(item[key])).strip()
                break
        source_id = str(item.get("id") or item.get("recipe_id") or item.get("ID") or item.get("slug") or title)
        raw_ingredients = []
        for key in ("ingredients", "recipeIngredient", "ingredient_list", "Ingredients", "Recipe_ingredients", "recipe_ingredients", "ingredients_list", "ingredients_text", "ingredient"):
            if item.get(key) not in (None, ""):
                candidate = item.get(key)
                raw_ingredients = candidate if isinstance(candidate, list) else _normalise_text_list(candidate)
                break
        raw_steps = []
        for key in ("steps", "instructions", "instruction", "directions", "method", "preparation", "Recipe", "recipe", "directions_text", "recipe_instructions", "cooking_instructions", "preparation_steps", "instructions_text", "recipe_steps"):
            if item.get(key) not in (None, ""):
                candidate = item.get(key)
                raw_steps = candidate if isinstance(candidate, list) else _normalise_text_list(candidate)
                break

    if not title or not raw_ingredients:
        return None
    ingredients, by_id, by_name = ingredient_state
    recipe_ingredients: list[dict[str, Any]] = []
    for raw in raw_ingredients:
        if isinstance(raw, dict):
            name = str(_pick_language(raw.get("name") or raw.get("ingredient") or "")).strip()
            qty = raw.get("qty", raw.get("quantity", raw.get("amount")))
            unit = raw.get("unit")
            source_text = _pick_language(raw.get("note"))
        else:
            name, qty, unit = _split_jsonld_ingredient(str(raw))
            source_text = str(raw)
        if not name:
            continue
        ing_id = ensure_ingredient(name, ingredients, by_id, by_name, dataset)
        if not ing_id:
            continue
        raw_qty = qty
        try:
            qty = float(qty) if qty is not None and str(qty).strip() else None
        except (TypeError, ValueError):
            if unit in (None, "") and raw_qty not in (None, ""):
                unit = str(raw_qty).strip()  # preserve qualitative amounts; never invent a number
            qty = None
        recipe_ingredients.append({"ingredient_id": ing_id, "quantity": qty, "unit": unit,
                                   "is_optional": False, "source_text": source_text or str(raw_qty or "")})
    if not recipe_ingredients:
        return None

    steps = []
    for index, raw_step in enumerate(raw_steps, 1):
        if isinstance(raw_step, dict):
            text_value = raw_step.get("text") or raw_step.get("instruction") or raw_step.get("step") or ""
            text = str(_pick_language(text_value)).strip()
            duration = raw_step.get("minutes") or raw_step.get("duration_minutes")
        else:
            text = str(_pick_language(raw_step)).strip()
            duration = None
        text = re.sub(r"^\s*\d+[.)]\s*", "", text)
        if not text or is_placeholder_instruction(text):
            continue
        try:
            duration = parse_duration_minutes(duration)
        except (TypeError, ValueError):
            duration = None
        steps.append({"step_number": len(steps) + 1, "instruction_ar": text, "instruction_fr": text,
                      "instruction_en": text, "duration_minutes": duration,
                      "translation_status": "source_fallback"})
    source_url = str(item.get("source_url") or item.get("url") or item.get("Source") or item.get("URL") or item.get("_dataset_homepage") or item.get("_dataset_source_url") or "")
    license_value = item.get("license") or item.get("License") or item.get("licence") or item.get("_dataset_license")
    if not license_value and "Culinary Recipes Dataset (Zenodo)" in dataset:
        license_value = "ODbL-1.0 (dataset-level license; verify underlying content rights)"
    if is_archive:
        attribution = {"source": item.get("source_title") or dataset,
                       "author": item.get("author"), "year": item.get("source_year"),
                       "url": source_url, "license": license_value,
                       "rights_status": "source_license_recorded" if license_value else "rights_review_required"}
        cuisine = item.get("culture") or item.get("collection_name") or item.get("collection") or "Historical"
        categories = item.get("tags") or [item.get("collection") or "historical"]
        description = str(item.get("source_title") or "Historical recipe")
    else:
        attribution = item.get("attribution") if isinstance(item.get("attribution"), dict) else {}
        if not attribution and item.get("_dataset_attribution"):
            attribution = {"credit_line": item.get("_dataset_attribution")}
        if item.get("Recipe_author"):
            attribution.setdefault("author", item.get("Recipe_author"))
        if item.get("_dataset_homepage"):
            attribution.setdefault("dataset_homepage", item.get("_dataset_homepage"))
        attribution = {**attribution, "url": attribution.get("url") or source_url,
                       "license": attribution.get("license") or license_value,
                       "rights_status": attribution.get("rights_status") or ("source_license_recorded" if license_value else "rights_review_required")}
        cuisine = item.get("cuisine") or item.get("area") or item.get("_country_name") or item.get("country") or item.get("culture") or "International"
        categories = item.get("categories") or item.get("tags") or [value for value in (item.get("category") or item.get("Recipe_category"), item.get("Recipe_subcategory")) if value] or ["world"]
        description = str(_pick_language(item.get("description") or item.get("summary") or ""))

    image = item.get("image_url") or item.get("image") or item.get("photo_url") or item.get("thumbnail")
    image_license = item.get("image_license")
    if not image and isinstance(item.get("photo"), dict):
        image = item["photo"].get("url")
        image_license = item["photo"].get("license") or image_license
    if isinstance(image, dict):
        image = image.get("url") or image.get("contentUrl")
    if not isinstance(image, str):
        image = None
    try:
        servings = item.get("servings") or item.get("yield") or item.get("recipeYield") or item.get("baseServings")
        servings = int(servings) if servings not in (None, "") and str(servings).isdigit() else None
    except Exception:
        servings = None
    prep_raw = next((item.get(key) for key in ("prep_minutes", "prep_time", "prepMinutes") if item.get(key) is not None), None)
    cook_raw = next((item.get(key) for key in ("cook_minutes", "cook_time", "cookMinutes") if item.get(key) is not None), None)
    prep = parse_duration_minutes(prep_raw)
    cook = parse_duration_minutes(cook_raw)

    rec_id = stable_id("rec", dataset, f"{source_id}|{source_url}")
    return {
        "id": rec_id, "slug": slugify(f"{title}-{source_id}"),
        "title_ar": title, "title_fr": title, "title_en": title,
        "description_ar": description, "description_fr": description, "description_en": description,
        "content_language": str(item.get("language") or item.get("lang") or "und"),
        "translation_status": "source_fallback",
        "cuisine": str(cuisine), "categories": [slugify(str(value)) for value in (categories if isinstance(categories, list) else [categories]) if value],
        "difficulty": item.get("difficulty") if item.get("difficulty") in {"easy", "medium", "hard"} else ("medium" if len(steps) > 5 else "easy"),
        "prep_minutes": prep, "cook_minutes": cook, "default_servings": servings,
        "estimated_cost_tnd": None, "cost_note": "Not provided by source.",
        "diet_tags": item.get("diet_tags") or item.get("tags") or item.get("diets") or [],
        "source_name": dataset, "source_id": source_id, "source_url": source_url,
        "source_records": [{"source": dataset, "source_id": source_id, "url": source_url}],
        "attribution": attribution, "license": license_value or attribution.get("license"),
        "review_status": "source_imported_review" if license_value else "rights_review_required",
        "image_url": image, "image_license": image_license, "image_path": None, "videos": [],
        "ingredients": recipe_ingredients, "steps": steps,
    }


class ImportStore:
    def __init__(self, paths: Paths, dry_run: bool = False) -> None:
        self.paths = paths
        self.dry_run = dry_run
        self.ingredients = read_json_list(paths.ingredients, "ingredients")
        self.recipes = read_json_list(paths.recipes, "recipes")
        self.by_ing_id = {str(item.get("id")): item for item in self.ingredients if item.get("id")}
        self.by_ing_name: dict[str, str] = {}
        for item in self.ingredients:
            ing_id = str(item.get("id") or "")
            names = [item.get("canonical_name"), item.get("name_en"), item.get("name_ar"), item.get("name_fr")]
            names.extend(item.get("aliases") or [])
            for name in names:
                norm = normalized_text(name)
                if norm and ing_id:
                    self.by_ing_name.setdefault(norm, ing_id)
        self.by_recipe_id = {str(item.get("id")): item for item in self.recipes if item.get("id")}
        self.by_title: dict[str, dict[str, Any]] = {}
        for item in self.recipes:
            title = item.get("title_en") or item.get("title_fr") or item.get("title_ar") or item.get("title")
            fingerprint = normalized_text(title)
            if fingerprint:
                self.by_title.setdefault(fingerprint, item)
        self.added_recipes = 0
        self.duplicates = 0
        self.skipped = 0
        self.changed = False
        self.new_image_jobs: list[tuple[dict[str, Any], str]] = []
        self.audit_events: list[dict[str, str]] = []

    def record_event(self, source: str, status: str, reason: str, title: str = "", source_id: str = "") -> None:
        self.audit_events.append({
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "source": source, "status": status, "reason": reason,
            "title": title, "source_id": source_id,
        })

    def write_audit_report(self) -> Path | None:
        if not self.audit_events:
            return None
        folder = self.paths.root / "kitchen-data-factory" / "data" / "audits" / "import_diagnostics"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = folder / f"import_diagnostics_{stamp}.csv"
        with target.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=[
                "timestamp", "source", "status", "reason", "title", "source_id"
            ])
            writer.writeheader()
            writer.writerows(self.audit_events)
        return target

    def ingredient_state(self):
        return self.ingredients, self.by_ing_id, self.by_ing_name

    def ingest(self, recipe: dict[str, Any], download_images: bool, log) -> str:
        recipe_id = str(recipe.get("id") or "")
        if not recipe_id:
            self.skipped += 1
            self.record_event(str(recipe.get("source_name") or "unknown"), "skipped", "missing_recipe_id",
                              str(recipe.get("title_en") or recipe.get("title_fr") or ""))
            return "skipped"
        if recipe_id in self.by_recipe_id:
            self.duplicates += 1
            self.record_event(str(recipe.get("source_name") or "unknown"), "duplicate", "exact_recipe_id",
                              str(recipe.get("title_en") or recipe.get("title_fr") or ""), recipe_id)
            return "duplicate"
        title = recipe.get("title_en") or recipe.get("title_fr") or recipe.get("title_ar") or recipe.get("title")
        fingerprint = normalized_text(title)
        existing = self.by_title.get(fingerprint) if fingerprint else None
        if existing:
            self.duplicates += 1
            self.record_event(str(recipe.get("source_name") or "unknown"), "duplicate", "normalized_title_match",
                              str(title or ""), recipe_id)
            # Preserve information that this same dish was present in another source.
            incoming_sources = recipe.get("source_records") or []
            existing_sources = existing.setdefault("source_records", [])
            known = {(str(x.get("source")), str(x.get("source_id"))) for x in existing_sources if isinstance(x, dict)}
            for record in incoming_sources:
                if isinstance(record, dict) and (str(record.get("source")), str(record.get("source_id"))) not in known:
                    existing_sources.append(record)
                    known.add((str(record.get("source")), str(record.get("source_id"))))
                    self.changed = True
            sources = existing.setdefault("sources", [])
            for source_name in (recipe.get("source_name"),):
                if source_name and source_name not in sources:
                    sources.append(source_name)
                    self.changed = True
            # Enrich a missing image only; never overwrite an existing image URL.
            if not existing.get("image_url") and recipe.get("image_url"):
                existing["image_url"] = recipe["image_url"]
                if download_images:
                    self.new_image_jobs.append((existing, recipe["image_url"]))
                self.changed = True
            return "duplicate"
        if download_images and recipe.get("image_url"):
            self.new_image_jobs.append((recipe, str(recipe["image_url"])))
        recipe.setdefault("sources", [recipe.get("source_name", "Unknown")])
        self.recipes.append(recipe)
        self.by_recipe_id[recipe_id] = recipe
        if fingerprint:
            self.by_title[fingerprint] = recipe
        self.added_recipes += 1
        self.changed = True
        return "added"

    def save(self) -> None:
        if self.dry_run:
            return
        atomic_write_json(self.paths.ingredients, self.ingredients)
        atomic_write_json(self.paths.recipes, self.recipes)


def download_one_image(recipe: dict[str, Any], url: str, image_dir: Path) -> tuple[str, str | None]:
    try:
        response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT, stream=True)
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "").lower()
        if not content_type.startswith("image/"):
            return "skipped", "URL did not return an image content type"
        length = int(response.headers.get("Content-Length") or 0)
        if length and length > IMAGE_MAX_BYTES:
            return "skipped", "Image exceeds 15 MB safety limit"
        parsed = urlparse(url)
        suffix = Path(parsed.path).suffix.lower()
        if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
            suffix = ".webp" if "webp" in content_type else ".jpg"
        filename = f"{slugify(recipe.get('id'))}{suffix}"
        image_dir.mkdir(parents=True, exist_ok=True)
        target = image_dir / filename
        if not target.exists():
            written = 0
            with target.open("wb") as stream:
                for chunk in response.iter_content(chunk_size=64 * 1024):
                    if not chunk:
                        continue
                    written += len(chunk)
                    if written > IMAGE_MAX_BYTES:
                        stream.close()
                        target.unlink(missing_ok=True)
                        return "skipped", "Image exceeded 15 MB while downloading"
                    stream.write(chunk)
        return "ok", str(target)
    except Exception as exc:
        return "error", str(exc)


def run_image_downloads(store: ImportStore, log) -> tuple[int, int]:
    jobs = store.new_image_jobs
    if not jobs:
        return 0, 0
    ok = failed = 0
    with Progress(SpinnerColumn(), TextColumn("[bold]Downloading images"), BarColumn(), TaskProgressColumn(), TimeElapsedColumn(), console=console) as progress:
        task = progress.add_task("images", total=len(jobs))
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(download_one_image, recipe, url, store.paths.images): recipe for recipe, url in jobs}
            for future in as_completed(futures):
                recipe = futures[future]
                status, result = future.result()
                if status == "ok" and result:
                    recipe["image_path"] = Path(result).relative_to(store.paths.root).as_posix()
                    ok += 1
                else:
                    failed += 1
                    if status == "error":
                        log(f"Image failed for {recipe.get('title_en') or recipe.get('title_ar')}: {result}")
                progress.advance(task)
    return ok, failed


def make_dashboard(paths: Paths, store: ImportStore, selected: dict[str, bool], download_images: bool, scopes: dict[str, dict[str, Any]]) -> None:
    console.clear()
    header = Text(APP_NAME, style="bold bright_yellow")
    header.append("  |  MULTI-SOURCE IMPORTER", style="bold white")
    stats = Table.grid(expand=True)
    stats.add_column(ratio=1)
    stats.add_column(ratio=1)
    stats.add_column(ratio=1)
    stats.add_row(
        f"[bold cyan]{len(store.recipes):,}[/] recipes in database",
        f"[bold cyan]{len(store.ingredients):,}[/] ingredients",
        f"[bold cyan]{sum(selected.values())}[/] sources selected",
    )
    source_table = Table(box=box.SIMPLE, expand=True)
    source_table.add_column("#", style="bold yellow", width=3)
    source_table.add_column("Source", style="bold")
    source_table.add_column("Status")
    source_table.add_column("Scope", overflow="fold")
    rows = [
        ("1", "TheMealDB", selected["themealdb"], describe_mealdb_scope(scopes["themealdb"])),
        ("2", "Open Recipe Corpus", selected["open_recipe_corpus"], describe_orc_scope(scopes["open_recipe_corpus"])),
        ("3", "Recipe websites (JSON-LD)", selected["recipe_pages"], str(scopes["recipe_pages"].get("target") or "No URL/file selected")),
        ("4", "Local JSON / JSONL", selected["local_file"], str(scopes["local_file"].get("path") or "No file selected")),
        ("5", "Remote datasets (ZIP/JSON/JSONL/CSV)", selected["remote_datasets"], str(scopes["remote_datasets"].get("target") or "No URL list selected")),
    ]
    for no, name, enabled, scope in rows:
        source_table.add_row(no, name, "[green]ENABLED[/]" if enabled else "[dim]disabled[/]", scope)
    output = (
        f"[dim]Recipes:[/] {paths.recipes}\n"
        f"[dim]Ingredients:[/] {paths.ingredients}\n"
        f"[dim]Images:[/] {paths.images}\n"
        f"[dim]Image downloads:[/] {'[green]ON[/]' if download_images else '[yellow]OFF[/]' }"
    )
    console.print(Panel(stats, title=header, border_style="yellow", padding=(1, 2)))
    console.print(Panel(source_table, title="SOURCE CONTROL", border_style="cyan"))
    console.print(Panel(output, title="OUTPUT TARGETS", border_style="blue"))


def describe_mealdb_scope(scope: dict[str, Any]) -> str:
    mode = scope.get("mode", "all")
    if mode == "all":
        return "Full A–Z scan"
    if mode == "letters":
        return f"Letters: {scope.get('letters', 'ab')}"
    if mode == "search":
        return f"Search: {scope.get('query') or '(empty)'}"
    return f"Ingredient: {scope.get('ingredient') or '(empty)'}"


def describe_orc_scope(scope: dict[str, Any]) -> str:
    query = str(scope.get("query") or "").strip()
    maximum = int(scope.get("max_recipes", 100))
    return f"Search: {query}" if query else f"Catalog · max {maximum or 'all'} full recipes"


def log_message(message: str) -> None:
    console.print(f"[dim]{datetime.now().strftime('%H:%M:%S')}[/]  {message}")


def configure_mealdb(scope: dict[str, Any]) -> None:
    console.print("\n[bold cyan]TheMealDB import scope[/]")
    console.print("[1] A–Z scan (all recipes available through free V1)\n[2] Selected letters\n[3] Search by recipe name\n[4] Search by one main ingredient")
    choice = Prompt.ask("Choose mode", choices=["1", "2", "3", "4"], default="1")
    if choice == "1":
        scope.update(mode="all")
    elif choice == "2":
        letters = Prompt.ask("Letters (e.g. abcxyz)", default="abc")
        scope.update(mode="letters", letters="".join(dict.fromkeys(ch.lower() for ch in letters if ch.lower() in string.ascii_lowercase)))
    elif choice == "3":
        scope.update(mode="search", query=Prompt.ask("Recipe name / keyword"))
    else:
        scope.update(mode="ingredient", ingredient=Prompt.ask("Ingredient name (English API term)"))


def configure_orc(scope: dict[str, Any]) -> None:
    console.print("\n[bold cyan]Open Recipe Corpus import scope[/]")
    console.print("[dim]The public API limit is 10 requests per 10 seconds; this importer waits about 1 second between calls. 0 = all available recipes and can take a long time.[/]")
    console.print("[1] Search by keyword\n[2] Browse the catalog")
    choice = Prompt.ask("Choose mode", choices=["1", "2"], default="1")
    query = Prompt.ask("Search term", default="") if choice == "1" else ""
    maximum = IntPrompt.ask("Maximum full recipes to import (0 = no cap)", default=100)
    language = Prompt.ask("Language", choices=["en", "pl"], default="en")
    scope.update(query=query, max_recipes=max(0, maximum), language=language)


def configure_recipe_pages(scope: dict[str, Any]) -> None:
    console.print("\n[bold cyan]Recipe website importer[/]")
    console.print("Paste one recipe page URL, or a path to a .txt file containing one URL per line.")
    console.print("Only pages that expose Schema.org Recipe JSON-LD can be parsed; no login/paywall bypass is attempted.")
    scope["target"] = Prompt.ask("Recipe URL or URL-list file", default=scope.get("target") or "")


def configure_remote_datasets(scope: dict[str, Any]) -> None:
    console.print("\n[bold cyan]Remote dataset importer[/]")
    console.print("Paste one direct .zip/.json/.jsonl/.csv URL, or a .txt file with one dataset URL per line.")
    console.print("Supports downloadable data files, not ordinary recipe webpages. Files are cached locally.")
    scope["target"] = Prompt.ask("Dataset URL or URL-list file", default=scope.get("target") or "")


def configure_local(scope: dict[str, Any]) -> None:
    console.print("\n[bold cyan]Local import[/]")
    scope["path"] = Prompt.ask("Path to JSON or JSONL file", default=scope.get("path") or "")



def diagnose_unconverted_record(raw: dict[str, Any]) -> str:
    """Explain common converter rejection causes without altering source data."""
    title_keys = ("name", "title", "recipe_name", "recipe_title", "dish_name",
                  "dish", "Dish_Title", "strMeal", "Name", "Title")
    ingredient_keys = ("ingredients", "recipeIngredient", "ingredient_list", "Ingredients",
                       "Recipe_ingredients", "recipe_ingredients", "ingredients_list",
                       "ingredients_text", "ingredient", "body")
    has_title = any(raw.get(key) not in (None, "") for key in title_keys)
    has_ingredients = any(raw.get(key) not in (None, "", [], {}) for key in ingredient_keys)
    if not has_title:
        return "missing_or_unrecognized_title_field"
    if not has_ingredients:
        return "missing_or_unrecognized_ingredients_field"
    candidate = next((raw.get(key) for key in ingredient_keys
                      if raw.get(key) not in (None, "", [], {})), None)
    if isinstance(candidate, list) and not candidate:
        return "empty_ingredients_list"
    return "converter_rejected_record_check_source_schema_or_ingredient_values"

def run_import(paths: Paths, store: ImportStore, selected: dict[str, bool], scopes: dict[str, dict[str, Any]], download_images: bool) -> None:
    active = [key for key, enabled in selected.items() if enabled]
    if not active:
        console.print("[yellow]No sources enabled. Select at least one source first.[/]")
        Prompt.ask("Press Enter")
        return
    if not store.changed and not paths.recipes.exists() and not paths.ingredients.exists():
        console.print("[yellow]Target JSON files do not exist yet. Empty files will be created.[/]")
    if not Confirm.ask(f"Start {'DRY-RUN' if store.dry_run else 'LIVE import'} from {len(active)} source(s)?", default=True):
        return
    backup = None
    if not store.dry_run:
        backup = make_backup(paths)
        console.print(f"[green]Backup created:[/] {backup}")
    else:
        download_images = False
        console.print("[bold yellow]DRY-RUN: no backups, recipe JSON writes, ingredient JSON writes, or image downloads will occur.[/]")
    initial_recipe_count = store.added_recipes
    initial_duplicate_count = store.duplicates
    initial_skipped_count = store.skipped
    total_errors = 0
    for key in active:
        if key == "themealdb":
            source = MealDBSource()
            converter = lambda raw: build_mealdb_record(raw, store.ingredient_state())
        elif key == "open_recipe_corpus":
            source = OpenRecipeCorpusSource()
            converter = lambda raw: build_orc_record(raw, store.ingredient_state())
        elif key == "recipe_pages":
            source = RecipePageSource()
            converter = lambda raw: build_jsonld_record(raw, str(raw.get("_page_url") or ""), store.ingredient_state())
        elif key == "remote_datasets":
            source = RemoteDatasetSource()
            converter = lambda raw: build_remote_dataset_record(raw, store.ingredient_state())
        else:
            source = LocalFileSource()
            converter = build_local_record
        console.rule(f"[bold bright_yellow]{source.label}[/]")
        source_added_before = store.added_recipes
        source_dupes_before = store.duplicates
        source_skipped_before = store.skipped
        seen_source_ids: set[str] = set()
        processed = 0
        last_saved_batch = store.added_recipes // SAVE_EVERY
        try:
            with Progress(SpinnerColumn(), TextColumn("[bold]{task.description}"), BarColumn(), TaskProgressColumn(), TimeElapsedColumn(), console=console) as progress:
                task = progress.add_task(f"Importing {source.label}", total=None)
                for raw in source.fetch(scopes[key], log_message):
                    processed += 1
                    try:
                        source_record_id = str(raw.get("idMeal") or raw.get("id") or "")
                        if source_record_id and source_record_id in seen_source_ids:
                            store.duplicates += 1
                            store.record_event(source.label, "duplicate", "repeated_source_id_within_current_batch",
                                               str(raw.get("name") or raw.get("title") or raw.get("strMeal") or ""),
                                               source_record_id)
                            progress.update(task, description=f"{source.label} · {processed} checked")
                            continue
                        if source_record_id:
                            seen_source_ids.add(source_record_id)
                        normalized = converter(raw)
                        if not normalized:
                            store.skipped += 1
                            store.record_event(source.label, "skipped", diagnose_unconverted_record(raw),
                                               str(raw.get("name") or raw.get("title") or raw.get("strMeal") or ""),
                                               str(raw.get("id") or raw.get("idMeal") or raw.get("recipe_id") or ""))
                        else:
                            store.ingest(normalized, download_images, log_message)
                        progress.update(task, description=f"{source.label} · {processed} checked · +{store.added_recipes - source_added_before}")
                        current_batch = store.added_recipes // SAVE_EVERY
                        if store.changed and current_batch > last_saved_batch:
                            store.save()
                            last_saved_batch = current_batch
                    except Exception as exc:
                        total_errors += 1
                        store.record_event(source.label, "error", f"{type(exc).__name__}: {exc}",
                                           str(raw.get("name") or raw.get("title") or ""),
                                           str(raw.get("id") or raw.get("idMeal") or ""))
                        log_message(f"[red]Record skipped due to error:[/] {exc}")
                progress.update(task, description=f"{source.label} complete")
        except KeyboardInterrupt:
            store.save()
            console.print("[yellow]Import interrupted. Current results were saved.[/]")
            break
        except Exception as exc:
            total_errors += 1
            store.record_event(source.label, "source_error", f"{type(exc).__name__}: {exc}")
            log_message(f"[red]{source.label} failed:[/] {exc}")
        console.print(
            f"[green]+{store.added_recipes - source_added_before} added[/]  "
            f"[yellow]{store.duplicates - source_dupes_before} duplicates[/]  "
            f"[red]{store.skipped - source_skipped_before} skipped[/]"
        )
        store.save()
    images_ok = images_failed = 0
    if download_images:
        images_ok, images_failed = run_image_downloads(store, log_message)
    if store.changed:
        store.save()
    audit_path = store.write_audit_report()
    console.print(Panel.fit(
        f"[bold green]Import finished[/]\n\n"
        f"New recipes: [green]{store.added_recipes - initial_recipe_count:,}[/]\n"
        f"Duplicates: [yellow]{store.duplicates - initial_duplicate_count:,}[/]\n"
        f"Skipped: [red]{store.skipped - initial_skipped_count:,}[/]\n"
        f"Images downloaded: [green]{images_ok:,}[/]  |  Image errors/skips: {images_failed:,}\n"
        f"Record errors: {total_errors:,}\n\n"
        f"Total recipes: {len(store.recipes):,}\nTotal ingredients: {len(store.ingredients):,}",
        title="IMPORT SUMMARY", border_style="green", padding=(1, 3)
    ))
    console.print(f"[dim]Backup:[/] {backup if backup else 'Not created (dry-run)'}")
    console.print(f"[dim]Recipes:[/] {paths.recipes}")
    console.print(f"[dim]Ingredients:[/] {paths.ingredients}")
    if audit_path:
        console.print(f"[bold cyan]Import diagnostics:[/] {audit_path}")
    Prompt.ask("Press Enter to return to dashboard")


def main() -> None:
    import argparse
    cli = argparse.ArgumentParser(description="Ntaybo multi-source recipe harvester")
    cli.add_argument("--dry-run", action="store_true", help="Fetch and validate records without writing recipe/ingredient JSON or downloading images")
    args = cli.parse_args()
    root = discover_project_root()
    if root == Path("/") or not (root / "kitchen-data-factory").exists():
        console.print(Panel("The Ntaybo project folder was not detected automatically.", border_style="yellow"))
        entered = Prompt.ask("Enter the Ntaybo repository root", default=str(Path.cwd()))
        root = Path(entered).expanduser().resolve()
    paths = Paths.from_root(root)
    if not args.dry_run:
        paths.recipes.parent.mkdir(parents=True, exist_ok=True)
        paths.ingredients.parent.mkdir(parents=True, exist_ok=True)
    store = ImportStore(paths, dry_run=args.dry_run)
    if args.dry_run:
        console.print("[bold yellow]DRY-RUN MODE ENABLED[/] — all imports are simulated; source data files will not be changed.")

    selected = {"themealdb": True, "open_recipe_corpus": True, "recipe_pages": False, "local_file": False, "remote_datasets": False}
    scopes: dict[str, dict[str, Any]] = {
        "themealdb": {"mode": "all"},
        "open_recipe_corpus": {"query": "", "max_recipes": 100, "language": "en"},
        "recipe_pages": {"target": ""},
        "local_file": {"path": ""},
        "remote_datasets": {"target": "", "cache_dir": str(paths.root / "kitchen-data-factory" / "data" / "import_cache" / "remote_datasets")},
    }
    download_images = False

    while True:
        make_dashboard(paths, store, selected, download_images, scopes)
        console.print("\n[bold bright_yellow]MAIN MENU[/]")
        console.print("[1] Toggle / select sources\n[2] Configure TheMealDB scope\n[3] Configure Open Recipe Corpus scope\n[4] Configure recipe website URL(s)\n[5] Configure local Ntaybo JSON/JSONL file\n[6] Configure remote dataset URL(s) [ZIP/JSON/JSONL/CSV]\n[7] Toggle image downloads\n[8] Start multi-source import\n[9] Open output folder\n[10] Exit")
        choice = Prompt.ask("Select", choices=[str(i) for i in range(1, 11)], default="8")
        if choice == "1":
            console.print("\n[bold cyan]Source selection[/]")
            console.print("[1] TheMealDB  [2] Open Recipe Corpus API  [3] Recipe webpages (JSON-LD)")
            console.print("[4] Local Ntaybo JSON/JSONL  [5] Remote datasets (ZIP/JSON/JSONL/CSV)")
            console.print("[6] Enable both online APIs  [7] Disable all sources")
            toggle = Prompt.ask("Choose", choices=["1", "2", "3", "4", "5", "6", "7", "0"], default="0")
            if toggle in ("1", "2", "3", "4", "5"):
                key = {"1": "themealdb", "2": "open_recipe_corpus", "3": "recipe_pages", "4": "local_file", "5": "remote_datasets"}[toggle]
                selected[key] = not selected[key]
            elif toggle == "6":
                selected.update(themealdb=True, open_recipe_corpus=True)
            elif toggle == "7":
                selected.update(themealdb=False, open_recipe_corpus=False, recipe_pages=False, local_file=False, remote_datasets=False)
        elif choice == "2":
            configure_mealdb(scopes["themealdb"])
        elif choice == "3":
            configure_orc(scopes["open_recipe_corpus"])
        elif choice == "4":
            configure_recipe_pages(scopes["recipe_pages"])
            selected["recipe_pages"] = True
        elif choice == "5":
            configure_local(scopes["local_file"])
            selected["local_file"] = True
        elif choice == "6":
            configure_remote_datasets(scopes["remote_datasets"])
            selected["remote_datasets"] = True
        elif choice == "7":
            download_images = not download_images
        elif choice == "8":
            run_import(paths, store, selected, scopes, download_images)
            store = ImportStore(paths, dry_run=args.dry_run)
        elif choice == "9":
            try:
                if os.name == "nt":
                    os.startfile(str(paths.recipes.parent))  # type: ignore[attr-defined]
                elif sys.platform == "darwin":
                    os.system(f'open "{paths.recipes.parent}"')
                else:
                    os.system(f'xdg-open "{paths.recipes.parent}" >/dev/null 2>&1')
            except Exception as exc:
                console.print(f"[red]Could not open folder:[/] {exc}")
                Prompt.ask("Press Enter")
        else:
            console.print("[bold]Ntaybo Recipe Data Factory closed.[/]")
            break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Stopped by user. Any completed source batch has been saved.[/]")
    except Exception as exc:
        console.print(Panel(f"[bold red]Fatal error[/]\n{exc}", border_style="red"))
        raise
