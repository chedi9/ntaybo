#!/usr/bin/env python3
"""Find, review, and locally optimize openly licensed Ntaybo recipe photos.

Run from the repository root:
  python kitchen-data-factory/scripts/source_recipe_photos.py search
  python kitchen-data-factory/scripts/source_recipe_photos.py search rec_new_dish --query "dish name"
  python kitchen-data-factory/scripts/source_recipe_photos.py pick rec_brik_thon "File:Exact filename.jpg"
  python kitchen-data-factory/scripts/source_recipe_photos.py sql

Search results are candidates, never automatic selections. Inspect the generated
HTML review page, open each Commons source page, and choose an accurate photo.
The SQL command only prints statements; it never connects to or changes D1.

Requires Pillow: python -m pip install Pillow
Uses the free Wikimedia Commons MediaWiki API. No API key or paid service.
"""
from __future__ import annotations

import argparse
import html
import io
import json
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "NtayboRecipePhotoSourcing/1.1 (https://github.com/chedi9/ntaybo)"
ROOT = Path.cwd()
REVIEW = ROOT / "kitchen-data-factory/data/recipe_images/review"
PUBLIC = ROOT / "apps/web/public/images/recipes"
CREDITS = PUBLIC / "credits.json"
MIN_WIDTH = 960
MAX_DOWNLOAD_BYTES = 20 * 1024 * 1024
ALLOWED_LICENSES = {
    "cc0 1.0",
    "cc by 2.0", "cc by 2.5", "cc by 3.0", "cc by 4.0",
    "cc by-sa 2.0", "cc by-sa 2.5", "cc by-sa 3.0", "cc by-sa 4.0",
    "public domain", "public domain mark",
}
RECIPE_QUERIES = {
    "rec_brik_thon": ["brik tunisien", "Tunisian brik", "بريك تونسي"],
    "rec_ojja_simple": ["ojja tunisienne", "Tunisian ojja", "عجة تونسية"],
    "rec_makrouna_harissa_ton": ["makrouna tunisienne", "Tunisian pasta", "مقرونة تونسية"],
    "rec_shakshouka_potato": ["shakshouka tunisienne", "Tunisian shakshouka", "شكشوكة تونسية"],
}


def fetch(url: str, *, attempts: int = 4) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(attempts):
        try:
            with urlopen(request, timeout=60) as response:
                data = response.read(MAX_DOWNLOAD_BYTES + 1)
                if len(data) > MAX_DOWNLOAD_BYTES:
                    raise ValueError(f"Download exceeds {MAX_DOWNLOAD_BYTES // (1024 * 1024)} MiB limit")
                return data
        except HTTPError as exc:
            if exc.code == 429 and attempt + 1 < attempts:
                time.sleep(5 * (attempt + 1))
                continue
            raise
        except URLError:
            if attempt + 1 >= attempts:
                raise
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("Download retry loop ended unexpectedly")


def plain(value: str | None) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", value or "")).split())


def api_query(params: dict, thumb_width: int) -> list[dict]:
    request_params = {
        **params,
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": thumb_width,
    }
    payload = json.loads(fetch(f"{API}?{urlencode(request_params)}"))
    pages = payload.get("query", {}).get("pages", [])
    if isinstance(pages, dict):
        pages = list(pages.values())

    results = []
    for page in pages:
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        metadata = info.get("extmetadata") or {}

        def field(key: str) -> str:
            value = metadata.get(key) or {}
            return plain(value.get("value"))

        results.append({
            "title": page.get("title", ""),
            "width": int(info.get("width") or 0),
            "height": int(info.get("height") or 0),
            "mime": info.get("mime", ""),
            "thumb": info.get("thumburl") or info.get("url", ""),
            "page": info.get("descriptionurl", ""),
            "license": field("LicenseShortName"),
            "license_url": field("LicenseUrl"),
            "author": field("Artist"),
            "credit": field("Credit"),
            "description": field("ImageDescription")[:500],
            "date": field("DateTimeOriginal") or field("DateTime"),
        })
    return results


