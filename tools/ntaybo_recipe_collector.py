#!/usr/bin/env python3
"""Collect Ntaybo recipe JSON batches locally. Never connects to Cloudflare or D1.

Run from any directory:
    python tools/ntaybo_recipe_collector.py

Paste a complete JSON object, then type END on its own line.
Repeat batches in the same run; type QUIT instead of END to exit.
Markdown JSON fences are accepted.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path.cwd()
OUT = ROOT / "ntaybo_recipe_batches"
BATCHES = OUT / "batches"
MASTER = OUT / "accepted_recipes.json"
REJECTED = OUT / "rejected_recipes.json"
PROGRESS = OUT / "progress.json"
TARGET = 2000


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Cannot read {path}: {exc}") from exc


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def clean_fences(raw: str) -> str:
    raw = re.sub(r"^\s*```(?:json)?\s*", "", raw.strip(), flags=re.I)
    return re.sub(r"\s*```\s*$", "", raw).strip()


def read_batch() -> str | None:
    print("\nPaste the full JSON response. Finish with END on its own line (QUIT exits).")
    lines: list[str] = []
    while True:
        try:
            line = input()
        except EOFError:
            return None
        if line.strip() == "QUIT":
            return None
        if line.strip() == "END":
            return "\n".join(lines).strip()
        lines.append(line)


def validate(payload: Any, known_ids: set[str], known_slugs: set[str]):
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(payload, dict):
        return ["Top-level JSON must be an object."], warnings, [], []

    recipes = payload.get("corrected_recipes")
    rejected = payload.get("rejected_recipes", [])
    if not isinstance(recipes, list):
        errors.append("'corrected_recipes' must be an array.")
        recipes = []
    if not isinstance(rejected, list):
        errors.append("'rejected_recipes' must be an array.")
        rejected = []

    batch_ids: set[str] = set()
    batch_slugs: set[str] = set()
    for n, recipe in enumerate(recipes, 1):
        where = f"corrected_recipes[{n}]"
        if not isinstance(recipe, dict):
            errors.append(f"{where} must be an object.")
            continue
        for key in ("id", "slug", "title_ar", "title_fr", "ingredients", "steps"):
            if not recipe.get(key):
                errors.append(f"{where}: missing {key!r}.")
        rid = str(recipe.get("id", "")).strip()
        slug = str(recipe.get("slug", "")).strip()
        if rid:
            if rid in batch_ids or rid in known_ids:
                errors.append(f"{where}: duplicate recipe ID: {rid}")
            batch_ids.add(rid)
            if not re.fullmatch(r"rec_[a-z0-9_]+", rid):
                warnings.append(f"{where}: ID should use lowercase ASCII: {rid}")
        if slug:
            if slug in batch_slugs or slug in known_slugs:
                errors.append(f"{where}: duplicate slug: {slug}")
            batch_slugs.add(slug)
            if not re.fullmatch(r"[a-z0-9-]+", slug):
                warnings.append(f"{where}: slug should be lowercase ASCII kebab-case: {slug}")

        ingredients = recipe.get("ingredients")
        steps = recipe.get("steps")
        if not isinstance(ingredients, list) or not ingredients:
            errors.append(f"{where}: ingredients must be a non-empty array.")
        else:
            for i, ing in enumerate(ingredients, 1):
                if not isinstance(ing, dict):
                    errors.append(f"{where}: ingredient {i} must be an object.")
                    continue
                for key in ("ingredient_id", "quantity", "unit"):
                    if ing.get(key) is None or ing.get(key) == "":
                        errors.append(f"{where}: ingredient {i} missing {key}.")
        if not isinstance(steps, list) or not steps:
            errors.append(f"{where}: steps must be a non-empty array.")
        else:
            for i, step in enumerate(steps, 1):
                if not isinstance(step, dict):
                    errors.append(f"{where}: step {i} must be an object.")
                    continue
                if not step.get("instruction_fr") or not step.get("instruction_ar"):
                    warnings.append(f"{where}: step {i} lacks Arabic or French text.")
        if recipe.get("review_status") == "approved":
            warnings.append(f"{where}: marked approved; confirm this is intentional.")
        if not recipe.get("review_status"):
            warnings.append(f"{where}: review_status is missing.")

    for i, item in enumerate(rejected, 1):
        if not isinstance(item, dict) or not item.get("id") or not item.get("reason"):
            errors.append(f"rejected_recipes[{i}] needs an id and reason.")

    return errors, warnings, recipes, rejected


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    BATCHES.mkdir(parents=True, exist_ok=True)
    master = read_json(MASTER, [])
    rejected_master = read_json(REJECTED, [])
    progress = read_json(PROGRESS, {"batches_saved": 0})
    if not isinstance(master, list) or not isinstance(rejected_master, list):
        raise SystemExit("Master JSON files must contain arrays.")

    print("=" * 58)
    print("NTAYBO RECIPE BATCH COLLECTOR")
    print("=" * 58)
    print(f"Collected corrected recipes: {len(master)} / {TARGET}")
    print(f"Remaining: {max(0, TARGET - len(master))}")
    print("Local-only: no database writes, deployments, or network calls.")

    while True:
        raw = read_batch()
        if raw is None:
            print("Exiting. Your saved files are preserved.")
            return
        if not raw:
            print("Empty paste; nothing saved.")
            continue

        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        try:
            payload = json.loads(clean_fences(raw))
        except json.JSONDecodeError as exc:
            bad = OUT / f"invalid_{stamp}.txt"
            bad.write_text(raw, encoding="utf-8")
            print(f"Invalid JSON: {exc}\nPaste preserved in {bad}")
            continue

        known_ids = {str(r.get("id", "")) for r in master if isinstance(r, dict)}
        known_slugs = {str(r.get("slug", "")) for r in master if isinstance(r, dict)}
        errors, warnings, recipes, rejected = validate(payload, known_ids, known_slugs)

        batch_no = int(progress.get("batches_saved", 0)) + 1
        batch_file = BATCHES / f"batch_{batch_no:03d}_{stamp}.json"
        write_json(batch_file, payload)
        print(f"\nRaw batch archived: {batch_file}")
        print(f"Corrected: {len(recipes)} | Rejected: {len(rejected)}")
        for msg in errors:
            print(f"ERROR: {msg}")
        for msg in warnings:
            print(f"WARNING: {msg}")

        if errors:
            print("BLOCKED: this batch was archived but not added to the master files.")
        else:
            master.extend(recipes)
            rejected_master.extend(rejected)
            write_json(MASTER, master)
            write_json(REJECTED, rejected_master)
            progress.update({
                "batches_saved": batch_no,
                "corrected_saved": len(master),
                "rejected_saved": len(rejected_master),
                "last_batch": batch_file.name,
                "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            })
            write_json(PROGRESS, progress)
            print(f"SAVED: {len(master)} / {TARGET} corrected recipes total.")
            print(f"Remaining: {max(0, TARGET - len(master))}")

        print("\nPaste another batch, or type QUIT to finish.")


if __name__ == "__main__":
    main()
