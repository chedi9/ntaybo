# Ntaybo translation — compact copy/paste mode

The interactive helper sends a compact positional format to DeepSeek (or another chat translation service). It keeps recipe IDs and metadata on your computer and restores them before the existing validator runs.

## Run it from the translation starter directory

From `kitchen-data-factory/ntaybo_translation_starter/`:

```bash
git pull --ff-only
python3 ../scripts/ntaybo_translate_chat.py \
  --workdir ntaybo_translation \
  --loop-script ntaybo_translation_loop.py \
  --provider DeepSeek \
  --model "V4.1-Flash-1214"
```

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

The order is the link. The helper checks the number of rows and that every row contains two non-empty strings. It then restores `unit_id`, `recipe_id`, `field`, `item_index`, `context_title`, and `source_text` from the original local batch, adds both translations, and sends the complete records to `ntaybo_translation_loop.py accept`.

This also means DeepSeek does not need to generate IDs, copy metadata, or repeat long JSON key names. The old full-object response format remains accepted for backward compatibility.

## Workflow

1. The helper copies the compact request to the clipboard.
2. Paste it into DeepSeek and send it.
3. Copy the returned JSON array.
4. Paste the array into the waiting terminal and press Enter on an empty line.
5. The helper reconstructs the complete records and validates them.
6. If accepted, it copies the next batch automatically. If rejected, the same batch remains active.

No translated JSON file needs to be created manually. The helper uses and deletes a temporary file internally for the existing validator.

## Safety

- All IDs and source records remain local and are restored before validation.
- It does not connect to Cloudflare D1.
- It does not deploy the application.
- Accepted translations remain saved when the session is stopped with Ctrl+C.
- Machine translations remain unreviewed until the separate Ntaybo review process approves them.