def normalized_license(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def license_is_allowed(item: dict) -> bool:
    license_name = normalized_license(item.get("license", ""))
    if license_name not in ALLOWED_LICENSES:
        return False
    if not item.get("license_url") or not item.get("page"):
        return False
    if license_name.startswith("cc by") and not item.get("author"):
        return False
    return True


def usable(item: dict) -> bool:
    return (
        license_is_allowed(item)
        and item.get("width", 0) >= MIN_WIDTH
        and item.get("mime") in {"image/jpeg", "image/png", "image/webp"}
        and bool(item.get("thumb"))
    )


def safe_slug(value: str) -> str:
    if not re.fullmatch(r"[a-z0-9_-]+", value, re.IGNORECASE):
        raise ValueError("Recipe ID must contain only letters, numbers, underscores, or hyphens")
    return value


def search(recipe_ids: list[str], extra_queries: list[str] | None) -> None:
    ids = recipe_ids or list(RECIPE_QUERIES)
    sections = []
    total = 0

    for recipe_id in ids:
        safe_slug(recipe_id)
        terms = extra_queries or RECIPE_QUERIES.get(recipe_id)
        if not terms:
            raise ValueError(f"No default query for {recipe_id}; pass --query \"dish name\"")
        folder = REVIEW / recipe_id
        folder.mkdir(parents=True, exist_ok=True)
        seen: set[str] = set()
        cards = []

        for term in terms:
            results = api_query({
                "generator": "search",
                "gsrnamespace": 6,
                "gsrlimit": 30,
                "gsrsearch": f"{term} filetype:bitmap",
            }, 640)
            for item in results:
                title = item["title"]
                if title in seen or not usable(item):
                    continue
                seen.add(title)
                try:
                    image_bytes = fetch(item["thumb"])
                    # Validate that the returned bytes are a decodable image.
                    from PIL import Image
                    with Image.open(io.BytesIO(image_bytes)) as image:
                        image.verify()
                except Exception as exc:
                    print(f"Skipping {title}: image validation failed ({exc})", file=sys.stderr)
                    continue

                extension = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[item["mime"]]
                filename = f"{len(cards) + 1:02d}.{extension}"
                (folder / filename).write_bytes(image_bytes)
                safe = {key: html.escape(str(item.get(key, ""))) for key in
                        ("title", "license", "author", "description", "page", "license_url")}
                cards.append(
                    f'<figure><img loading="lazy" src="{recipe_id}/{filename}" alt="">'
                    f'<figcaption><strong>{safe["title"]}</strong><br>'
                    f'{safe["license"]} · {safe["author"]}<br>'
                    f'{safe["description"]}<br>'
                    f'<a href="{safe["page"]}" target="_blank" rel="noopener">Commons source page</a>'
                    f' · <a href="{safe["license_url"]}" target="_blank" rel="noopener">license</a>'
                    f'</figcaption></figure>'
                )
                time.sleep(0.3)

        total += len(cards)
        sections.append(
            f'<h2>{html.escape(recipe_id)} — {len(cards)} candidates</h2>'
            f'<div class="cards">{"".join(cards) or "<p>No qualifying candidates found.</p>"}</div>'
        )
        print(f"{recipe_id}: {len(cards)} qualifying candidates")

    REVIEW.mkdir(parents=True, exist_ok=True)
    page = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Ntaybo photo review</title><style>'
        'body{font:16px system-ui,sans-serif;margin:24px;background:#f6f5f1;color:#242424}'
        '.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px}'
        'figure{margin:0;padding:12px;background:white;border-radius:12px}'
        'img{width:100%;height:190px;object-fit:contain;background:#eee}'
        'figcaption{font-size:13px;line-height:1.5;overflow-wrap:anywhere}'
        'a{color:#155e75}</style><h1>Ntaybo — photo candidates</h1>'
        '<p>Review each source and license. Search results are not automatic approvals.</p>'
        + "".join(sections) + "</html>"
    )
    (REVIEW / "index.html").write_text(page, encoding="utf-8")
    print(f"Total: {total} candidates")
    print(f"Review page: {REVIEW / 'index.html'}")


