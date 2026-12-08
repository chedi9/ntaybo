#!/usr/bin/env python3
"""Collision-safe ingredient catalogue validation and exact resolution.

This module is deliberately independent of the v3 importer. It never mutates
catalogue records and never chooses a winner when an alias belongs to multiple
ingredient IDs.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


def normalize_alias(value: Any) -> str:
    """Normalize an alias consistently for lookup without changing source data."""
    text = unicodedata.normalize("NFKD", str(value or "").casefold().strip())
    text = "".join(char for char in text if not unicodedata.category(char).startswith("M"))
    text = text.replace("&", " and ")
    for punctuation in ("'", "’", "´"):
        text = text.replace(punctuation, "")
    text = "".join(char if char.isalnum() else " " for char in text)
    return re.sub(r"\s+", " ", text).strip()


@dataclass(frozen=True)
class Resolution:
    status: str
    normalized_query: str
    ingredient: Optional[Mapping[str, Any]] = None
    candidates: Tuple[Mapping[str, Any], ...] = ()
    reason: Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "normalized_query": self.normalized_query,
            "ingredient_id": (self.ingredient or {}).get("id"),
            "canonical_name": (self.ingredient or {}).get("canonical_name"),
            "candidate_ids": [item.get("id") for item in self.candidates],
            "reason": self.reason,
        }


@dataclass
class CatalogueIndex:
    safe_lookup: Dict[str, Mapping[str, Any]]
    collisions: Dict[str, Tuple[Mapping[str, Any], ...]]
    validation: Dict[str, Any]

    def resolve_exact(self, phrase: Any) -> Resolution:
        key = normalize_alias(phrase)
        if not key:
            return Resolution("unmatched", key, reason="empty_query")
        if self.validation.get("issues"):
            return Resolution(
                "ambiguous", key,
                reason="catalogue_has_structural_validation_errors",
            )
        if key in self.collisions:
            return Resolution(
                "ambiguous", key,
                candidates=self.collisions[key],
                reason="alias_collision_across_ingredient_ids",
            )
        ingredient = self.safe_lookup.get(key)
        if ingredient is None:
            return Resolution("unmatched", key, reason="no_exact_alias")
        return Resolution("matched", key, ingredient=ingredient, reason="exact_alias")


def _record_names(record: Mapping[str, Any]) -> List[str]:
    names: List[str] = []
    for field in ("canonical_name", "name_en", "name_fr", "name_ar", "name"):
        value = record.get(field)
        if isinstance(value, str) and value.strip():
            names.append(value.strip())
    aliases = record.get("aliases") or []
    if isinstance(aliases, str):
        aliases = [aliases]
    if isinstance(aliases, list):
        names.extend(str(value).strip() for value in aliases if str(value).strip())
    return names


def build_catalogue_index(records: Sequence[Mapping[str, Any]]) -> CatalogueIndex:
    """Validate records and construct a lookup that cannot silently overwrite."""
    issues: List[Dict[str, str]] = []
    ids: Dict[str, int] = {}
    alias_owners: Dict[str, Dict[str, Mapping[str, Any]]] = defaultdict(dict)
    records_without_aliases = 0

    for position, record in enumerate(records):
        ingredient_id = str(record.get("id") or "").strip()
        canonical = str(record.get("canonical_name") or "").strip()

        if not ingredient_id:
            issues.append({"code": "missing_id", "record": str(position)})
        elif ingredient_id in ids:
            issues.append({
                "code": "duplicate_id",
                "record": str(position),
                "ingredient_id": ingredient_id,
                "first_record": str(ids[ingredient_id]),
            })
        else:
            ids[ingredient_id] = position

        if not canonical:
            issues.append({"code": "missing_canonical_name", "record": str(position)})

        aliases = _record_names(record)
        if not aliases:
            records_without_aliases += 1

        # Records without an ID cannot safely participate in identity resolution.
        if not ingredient_id:
            continue
        for alias in aliases:
            key = normalize_alias(alias)
            if key:
                alias_owners[key][ingredient_id] = record

    collisions: Dict[str, Tuple[Mapping[str, Any], ...]] = {}
    safe_lookup: Dict[str, Mapping[str, Any]] = {}
    for key, owners in alias_owners.items():
        if len(owners) > 1:
            collisions[key] = tuple(owners[k] for k in sorted(owners))
        elif len(owners) == 1:
            safe_lookup[key] = next(iter(owners.values()))

    validation = {
        "record_count": len(records),
        "unique_id_count": len(ids),
        "safe_alias_count": len(safe_lookup),
        "collision_count": len(collisions),
        "records_without_aliases": records_without_aliases,
        "issues": issues,
        "valid": not issues and not collisions,
    }
    return CatalogueIndex(safe_lookup, collisions, validation)


def load_catalogue(path: str) -> List[Dict[str, Any]]:
    """Load a JSON catalogue accepting either a list or a common wrapper key."""
    import json
    from pathlib import Path

    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        for key in ("ingredients", "items", "data"):
            if isinstance(data.get(key), list):
                return [item for item in data[key] if isinstance(item, dict)]
    raise ValueError("Catalogue JSON must be a list or contain an ingredients/items/data list.")
