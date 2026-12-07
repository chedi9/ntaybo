#!/usr/bin/env python3
# Ntaybo Open Recipe Archive Analyzer
# Read-only: scans a ZIP in the scripts folder and writes reports only.
# Does NOT modify recipe or ingredient databases and does NOT extract the archive.

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

SUPPORTED_TEXT = {".md", ".markdown", ".json", ".jsonl", ".ndjson", ".txt", ".csv"}
RECIPE_EXTS = {".md", ".markdown", ".json", ".jsonl", ".ndjson"}
MAX_SAMPLE_BYTES = 512 * 1024
MAX_JSONL_SAMPLE_LINES = 2000


def progress(label: str, current: int, total: int, started: float, width: int = 32):
    total = max(total, 1)
    pct = min(100, int(current * 100 / total))
    filled = int(width * pct / 100)
    bar = "█" * filled + "─" * (width - filled)
    elapsed = time.monotonic() - started
    sys.stdout.write(f"\r{label:<24} [{bar}] {pct:3d}%  {current:,}/{total:,}  {elapsed:,.1f}s")
    sys.stdout.flush()
    if current >= total:
        print()


def norm(value: Any) -> str:
    if value is None:
        return ""
    value = str(value).casefold()
    value = re.sub(r"[^a-z0-9\u0600-\u06ff]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def load_existing_titles(path: Path | None) -> set[str]:
    if not path or not path.is_file():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, list):
            return set()
        titles = set()
        for row in data:
            if isinstance(row, dict):
                for key in ("title_en", "title_fr", "title_ar", "title", "name"):
                    value = norm(row.get(key))
                    if value:
                        titles.add(value)
        return titles
    except Exception as exc:
        print(f"WARNING: Could not read existing recipe database: {exc}")
        return set()


