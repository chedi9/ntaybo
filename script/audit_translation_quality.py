#!/usr/bin/env python3
"""Audit completed translation rows and emit a human review queue (no auto-fixes)."""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

NUMBER_RE = re.compile(r"\d+(?:[.,/]\d+)?")
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def numbers(text: str) -> list[str]:
    found = []
    for token in NUMBER_RE.findall(text.translate(ARABIC_DIGITS)):
        found.append(token.replace(",", "."))
    return found


def risk_flags(row: dict) -> list[str]:
    source = row["source_text"].casefold()
    translated = row["translation"].casefold()
    flags = []
    if source.strip() == translated.strip() and row.get("field") not in ("title", "notes"):
        flags.append("unchanged_source_text")
    src_numbers, dst_numbers = numbers(source), numbers(translated)
    if src_numbers and src_numbers != dst_numbers:
        flags.append("numeric_value_mismatch")
    if "gooseberr" in source and "groseille" not in translated:
        flags.append("gooseberry_term_review")
    if re.search(r"\bcloves?\b", source):
        if "garlic" in source and not ("ail" in translated and "gousse" in translated):
            flags.append("garlic_clove_term_review")
        elif "garlic" not in source and not ("clou" in translated and "girofle" in translated):
            flags.append("clove_spice_term_review")
    if re.search(r"\bcitron\b", source) and not re.search(r"\b(citron|cédrat|cedrat)\b", translated):
        flags.append("citron_fruit_term_review")
    return flags


def review_hint(row: dict, flags: list[str]) -> str:
    source = row["source_text"].casefold()
    hints = []
    if "gooseberry_term_review" in flags:
        hints.append("French culinary term: groseille à maquereau; plural groseilles à maquereau")
    if "garlic_clove_term_review" in flags:
        hints.append("Use gousse(s) d'ail for garlic cloves")
    elif "clove_spice_term_review" in flags:
        hints.append("Use clou(x) de girofle for the spice")
    if "numeric_value_mismatch" in flags:
        hints.append(f"Verify numeric values; source contains {numbers(row['source_text'])}, translation contains {numbers(row['translation'])}")
    if "unchanged_source_text" in flags:
        hints.append("Check whether this common ingredient/drink needs translation or is an accepted loanword")
    return " | ".join(hints)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--translated", type=Path, required=True, help="Translated JSONL or resumable shard")
    parser.add_argument("--output", type=Path, required=True, help="CSV review queue")
    args = parser.parse_args()

    counts: Counter[str] = Counter()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.translated.open(encoding="utf-8") as source, args.output.open("w", encoding="utf-8", newline="") as target:
        fields = ["unit_id", "field", "occurrences", "review_flags", "review_hint", "source_text", "translation"]
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        for line_no, line in enumerate(source, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not row.get("translation", "").strip():
                counts["empty_translation"] += 1
                flags = ["empty_translation"]
            else:
                flags = risk_flags(row)
            counts["rows_checked"] += 1
            for flag in flags:
                counts[flag] += 1
            if flags:
                writer.writerow({
                    "unit_id": row.get("unit_id", ""),
                    "field": row.get("field", ""),
                    "occurrences": row.get("occurrences", 1),
                    "review_flags": "|".join(flags),
                    "review_hint": review_hint(row, flags),
                    "source_text": row.get("source_text", ""),
                    "translation": row.get("translation", ""),
                })
    print(f"Rows checked: {counts['rows_checked']:,}")
    for key, value in counts.most_common():
        if key != "rows_checked":
            print(f"{key}: {value:,}")
    print(f"Review queue: {args.output}")


if __name__ == "__main__":
    main()
