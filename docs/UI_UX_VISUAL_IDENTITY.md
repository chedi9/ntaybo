# Ntaybo UI/UX and Visual Identity

**Status:** Implemented in the web frontend on `feat/ntaybo-complete-ui-ux`; local build and browser QA are still required.

## 1. Source of truth

The visual direction is based on `ntaybo logo/NTAYBO_Moodboard_and_Art_Direction.txt` (Version 1.0, 7 December 2026) and the approved artwork in `ntaybo logo/`. The UX flow follows the owner-provided `Ntaybo UX Roadmap (2026)`.

Creative concept: **Warm clarity for everyday cooking.**

The identity must feel trustworthy, welcoming, practical, fresh, inclusive and modern. Keep the approved logo artwork intact. Do not redraw its symbol or wordmark, introduce a new food icon, or use emoji as the core icon system.

## 2. Design tokens

| Token | Value | Usage |
|---|---|---|
| Golden yellow | `#F5C542` | Primary action, selected states, brand accents |
| Deep olive | `#26352D` | Main text, structure, dark surfaces |
| Warm cream | `#FFF9E9` | Main page background |
| Amber | `#E89B32` | Restrained warm accent |
| Sage | `#6C956D` | Positive/fresh supporting accents |
| White | `#FFFFFF` | Cards, inputs and content surfaces |

Typography: Nunito Sans for Latin text and Noto Sans Arabic for Arabic. Use strong, rounded headings, readable body sizes and comfortable Arabic line-height. French is LTR; Arabic is true RTL.

Shape language: rounded cards and pills, restrained borders, soft shadows only when they clarify hierarchy. Avoid glassmorphism, loud gradients, random blobs and decorative motion.

Photography direction: realistic, natural-light food photography with honest portions and uncluttered settings. The current recipe API does not expose recipe image URLs, so the frontend uses a branded neutral art placeholder rather than fabricating dish photography. Add real images only when rights-cleared image data is available.

## 3. Product UX principles

1. Make the next action obvious.
2. Keep ingredient entry as the central task.
3. Require explicit ingredient confirmation; never silently select parser candidates.
4. Make selected ingredients removable and easy to clear.
5. Keep recipe matching and allergen exclusion connected to the existing API.
6. Explain ready-to-cook versus almost-ready results.
7. Keep recipe details readable and cooking steps focused.
8. Mirror layout and directional controls for Arabic RTL.
9. Provide visible loading, error and empty states.
10. Respect keyboard focus and reduced-motion preferences.

## 4. Screen system

### Home and ingredient entry
- Compact branded header with language switch.
- Clear cooking proposition and bilingual text input.
- Explicit analyze action and input guidance.
- Ingredient candidates are not preselected.
- Selected ingredient chips can be removed; unselected candidates remain available.
- Manual ingredient search returns selectable choices instead of silently adding the first result.
- Allergen exclusions remain connected to the existing recipe-match request.

### Discovery
- Separate "You can cook now" and "Almost ready" groups.
- Each recipe card presents title, secondary-language title, time, servings, difficulty, cost when provided, explanation and missing ingredients.
- Category discovery remains API-backed.
- Loading and empty states are visible.

### Recipe detail
- Clear title, description and recipe metadata.
- Ingredients are grouped into available and missing items when the user has an ingredient selection.
- Category browsing without an ingredient selection displays the recipe ingredients neutrally rather than incorrectly marking every ingredient missing.
- Steps are numbered and readable; the cooking action is prominent.
- Video links are rendered only when a recipe record supplies a URL.

### Cooking mode
- One step at a time, step counter and progress indicator.
- Previous/next navigation mirrors with RTL.
- A countdown can be started for a step only when its recipe data provides a duration.
- Timer can be paused and reset.
- No claim of background timer persistence or native keep-screen-on support.

## 5. Responsive and accessibility rules

- Mobile-first layout with a constrained desktop content width.
- Keyboard-visible focus states.
- Native labeled form controls and checkbox labels.
- Status messages use alert/status semantics where applicable.
- Reduced-motion preferences are respected.
- Contrast must be checked against WCAG AA in browser QA; CSS token choices alone do not constitute a completed audit.
- Test Arabic shaping, mixed Arabic/French strings, text zoom, narrow screens and keyboard-only navigation.

## 6. Engineering constraints

- No new package dependencies.
- No paid APIs, hosting, subscriptions or billing.
- Preserve the current React + TypeScript + Vite frontend, Worker/D1 deployment path and API calls.
- No database schema or recipe data changes in this UI implementation.
- No photo-recognition feature in the pilot.
- Recipe instructions remain sourced from existing recipe records; the UI does not generate instructions.

## 7. Verification still required

Run from `apps/web/`:

```powershell
npm ci
npm run build
```

Then verify manually:
- French LTR and Arabic RTL on desktop and narrow mobile widths.
- Ingredient parsing does not auto-select candidates.
- Manual search requires an explicit result selection.
- Remove one chip and clear all.
- Allergen exclusions are passed to the API and excluded recipes remain absent.
- Category browse, recipe match, recipe detail and back navigation.
- Timer start, pause, reset and expiry.
- Keyboard-only focus order, visible focus and reduced-motion mode.
- API offline/error states.

Do not mark accessibility or production readiness complete until these checks are run and recorded.
