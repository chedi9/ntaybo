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
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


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

    # Backward compatibility: if the service returns complete translated
    # batch records, leave them intact for the existing validator.
    if isinstance(response, dict):
        return response
    if isinstance(response, list) and response and all(isinstance(row, dict) for row in response):
        return response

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

    for required in (loop_script, current_batch):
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

    while True:
        try:
            raw_batch = current_batch.read_text(encoding="utf-8")
            batch_value = json.loads(raw_batch)
            if batch_value in ({}, []):
                print("No pending batch in current_batch.json.")
                run_status(args.python, loop_script, workdir, cwd)
                break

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
            print("Copy DeepSeek's JSON array, paste it here, then press Enter on an empty line.\n")
        else:
            print("Clipboard utility unavailable. Install xclip or wl-clipboard.")
            print("Copy this request manually:\n")
            print(request)

        response = read_pasted_json()
        if response is None:
            print("\nStopped. Accepted translations and progress are preserved.")
            return 0

        temp_path: Path | None = None
        accepted = False
        try:
            restored = restore_compact_response(batch_value, response)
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

            print("\nChecking translations and restoring original IDs...")
            accepted = subprocess.run(command, cwd=cwd, check=False).returncode == 0
        except (OSError, ValueError) as exc:
            print(f"RESPONSE FORMAT ERROR: {exc}")
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

        if not accepted:
            print("\nNOT ACCEPTED. The same batch remains active.")
            print("Correct the response and paste the complete JSON array again.")
            continue

        accepted_this_session += 1
        print("\nBatch accepted and saved.")
        run_status(args.python, loop_script, workdir, cwd)

        try:
            next_raw = current_batch.read_text(encoding="utf-8")
        except OSError:
            print("The next current_batch.json was not found. Check the status above.")
            break
        next_hash = hashlib.sha256(next_raw.encode("utf-8")).hexdigest()
        if not next_raw.strip() or next_hash == old_hash:
            print("The current batch did not change; stopping to prevent duplicate work.")
            break
        print("\nPreparing and copying the next compact batch...\n")

    print(f"Session complete. Newly accepted batches: {accepted_this_session}.")
    print("Run the same command again to resume later.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped. Accepted translations are preserved.")
        raise SystemExit(130)
