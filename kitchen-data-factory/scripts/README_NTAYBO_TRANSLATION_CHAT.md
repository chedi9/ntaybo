# Ntaybo translation — compact copy/paste mode

The interactive helper sends compact positional rows to DeepSeek and restores the original recipe IDs locally. It accepts safe rows, defers problematic rows for later repair, and automatically copies the final repair queue when the main translation pass finishes.

## Run it from the translation starter directory

From `kitchen-data-factory/ntaybo_translation_starter/`:

```bash
git pull --ff-only
python3 -m py_compile ../scripts/ntaybo_translate_chat.py
python3 ../scripts/ntaybo_translate_chat.py \
  --workdir ntaybo_translation \
  --loop-script ntaybo_translation_loop.py \
  --provider DeepSeek \
  --model "V4.1-Flash-1214" \
  --batch-size 250
```

The current pending batch is not resized. The new size applies to subsequent batches and is stored in `state.json`. Supported size: 1–250 source units. Start at 250; increase only after checking that the service returns complete arrays consistently.

Clipboard support on Kali/Debian with X11:

```bash
sudo apt install xclip
```

On Wayland:

```bash
sudo apt install wl-clipboard
```

## Compact exchange format

The helper sends rows as:

```json
["field", "recipe context", "source text"]
```

The service must return the same number of rows in the same order:

```json
[
  ["French translation", "Arabic translation"],
  ["French translation", "Arabic translation"]
]
```

If an individual row cannot be translated confidently, the service must preserve its position and return:

```json
[null, null]
```

Do not omit rows, change their order, or return explanations/Markdown.

## Error tolerance and final repair

For each batch, the helper checks:
- The row count and two-language pair structure.
- That French and Arabic translations are both non-empty.
- That numeric tokens, digits, and common fractions are preserved in both translations.
- The existing Ntaybo validator's checks on the safe subset.

Good rows are accepted through the existing validator. Problem rows are not inserted into the translation ledger yet; they are stored for repair. If the existing validator rejects a proposed safe subset, those rows are also deferred rather than losing the batch.

Files created in the local translation workspace:

- `translation_errors.json`: machine-readable deferred rows, including IDs, original text, and reason.
- `translation_errors.md`: readable error report.
- `translation_repair_history.jsonl`: history of repaired rows.

When every normal batch has been processed, the helper automatically copies a compact repair request containing the remaining unresolved source rows. Paste it into DeepSeek, copy the returned JSON array, paste it into the terminal, and press Enter on an empty line. Successfully repaired rows are written back into `ledger.json`; only still-invalid rows are copied again. You can stop and resume this repair stage without losing the queue.

If a model response has a different number of rows than requested, the helper defers the entire batch rather than guessing positional alignment.

## Safety and review

- IDs, source records, and batch metadata remain local; the helper restores them before acceptance.
- No Cloudflare D1 connection or application deployment is performed.
- Accepted rows are machine-translated, not human-reviewed.
- Deferred rows remain excluded from the ledger until a valid repair is accepted.
- Do not publish translations until the separate Ntaybo culinary, quantity, safety, and language review is complete.
