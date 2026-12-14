#!/usr/bin/env python3
"""Estimate archive translation time from a live JSONL shard's recent rate."""

from __future__ import annotations

import argparse
import time
from datetime import timedelta
from pathlib import Path


def count_rows(paths: list[Path]) -> int:
    total = 0
    for path in paths:
        with path.open("rb") as source:
            total += sum(1 for line in source if line.strip())
    return total


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="JSONL source bundle")
    parser.add_argument("--translated", type=Path, nargs="+", required=True,
                        help="One or more live translated JSONL shards")
    parser.add_argument("--interval-seconds", type=float, default=60,
                        help="Sampling interval; longer intervals smooth batchy writes (default: 60)")
    args = parser.parse_args()

    if args.interval_seconds <= 0:
        parser.error("--interval-seconds must be positive")
    total = count_rows([args.source])
    start_count = count_rows(args.translated)
    print(f"Starting sample: {start_count:,}/{total:,} rows", flush=True)
    time.sleep(args.interval_seconds)
    end_count = count_rows(args.translated)
    delta = end_count - start_count
    elapsed = args.interval_seconds
    print(f"Ending sample: {end_count:,}/{total:,} rows ({delta:+,} rows in {elapsed:g}s)")

    if delta <= 0:
        print("ETA unavailable: no shard growth during the sample. Check that the runner is active.")
        return 0

    rate = delta / elapsed
    remaining = max(0, total - end_count)
    seconds_left = remaining / rate
    print(f"Recent rate: {rate:.2f} rows/second")
    print(f"Estimated remaining: {timedelta(seconds=int(seconds_left))} ({seconds_left / 3600:.1f} hours)")
    print("Estimate uses row counts and this sample's rate; text length, model load, and pauses can change throughput.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
