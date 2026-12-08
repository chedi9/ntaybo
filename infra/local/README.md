# Local Development Infrastructure

The repository must retain a usable local development path regardless of hosted-service availability.

## Local components

1. Python 3.11+ and FastAPI for the reference API (`services/api/`).
2. PostgreSQL for local relational-schema development when needed; schema material is in `kitchen-data-factory/database/migrations/`.
3. React + Vite for the web client (`apps/web/`).
4. Expo/Android Studio only when Android implementation is approved and started.

## Start the local API

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r services/api/requirements.txt
python -m uvicorn services.api.app.main:app --reload
```

## Start the web client

In a second terminal:

```powershell
cd apps/web
npm install
npm run dev
```

Configure the frontend API target according to the current app configuration. Do not put credentials in Vite-exposed variables.

## Hosted deployment note

The web application also has a Cloudflare Workers + D1 deployment path. Cloudflare is not part of the local infrastructure and is not guaranteed to remain free at every usage level. Review [COST_POLICY.md](../../docs/COST_POLICY.md) and account billing/usage controls before changing deployment settings.