def decode_text(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", errors="replace")


def markdown_summary(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    title = ""
    for line in lines:
        match = re.match(r"^\s{0,3}#\s+(.+?)\s*#*\s*$", line)
        if match:
            title = match.group(1).strip()
            break
    if not title:
        for line in lines:
            clean = line.strip()
            if clean and not clean.startswith(("#", "---", "```")):
                title = clean[:180]
                break

    ingredient_headers = re.compile(r"ingredients?|what you need|you will need|المكونات", re.I)
    instruction_headers = re.compile(r"instructions?|directions?|method|preparation|steps?|how to make|الطريقة|طريقة التحضير", re.I)
    sections = {"ingredients": [], "instructions": []}
    active = None
    for line in lines:
        clean = line.strip()
        if not clean:
            continue
        heading = re.sub(r"^#+\s*", "", clean).strip(" :*")
        if ingredient_headers.search(heading) and len(heading) < 90:
            active = "ingredients"
            continue
        if instruction_headers.search(heading) and len(heading) < 90:
            active = "instructions"
            continue
        if clean.startswith("#"):
            active = None
            continue
        if active:
            item = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s*", "", clean).strip()
            if item and not item.startswith(("```", "---")):
                sections[active].append(item)

    return {
        "title": title,
        "ingredient_count": len(sections["ingredients"]),
        "instruction_count": len(sections["instructions"]),
        "ingredients_sample": " | ".join(sections["ingredients"][:8]),
        "instructions_sample": " | ".join(sections["instructions"][:5]),
        "has_ingredients_section": bool(sections["ingredients"]),
        "has_instructions_section": bool(sections["instructions"]),
    }


def iter_json_records(text: str, suffix: str):
    if suffix in {".jsonl", ".ndjson"}:
        for line in text.splitlines()[:MAX_JSONL_SAMPLE_LINES]:
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
                if isinstance(value, dict):
                    yield value
            except Exception:
                continue
    else:
        try:
            value = json.loads(text)
        except Exception:
            return
        if isinstance(value, list):
            for row in value:
                if isinstance(row, dict):
                    yield row
        elif isinstance(value, dict):
            for key in ("recipes", "data", "items", "results"):
                rows = value.get(key)
                if isinstance(rows, list):
                    for row in rows:
                        if isinstance(row, dict):
                            yield row
                    return
            yield value


def record_summary(record: dict[str, Any]) -> dict[str, Any]:
    title = ""
    for key in ("name", "title", "recipe_name", "recipe", "title_en", "title_fr"):
        if record.get(key):
            title = str(record[key]).strip()
            break
    ingredients = None
    for key in ("ingredients", "ingredient", "recipeIngredient"):
        if isinstance(record.get(key), list):
            ingredients = record[key]
            break
    steps = None
    for key in ("instructions", "steps", "directions", "method", "recipeInstructions"):
        if isinstance(record.get(key), (list, str)):
            steps = record[key]
            break
    if isinstance(steps, str):
        step_count = len([x for x in re.split(r"\n+|(?<=[.!?])\s+", steps) if x.strip()])
    elif isinstance(steps, list):
        step_count = len(steps)
    else:
        step_count = 0
    ing_sample = []
    if isinstance(ingredients, list):
        for item in ingredients[:8]:
            if isinstance(item, dict):
                ing_sample.append(str(item.get("name") or item.get("ingredient") or item)[:100])
            else:
                ing_sample.append(str(item)[:100])
    return {
        "title": title,
        "ingredient_count": len(ingredients) if isinstance(ingredients, list) else 0,
        "instruction_count": step_count,
        "ingredients_sample": " | ".join(ing_sample),
        "instructions_sample": "",
        "has_ingredients_section": bool(ingredients),
        "has_instructions_section": step_count > 0,
    }


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Read-only analyzer for Open Recipe Archive ZIP files.")
    parser.add_argument("--zip", default="", help="ZIP path; default searches this script's folder.")
    parser.add_argument("--recipes", default="", help="Optional existing Ntaybo recipes JSON path for title comparison.")
    parser.add_argument("--sample", type=int, default=300, help="Maximum recipe files to inspect in detail (default: 300).")
    args = parser.parse_args()

    if args.zip:
        zip_path = Path(args.zip).expanduser()
    else:
        candidates = sorted(here.glob("*open-recipe-archive*.zip")) + sorted(here.glob("*recipe-archive*.zip"))
        zip_path = candidates[0] if candidates else here / "open-recipe-archive-main.zip"

    if not zip_path.is_file():
        print("\nERROR: ZIP file not found.")
        print(f"Expected: {zip_path}")
        print("Put the ZIP beside this script or run with --zip \"FULL_PATH_TO_ZIP\".")
        input("\nPress Enter to exit...")
        return 2

    recipes_path = Path(args.recipes) if args.recipes else None
    existing_titles = load_existing_titles(recipes_path)
    out_dir = here / "open_recipe_archive_analysis"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 76)
    print(" NTAYBO // OPEN RECIPE ARCHIVE ANALYZER")
    print("=" * 76)
    print(f"ZIP: {zip_path}")
    print(f"Size: {zip_path.stat().st_size / (1024 * 1024):.2f} MB")
    print("Mode: READ-ONLY (no database writes; no ZIP extraction)")
    print(f"Detailed recipe inspection limit: {args.sample:,}")
    print("=" * 76)

    started = time.monotonic()
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            infos = [i for i in zf.infolist() if not i.is_dir()]
            bad = zf.testzip()
            if bad:
                print(f"WARNING: ZIP integrity test found a problem at: {bad}")
            print(f"Archive entries: {len(infos):,}")
            ext_counts = Counter(Path(i.filename).suffix.lower() or "[no extension]" for i in infos)
            recipe_candidates = [i for i in infos if Path(i.filename).suffix.lower() in RECIPE_EXTS]
            text_candidates = [i for i in infos if Path(i.filename).suffix.lower() in SUPPORTED_TEXT]
            print(f"Recipe-like files: {len(recipe_candidates):,}")
            print(f"Supported text/data files: {len(text_candidates):,}")
            print("\nFile types:")
            for ext, count in ext_counts.most_common(20):
                print(f"  {ext:<18} {count:>8,}")

            file_rows = []
            recipe_rows = []
            sample_targets = recipe_candidates[:max(0, args.sample)]
            total = len(sample_targets)
            for idx, info in enumerate(sample_targets, 1):
                name = info.filename
                suffix = Path(name).suffix.lower()
                row = {
                    "archive_path": name,
                    "extension": suffix,
                    "uncompressed_bytes": info.file_size,
                    "compressed_bytes": info.compress_size,
                }
                try:
                    if info.file_size > MAX_SAMPLE_BYTES:
                        row.update({"read_status": "too_large_for_sample", "title": "", "ingredient_count": 0,
                                    "instruction_count": 0, "ingredients_sample": "", "instructions_sample": "",
                                    "has_ingredients_section": False, "has_instructions_section": False})
                    else:
                        raw = zf.read(info)
                        text = decode_text(raw)
                        if suffix in {".md", ".markdown", ".txt"}:
                            summary = markdown_summary(text)
                        elif suffix in {".json", ".jsonl", ".ndjson"}:
                            records = list(iter_json_records(text, suffix))
                            if records:
                                summary = record_summary(records[0])
                            else:
                                summary = {"title": "", "ingredient_count": 0, "instruction_count": 0,
                                           "ingredients_sample": "", "instructions_sample": "",
                                           "has_ingredients_section": False, "has_instructions_section": False}
                        else:
                            summary = {"title": "", "ingredient_count": 0, "instruction_count": 0,
                                       "ingredients_sample": "", "instructions_sample": "",
                                       "has_ingredients_section": False, "has_instructions_section": False}
                        row.update({"read_status": "read", **summary})
                        title_key = norm(summary.get("title"))
                        row["title_matches_existing"] = bool(title_key and title_key in existing_titles)
                        if suffix in {".md", ".markdown", ".json", ".jsonl", ".ndjson"}:
                            recipe_rows.append(row.copy())
                except Exception as exc:
                    row.update({"read_status": f"error: {type(exc).__name__}: {exc}", "title": "",
                                "ingredient_count": 0, "instruction_count": 0, "ingredients_sample": "",
                                "instructions_sample": "", "has_ingredients_section": False,
                                "has_instructions_section": False})
                file_rows.append(row)
                if idx == total or idx % 10 == 0:
                    progress("Inspecting recipe files", idx, total, started)

            # Write inventory of every archive member without extracting it.
            inventory_path = out_dir / "archive_inventory.csv"
            with inventory_path.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=["archive_path", "extension", "uncompressed_bytes", "compressed_bytes"])
                writer.writeheader()
                for info in infos:
                    writer.writerow({
                        "archive_path": info.filename,
                        "extension": Path(info.filename).suffix.lower(),
                        "uncompressed_bytes": info.file_size,
                        "compressed_bytes": info.compress_size,
                    })

            sample_path = out_dir / "recipe_sample_analysis.csv"
            fields = ["archive_path", "extension", "uncompressed_bytes", "compressed_bytes", "read_status",
                      "title", "ingredient_count", "instruction_count", "has_ingredients_section",
                      "has_instructions_section", "title_matches_existing", "ingredients_sample", "instructions_sample"]
            with sample_path.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(file_rows)

            counts = Counter(Path(i.filename).suffix.lower() or "[no extension]" for i in infos)
            readable = [r for r in recipe_rows if r.get("read_status") == "read"]
            summary = {
                "zip_path": str(zip_path),
                "zip_size_bytes": zip_path.stat().st_size,
                "archive_entries": len(infos),
                "extension_counts": dict(counts),
                "recipe_like_files": len(recipe_candidates),
                "supported_text_files": len(text_candidates),
                "detailed_sample_limit": args.sample,
                "detailed_files_inspected": len(sample_targets),
                "sample_read_success": sum(r.get("read_status") == "read" for r in file_rows),
                "sample_read_errors": sum(str(r.get("read_status", "")).startswith("error:") for r in file_rows),
                "sample_too_large": sum(r.get("read_status") == "too_large_for_sample" for r in file_rows),
                "sample_with_titles": sum(bool(r.get("title")) for r in readable),
                "sample_with_ingredients": sum(bool(r.get("has_ingredients_section")) for r in readable),
                "sample_with_instructions": sum(bool(r.get("has_instructions_section")) for r in readable),
                "sample_title_matches_existing": sum(bool(r.get("title_matches_existing")) for r in readable),
                "existing_database_comparison_enabled": bool(existing_titles),
                "notes": [
                    "This is a sample-based structural analysis, not a complete recipe-quality audit.",
                    "No archive files were extracted.",
                    "No Ntaybo recipe or ingredient database was modified.",
                    "Title matching is a simple normalized exact-title comparison and may produce false negatives."
                ],
            }
            summary_path = out_dir / "analysis_summary.json"
            summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    except zipfile.BadZipFile:
        print("ERROR: The file is not a valid ZIP archive or is corrupted.")
        return 3
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}")
        return 4

    print("\n" + "-" * 76)
    print("ANALYSIS COMPLETE")
    print("-" * 76)
    print(f"Archive entries:             {summary['archive_entries']:,}")
    print(f"Recipe-like files:           {summary['recipe_like_files']:,}")
    print(f"Files inspected in detail:   {summary['detailed_files_inspected']:,}")
    print(f"Sample with titles:          {summary['sample_with_titles']:,}")
    print(f"Sample with ingredients:     {summary['sample_with_ingredients']:,}")
    print(f"Sample with instructions:    {summary['sample_with_instructions']:,}")
    print(f"Sample title matches:        {summary['sample_title_matches_existing']:,}")
    print("\nReports saved to:")
    print(out_dir)
    print(f"  - {inventory_path.name}")
    print(f"  - {sample_path.name}")
    print(f"  - {summary_path.name}")
    print("\nNo recipe database files were changed.")
    input("\nPress Enter to exit...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
