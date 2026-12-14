#!/usr/bin/env python3
"""Report validated translation progress by unique units and source occurrences."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as source:
        for line_no, line in enumerate(source, 1):
            if line.strip():
                yield line_no, json.loads(line)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Deduplicated source bundle JSONL")
    parser.add_argument("--translated", type=Path, nargs="+", required=True,
                        help="Combined output or one or more resumable worker shards")
    args = parser.parse_args()

    source_units: dict[str, tuple[str, int]] = {}
    source_occurrences: Counter[str] = Counter()
    source_unit_counts: Counter[str] = Counter()
    for line_no, row in read_jsonl(args.source):
        unit_id = row.get("unit_id")
        field = row.get("field")
        source_text = row.get("source_text")
        if not unit_id or not isinstance(field, str) or not isinstance(source_text, str):
            raise ValueError(f"{args.source}:{line_no}: malformed source unit")
        expected_id = hashlib.sha256((field + "\0" + source_text).encode("utf-8")).hexdigest()
        if unit_id != expected_id:
            raise ValueError(f"{args.source}:{line_no}: unit_id does not match source text")
        if unit_id in source_units:
            raise ValueError(f"{args.source}:{line_no}: duplicate source unit_id {unit_id}")
        occurrences = int(row.get("occurrences", 1))
        source_units[unit_id] = (field, occurrences)
        source_unit_counts[field] += 1
        source_occurrences[field] += occurrences

    # Capture each size before iteration so concurrent appends do not make this
    # snapshot's coverage depend on translation speed mid-report.
    translated_units: set[str] = set()
    translated_occurrences: Counter[str] = Counter()
    translated_unit_counts: Counter[str] = Counter()
    bad = Counter()
    translated_sizes = [(path, path.stat().st_size) for path in args.translated]
    for path, translated_size in translated_sizes:
        with path.open("rb") as translated:
            line_no = 0
            while translated.tell() < translated_size:
                raw = translated.readline()
                if not raw:
                    break
                line_no += 1
                try:
                    row: dict[str, Any] = json.loads(raw.decode("utf-8"))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    bad["invalid_json"] += 1
                    continue
                unit_id = row.get("unit_id")
                metadata = source_units.get(unit_id)
                if metadata is None:
                    bad["unknown_id"] += 1
                    continue
                field, occurrences = metadata
                if unit_id in translated_units:
                    bad["duplicate_id"] += 1
                    continue
                if row.get("field") != field or int(row.get("occurrences", 1)) != occurrences:
                    bad["source_metadata_mismatch"] += 1
                    continue
                if not row.get("translation", "").strip():
                    bad["empty_translation"] += 1
                    continue
                translated_units.add(unit_id)
                translated_occurrences[field] += occurrences
                translated_unit_counts[field] += 1

    source_total = len(source_units)
    occurrence_total = sum(source_occurrences.values())
    translated_total = len(translated_units)
    occurrence_done = sum(translated_occurrences.values())
    print(f"Unique units: {translated_total:,}/{source_total:,} ({translated_total / max(1, source_total):.1%})")
    print(f"Source occurrences covered: {occurrence_done:,}/{occurrence_total:,} ({occurrence_done / max(1, occurrence_total):.1%})")
    for field in sorted(source_occurrences):
        done = translated_occurrences[field]
        total = source_occurrences[field]
        units_total = source_unit_counts[field]
        units_done = translated_unit_counts[field]
        print(f"{field}: units {units_done:,}/{units_total:,}; occurrences {done:,}/{total:,} ({done / max(1, total):.1%})")
    print(f"Invalid output rows: {dict(bad) if bad else 0}")
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
