#!/usr/bin/env python3
"""Apply a small audited French culinary glossary to Argos JSONL output.

The raw model output is retained in `machine_translation`; this does not mark
translations reviewed. Numeric mismatches are intentionally left for humans.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path


def apply_rules(source: str, translation: str) -> tuple[str, list[str]]:
    src = source.casefold()
    out = translation
    rules = []

    if "gooseberr" in src:
        replacements = (
            (r"\bcrème\s+aux\s+oies\b", "crème aux groseilles à maquereau"),
            (r"\b(?:mûres?|baies?)\s+d['’]oie\b", "groseilles à maquereau"),
        )
        for pattern, value in replacements:
            out, n = re.subn(pattern, value, out, flags=re.IGNORECASE)
            if n:
                rules.append("gooseberry_fr")
        if src.strip() in {"gooseberry", "gooseberries"} and not rules:
            out = "groseille à maquereau" if src.strip() == "gooseberry" else "groseilles à maquereau"
            rules.append("gooseberry_fr")

    garlic_phrases = list(re.finditer(r"\b(?:cloves?\s+(?:of\s+)?garlic|garlic\s+cloves?)\b", src))
    clove_mentions = list(re.finditer(r"\bcloves?\b", src))
    has_garlic_cloves = bool(garlic_phrases)
    has_spice_cloves = len(clove_mentions) > len(garlic_phrases)

    if clove_mentions:
        changed_garlic = False
        if has_garlic_cloves:
            # Replace the complete garlic-clove phrase to avoid outputs such as
            # "gousses d'ail d'ail". Source phrases identify garlic cloves; a
            # separate bare "cloves" in the same source remains the spice.
            def garlic_noun(term: str) -> str:
                plural = bool(re.search(r"\b(?:clous|girofles|cloves)\b", term, re.IGNORECASE))
                return "gousses d'ail" if plural else "gousse d'ail"

            garlic_replacements = (
                r"\b(?:clous?\s+de\s+girofle|girofles?|cloves?)\s+(?:d['’]ail|à\s+l['’]ail)\b",
                r"\bcloves?\s+(?:of\s+)?garlic\b",
                r"\bgarlic\s+cloves?\b",
            )
            for pattern in garlic_replacements:
                out, n = re.subn(
                    pattern,
                    lambda m: garlic_noun(m.group(0)),
                    out,
                    flags=re.IGNORECASE,
                )
                changed_garlic = changed_garlic or bool(n)
            if not has_spice_cloves:
                out, n = re.subn(
                    r"\b(?:clous?\s+de\s+girofle|girofles?|cloves?)\b",
                    lambda m: garlic_noun(m.group(0)),
                    out,
                    flags=re.IGNORECASE,
                )
                changed_garlic = changed_garlic or bool(n)
        if changed_garlic:
            rules.append("garlic_clove_fr")

        if has_spice_cloves or not has_garlic_cloves:
            spice_replacements = (
                (r"\bgirofles?\s+(?:du\s+sol|moulues?|en\s+poudre)\b", "clous de girofle moulus"),
                (r"\bgirofles?,?\s+meurtris?\b", "clous de girofle écrasés"),
                (r"\b(?:girofles?|vêtements|cloves?)\b", "clous de girofle"),
            )
            changed_spice = False
            for pattern, value in spice_replacements:
                out, n = re.subn(pattern, value, out, flags=re.IGNORECASE)
                changed_spice = changed_spice or bool(n)
            if changed_spice:
                rules.append("clove_spice_fr")

    return out, sorted(set(rules))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    counts: Counter[str] = Counter()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.input.open(encoding="utf-8") as source, args.output.open("w", encoding="utf-8") as target:
        for line in source:
            if not line.strip():
                continue
            row = json.loads(line)
            machine = row.get("machine_translation", row.get("translation", ""))
            corrected, rules = apply_rules(row.get("source_text", ""), machine)
            if rules:
                row["machine_translation"] = machine
                row["translation"] = corrected
                row["glossary_corrections"] = rules
                for rule in rules:
                    counts[rule] += 1
            target.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Rows processed: {sum(counts.values()):,} glossary corrections")
    for rule, count in counts.most_common():
        print(f"{rule}: {count:,}")
    print(f"Output: {args.output}")
    print("Translations remain unreviewed; source/model text is preserved.")


if __name__ == "__main__":
    main()
