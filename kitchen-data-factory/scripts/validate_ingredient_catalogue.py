#!/usr/bin/env python3
"""Validate an ingredient catalogue and report ambiguous aliases."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from ingredient_resolution import build_catalogue_index, load_catalogue  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue", help="Path to ingredient catalogue JSON")
    parser.add_argument("--json", dest="json_path", help="Optional path for a machine-readable report")
    args = parser.parse_args()

    records = load_catalogue(args.catalogue)
    index = build_catalogue_index(records)
    report = dict(index.validation)
    report["collisions"] = {
        alias: [
            {"id": item.get("id"), "canonical_name": item.get("canonical_name")}
            for item in candidates
        ]
        for alias, candidates in sorted(index.collisions.items())
    }

    print("INGREDIENT CATALOGUE VALIDATION")
    print(f"Records: {report['record_count']}")
    print(f"Unique IDs: {report['unique_id_count']}")
    print(f"Safe aliases: {report['safe_alias_count']}")
    print(f"Cross-ID collisions: {report['collision_count']}")
    print(f"Records without aliases: {report['records_without_aliases']}")
    print(f"Structural issues: {len(report['issues'])}")

    if index.collisions:
        print("\nAMBIGUOUS ALIASES (excluded from automatic lookup)")
        for alias, candidates in sorted(index.collisions.items()):
            owners = ", ".join(
                f"{item.get('id')} ({item.get('canonical_name')})"
                for item in candidates
            )
            print(f"- {alias}: {owners}")

    if args.json_path:
        Path(args.json_path).write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"\nJSON report: {args.json_path}")

    print("\nVALID" if report["valid"] else "\nINVALID — review issues before enabling this catalogue")
    return 0 if report["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
