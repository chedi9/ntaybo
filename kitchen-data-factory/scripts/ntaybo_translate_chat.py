#!/usr/bin/env python3
"""Clipboard-driven translation loop for Ntaybo.

Run from the local translation starter directory. The script copies the next
batch plus the translation instructions to the clipboard, waits for a pasted
JSON response, validates it through ntaybo_translation_loop.py, and repeats.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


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
                command,
                input=data,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=8,
                check=False,
            )
            if result.returncode == 0:
                return True, label
        except (OSError, subprocess.TimeoutExpired):
            continue
    return False, ""


def build_request(prompt_path: Path, batch_path: Path) -> str:
    prompt = prompt_path.read_text(encoding="utf-8")
    batch = json.loads(batch_path.read_text(encoding="utf-8"))
    batch_json = json.dumps(batch, ensure_ascii=False, indent=2)
    return (
        "Translate the batch below according to the instructions. Return ONLY "
        "the complete JSON response, without an introduction, explanation, "
        "or Markdown code fences. Preserve every record and identifier. Do "
        "not invent or omit ingredients, quantities, units, or preparation steps.\n\n"
        "===== NTAYBO TRANSLATION INSTRUCTIONS =====\n"
        f"{prompt.rstrip()}\n\n"
        "===== BATCH TO TRANSLATE (JSON) =====\n"
        f"{batch_json}\n"
    )


def parse_json_from_text(buffer: str) -> Any | None:
    """Parse the first complete JSON object/array, allowing surrounding prose."""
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
    print("Paste the complete translated JSON, then press Enter on an empty line.")
    print("The blank line submits the response. Ctrl+C stops safely.\n")

    while True:
        lines: list[str] = []
        saw_content = False
        while True:
            line = sys.stdin.readline()
            if line == "":
                return None

            if not line.strip():
                # Ignore leading blank lines, but treat an empty line after
                # pasted content as the user's submit action.
                if not saw_content:
                    continue
                parsed = parse_json_from_text("".join(lines))
                if parsed is not None:
                    return parsed
                print("That response is not complete valid JSON. Paste it again.\n")
                break

            saw_content = True
            lines.append(line)


def run_status(python: str, loop_script: Path, workdir: Path, cwd: Path) -> None:
    subprocess.run(
        [python, str(loop_script), "status", "--workdir", str(workdir)],
        cwd=cwd,
        check=False,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Copy a Ntaybo translation batch, paste its answer, validate, and repeat."
    )
    parser.add_argument("--workdir", default="ntaybo_translation")
    parser.add_argument("--loop-script", default="ntaybo_translation_loop.py")
    parser.add_argument("--provider", default="DeepSeek")
    parser.add_argument("--model", default="")
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args()

    cwd = Path.cwd()
    workdir = (cwd / args.workdir).resolve()
    loop_script = (cwd / args.loop_script).resolve()
    prompt_path = workdir / "PROMPT.txt"
    current_batch = workdir / "current_batch.json"

    for required in (loop_script, prompt_path, current_batch):
        if not required.is_file():
            print(f"ERROR: Required file not found: {required}")
            return 2

    print("\nNTAYBO — COPY / PASTE TRANSLATION LOOP")
    print("No manual translated files or batch numbering.\n")
    accepted_this_session = 0

    while True:
        try:
            raw_batch = current_batch.read_text(encoding="utf-8")
            batch_value = json.loads(raw_batch)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"ERROR: Cannot read the current batch: {exc}")
            return 2

        if batch_value in ({}, []):
            print("No pending batch in current_batch.json.")
            run_status(args.python, loop_script, workdir, cwd)
            break

        old_hash = hashlib.sha256(raw_batch.encode("utf-8")).hexdigest()
        request = build_request(prompt_path, current_batch)
        copied, clipboard_tool = copy_to_clipboard(request)

        print("=" * 68)
        print(f"NEXT TRANSLATION | accepted this session: {accepted_this_session}")
        print(f"Prompt size: {len(request):,} characters")
        if copied:
            print(f"Copied to clipboard ({clipboard_tool}).")
            print("Paste it into DeepSeek, ChatGPT, or another translation service.")
            print("Copy the complete JSON answer, return here, paste it, then press Enter.\n")
        else:
            print("Clipboard utility not found. Install xclip or wl-clipboard.")
            print("The full request is printed below; copy it manually.\n")
            print(request)
            print("=" * 68)

        translated = read_pasted_json()
        if translated is None:
            print("\nStopped. Accepted batches and progress are preserved.")
            return 0

        temp_path: Path | None = None
        accepted = False
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                suffix="_translated.json",
                prefix="ntaybo_",
                dir=workdir,
                delete=False,
            ) as temp_file:
                json.dump(translated, temp_file, ensure_ascii=False, indent=2)
                temp_path = Path(temp_file.name)

            command = [
                args.python,
                str(loop_script),
                "accept",
                "--workdir",
                str(workdir),
                "--translated",
                str(temp_path),
                "--provider",
                args.provider,
            ]
            if args.model:
                command.extend(["--model", args.model])

            print("\nValidating translated batch...")
            accepted = subprocess.run(command, cwd=cwd, check=False).returncode == 0
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

        if not accepted:
            print("\nNOT ACCEPTED. The current batch remains active.")
            print("Correct the translation, copy the complete JSON again, and paste it here.")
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
        print("\nPreparing the next batch...\n")

    print(f"Session complete. Newly accepted batches: {accepted_this_session}.")
    print("Run the same command again to resume later.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped. Accepted translations are preserved.")
        raise SystemExit(130)
