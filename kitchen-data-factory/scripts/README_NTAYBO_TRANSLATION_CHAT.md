# Ntaybo translation — compact copy/paste mode

The interactive helper sends a compact positional format to DeepSeek (or another chat translation service). It keeps recipe IDs and metadata on your computer and restores them into the exact item-array shape expected by the existing validator.

## Run it from the translation starter directory

From `kitchen-data-factory/ntaybo_translation_starter/`:

```bash
git pull --ff-only
python3 ../scripts/ntaybo_translate_chat.py \
  --workdir ntaybo_translation \
  --loop-script ntaybo_translation_loop.py \
  --provider DeepSeek \
  --model "V4.1-Flash-1214" \
  --batch-size 250
```

The current pending batch is not resized. The new size applies to batches generated after the current batch is accepted. The setting is saved in `state.json`, so it remains in effect when you restart the helper.

Supported range: 1–250 units per batch. Start at 250; increase only after confirming the service returns all rows reliably.

Clipboard support on Kali/Debian:

```bash
sudo apt install xclip
```

On Wayland, use `sudo apt install wl-clipboard`.

## Compact format

Instead of sending every unit as an object with repeated IDs and field names, the helper sends each unit as:

```json
["field", "recipe context", "source text"]
```

DeepSeek is asked to return only:

```json
[
  ["French translation", "Arabic translation"],
  ["French translation", "Arabic translation"]
]
```

The row order is the link. The helper checks the number of rows and that every row contains two non-empty strings. It restores `unit_id`, `recipe_id`, `field`, `item_index`, `source_text`, and both translations from the original local batch. It then places those records back inside the original batch envelope, preserving `batch_id`, `source_sha256`, and `target_languages`, before calling `ntaybo_translation_loop.py accept`.

The previous full-object response format remains accepted for backward compatibility. The original batch envelope is always retained locally because the validator checks its `batch_id`.

## Workflow

1. The helper copies the compact request to the clipboard.
2. Paste it into DeepSeek and send it.
3. Copy the returned JSON array.
4. Paste the array into the waiting terminal and press Enter on an empty line.
5. The helper reconstructs the complete unit records and validates them.
6. If accepted, it copies the next batch automatically. If rejected, the same batch remains active.

No translated JSON file needs to be created manually. The helper uses and deletes a temporary file internally for the existing validator.

## Safety

- All IDs and source records remain local and are restored before validation.
- The helper does not connect to Cloudflare D1.
- It does not deploy the application.
- Accepted translations remain saved when the session is stopped with Ctrl+C.
- Machine translations remain unreviewed until the separate Ntaybo review process approves them.
