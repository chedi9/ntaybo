# Ntaybo translation — copy/paste mode

This helper removes the manual translated-JSON-file step. It uses the existing local translation workspace and its validator.

## Run it from the translation starter directory

The repository helper is stored in `kitchen-data-factory/scripts/`. From:

`kitchen-data-factory/ntaybo_translation_starter/`

pull the latest `main` branch, then run:

```bash
git pull --ff-only
python3 ../scripts/ntaybo_translate_chat.py \
  --workdir ntaybo_translation \
  --loop-script ntaybo_translation_loop.py \
  --provider DeepSeek \
  --model "V4.1-Flash-1214"
```

## Workflow

1. The helper combines `PROMPT.txt` and `current_batch.json`.
2. It copies the complete translation request to the clipboard.
3. Paste it into DeepSeek, ChatGPT, or another translation service.
4. Copy the service's complete JSON response and paste it into the waiting terminal.
5. Press Enter on an empty line to submit the pasted response.
6. The helper sends it to the existing `ntaybo_translation_loop.py accept` validator.
7. On acceptance, progress is saved, the next batch is prepared, and it is copied automatically.
8. On rejection, the same batch remains active so it can be corrected and pasted again.

No translated output file needs to be created manually. The helper uses a temporary file internally and removes it after validation.

## Clipboard requirement

The helper detects `wl-copy`, `xclip`, `xsel`, `pbcopy`, or Windows `clip`.

On Debian/Kali with X11:

```bash
sudo apt install xclip
```

On Wayland:

```bash
sudo apt install wl-clipboard
```

## Safety

- The helper only operates on the local translation workspace.
- It does not connect to Cloudflare D1.
- It does not deploy the application.
- Accepted translations remain saved if the session is stopped with Ctrl+C.
- Do not treat machine translations as reviewed or approved translations until they pass Ntaybo's review process.
