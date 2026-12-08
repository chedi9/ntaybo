# API Contract

The API is versioned under `/api/v1`. The FastAPI service in `services/api/` is the local reference implementation. The Cloudflare Worker in `apps/web/worker/` serves the deployed web application API. Keep both implementations behaviorally aligned.

## Implemented routes

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/v1/health` | Service health check |
| GET | `/api/v1/ingredients?q=&category=` | Search canonical ingredients by Arabic, French, and supported Tunisian aliases |
| GET | `/api/v1/ingredients/categories` | List ingredient categories |
| POST | `/api/v1/ingredients/parse-text` | Parse free text into candidates that the user can review |
| POST | `/api/v1/recipes/match` | Match confirmed ingredient IDs and return `you_can_cook_now` / `almost_ready` groups |
| GET | `/api/v1/recipes?category=` | Browse approved recipes |
| GET | `/api/v1/recipes/{id}` | Retrieve an approved recipe and its details |
| GET | `/api/v1/categories` | List recipe discovery categories |

## Contract rules

- Use canonical ingredient IDs in matching requests.
- Parsed ingredient candidates are not confirmed until the user reviews them.
- Apply allergen exclusions before ranking; never treat an allergy as a soft preference.
- Only approved recipe records may be returned.
- Preserve structured errors and validate request input.
- Do not expose database credentials or server-only configuration to clients.
- Treat estimated cost and availability metadata as estimates, not guaranteed live prices.

## Verification

Run the FastAPI tests from the repository root:

```powershell
python -m unittest discover -s tests -v
```

For Worker changes, also run the web checks documented in [the web roadmap](ROADMAP_WEB_CLOUDFLARE.md). A route listed here describes the intended current contract; it is not a substitute for running regression tests after changing either implementation.

