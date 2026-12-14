#!/usr/bin/env python3
"""Split a single Argos JSONL checkpoint into deterministic worker shards.

Run only after stopping the translator. Shard selection matches
run_argos_translation.py: sha256(unit_id) prefix modulo worker count.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path


def shard_for(unit_id: str, workers: int) -> int:
    return int(hashlib.sha256(unit_id.encode()).hexdigest()[:8], 16) % workers


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Existing single-worker .part-00 checkpoint")
    parser.add_argument("--output", type=Path, required=True, help="Runner output base, without .part-NN")
    parser.add_argument("--workers", type=int, required=True)
    args = parser.parse_args()
    if args.workers < 2 or args.workers > 4:
        parser.error("--workers must be between 2 and 4")
    if not args.input.is_file():
        parser.error(f"checkpoint does not exist: {args.input}")

    targets = [args.output.with_name(args.output.name + f".part-{i:02d}") for i in range(args.workers)]
    existing = [path for path in targets if path.exists() and path != args.input]
    if existing:
        parser.error("refusing to overwrite existing worker shards: " + ", ".join(map(str, existing)))
    backup = args.input.with_name(args.input.name + ".pre-repartition.bak")
    if backup.exists():
        parser.error(f"backup already exists: {backup}")

    counts = [0] * args.workers
    seen: set[str] = set()
    temp_paths: list[Path] = []
    try:
        with tempfile.TemporaryDirectory(prefix="archive-shards-", dir=args.input.parent) as temp_dir:
            handles = []
            for shard in range(args.workers):
                path = Path(temp_dir) / f"part-{shard:02d}"
                temp_paths.append(path)
                handles.append(path.open("w", encoding="utf-8"))
            try:
                with args.input.open(encoding="utf-8") as source:
                    for line_number, line in enumerate(source, 1):
                        if not line.strip():
                            continue
                        row = json.loads(line)
                        unit_id = row.get("unit_id")
                        if not isinstance(unit_id, str) or not unit_id:
                            raise ValueError(f"line {line_number}: missing unit_id")
                        if unit_id in seen:
                            raise ValueError(f"duplicate unit_id in checkpoint: {unit_id}")
                        seen.add(unit_id)
                        shard = shard_for(unit_id, args.workers)
                        handles[shard].write(line if line.endswith("\n") else line + "\n")
                        counts[shard] += 1
                for handle in handles:
                    handle.flush()
                    os.fsync(handle.fileno())
            finally:
                for handle in handles:
                    handle.close()

            # Preserve the original before replacing part-00. All new shards
            # are complete and validated before any target is changed.
            os.replace(args.input, backup)
            try:
                for source_path, target_path in zip(temp_paths, targets):
                    os.replace(source_path, target_path)
            except BaseException:
                # Restore the original checkpoint if installation was partial.
                for target_path in targets:
                    if target_path.exists():
                        target_path.unlink()
                os.replace(backup, args.input)
                raise
    except BaseException:
        raise

    print(f"Repartitioned {sum(counts):,} unique rows across {args.workers} shards.")
    for shard, count in enumerate(counts):
        print(f"part-{shard:02d}: {count:,}")
    print(f"Original checkpoint backup: {backup}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
