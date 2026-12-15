#!/usr/bin/env python3
"""Compact clipboard-driven translation loop for Ntaybo.

The model receives only [field, context_title, source_text] rows and returns
[translation_fr, translation_ar] pairs in the same order. This helper restores
the original IDs and metadata before passing the result to the existing validator.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from datetime import datetime, timezone


UNIT_LIST_KEYS = ("units", "items", "records", "batch")


def copy_to_clipboard(text: str) -> tuple[bool, str]:
    data = text.encode("utf-8")
    candidates: list[tuple[list[str], str]] = []
    if shutil.which("wl-copy"):
        candidates.append((["wl-copy"], "wl-copy"))
    if shutil.which("xclip"):
        candidates.append((["xclip", "-selection", "clipboard", "-in"], "xclip"))
    if shutil.which("xsel"):
        candidates.append((["xsel", "--clipboard", "--input"], "xsel"))
    if shutil.which("pbcopy"):
        candidates.append((["pbcopy"], "pbcopy"))
    if os.name == "nt":
        candidates.append((["clip"], "clip"))

    for command, label in candidates:
        try:
            result = subprocess.run(
                command, input=data, stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE, timeout=8, check=False
            )
            if result.returncode == 0:
                return True, label
        except (OSError, subprocess.TimeoutExpired):
            continue
    return False, ""


def locate_units(batch: Any) -> tuple[list[dict[str, Any]], str | None]:
    """Return the unit list and its wrapper key, or fail on unknown shapes."""
    if isinstance(batch, list) and all(isinstance(row, dict) for row in batch):
        return batch, None
    if isinstance(batch, dict):
        for key in UNIT_LIST_KEYS:
            value = batch.get(key)
            if isinstance(value, list) and all(isinstance(row, dict) for row in value):
                return value, key
    raise ValueError(
        "Unsupported current_batch.json structure. Expected a list of unit "
        "objects or an object containing a units/items/records/batch list."
    )


def build_compact_request(batch: Any) -> tuple[str, int]:
    units, _wrapper_key = locate_units(batch)
    compact_rows: list[list[str]] = []

    for index, unit in enumerate(units):
        source = unit.get("source_text")
        if not isinstance(source, str):
            raise ValueError(f"Unit {index} has no string source_text field.")
        field = unit.get("field", "")
        context = unit.get("context_title", "")
        compact_rows.append([
            str(field) if field is not None else "",
            str(context) if context is not None else "",
            source,
        ])

    compact_json = json.dumps(compact_rows, ensure_ascii=False, separators=(",", ":"))
    request = (
        "Translate every source string into French and Arabic.\n"
        "Input rows are [field, recipe_context, source_text].\n"
        "Return ONLY a JSON array in the SAME ORDER, with exactly one "
        "[translation_fr, translation_ar] pair per input row.\n"
        "Do not return IDs, keys, explanations, or Markdown. Do not skip rows.\n"
        "Use natural, clear French and standard written Arabic. Keep the meaning "
        "and cooking terminology accurate. Never add, remove, or alter ingredients, "
        "quantities, units, temperatures, timings, or instructions.\n"
        "If one row cannot be translated, keep its position and return [null,null] for that row. Never omit a row.\n"
        "For titles, translate as natural recipe titles. For ingredient lines, "
        "preserve every amount and unit. For steps, preserve the complete action "
        "and sequence.\n"
    )
    request += "\nRows:\n" + compact_json
    return request, len(units)


def restore_compact_response(batch: Any, response: Any) -> Any:
    """Restore compact pairs inside the original batch envelope."""
    units, wrapper_key = locate_units(batch)

    if isinstance(response, dict) and isinstance(response.get("translations"), list):
        response = response["translations"]

    # Backward compatibility: preserve a complete response envelope, or
    # wrap a bare list of translated item records in the original envelope.
    if isinstance(response, dict):
        return response
    if isinstance(response, list) and response and all(isinstance(row, dict) for row in response):
        if wrapper_key is None:
            raise ValueError("Current batch has no item wrapper; cannot preserve batch_id.")
        restored_batch = copy.deepcopy(batch)
        restored_batch[wrapper_key] = response
        return restored_batch

    if not isinstance(response, list):
        raise ValueError("Expected a JSON array of [French, Arabic] translation pairs.")

    if len(response) != len(units):
        raise ValueError(
            f"Wrong number of translations: expected {len(units)}, received {len(response)}."
        )

    restored_units = copy.deepcopy(units)
    for index, (unit, pair) in enumerate(zip(restored_units, response)):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(
                f"Translation row {index + 1} must be exactly [French, Arabic]."
            )
        french, arabic = pair
        if not isinstance(french, str) or not french.strip():
            raise ValueError(f"French translation is empty or invalid at row {index + 1}.")
        if not isinstance(arabic, str) or not arabic.strip():
            raise ValueError(f"Arabic translation is empty or invalid at row {index + 1}.")
        unit["translation_fr"] = french.strip()
        unit["translation_ar"] = arabic.strip()

    # The validator checks batch_id before validating translated items.
    # Preserve the exact current_batch.json envelope, including batch_id,
    # source_sha256 and target_languages, and replace only its items.
    if wrapper_key is None:
        raise ValueError("Current batch has no item wrapper; cannot preserve batch_id.")
    restored_batch = copy.deepcopy(batch)
    restored_batch[wrapper_key] = restored_units
    return restored_batch



def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json_atomic(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", prefix=path.name + ".",
            suffix=".tmp", dir=path.parent, delete=False
        ) as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
            temp_path = Path(handle.name)
        os.replace(temp_path, path)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink(missing_ok=True)


def load_error_queue(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(value, dict):
        return value
    if isinstance(value, list):
        return {
            str(row["unit_id"]): row
            for row in value
            if isinstance(row, dict) and row.get("unit_id")
        }
    raise ValueError(f"Unsupported error queue format: {path}")


def write_error_report(queue: dict[str, dict[str, Any]], path: Path) -> None:
    """Create a readable local report alongside the machine-readable repair queue."""
    lines = [
        "# Ntaybo deferred translation errors",
        "",
        "Unresolved text units: {}".format(len(queue)),
        "",
        "These rows were not accepted as translations. Repair them before review/publication.",
        "",
    ]
    for index, row in enumerate(queue.values(), 1):
        lines.extend([
            "## {}. {} — {}".format(index, row.get("field", "unknown"), row.get("context_title", "")),
            "",
            "- Unit ID: {}".format(row.get("unit_id", "")),
            "- Recipe ID: {}".format(row.get("recipe_id", "")),
            "- Batch: {}".format(row.get("batch_id", "")),
            "- Reason: {}".format(row.get("reason", "")),
            "- Attempts: {}".format(row.get("attempts", 0)),
            "",
            "Source text:",
            "",
            str(row.get("source_text", "")).replace("\n", "\n> "),
            "",
        ])
    report_path = path.with_suffix(".md")
    report_path.write_text("\n".join(lines), encoding="utf-8")


def number_signature(value: str) -> list[str]:
    """Extract numeric tokens while normalizing Arabic digits and common fractions."""
    value = value.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    fractions = {
        "½": "1/2", "¼": "1/4", "¾": "3/4", "⅓": "1/3",
        "⅔": "2/3", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8",
        "⅞": "7/8",
    }
    for source, target in fractions.items():
        value = value.replace(source, target)
    return [
        token.replace(",", ".")
        for token in re.findall(r"\d+(?:[.,]\d+)?", value)
    ]


def translation_problem(unit: dict[str, Any], pair: Any) -> str | None:
    """Return a defer reason, or None when a translation pair is structurally safe."""
    if not isinstance(pair, list) or len(pair) != 2:
        return "malformed_or_missing_pair"

    french, arabic = pair
    if not isinstance(french, str) or not french.strip():
        return "missing_french_translation"
    if not isinstance(arabic, str) or not arabic.strip():
        return "missing_arabic_translation"

    def looks_like_error(text: str) -> bool:
        value = text.strip().lower()
        markers = (
            "error:", "unable to translate", "cannot translate",
            "translation unavailable", "n/a", "null", "not translated",
        )
        return value in {"", "error", "failed", "none", "null", "n/a"} or value.startswith(markers)

    if looks_like_error(french) or looks_like_error(arabic):
        return "model_returned_error_or_placeholder"

    source_numbers = number_signature(str(unit.get("source_text", "")))
    french_numbers = number_signature(french)
    arabic_numbers = number_signature(arabic)
    if source_numbers != french_numbers:
        return (
            "numeric_tokens_mismatch_fr:"
            f"source={source_numbers!r};translated={french_numbers!r}"
        )
    if source_numbers != arabic_numbers:
        return (
            "numeric_tokens_mismatch_ar:"
            f"source={source_numbers!r};translated={arabic_numbers!r}"
        )
    return None


def add_deferred(
    queue: dict[str, dict[str, Any]],
    unit: dict[str, Any],
    reason: str,
    batch_id: str,
) -> None:
    unit_id = str(unit.get("unit_id", ""))
    if not unit_id:
        raise ValueError("Cannot defer a unit without unit_id.")
    old = queue.get(unit_id, {})
    queue[unit_id] = {
        "unit_id": unit_id,
        "recipe_id": unit.get("recipe_id"),
        "field": unit.get("field"),
        "item_index": unit.get("item_index"),
        "context_title": unit.get("context_title", ""),
        "source_text": unit.get("source_text", ""),
        "batch_id": batch_id,
        "reason": reason,
        "attempts": int(old.get("attempts", 0)),
        "first_deferred_at": old.get("first_deferred_at", now_utc()),
        "last_deferred_at": now_utc(),
    }


def make_next_batch_after_skip(workdir: Path, current_batch: dict[str, Any]) -> None:
    """Advance a batch containing no safely acceptable rows, preserving its deferred rows."""
    state_path = workdir / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    units = json.loads((workdir / "units.json").read_text(encoding="utf-8"))
    next_index = int(state.get("next_unit_index", 0))
    batch_size = int(state.get("batch_size", 100))

    # accepted_batches also acts as the monotonic batch sequence in the existing
    # generator. A fully deferred batch is processed, but not counted as a good translation.
    state["accepted_batches"] = int(state.get("accepted_batches", 0)) + 1
    state["updated_at"] = now_utc()

    current_path = workdir / "current_batch.json"
    if next_index < len(units):
        end = min(next_index + batch_size, len(units))
        batch_number = state["accepted_batches"] + 1
        payload = {
            "batch_id": f"batch_{batch_number:04d}",
            "source_sha256": state["source_sha256"],
            "target_languages": ["fr", "ar"],
            "items": units[next_index:end],
        }
        write_json_atomic(workdir / "batches" / f"batch_{batch_number:04d}.json", payload)
        write_json_atomic(current_path, payload)
        state["next_unit_index"] = end
    else:
        current_path.unlink(missing_ok=True)

    save_path = state_path
    write_json_atomic(save_path, state)


def accept_subset_with_validator(
    *,
    batch_path: Path,
    original_batch: dict[str, Any],
    subset_batch: dict[str, Any],
    loop_script: Path,
    workdir: Path,
    cwd: Path,
    python: str,
    provider: str,
    model: str,
) -> bool:
    """Run the existing validator against only the safely translated subset."""
    original_bytes = batch_path.read_bytes()
    translated_path: Path | None = None
    accepted = False
    try:
        write_json_atomic(batch_path, subset_batch)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix="_translated.json",
            prefix="ntaybo_", dir=workdir, delete=False
        ) as handle:
            json.dump(subset_batch, handle, ensure_ascii=False, indent=2)
            translated_path = Path(handle.name)

        command = [
            python, str(loop_script), "accept",
            "--workdir", str(workdir),
            "--translated", str(translated_path),
            "--provider", provider,
        ]
        if model:
            command.extend(["--model", model])

        print(f"Validating {len(subset_batch.get('items', []))} safe rows...")
        accepted = subprocess.run(command, cwd=cwd, check=False).returncode == 0
        return accepted
    finally:
        if translated_path is not None:
            translated_path.unlink(missing_ok=True)
        if not accepted:
            # Restore the full pending batch if validation failed. If it succeeded,
            # accept_batch() has already generated the next batch or removed this file.
            batch_path.write_bytes(original_bytes)


def build_repair_request(queue: dict[str, dict[str, Any]]) -> str:
    ordered = list(queue.values())
    rows = [
        [str(row.get("field") or ""), str(row.get("context_title") or ""),
         str(row.get("source_text") or "")]
        for row in ordered
    ]
    compact = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    return (
        "FINAL NTAYBO TRANSLATION REPAIR. Translate each source row into French and Arabic.\\n"
        "Rows are [field, recipe_context, source_text]. Return ONLY a JSON array in the SAME ORDER.\\n"
        "Each output row must be [translation_fr, translation_ar]. Return exactly one row per input row.\\n"
        "If a source row cannot be translated confidently, return [null,null] for that row; "
        "do not omit it and do not shift the order.\\n"
        "Preserve all quantities, digits, fractions, units, temperatures, and timings exactly. "
        "Use clear natural French and standard written Arabic. No prose or Markdown.\\n"
        "Rows:\\n" + compact
    )


def repair_error_queue(
    *,
    queue_path: Path,
    workdir: Path,
    provider: str,
    model: str,
) -> None:
    """At the end, repeatedly copy unresolved rows and patch successful repairs into ledger.json."""
    ledger_path = workdir / "ledger.json"
    history_path = workdir / "translation_repair_history.jsonl"

    while True:
        queue = load_error_queue(queue_path)
        if not queue:
            print("\\nNo deferred translation errors remain.")
            return

        request = build_repair_request(queue)
        copied, tool = copy_to_clipboard(request)
        print("\\n" + "=" * 68)
        print(f"FINAL REPAIR QUEUE: {len(queue):,} unresolved text units")
        if copied:
            print(f"Repair request copied to clipboard ({tool}).")
        else:
            print("Clipboard utility unavailable; copy the request below manually.")
            print(request)

        response = read_pasted_json()
        if response is None:
            print("\\nRepair stopped. Unresolved rows remain saved in translation_errors.json.")
            return
        if isinstance(response, dict) and isinstance(response.get("translations"), list):
            response = response["translations"]
        if not isinstance(response, list):
            print("Expected a JSON array. No rows were changed; copying the queue again.")
            continue

        ordered = list(queue.values())
        if len(response) != len(ordered):
            print(
                f"Expected exactly {len(ordered)} repair rows, received {len(response)}. "
                "No rows were applied because positional alignment is uncertain."
            )
            continue
        if len(response) > len(ordered):
            print(
                f"Received {len(response)} rows for {len(ordered)} items. "
                "Extra rows will be ignored."
            )

        ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.exists() else {}
        if not isinstance(ledger, dict):
            raise ValueError("ledger.json must contain an object keyed by unit_id.")

        fixed = 0
        updated_history: list[dict[str, Any]] = []
        remaining: dict[str, dict[str, Any]] = {}

        for index, error_row in enumerate(ordered):
            unit_id = str(error_row["unit_id"])
            pair = response[index] if index < len(response) else None
            problem = translation_problem(error_row, pair)
            if problem:
                entry = dict(error_row)
                entry["reason"] = problem if pair is not None else "missing_repair_response"
                entry["attempts"] = int(entry.get("attempts", 0)) + 1
                entry["last_deferred_at"] = now_utc()
                remaining[unit_id] = entry
                continue

            french, arabic = pair
            stamp = now_utc()
            ledger[unit_id] = {
                "unit_id": unit_id,
                "recipe_id": error_row.get("recipe_id"),
                "field": error_row.get("field"),
                "item_index": error_row.get("item_index"),
                "source_text": error_row.get("source_text"),
                "translation_fr": french.strip(),
                "translation_ar": arabic.strip(),
                "provider": provider,
                "model": model,
                "recorded_at": stamp,
            }
            updated_history.append({
                "unit_id": unit_id,
                "recipe_id": error_row.get("recipe_id"),
                "field": error_row.get("field"),
                "reason_before_repair": error_row.get("reason"),
                "provider": provider,
                "model": model,
                "recorded_at": stamp,
            })
            fixed += 1

        write_json_atomic(ledger_path, ledger)
        if updated_history:
            with history_path.open("a", encoding="utf-8") as history:
                for entry in updated_history:
                    history.write(json.dumps(entry, ensure_ascii=False) + "\\n")
        write_json_atomic(queue_path, remaining)
        write_error_report(remaining, queue_path)

        print(f"Repaired and saved: {fixed:,}")
        print(f"Still unresolved: {len(remaining):,}")
        if not remaining:
            print("All deferred translations have been repaired.")
            return
        print("Only unresolved rows will be copied again.")


def extract_json(buffer: str) -> Any | None:
    decoder = json.JSONDecoder()
    for index, char in enumerate(buffer):
        if char not in "[{":
            continue
        try:
            value, _end = decoder.raw_decode(buffer[index:])
            return value
        except json.JSONDecodeError:
            continue
    return None


def read_pasted_json() -> Any | None:
    print("Paste the complete JSON translation array, then press Enter on an empty line.")
    print("Ctrl+C stops safely. Accepted batches remain saved.\n")
    while True:
        lines: list[str] = []
        while True:
            line = sys.stdin.readline()
            if line == "":
                return None
            if not line.strip() and lines:
                parsed = extract_json("".join(lines))
                if parsed is not None:
                    return parsed
                print("That response is not valid complete JSON. Paste it again.\n")
                break
            if line.strip():
                lines.append(line)


def run_status(python: str, loop_script: Path, workdir: Path, cwd: Path) -> None:
    subprocess.run(
        [python, str(loop_script), "status", "--workdir", str(workdir)],
        cwd=cwd,
        check=False,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compact Ntaybo copy/paste translation loop."
    )
    parser.add_argument("--workdir", default="ntaybo_translation")
    parser.add_argument("--loop-script", default="ntaybo_translation_loop.py")
    parser.add_argument("--provider", default="DeepSeek")
    parser.add_argument("--model", default="")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="Set the size of batches generated after the current pending batch (1-250).",
    )
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args()

    cwd = Path.cwd()
    workdir = (cwd / args.workdir).resolve()
    loop_script = (cwd / args.loop_script).resolve()
    current_batch = workdir / "current_batch.json"

    for required in (loop_script, workdir / "state.json", workdir / "units.json"):
        if not required.is_file():
            print(f"ERROR: Required file not found: {required}")
            return 2

    print("\nNTAYBO — COMPACT COPY / PASTE TRANSLATION")
    print("IDs and metadata are kept locally; DeepSeek receives only the text needed.")

    if args.batch_size is not None:
        if not 1 <= args.batch_size <= 250:
            print("ERROR: --batch-size must be between 1 and 250.")
            return 2
        state_path = workdir / "state.json"
        try:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            if not isinstance(state, dict) or "batch_size" not in state:
                raise ValueError("state.json has no batch_size field.")
            old_size = int(state["batch_size"])
            state["batch_size"] = args.batch_size
            state_path.write_text(
                json.dumps(state, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(
                f"Future batch size changed: {old_size} -> {args.batch_size}. "
                "The current pending batch is unchanged.\n"
            )
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"ERROR: Could not update state.json safely: {exc}")
            return 2
    else:
        print()

    accepted_this_session = 0
    deferred_path = workdir / "translation_errors.json"

    while current_batch.exists():
        try:
            raw_batch = current_batch.read_text(encoding="utf-8")
            batch_value = json.loads(raw_batch)
            if batch_value in ({}, []):
                current_batch.unlink(missing_ok=True)
                break

            batch_units, wrapper_key = locate_units(batch_value)
            if wrapper_key is None:
                raise ValueError("Current batch lacks a batch envelope; expected an items array.")
            old_hash = hashlib.sha256(raw_batch.encode("utf-8")).hexdigest()
            request, unit_count = build_compact_request(batch_value)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            print(f"ERROR: {exc}")
            return 2

        copied, clipboard_tool = copy_to_clipboard(request)
        print("=" * 68)
        print(f"NEXT BATCH | {unit_count} text units | accepted this session: {accepted_this_session}")
        print(f"Compact request size: {len(request):,} characters")
        if copied:
            print(f"Copied to clipboard ({clipboard_tool}). Paste it into DeepSeek.")
            print("Copy its JSON array, paste it here, then press Enter on an empty line.\n")
        else:
            print("Clipboard utility unavailable. Install xclip or wl-clipboard.")
            print("Copy this request manually:\n")
            print(request)

        response = read_pasted_json()
        if response is None:
            print("\nStopped. Accepted translations and deferred errors are preserved.")
            return 0
        if isinstance(response, dict) and isinstance(response.get("translations"), list):
            response = response["translations"]

        # Compact pair format: salvage good rows, defer only defective rows.
        if isinstance(response, list) and (
            not response or not all(isinstance(row, dict) for row in response)
        ):
            queue = load_error_queue(deferred_path)
            pairs = response
            if len(pairs) != len(batch_units):
                print(
                    f"Row count mismatch: expected {len(batch_units)}, received {len(pairs)}. "
                    "Alignment is uncertain; the whole batch will be deferred safely."
                )
                for unit in batch_units:
                    add_deferred(
                        queue, unit,
                        f"response_row_count_mismatch:{len(pairs)}_of_{len(batch_units)}",
                        str(batch_value.get("batch_id", "unknown")),
                    )
                good_units: list[dict[str, Any]] = []
                bad_count = len(batch_units)
            else:
                good_units = []
                bad_count = 0
                for index, (unit, pair) in enumerate(zip(batch_units, pairs), 1):
                    problem = translation_problem(unit, pair)
                    if problem:
                        add_deferred(
                            queue, unit, f"row_{index}:{problem}",
                            str(batch_value.get("batch_id", "unknown")),
                        )
                        bad_count += 1
                    else:
                        translated_unit = copy.deepcopy(unit)
                        translated_unit["translation_fr"] = pair[0].strip()
                        translated_unit["translation_ar"] = pair[1].strip()
                        good_units.append(translated_unit)

            write_json_atomic(deferred_path, queue)
            write_error_report(queue, deferred_path)
            print(f"Deferred for later repair: {bad_count}")
            print(f"Safe rows ready for acceptance: {len(good_units)}")

            if good_units:
                subset_batch = copy.deepcopy(batch_value)
                subset_batch[wrapper_key] = good_units
                accepted = accept_subset_with_validator(
                    batch_path=current_batch,
                    original_batch=batch_value,
                    subset_batch=subset_batch,
                    loop_script=loop_script,
                    workdir=workdir,
                    cwd=cwd,
                    python=args.python,
                    provider=args.provider,
                    model=args.model,
                )
                if accepted:
                    accepted_this_session += 1
                    print("Safe rows accepted; deferred rows remain in translation_errors.json.")
                else:
                    print("Validator rejected the safe subset. Deferring its rows for final repair.")
                    queue = load_error_queue(deferred_path)
                    for unit in good_units:
                        add_deferred(
                            queue, unit, "existing_validator_rejected_row",
                            str(batch_value.get("batch_id", "unknown")),
                        )
                    write_json_atomic(deferred_path, queue)
                    write_error_report(queue, deferred_path)
                    make_next_batch_after_skip(workdir, batch_value)
            else:
                print("No safe rows in this batch; moving on and saving all rows for final repair.")
                make_next_batch_after_skip(workdir, batch_value)

            run_status(args.python, loop_script, workdir, cwd)
        else:
            # Backward compatibility: a full response object is still handled by
            # the original strict validator. It is never partially rewritten.
            try:
                restored = restore_compact_response(batch_value, response)
                temp_path: Path | None = None
                try:
                    with tempfile.NamedTemporaryFile(
                        mode="w", encoding="utf-8", suffix="_translated.json",
                        prefix="ntaybo_", dir=workdir, delete=False
                    ) as temp_file:
                        json.dump(restored, temp_file, ensure_ascii=False, indent=2)
                        temp_path = Path(temp_file.name)

                    command = [
                        args.python, str(loop_script), "accept",
                        "--workdir", str(workdir), "--translated", str(temp_path),
                        "--provider", args.provider,
                    ]
                    if args.model:
                        command.extend(["--model", args.model])
                    print("\nChecking full response with existing validator...")
                    result = subprocess.run(command, cwd=cwd, check=False)
                    if result.returncode == 0:
                        accepted_this_session += 1
                    else:
                        print("\nNOT ACCEPTED. The same batch remains active.")
                        continue
                finally:
                    if temp_path is not None:
                        temp_path.unlink(missing_ok=True)
            except (OSError, ValueError) as exc:
                print(f"RESPONSE FORMAT ERROR: {exc}")
                continue
            run_status(args.python, loop_script, workdir, cwd)

        if current_batch.exists():
            try:
                next_raw = current_batch.read_text(encoding="utf-8")
            except OSError:
                next_raw = ""
            next_hash = hashlib.sha256(next_raw.encode("utf-8")).hexdigest()
            if next_raw and next_hash == old_hash:
                print("The current batch did not change; stopping to prevent duplicate work.")
                return 2
            print("\nPreparing and copying the next batch...\n")

    print(f"\nMain translation pass finished. Safely accepted batches this session: {accepted_this_session}.")
    run_status(args.python, loop_script, workdir, cwd)
    try:
        repair_error_queue(
            queue_path=deferred_path,
            workdir=workdir,
            provider=args.provider,
            model=args.model,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"REPAIR QUEUE ERROR: {exc}")
        print(f"Deferred items remain saved at: {deferred_path}")
        return 2

    run_status(args.python, loop_script, workdir, cwd)
    print("\nTranslation session finished. No database writes or deployment were performed.")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped. Accepted translations are preserved.")
        raise SystemExit(130)
