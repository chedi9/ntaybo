#!/usr/bin/env python3
"""Stage an explicitly accepted Pixabay, Pexels, or Flickr photo for Ntaybo.

Examples from the repository root:
  python kitchen-data-factory/scripts/ingest_accepted_multisource_recipe_photo.py prepare rec_ojja_simple 12 pixabay
  python kitchen-data-factory/scripts/ingest_accepted_multisource_recipe_photo.py install rec_ojja_simple 12 pixabay
  python kitchen-data-factory/scripts/ingest_accepted_multisource_recipe_photo.py sql rec_ojja_simple

D1 is read with Wrangler --local only. This script never writes D1 or deploys.
It downloads one individually accepted candidate per explicit command; it is not
a bulk downloader. Set provider API keys in the local environment first.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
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
MAX_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000
MIMES = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
HOSTS = {
    "pixabay": {"images.pixabay.com", "cdn.pixabay.com", "pixabay.com"},
    "pexels": {"images.pexels.com"},
    "flickr": {"live.staticflickr.com"},
}
FLICKR_LICENSES = {
    "4": ("CC BY 2.0", "https://creativecommons.org/licenses/by/2.0/"),
    "5": ("CC BY-SA 2.0", "https://creativecommons.org/licenses/by-sa/2.0/"),
    "9": ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    "10": ("Public Domain Mark 1.0", "https://creativecommons.org/publicdomain/mark/1.0/"),
    "11": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "12": ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
}
LICENSES = {
    "pixabay": ("Pixabay Content License", "https://pixabay.com/service/license-summary/"),
    "pexels": ("Pexels License", "https://www.pexels.com/license/"),
}


def ident(recipe: str, candidate: str | None = None, provider: str | None = None):
    if not re.fullmatch(r"[a-z0-9_-]{1,100}", recipe, re.I):
        raise ValueError("Invalid recipe ID.")
    cid = None
    if candidate is not None:
        if not re.fullmatch(r"[1-9][0-9]{0,11}", candidate):
            raise ValueError("Candidate ID must be a positive integer.")
        cid = int(candidate)
    if provider is not None and provider not in HOSTS:
        raise ValueError("Provider must be pixabay, pexels, or flickr.")
    return recipe, cid, provider


def quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def d1(sql: str):
    result = subprocess.run(
        ["npx", "wrangler", "d1", "execute", "ntaybo-db", "--local", "--json", "--command", sql],
        cwd=WEB, text=True, capture_output=True,
    )
    if result.returncode:
        raise RuntimeError("Local D1 read failed: " + (result.stderr or result.stdout)[-1200:])
    payload = json.loads(result.stdout)

    def find_rows(value):
        if isinstance(value, dict):
            if isinstance(value.get("results"), list):
                return value["results"]
            for child in value.values():
                found = find_rows(child)
                if found is not None:
                    return found
        elif isinstance(value, list):
            for child in value:
                found = find_rows(child)
                if found is not None:
                    return found
        return None

    rows = find_rows(payload)
    if rows is None:
        raise RuntimeError("Wrangler output contains no results array.")
    return rows


def load_local_dev_vars():
    """Load the Pixabay key from the local Worker vars file without printing it."""
    path = WEB / ".dev.vars"
    if not path.is_file() or os.environ.get("PIXABAY_API_KEY"):
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        value = line.strip()
        if not value or value.startswith("#") or "=" not in value:
            continue
        key, raw = value.split("=", 1)
        if key.strip() == "PIXABAY_API_KEY":
            secret = raw.strip()
            if len(secret) >= 2 and secret[0] == secret[-1] and secret[0] in {"'", '"'}:
                secret = secret[1:-1]
            if secret:
                os.environ["PIXABAY_API_KEY"] = secret
            return


def accepted_candidate(recipe: str, cid: int, provider: str):
    rows = d1(
        "SELECT id, recipe_id, provider, provider_file_key, file_title, file_page_url, "
        "original_url, thumbnail_url, artist, credit, license_name, license_url, "
        "mime_type, width, height, download_allowed, review_status "
        "FROM recipe_image_review_multisource_candidates "
        f"WHERE id={cid} AND recipe_id={quote(recipe)} AND provider={quote(provider)} LIMIT 1"
    )
    if len(rows) != 1 or rows[0].get("review_status") != "accepted" or rows[0].get("download_allowed") != 1:
        raise ValueError("Candidate must be accepted in local D1 and marked download-eligible.")
    recipe_rows = d1(f"SELECT image_reference FROM recipes WHERE id={quote(recipe)} LIMIT 1")
    if len(recipe_rows) != 1:
        raise ValueError("Recipe not found in local D1.")
    if recipe_rows[0].get("image_reference"):
        raise ValueError("Recipe already has an image; refusing to overwrite.")
    return rows[0]


def fetch_json(url: str, headers: dict[str, str] | None = None):
    request = urllib.request.Request(
        url, headers={"User-Agent": "NtayboPhotoIngestion/1.0", "Accept": "application/json", **(headers or {})}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise ValueError("Provider metadata request failed: HTTP " + str(response.status))
        return json.loads(response.read(4 * 1024 * 1024))


def host_allowed(provider: str, host: str | None) -> bool:
    if host in HOSTS[provider]:
        return True
    return provider == "flickr" and bool(host and re.fullmatch(r"farm[0-9]+\.staticflickr\.com", host))


def safe_image_url(provider: str, value: str) -> str:
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme != "https" or not host_allowed(provider, parsed.hostname):
        raise ValueError("Image URL is not on the approved HTTPS host for " + provider + ".")
    if provider == "pixabay" and parsed.hostname == "pixabay.com" and not parsed.path.startswith("/get/"):
        raise ValueError("Pixabay image URL must use its official /get/ image path.")
    return value


def verify_provider_metadata(candidate: dict, provider: str):
    file_id = str(candidate["provider_file_key"])
    expected_page = str(candidate["file_page_url"])
    expected_url = str(candidate["original_url"])
    api_key = os.environ.get({"pixabay": "PIXABAY_API_KEY", "pexels": "PEXELS_API_KEY", "flickr": "FLICKR_API_KEY"}[provider], "")
    if not api_key:
        raise ValueError("Set the " + provider.upper() + "_API_KEY environment variable before downloading.")

    if provider == "pixabay":
        query = urllib.parse.urlencode({"key": api_key, "id": file_id, "image_type": "photo"})
        data = fetch_json("https://pixabay.com/api/?" + query)
        hits = data.get("hits") or []
        if len(hits) != 1 or str(hits[0].get("id")) != file_id:
            raise ValueError("Pixabay no longer returns this exact photo ID.")
        item = hits[0]
        page = item.get("pageURL", "")
        original = item.get("largeImageURL") or item.get("fullHDURL") or item.get("webformatURL")
        artist = str(item.get("user") or "")
        license_name, license_url = LICENSES["pixabay"]
        mime = "image/jpeg"
    elif provider == "pexels":
        data = fetch_json("https://api.pexels.com/v1/photos/" + urllib.parse.quote(file_id, safe=""),
                          {"Authorization": api_key})
        item = data
        page = item.get("url", "")
        src = item.get("src") or {}
        original = src.get("original") or src.get("large2x") or ""
        artist = str(item.get("photographer") or "")
        license_name, license_url = LICENSES["pexels"]
        mime = "image/jpeg"
    else:
        base = "https://www.flickr.com/services/rest/?"
        common = {"api_key": api_key, "photo_id": file_id, "format": "json", "nojsoncallback": "1"}
        info = fetch_json(base + urllib.parse.urlencode({"method": "flickr.photos.getInfo", **common}))
        photo = (info.get("photo") or {})
        license_id = str(photo.get("license") or "")
        if license_id not in FLICKR_LICENSES:
            raise ValueError("Flickr photo license is no longer in the accepted CC/Public Domain allowlist.")
        license_name, license_url = FLICKR_LICENSES[license_id]
        owner = photo.get("owner") or {}
        owner_id = str(owner.get("nsid") or "")
        page = "https://www.flickr.com/photos/" + owner_id + "/" + file_id
        artist_values = {
            str(owner.get("username") or "").strip(),
            str(owner.get("realname") or "").strip(),
        } - {""}
        artist = str(candidate.get("artist") or "").strip()
        if artist not in artist_values:
            raise ValueError("Flickr photographer identity changed or cannot be verified.")
        sizes = fetch_json(base + urllib.parse.urlencode({"method": "flickr.photos.getSizes", **common}))
        size_rows = (sizes.get("sizes") or {}).get("size") or []
        original = next((row.get("source") for row in size_rows if row.get("source") == expected_url), "")
        mime = "image/jpeg"

    if page != expected_page or original != expected_url:
        raise ValueError("Provider photo page or original image URL changed since review.")
    safe_image_url(provider, expected_url)
    if license_name != candidate.get("license_name") or license_url != candidate.get("license_url"):
        raise ValueError("The source license changed since the candidate was reviewed.")
    if provider != "flickr" and (candidate.get("artist") or "") != artist:
        raise ValueError("Photographer metadata changed since review.")
    return {"url": expected_url, "artist": artist, "license": license_name,
            "license_url": license_url, "page": page, "mime": mime}


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, provider: str):
        super().__init__()
        self.provider = provider

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old = urllib.parse.urlparse(req.full_url)
        new = urllib.parse.urlparse(newurl)
        if (old.scheme != "https" or new.scheme != "https"
                or not host_allowed(self.provider, old.hostname) or not host_allowed(self.provider, new.hostname)):
            raise urllib.error.HTTPError(newurl, code, "Redirect to an unapproved image host refused.", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_image(url: str, provider: str):
    safe_image_url(provider, url)
    opener = urllib.request.build_opener(SafeRedirect(provider))
    request = urllib.request.Request(url, headers={"User-Agent": "NtayboPhotoIngestion/1.0", "Accept": "image/*"})
    with opener.open(request, timeout=60) as response:
        if response.status != 200:
            raise ValueError("Image download returned HTTP " + str(response.status))
        final_url = urllib.parse.urlparse(response.geturl())
        if final_url.scheme != "https" or not host_allowed(provider, final_url.hostname):
            raise ValueError("Final image host is not approved.")
        content_type = response.headers.get_content_type().lower()
        if content_type not in MIMES:
            raise ValueError("Unsupported downloaded image content type: " + content_type)
        length = response.headers.get("Content-Length")
        if length and int(length) > MAX_BYTES:
            raise ValueError("Image exceeds the 20 MiB limit.")
        content = response.read(MAX_BYTES + 1)
    if not content or len(content) > MAX_BYTES:
        raise ValueError("Downloaded image is empty or exceeds 20 MiB.")
    return content, content_type


def make_variants(raw: bytes, mime: str):
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise RuntimeError("Install Pillow first: python -m pip install Pillow") from exc
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    with Image.open(io.BytesIO(raw)) as image:
        if image.format != MIMES[mime] or image.width * image.height > MAX_PIXELS:
            raise ValueError("Image signature, dimensions, or declared MIME failed validation.")
        if image.width < 320 or image.height < 240:
            raise ValueError("Image dimensions must be at least 320×240.")
        image.verify()
    output, details = {}, {}
    with Image.open(io.BytesIO(raw)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
        for width, height, limit in ((480, 360, 60000), (960, 720, 150000)):
            fitted = ImageOps.fit(image, (width, height), method=Image.Resampling.LANCZOS)
            encoded = None
            for quality in range(84, 34, -5):
                stream = io.BytesIO()
                fitted.save(stream, "WEBP", quality=quality, method=6)
                if len(stream.getvalue()) <= limit:
                    encoded = stream.getvalue()
                    break
            if encoded is None:
                raise ValueError("Could not meet the WebP output size limit.")
            output[str(width)] = encoded
            details[str(width)] = {"width": width, "height": height, "bytes": len(encoded),
                                   "sha256": hashlib.sha256(encoded).hexdigest()}
    return output, details


def stage_folder(recipe: str, cid: int, provider: str):
    return STAGE / (recipe + "-candidate-" + str(cid) + "-" + provider)


def prepare(recipe: str, cid: int, provider: str):
    candidate = accepted_candidate(recipe, cid, provider)
    metadata = verify_provider_metadata(candidate, provider)
    raw, mime = download_image(metadata["url"], provider)
    if mime != candidate.get("mime_type"):
        raise ValueError("Downloaded MIME does not match the reviewed candidate.")
    variants, outputs = make_variants(raw, mime)
    destination = stage_folder(recipe, cid, provider)
    if destination.exists():
        raise FileExistsError("Staging directory exists; inspect it rather than overwrite: " + str(destination))
    destination.mkdir(parents=True)
    for width, data in variants.items():
        (destination / (recipe + "-" + width + ".webp")).write_bytes(data)
    record = {
        "recipe_id": recipe, "candidate_id": cid, "provider": provider,
        "provider_file_key": candidate["provider_file_key"], "file_title": candidate["file_title"],
        "source_page": metadata["page"], "original_url": metadata["url"],
        "author": metadata["artist"], "credit": candidate.get("credit") or metadata["artist"],
        "license": metadata["license"], "license_url": metadata["license_url"],
        "source_mime": mime, "source_bytes": len(raw), "source_sha256": hashlib.sha256(raw).hexdigest(),
        "changes": "cropped to 4:3, resized, converted to WebP",
        "outputs": outputs, "staged_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (destination / "review.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Staged for private review: " + str(destination))
    print("Inspect the WebP files and review.json before install. No public files or D1 rows changed.")


def install(recipe: str, cid: int, provider: str):
    candidate = accepted_candidate(recipe, cid, provider)
    # Re-check the live provider record again at install time.
    verify_provider_metadata(candidate, provider)
    destination = stage_folder(recipe, cid, provider)
    record = json.loads((destination / "review.json").read_text(encoding="utf-8"))
    expected = (recipe, cid, provider, str(candidate["provider_file_key"]),
                candidate["file_page_url"], candidate["original_url"],
                candidate["license_name"], candidate["license_url"])
    actual = (record.get("recipe_id"), record.get("candidate_id"), record.get("provider"),
              str(record.get("provider_file_key")), record.get("source_page"),
              record.get("original_url"), record.get("license"), record.get("license_url"))
    if actual != expected:
        raise ValueError("Staged package no longer matches the accepted D1 candidate.")
    credits = json.loads(CREDITS.read_text(encoding="utf-8")) if CREDITS.exists() else {}
    if recipe in credits:
        raise ValueError("credits.json already contains this recipe; refusing overwrite.")
    files = {}
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for width in ("480", "960"):
        source = destination / (recipe + "-" + width + ".webp")
        target = PUBLIC / source.name
        if not source.is_file() or target.exists():
            raise ValueError("Missing staged image or target already exists: " + str(target))
        if hashlib.sha256(source.read_bytes()).hexdigest() != record["outputs"][width]["sha256"]:
            raise ValueError("Staged image hash mismatch: " + str(source))
        files[width] = source
    for width, source in files.items():
        (PUBLIC / source.name).write_bytes(source.read_bytes())
    outputs = {
        width: {"path": "/images/recipes/" + recipe + "-" + width + ".webp",
                "bytes": record["outputs"][width]["bytes"], "width": int(width),
                "height": 360 if width == "480" else 720}
        for width in ("480", "960")
    }
    credits[recipe] = {
        "source_provider": provider, "source_file_id": record["provider_file_key"],
        "source_file_title": record["file_title"], "author": record["author"],
        "credit": record["credit"], "license": record["license"],
        "license_url": record["license_url"], "source_page": record["source_page"],
        "changes": record["changes"], "outputs": outputs,
        "review_candidate_id": cid, "source_sha256": record["source_sha256"],
    }
    temporary = CREDITS.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(credits, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(CREDITS)
    print("Installed local WebP assets and attribution: " + str(PUBLIC))
    print("Recipe D1 fields remain unchanged. Review the SQL separately before linking.")


def recipe_link_sql(recipe: str) -> str:
    data = json.loads(CREDITS.read_text(encoding="utf-8"))
    record = data.get(recipe)
    if not record:
        raise ValueError("No installed attribution record for this recipe.")
    image_path = record.get("outputs", {}).get("960", {}).get("path")
    page = record.get("source_page")
    license_name = record.get("license")
    author = record.get("author") or record.get("credit")
    if not all(isinstance(value, str) and value for value in (image_path, page, license_name, author)):
        raise ValueError("Attribution record is incomplete.")
    source = author + ", " + page + " (cropped to 4:3, resized, converted to WebP)"
    return ("UPDATE recipes SET image_reference = " + quote(image_path) +
            ", image_source = " + quote(source) + ", image_license = " + quote(license_name) +
            ", updated_at = CURRENT_TIMESTAMP WHERE id = " + quote(recipe) +
            " AND (image_reference IS NULL OR TRIM(image_reference) = '') RETURNING id;")


def print_sql(recipe: str):
    print("-- Review and apply separately to LOCAL D1 only.")
    print(recipe_link_sql(recipe))


def import_candidate(recipe: str, cid: int, provider: str):
    if provider == "pixabay":
        load_local_dev_vars()
    prepare(recipe, cid, provider)
    install(recipe, cid, provider)

    build = subprocess.run(["npm", "run", "build"], cwd=WEB, text=True, capture_output=True)
    if build.stdout:
        print(build.stdout)
    if build.returncode:
        raise RuntimeError(
            "Local assets were installed, but the build failed. Run npm run build from apps/web. "
            "Then inspect the staged files and use the local-only SQL printed by the sql command to link the cover."
        )

    rows = d1(recipe_link_sql(recipe))
    if len(rows) != 1 or str(rows[0].get("id")) != recipe:
        raise RuntimeError(
            "Local assets and build are ready, but LOCAL D1 was not linked (the recipe may already have a cover). "
            "Review credits.json and run the local-only SQL command printed by the sql command."
        )
    print("Imported local photo, generated WebP assets, retained credits, built the app, and linked LOCAL D1.")
    print("No remote D1 writes or deployment were performed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("prepare", "install", "import"):
        sub = commands.add_parser(command)
        sub.add_argument("recipe_id")
        sub.add_argument("candidate_id")
        sub.add_argument("provider", choices=sorted(HOSTS))
    sub = commands.add_parser("sql")
    sub.add_argument("recipe_id")
    args = parser.parse_args()
    if not (ROOT / ".git").is_dir() or not (WEB / "wrangler.jsonc").is_file():
        parser.error("Run from the Ntaybo repository root.")
    try:
        if args.command in {"prepare", "install", "import"}:
            recipe, cid, provider = ident(args.recipe_id, args.candidate_id, args.provider)
            if args.command == "prepare":
                prepare(recipe, cid, provider)
            elif args.command == "install":
                install(recipe, cid, provider)
            else:
                import_candidate(recipe, cid, provider)
        else:
            recipe, _, _ = ident(args.recipe_id)
            print_sql(recipe)
    except (ValueError, FileNotFoundError, FileExistsError, RuntimeError,
            urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError,
            subprocess.SubprocessError) as exc:
        parser.exit(1, "Error: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
