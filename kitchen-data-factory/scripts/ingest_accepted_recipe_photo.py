#!/usr/bin/env python3
"""Stage an explicitly accepted Wikimedia candidate for local Ntaybo review.

From repository root:
  python kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py prepare REC_ID CANDIDATE_ID
  python kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py install REC_ID CANDIDATE_ID
  python kitchen-data-factory/scripts/ingest_accepted_recipe_photo.py sql REC_ID

Every D1 query uses Wrangler --local. This tool never writes D1.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()
WEB = ROOT / "apps/web"
STAGE = ROOT / "kitchen-data-factory/data/recipe_images/ingestion_staging"
PUBLIC = WEB / "public/images/recipes"
CREDITS = PUBLIC / "credits.json"
API = "https://commons.wikimedia.org/w/api.php"
UA = "NtayboAcceptedPhotoIngestion/1.0 (https://github.com/chedi9/ntaybo)"
MAX_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000
UPLOAD_HOST = "upload.wikimedia.org"
LICENSES = {
    "cc0 1.0", "cc by 2.0", "cc by 2.5", "cc by 3.0", "cc by 4.0",
    "cc by-sa 2.0", "cc by-sa 2.5", "cc by-sa 3.0", "cc by-sa 4.0",
    "public domain", "public domain mark",
}
MIMES = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}


def ident(recipe: str, candidate: str | None = None):
    if not re.fullmatch(r"[a-z0-9_-]{1,100}", recipe, re.I):
        raise ValueError("Invalid recipe ID.")
    if candidate is not None and not re.fullmatch(r"[1-9][0-9]{0,11}", candidate):
        raise ValueError("Candidate ID must be a positive integer.")
    return recipe, int(candidate) if candidate is not None else None


def d1(sql: str):
    p = subprocess.run(
        ["npx", "wrangler", "d1", "execute", "ntaybo-db", "--local", "--json", "--command", sql],
        cwd=WEB, text=True, capture_output=True,
    )
    if p.returncode:
        raise RuntimeError("Local D1 read failed: " + (p.stderr or p.stdout)[-1500:])
    try:
        payload = json.loads(p.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Could not parse Wrangler --json output.") from exc

    def rows(obj):
        if isinstance(obj, dict):
            if isinstance(obj.get("results"), list):
                return obj["results"]
            for v in obj.values():
                found = rows(v)
                if found is not None:
                    return found
        if isinstance(obj, list):
            for v in obj:
                found = rows(v)
                if found is not None:
                    return found
        return None
    found = rows(payload)
    if found is None:
        raise RuntimeError("Wrangler output contains no results array.")
    return found


def q(value: str):
    return "'" + value.replace("'", "''") + "'"


def accepted(recipe: str, cid: int):
    rows = d1(
        "SELECT id, recipe_id, provider, file_title, file_page_url, original_url, "
        "artist, credit, license_name, license_url, mime_type, width, height, review_status "
        f"FROM recipe_image_review_candidates WHERE id={cid} AND recipe_id={q(recipe)} LIMIT 1"
    )
    if len(rows) != 1 or rows[0].get("review_status") != "accepted":
        raise ValueError("Candidate is not recorded as accepted for this recipe in local D1.")
    c = rows[0]
    if c.get("provider") != "wikimedia_commons":
        raise ValueError("Unsupported candidate provider.")
    r = d1(f"SELECT image_reference FROM recipes WHERE id={q(recipe)} LIMIT 1")
    if len(r) != 1:
        raise ValueError("Recipe not found in local D1.")
    if r[0].get("image_reference"):
        raise ValueError("Recipe already has an image; refusing to overwrite.")
    return c


def plain(value):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", value or "")).split())


def commons_metadata(title: str):
    if not title.startswith("File:") or len(title) > 500:
        raise ValueError("Invalid Commons file title.")
    params = urllib.parse.urlencode({
        "action": "query", "format": "json", "formatversion": 2,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "titles": title,
    })
    req = urllib.request.Request(API + "?" + params, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as response:
        if response.status != 200:
            raise ValueError(f"Commons metadata HTTP {response.status}.")
        data = json.loads(response.read(2 * 1024 * 1024))
    pages = data.get("query", {}).get("pages", [])
    if len(pages) != 1 or pages[0].get("title") != title:
        raise ValueError("Commons no longer returns the exact reviewed title.")
    infos = pages[0].get("imageinfo") or []
    if len(infos) != 1:
        raise ValueError("Commons image metadata is unavailable.")
    i = infos[0]
    m = i.get("extmetadata") or {}
    def field(k):
        return plain((m.get(k) or {}).get("value"))
    return {
        "title": pages[0]["title"], "url": i.get("url", ""),
        "page": i.get("descriptionurl", ""), "mime": i.get("mime", ""),
        "size": int(i.get("size") or 0), "width": int(i.get("width") or 0),
        "height": int(i.get("height") or 0), "license": field("LicenseShortName"),
        "license_url": field("LicenseUrl"), "artist": field("Artist"),
        "credit": field("Credit"), "description": field("ImageDescription")[:1000],
        "date": field("DateTimeOriginal") or field("DateTime"),
    }


def license_ok(item):
    name = re.sub(r"\s+", " ", item["license"].strip().lower())
    parsed = urllib.parse.urlparse(item["license_url"])
    if name not in LICENSES or parsed.scheme != "https" or parsed.hostname not in {
        "creativecommons.org", "www.creativecommons.org", "commons.wikimedia.org"
    }:
        return False
    return not name.startswith("cc by") or bool(item["artist"])


def verify_metadata(c, m):
    if m["title"] != c["file_title"] or m["page"] != c["file_page_url"]:
        raise ValueError("Commons file identity/source page changed; re-review required.")
    u = urllib.parse.urlparse(m["url"])
    if u.scheme != "https" or u.hostname != UPLOAD_HOST or m["url"] != c["original_url"]:
        raise ValueError("Original upload URL changed or is not on the approved host.")
    if m["mime"] not in MIMES or m["mime"] != c["mime_type"]:
        raise ValueError("Unsupported or changed source MIME type.")
    if not 0 < m["size"] <= MAX_BYTES or m["width"] < 320 or m["height"] < 240:
        raise ValueError("Source size/dimensions are outside the allowed limits.")
    if not license_ok(m):
        raise ValueError("Current per-file license or creator metadata is not allowed.")
    if m["license"] != c["license_name"] or m["license_url"] != c["license_url"] or m["artist"] != (c.get("artist") or ""):
        raise ValueError("License or creator metadata changed since review.")


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlparse(req.full_url), urllib.parse.urlparse(newurl)
        if old.hostname != UPLOAD_HOST or new.hostname != UPLOAD_HOST or new.scheme != "https":
            raise urllib.error.HTTPError(newurl, code, "Non-approved redirect refused", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(m):
    u = urllib.parse.urlparse(m["url"])
    if u.scheme != "https" or u.hostname != UPLOAD_HOST:
        raise ValueError("Download URL is not an approved HTTPS Wikimedia upload URL.")
    opener = urllib.request.build_opener(SafeRedirect())
    req = urllib.request.Request(m["url"], headers={"User-Agent": UA, "Accept": m["mime"]})
    with opener.open(req, timeout=60) as response:
        final = urllib.parse.urlparse(response.geturl())
        if response.status != 200 or final.scheme != "https" or final.hostname != UPLOAD_HOST:
            raise ValueError("Download response or final host failed validation.")
        if response.headers.get_content_type().lower() != m["mime"]:
            raise ValueError("Download Content-Type does not match Commons metadata.")
        declared = response.headers.get("Content-Length")
        if declared and int(declared) > MAX_BYTES:
            raise ValueError("Download exceeds 20 MiB.")
        data = response.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES or len(data) != m["size"]:
        raise ValueError("Downloaded byte count is invalid or differs from Commons metadata.")
    return data


def make_variants(raw, mime):
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise RuntimeError("Install Pillow first: python -m pip install Pillow") from exc
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    with Image.open(io.BytesIO(raw)) as im:
        if im.format != MIMES[mime] or im.width * im.height > MAX_PIXELS or im.width < 320 or im.height < 240:
            raise ValueError("Image signature, dimensions, or pixel count failed validation.")
        im.verify()
    out, details = {}, {}
    with Image.open(io.BytesIO(raw)) as im:
        image = ImageOps.exif_transpose(im).convert("RGB")
        for width, height, limit in ((480, 360, 60000), (960, 720, 150000)):
            fitted = ImageOps.fit(image, (width, height), method=Image.Resampling.LANCZOS)
            encoded = None
            for quality in range(84, 34, -5):
                buf = io.BytesIO()
                fitted.save(buf, "WEBP", quality=quality, method=6)
                if len(buf.getvalue()) <= limit:
                    encoded = buf.getvalue()
                    break
            if encoded is None:
                raise ValueError(f"Could not meet WebP byte limit for {width}px output.")
            out[str(width)] = encoded
            details[str(width)] = {
                "width": width, "height": height, "bytes": len(encoded),
                "sha256": hashlib.sha256(encoded).hexdigest(),
            }
    return out, details


def folder(recipe, cid):
    return STAGE / f"{recipe}-candidate-{cid}"


def prepare(recipe, cid):
    c = accepted(recipe, cid)
    m = commons_metadata(c["file_title"])
    verify_metadata(c, m)
    raw = download(m)
    variants, outputs = make_variants(raw, m["mime"])
    dest = folder(recipe, cid)
    if dest.exists():
        raise FileExistsError(f"Staging directory exists; inspect it instead of overwriting: {dest}")
    dest.mkdir(parents=True)
    for width, data in variants.items():
        (dest / f"{recipe}-{width}.webp").write_bytes(data)
    record = {
        "recipe_id": recipe, "candidate_id": cid, "commons_file": m["title"],
        "source_page": m["page"], "original_url": m["url"], "author": m["artist"],
        "credit": m["credit"], "license": m["license"], "license_url": m["license_url"],
        "description": m["description"], "source_date": m["date"], "source_mime": m["mime"],
        "source_bytes": len(raw), "source_width": m["width"], "source_height": m["height"],
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "changes": "cropped to 4:3, resized, converted to WebP",
        "outputs": outputs, "staged_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (dest / "review.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Staged for private review: {dest}")
    print("Inspect both WebP files and review.json. No public assets, credits, or D1 rows changed.")


def install(recipe, cid):
    # Re-check durable acceptance and current recipe image state at install time.
    candidate = accepted(recipe, cid)
    dest = folder(recipe, cid)
    record = json.loads((dest / "review.json").read_text(encoding="utf-8"))
    if record.get("recipe_id") != recipe or record.get("candidate_id") != cid:
        raise ValueError("Staged package does not match the requested candidate.")
    if (record.get("commons_file") != candidate.get("file_title")
            or record.get("source_page") != candidate.get("file_page_url")
            or record.get("original_url") != candidate.get("original_url")
            or record.get("license") != candidate.get("license_name")
            or record.get("license_url") != candidate.get("license_url")):
        raise ValueError("Staged package no longer matches the accepted D1 candidate.")
    if not license_ok({"license": record["license"], "license_url": record["license_url"], "artist": record["author"]}):
        raise ValueError("Staged attribution/license is not allowed.")
    if not record.get("author") and not record.get("credit"):
        raise ValueError("Attribution requires an author or credit.")
    credits = json.loads(CREDITS.read_text(encoding="utf-8")) if CREDITS.exists() else {}
    if recipe in credits:
        raise ValueError("credits.json already has this recipe; refusing overwrite.")
    files = {}
    for width in ("480", "960"):
        src = dest / f"{recipe}-{width}.webp"
        target = PUBLIC / src.name
        if not src.is_file() or target.exists():
            raise ValueError(f"Missing staged image or public target already exists: {target}")
        if hashlib.sha256(src.read_bytes()).hexdigest() != record["outputs"][width]["sha256"]:
            raise ValueError(f"Staged image hash mismatch: {src}")
        files[width] = src
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for width, src in files.items():
        (PUBLIC / src.name).write_bytes(src.read_bytes())
    outputs = {
        w: {"path": f"/images/recipes/{recipe}-{w}.webp", "bytes": record["outputs"][w]["bytes"],
            "width": int(w), "height": 360 if w == "480" else 720}
        for w in ("480", "960")
    }
    credits[recipe] = {
        "commons_file": record["commons_file"], "author": record["author"], "credit": record["credit"],
        "license": record["license"], "license_url": record["license_url"],
        "source_page": record["source_page"], "description": record["description"],
        "source_date": record["source_date"], "changes": record["changes"],
        "outputs": outputs, "review_candidate_id": cid, "source_sha256": record["source_sha256"],
    }
    tmp = CREDITS.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(credits, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(CREDITS)
    print(f"Installed local public assets and attribution: {PUBLIC}")
    print("No recipe D1 fields were changed. Use 'sql' for a separate, reviewable link statement.")


def print_sql(recipe):
    credits = json.loads(CREDITS.read_text(encoding="utf-8"))
    rec = credits.get(recipe)
    if not rec:
        raise ValueError("No installed attribution record for this recipe.")
    path = rec.get("outputs", {}).get("960", {}).get("path")
    page, license_name = rec.get("source_page"), rec.get("license")
    author = rec.get("author") or rec.get("credit")
    if not all(isinstance(v, str) and v for v in (path, page, license_name, author)):
        raise ValueError("Attribution record is incomplete.")
    source = f"{author}, {page} ({rec.get('changes', 'optimized WebP')})"
    print("-- Prints SQL only. Review and apply separately to LOCAL D1 if explicitly desired.")
    print("UPDATE recipes SET "
          f"image_reference={q(path)}, image_source={q(source)}, image_license={q(license_name)} "
          f"WHERE id={q(recipe)} AND (image_reference IS NULL OR image_reference='');")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("prepare", "install"):
        sp = sub.add_parser(name)
        sp.add_argument("recipe_id")
        sp.add_argument("candidate_id")
    sp = sub.add_parser("sql")
    sp.add_argument("recipe_id")
    args = p.parse_args()
    if not (ROOT / ".git").is_dir() or not (WEB / "wrangler.jsonc").is_file():
        p.error("Run from the Ntaybo repository root.")
    try:
        if args.command in {"prepare", "install"}:
            recipe, cid = ident(args.recipe_id, args.candidate_id)
            (prepare if args.command == "prepare" else install)(recipe, cid)
        else:
            recipe, _ = ident(args.recipe_id)
            print_sql(recipe)
    except (ValueError, FileNotFoundError, FileExistsError, RuntimeError,
            urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError,
            subprocess.SubprocessError) as exc:
        p.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
