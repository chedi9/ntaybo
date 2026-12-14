# Ntaybo — Development Roadmap

**Version:** 2.0  
**Status:** Active — Tunisian-first MVP  
**Initial market:** Tunisia  
**Platforms:** Web first; Android later  
**Languages:** Arabic (RTL) and French (LTR)  
**Financial rule:** **$0 spending unless the owner explicitly changes this rule**

> This roadmap supersedes earlier international/2,000-recipe launch plans and the archive-first data milestones. Historical work remains preserved but deferred.

## 1. Product goal

Launch a useful Tunisian cooking platform with a polished bilingual menu and a trustworthy starter collection of Tunisian recipes. Grow the catalogue toward approximately **1,000 distinct recipes** through separate, validated batches. The 1,000 target is not a launch gate: publish a smaller, coherent collection as soon as the core experience is ready.

## 2. MVP scope

### Must have

- Tunisian recipes only in the initial public catalogue.
- Arabic/French language switching and correct RTL/LTR layout.
- Clear home/discovery page and navigation.
- Recipe search and useful categories.
- Recipe cards and complete recipe detail pages.
- Ingredients with quantities/units and ordered cooking instructions.
- Basic filters that are supported by reliable recipe metadata.
- Favorites or a simple saved-recipes experience if the existing implementation supports it reliably.
- Guest access; do not require accounts without a concrete need.
- Loading, empty, error, and not-found states.

### Keep simple or defer

- Ingredient-based matching: retain what already works, but do not block the recipe catalogue/menu on a perfect ingredient dictionary or parser.
- Meal planner, calendar, shopping list, budget estimates: later increments after core browsing works.
- Expanded allergen/diet filters: expose only where ingredient metadata is sufficiently reviewed; never claim allergen-free based on absent data.
- International cuisines and the historical Open Recipe Archive: deferred.
- Archive-wide translation/import, photo recognition, creator partnerships, and additional database domains: future work, not MVP prerequisites.
- Images and videos are optional; missing media must not prevent a complete recipe from being usable.

## 3. Recipe catalogue plan

- Long-term planning target: approximately 1,000 distinct Tunisian recipes.
- Generate in separate manageable batches, recommended 25–50 records per output.
- Start with a small end-to-end batch to prove the content format, validation, review, import, and UI display before scaling.
- Use a balanced category plan (traditional everyday dishes, regional dishes/variants, quick and budget meals, soups/starters, breads/pastries/sweets, and seasonal/occasion dishes). Category allocations are planning guidance, not quotas.
- Do not pad counts. Variants must be meaningfully distinct and labeled accurately.
- Each record should have a stable ID, Arabic and French titles, description, category, ingredients with quantities and units, ordered steps, servings, prep/cook times when known, difficulty when justified, tags, and provenance/content status.
- Keep source and licensing details when adapting sourced material. For original generated recipes, label them as original editorial drafts rather than inventing external citations or historical claims.
- Validate required fields, ingredient/step consistency, quantities, language quality, exact/near duplicates, and basic culinary plausibility. Human review is required before publication.
- Do not invent regional attribution, author, URL, license, nutrition data, allergen guarantees, or precise times to fill gaps.

## 4. Delivery phases

### Phase 1 — Menu and scope alignment

- [ ] Inspect the existing web navigation and menu components.
- [ ] Simplify the home page around Tunisian recipes and clear discovery paths.
- [ ] Confirm Arabic/French labels, RTL/LTR behavior, and responsive layout.
- [ ] Remove or relabel international/archive-first promotional surfaces from the MVP path without deleting archive functionality.

**Exit:** A user can understand the product and browse the Tunisian-first experience in both languages.

### Phase 2 — Recipe content pipeline

- [ ] Inspect the existing recipe schema and current approved sample records.
- [ ] Define the smallest compatible JSON/JSONL recipe contract; reuse current schema where possible.
- [ ] Generate one small Tunisian recipe batch.
- [ ] Validate structure, bilingual alignment, provenance, duplicates, and cooking instructions.
- [ ] Review and import the batch into a non-production/local environment.
- [ ] Verify recipe list and detail rendering before generating more batches.

**Exit:** A repeatable batch workflow can safely add reviewed recipes without manual schema redesign.

### Phase 3 — Core recipe experience

- [ ] Complete search and category browsing.
- [ ] Complete readable recipe detail and cooking instructions.
- [ ] Verify filters only use reliable metadata.
- [ ] Verify favorites and guest behavior.
- [ ] Test Arabic RTL and French LTR across core screens.
- [ ] Add useful empty/loading/error states.

**Exit:** A guest can discover a Tunisian recipe, open it, and cook from complete instructions in either language.

### Phase 4 — Grow and launch

- [ ] Generate additional batches, deduplicate against the full catalogue, and review each batch.
- [ ] Grow toward approximately 1,000 distinct recipes without making the number a release blocker.
- [ ] Run recipe-data validation, frontend build, automated tests, and manual bilingual QA.
- [ ] Review content rights, privacy, accessibility, and the $0 dependency policy.
- [ ] Obtain explicit owner approval before any production D1 write or deployment.

**Exit:** The first public release is stable and useful with the reviewed catalogue available at launch.

### Phase 5 — Progressive expansion

Add only when the core product and user feedback justify it:

1. Meal planner and weekly calendar.
2. Shopping list and ingredient aggregation.
3. Budget estimates with transparent assumptions.
4. Better ingredient matching and dialect aliases.
5. Carefully reviewed dietary/allergen metadata.
6. Additional Tunisian seasonal/regional collections.
7. International cuisines and selected archive content.
8. Android app, photo recognition, and creator partnerships as separately approved work.

## 5. Engineering and operating rules

- Reuse the existing schema and API; add tables only for a concrete feature requirement.
- Keep the existing archive, translation, mapping, and importer work intact but off the MVP critical path.
- Work on main only unless the owner explicitly changes this preference. Preserve unrelated and untracked local files; never use git add .
- Keep the $0 rule. Do not activate billing, purchase domains, or use paid APIs/services without explicit approval.
- No live D1 writes, migrations, or deployment without separate explicit owner approval.
- Record meaningful scope/architecture decisions in DECISIONS.md, and update AI_HANDOFF.md after implementation sessions.

## 6. Immediate next actions

1. Inspect the current menu/navigation and identify the smallest safe UI changes.
2. Inspect the current recipe schema and existing sample records; do not redesign tables pre-emptively.
3. Define and validate one small Tunisian recipe batch end-to-end.
4. Improve the menu and recipe browsing experience around that real data.
5. Scale batch generation only after the first batch passes validation and review.

---

**Roadmap rule:** A smaller, trustworthy Tunisian recipe experience is better than an unfinished massive database. Ship the useful core first; expand only when the product needs it.