def pick(recipe_id: str, title: str) -> None:
    from PIL import Image, ImageOps

    safe_slug(recipe_id)
    if not title.startswith("File:"):
        raise ValueError('Use the exact Commons title, including the "File:" prefix')
    found = api_query({"titles": title}, 1920)
    if not found or found[0].get("title") != title:
        raise ValueError("Commons did not return the exact requested file")
    item = found[0]
    if not usable(item):
        raise ValueError(
            "Refused: image is too small/unsupported or its license, source, or required author metadata is missing/unsupported"
        )

    raw = fetch(item["thumb"])
    with Image.open(io.BytesIO(raw)) as opened:
        opened.verify()
    with Image.open(io.BytesIO(raw)) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")

    PUBLIC.mkdir(parents=True, exist_ok=True)
    outputs = {}
    for width, height, limit in ((480, 360, 60_000), (960, 720, 150_000)):
        resized = ImageOps.fit(image, (width, height), method=Image.Resampling.LANCZOS)
        encoded = None
        for quality in range(84, 34, -5):
            buffer = io.BytesIO()
            resized.save(buffer, "WEBP", quality=quality, method=6)
            if buffer.tell() <= limit:
                encoded = buffer.getvalue()
                break
        if encoded is None:
            raise ValueError(f"Could not meet {limit // 1000} KB target for {width}px image")
        output = PUBLIC / f"{recipe_id}-{width}.webp"
        output.write_bytes(encoded)
        outputs[str(width)] = {
            "path": f"/images/recipes/{output.name}",
            "bytes": len(encoded),
            "width": width,
            "height": height,
        }
        print(f"{output}: {len(encoded) // 1000} KB")

    credits = {}
    if CREDITS.exists():
        credits = json.loads(CREDITS.read_text(encoding="utf-8"))
    credits[recipe_id] = {
        "commons_file": item["title"],
        "author": item["author"],
        "credit": item["credit"],
        "license": item["license"],
        "license_url": item["license_url"],
        "source_page": item["page"],
        "description": item["description"],
        "source_date": item["date"],
        "changes": "cropped to 4:3, resized, converted to WebP",
        "outputs": outputs,
    }
    CREDITS.write_text(json.dumps(credits, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Attribution recorded in {CREDITS}")
    print("Review the image and credit record before referencing it in recipe data.")


def print_sql() -> None:
    if not CREDITS.exists():
        raise FileNotFoundError(f"No attribution manifest found at {CREDITS}")
    credits = json.loads(CREDITS.read_text(encoding="utf-8"))

    def quote(value: str) -> str:
        return "'" + value.replace("'", "''") + "'"

    for recipe_id, record in sorted(credits.items()):
        source = (
            f'{record.get("author") or record.get("credit") or "Public domain"}, '
            f'{record["source_page"]} (cropped to 4:3, resized, converted to WebP)'
        )
        image_ref = record["outputs"]["960"]["path"]
        print(
            "UPDATE recipes SET "
            f"image_reference = {quote(image_ref)}, "
            f"image_source = {quote(source)}, "
            f"image_license = {quote(record['license'])} "
            f"WHERE id = {quote(recipe_id)};"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    search_parser = commands.add_parser("search", help="find candidates and build a local review page")
    search_parser.add_argument("recipe_ids", nargs="*")
    search_parser.add_argument("--query", action="append", help="search phrase; may be repeated")

    pick_parser = commands.add_parser("pick", help="download and optimize one reviewed Commons file")
    pick_parser.add_argument("recipe_id")
    pick_parser.add_argument("title", help='exact Commons file title, e.g. "File:Example.jpg"')

    commands.add_parser("sql", help="print SQL updates; does not execute them")
    args = parser.parse_args()

    if not (ROOT / "apps/web").is_dir():
        parser.error("Run this command from the Ntaybo repository root")

    try:
        if args.command == "search":
            search(args.recipe_ids, args.query)
        elif args.command == "pick":
            pick(args.recipe_id, args.title)
        else:
            print_sql()
    except (ValueError, FileNotFoundError, HTTPError, URLError, json.JSONDecodeError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
