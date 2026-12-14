#!/usr/bin/env python3
"""Translate a deduplicated archive JSONL bundle with installed Argos models.

Writes a resumable checkpoint JSONL. Requires Argos Translate plus the matching
English-to-target model installed locally; it never sends text over the network.
"""
from __future__ import annotations

import argparse
import json
import hashlib
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def translate_records(records, pkg_translation, ct_translator, settings):
    """Batch short recipe fields through CTranslate2 in one model call."""
    pkg = pkg_translation.pkg
    sentences = []
    spans = []
    for row in records:
        pieces = [p.strip() for p in re.split(r"(?<=[.!?])\s+|[\r\n]+", row["source_text"]) if p.strip()]
        start = len(sentences)
        sentences.extend(pieces or [row["source_text"]])
        spans.append((start, len(sentences)))
    tokenized = [pkg.tokenizer.encode(sentence) for sentence in sentences]
    target_prefix = [[pkg.target_prefix]] * len(tokenized) if pkg.target_prefix else None
    results = ct_translator.translate_batch(
        tokenized,
        target_prefix=target_prefix,
        replace_unknowns=True,
        max_batch_size=settings.batch_size,
        batch_type="tokens",
        beam_size=settings.beam_size,
        num_hypotheses=1,
        length_penalty=0.2,
        return_scores=True,
    )
    translated = []
    for result in results:
        value = pkg.tokenizer.decode(result.hypotheses[0]).strip()
        if pkg.target_prefix and value.startswith(pkg.target_prefix):
            value = value[len(pkg.target_prefix):].strip()
        translated.append(value)
    return [" ".join(translated[start:end]).strip() for start, end in spans]


def translate_shard(job: tuple[str, str, str, int, int, int, int]) -> tuple[int, int]:
    input_name, output_name, target_code, shard, shards, limit, batch_size = job
    import argostranslate.translate
    import ctranslate2
    from argostranslate import settings

    installed = argostranslate.translate.get_installed_languages()
    source = next((x for x in installed if x.code == "en"), None)
    target = next((x for x in installed if x.code == target_code), None)
    if source is None or target is None or source.get_translation(target) is None:
        raise RuntimeError(f"No installed Argos en->{target_code} package")
    translator = source.get_translation(target)
    pkg_translation = translator.underlying
    pkg = pkg_translation.pkg
    if pkg_translation.translator is None:
        pkg_translation.translator = ctranslate2.Translator(
            str(pkg.package_path / "model"),
            device=settings.device,
            inter_threads=settings.inter_threads,
            intra_threads=settings.intra_threads,
            compute_type=settings.compute_type,
        )
    ct_translator = pkg_translation.translator

    output_path = Path(output_name)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    completed: set[str] = set()
    if output_path.exists():
        with output_path.open(encoding="utf-8") as f:
            completed = {json.loads(line)["unit_id"] for line in f if line.strip()}
    newly_done = 0
    next_report = 1000
    batch = []
    with Path(input_name).open(encoding="utf-8") as inp, output_path.open("a", encoding="utf-8") as out:
        for line in inp:
            if not line.strip():
                continue
            row = json.loads(line)
            if int(hashlib.sha256(row["unit_id"].encode()).hexdigest()[:8], 16) % shards != shard:
                continue
            if row["unit_id"] in completed:
                continue
            if limit and newly_done + len(batch) >= limit:
                flush_batch(out, batch, pkg_translation, ct_translator, settings, shard, shards)
                newly_done += len(batch)
                batch.clear()
                if newly_done >= next_report:
                    print(f"shard {shard + 1}/{shards}: translated {newly_done:,}", flush=True)
                    next_report = (newly_done // 1000 + 1) * 1000
                break
            batch.append(row)
            if len(batch) >= batch_size:
                flush_batch(out, batch, pkg_translation, ct_translator, settings, shard, shards)
                newly_done += len(batch)
                batch.clear()
                if newly_done >= next_report:
                    print(f"shard {shard + 1}/{shards}: translated {newly_done:,}", flush=True)
                    next_report = (newly_done // 1000 + 1) * 1000
        if batch:
            flush_batch(out, batch, pkg_translation, ct_translator, settings, shard, shards)
            newly_done += len(batch)
    return shard, newly_done


def flush_batch(out, batch, pkg_translation, ct_translator, settings, shard, shards):
    for row, translation in zip(batch, translate_records(batch, pkg_translation, ct_translator, settings)):
        if not translation:
            raise RuntimeError(f"Empty translation for {row['unit_id']}")
        row["translation"] = translation
        out.write(json.dumps(row, ensure_ascii=False) + "\n")
    out.flush()
    os.fsync(out.fileno())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--target", choices=("fr", "ar"), required=True)
    parser.add_argument("--limit", type=int, default=0, help="Translate only first N pending units (pilot)")
    parser.add_argument("--workers", type=int, default=1, help="Parallel CPU workers; each writes a resumable shard")
    parser.add_argument("--batch-size", type=int, default=32, help="Source strings sent to CTranslate2 at once")
    args = parser.parse_args()

    try:
        import argostranslate.translate  # noqa: F401
    except ImportError as exc:
        raise SystemExit("Argos Translate is not installed. Install it and its English-to-target model first.") from exc
    if args.workers < 1 or args.workers > 4:
        raise SystemExit("--workers must be between 1 and 4")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    jobs = []
    for shard in range(args.workers):
        shard_path = args.output.with_name(args.output.name + f".part-{shard:02d}")
        jobs.append((str(args.input), str(shard_path), args.target, shard, args.workers, args.limit, args.batch_size))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(translate_shard, jobs))

    # Deterministic combined bundle; shard files are retained as resumable checkpoints.
    with args.output.open("w", encoding="utf-8") as combined:
        for shard in range(args.workers):
            shard_path = args.output.with_name(args.output.name + f".part-{shard:02d}")
            if shard_path.exists():
                with shard_path.open(encoding="utf-8") as source_file:
                    for line in source_file:
                        combined.write(line)
    print(f"New translations written: {sum(count for _, count in results):,}")
    print(f"Combined checkpoint: {args.output}; shard checkpoints retained")


if __name__ == "__main__":
    main()
