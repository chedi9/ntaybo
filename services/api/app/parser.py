import re
import unicodedata
from typing import Any


def normalize_text(text: str) -> str:
    text = text.strip().lower()
    # Strip French accents for resilient matching
    nfkd = unicodedata.normalize("NFKD", text)
    no_accents = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    # Normalize common Arabic letter variants
    no_accents = (
        no_accents.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
        .replace("ى", "ي")
    )
    no_accents = re.sub(r"[^\w\s]", " ", no_accents)
    return re.sub(r"\s+", " ", no_accents).strip()


def parse_ingredients_text(
    text: str, ingredients: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    norm_input = f" {normalize_text(text)} "
    candidates: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    # Sort aliases longest-first so multi-word phrases match before single words
    alias_entries: list[tuple[str, str, dict[str, Any]]] = []
    for ing in ingredients:
        # Include the displayed names and canonical label as well as aliases.
        # Some expanded-catalogue entries have translations but only English
        # aliases, which otherwise makes their French/Arabic names unsearchable.
        names = [
            *ing.get("aliases", []),
            ing.get("canonical_name", ""),
            ing.get("name_fr", ""),
            ing.get("name_ar", ""),
        ]
        for alias in names:
            if not isinstance(alias, str):
                continue
            norm_alias = normalize_text(alias)
            if norm_alias:
                alias_entries.append((norm_alias, alias, ing))
    alias_entries.sort(key=lambda item: len(item[0]), reverse=True)

    for norm_alias, raw_alias, ing in alias_entries:
        ing_id = ing["id"]
        if ing_id in seen_ids:
            continue
        # Match whole token or Arabic prefixed with 'و' (and)
        pattern = rf"(?:^|\s|و){re.escape(norm_alias)}(?:\s|$)"
        if re.search(pattern, norm_input):
            seen_ids.add(ing_id)
            candidates.append(
                {
                    "ingredient_id": ing_id,
                    "canonical_name": ing["canonical_name"],
                    "name_ar": ing["name_ar"],
                    "name_fr": ing["name_fr"],
                    "matched_alias": raw_alias,
                    "confidence": 0.95 if len(norm_alias) >= 3 else 0.8,
                }
            )

    return candidates
