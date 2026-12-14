#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMPORT_DIR="$REPO_ROOT/kitchen-data-factory/data/imports/wikibooks_recipes_2000"

command -v python3 >/dev/null || { echo "python3 is required" >&2; exit 1; }
command -v npm >/dev/null || { echo "Node.js/npm is required for Wrangler and deployment" >&2; exit 1; }

cd "$REPO_ROOT"
python3 script/prepare_wikibooks_recipes.py
python3 - "$IMPORT_DIR/manifest.json" <<'PY'
import json, sys
from pathlib import Path
m = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if m.get("prepared_rows") != 2000 or not m.get("complete_method_required") or m.get("license") != "CC-BY-SA-4.0":
    raise SystemExit("Import stopped: expected 2,000 complete CC BY-SA recipe methods")
print("Manifest validated: 2,000 complete, attributed recipe methods.")
PY

cd "$REPO_ROOT/apps/web"
for batch in "$IMPORT_DIR"/sql_batches/*.sql; do
  echo "Importing $(basename "$batch") to remote ntaybo-db"
  npx wrangler d1 execute ntaybo-db --remote --file "$batch"
done

echo "Building and deploying the full-method recipe archive"
npm run deploy
echo "Published. Verify /api/v1/archive/recipes?limit=1 and open a recipe to confirm its steps and source attribution."
