# API Documentation (`/api/v1`)

- `GET /api/v1/health` — Service health check.
- `GET /api/v1/ingredients?q=&category=` — Search canonical ingredients by Arabic, French, or Tunisian dialect aliases.
- `GET /api/v1/ingredients/categories` — List ingredient categories.
- `POST /api/v1/ingredients/parse-text` — Parse Arabic/French free text into confirmable ingredient candidates.
- `POST /api/v1/recipes/match` — Match confirmed ingredient IDs into `you_can_cook_now` and `almost_ready` groups with strict `excluded_allergens` filtering.
- `GET /api/v1/recipes?category=` — Browse approved recipes.
- `GET /api/v1/recipes/{id}` — Retrieve full recipe details and steps.
- `GET /api/v1/recipes/batch?ids=a,b,c` — Lean batch read (id, titles, `default_servings`, `ingredients`) for up to 50 approved recipes in one request. Unknown or unapproved ids are omitted from `items`; invalid ids or more than 50 return 400. Used by the shopping list.
- `GET /api/v1/categories` — List recipe discovery categories.
