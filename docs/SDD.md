# CURRENT SCOPE OVERRIDE — 2026-12-14

**This section is authoritative where older sections below conflict with it.**

Ntaybo's first release is a **Tunisian-cuisine-first web MVP**, with Arabic (RTL) and French (LTR). The product should provide a polished menu, recipe discovery, categories, complete recipe details, and a trustworthy starter catalogue. The long-term content target is approximately 1,000 distinct Tunisian recipes generated in separate validated batches; a smaller reviewed collection may launch first. The 1,000 figure is not a launch blocker.

International cuisines, the large historical archive, archive-wide translation/import, photo recognition, and advanced meal planning/shopping/budgeting are deferred. Preserve existing work; do not delete it or let it block the MVP. Reuse the current schema and add tables only when a concrete feature requires them. AI-generated recipes remain drafts until validated, deduplicated, and editorially reviewed. Do not invent provenance, regional claims, licenses, nutrition facts, or allergen guarantees. The strict $0 rule remains active. Live D1 changes and deployment require separate explicit owner approval.

For current sequencing, see [docs/roadmap.md](roadmap.md) and [docs/AI_HANDOFF.md](AI_HANDOFF.md).

---

# Ntaybo --- Software Design Document (SDD)

**Document status:** Draft v1.0\
**Product name:** Ntaybo\
**Initial market:** Tunisia\
**Initial platforms:** Android first\
**Launch languages:** Arabic and French\
**Hard financial constraint:** **\$0 spending --- non-negotiable**\
**Photo recognition:** Explicitly deferred until after the pilot phase

------------------------------------------------------------------------

## 1. Executive Summary

The product is a free, Tunisia-first cooking assistant that helps people
decide what to cook, based on the ingredients they have, their
preferences, available time, household size, and budget.

It is intended for everyone: students, people living alone, couples,
families, beginners, and experienced home cooks. The experience must be
approachable for someone who knows exactly what ingredients they have
and for someone who can only describe them approximately.

Users can: 1. Select ingredients manually. 2. Describe ingredients in
natural language, including Tunisian Arabic and French. 3. Discover
meals by category, such as quick meals, snacks, budget-friendly meals,
traditional food, healthy options, and desserts. 4. Receive
recommendations grounded in a curated recipe database. 5. Follow clear
step-by-step instructions. 6. Watch relevant cooking videos embedded
from YouTube. 7. Save recipes, build shopping lists, and plan meals. 8.
Estimate meal and meal-plan costs.

Ingredient photo recognition is planned, but **must not be included in
the pilot**. It is a post-pilot feature, subject to user feedback,
technical feasibility, and the \$0 rule.

The app must be designed and operated under a strict \$0 budget. No paid
subscriptions, paid APIs, online purchases, paid hosting, paid domains,
or services that can unexpectedly charge the project may be adopted. Any
proposed service must be checked for free-tier limits and billing risks
before use.

The initial product should prioritize reliable recipe discovery and a
useful cooking experience over a large feature count.

## 2. Product Vision and Goals

### 2.1 Vision

Make everyday cooking easier and more affordable by helping people turn
the ingredients they already have into meals they want to eat.

### 2.2 Product goals

-   Reduce the effort required to decide what to cook.
-   Help users make better use of ingredients already at home.
-   Make Tunisian recipes and local ingredient vocabulary first-class
    content.
-   Support both Arabic and French, including Arabic right-to-left
    layouts.
-   Offer practical options for different budgets, schedules, and
    household sizes.
-   Provide clear recipe instructions and useful video demonstrations.
-   Help users plan meals and shopping without losing control of their
    budget.
-   Keep the app useful without requiring an account.
-   Keep the entire project within a strict \$0 spending limit.

### 2.3 Non-goals for the pilot

-   Ingredient photo recognition.
-   Automatic grocery ordering or payments.
-   Paid subscriptions or premium features.
-   Restaurant delivery or food ordering.
-   Social-network features or a public creator platform.
-   Guaranteed real-time supermarket prices.
-   Medical diagnosis or therapeutic nutrition advice.
-   A chef-partnership marketplace.

These may be reconsidered later, but none is required for the pilot.

## 3. Product Principles and Non-negotiable Rules

1.  **\$0 spending:** No purchases, paid plans, paid APIs, paid hosting,
    or hidden-cost dependencies.
2.  **Pilot before photo recognition:** Manual and text input must be
    sufficient for a complete pilot.
3.  **Server-backed recipe content:** Recipe content is managed in a
    database and delivered by the backend; it must not be hardcoded into
    app screens.
4.  **One ingredient format:** Manual and text input must normalize into
    the same canonical ingredient representation. Future photo
    recognition must use that same format.
5.  **Human-confirmable interpretation:** Users must be able to review
    and correct ingredients extracted from free text.
6.  **Trustworthy recipes:** Recommendations must come from reviewed
    recipe records. The app must not invent unverified instructions.
7.  **Local relevance:** Tunisian cuisine, ingredient names, dialect
    aliases, measurements, and realistic budget context are important.
8.  **Everyone is welcome:** Do not design the product as if it is only
    for women, families, or a single household type.
9.  **Video rights and platform compliance:** YouTube videos should be
    surfaced through permitted YouTube links or embeds. Do not download,
    rehost, or strip attribution from creators' videos.
10. **No misleading prices:** Costs are estimates with visible
    assumptions, not guaranteed current store prices.
11. **Privacy by default:** Collect only data needed to operate
    requested features.
12. **Accessible and practical:** Clear instructions, readable
    typography, responsive layouts, and usable flows on modest Android
    devices.

## 4. Target Users and Use Cases

### 4.1 Target audience

-   Students and people living alone.
-   Couples and shared households.
-   Families of different sizes.
-   People who cook daily.
-   Beginners learning to cook.
-   People looking for quick meals.
-   People trying to reduce food waste or control spending.
-   People who prefer Tunisian Arabic, Modern Standard Arabic, or
    French.

### 4.2 Main user stories

-   As a user, I want to select ingredients I have so I can discover
    meals I can cook now.
-   As a user, I want to describe ingredients in Tunisian Arabic or
    French so I do not need to know exact database names.
-   As a user, I want to see meals that need only one or two additional
    ingredients.
-   As a user, I want to filter recipes by time, budget, difficulty, and
    number of servings.
-   As a beginner, I want clear steps and a video demonstration when one
    is available.
-   As a user, I want to save recipes and create a shopping list.
-   As a household planner, I want to plan breakfast, lunch, and dinner
    for a week or month.
-   As a user with an allergy, I want allergen information and strict
    exclusions.
-   As a guest, I want to use the main recipe-discovery flow without
    creating an account.

## 5. Scope and Release Strategy

### 5.1 Pilot scope

The pilot should validate the core promise: users can provide
ingredients or browse categories and receive useful, trustworthy recipe
recommendations.

**Pilot includes:** - Arabic and French interface. - RTL/LTR support. -
Guest-first use. - Manual ingredient selection. - Free-text ingredient
description with review/correction. - Recipe discovery categories and
filters. - Recipe matching and ranking. - Recipe detail pages. -
Step-by-step cooking mode. - YouTube video links/embeds attached to
recipes where a suitable video is available. - Favorites, if
implementation effort permits without delaying core validation. - Basic
shopping list, if implementation effort permits. - Feedback/reporting on
recipe relevance and incorrect content. - Basic analytics that respect
privacy and cost constraints.

**Pilot excludes:** - Photo recognition. - Chef partnership management
or paid creator contracts. - Grocery ordering. - Paid services or
infrastructure. - Complex social/community features. - Guaranteed live
food prices.

### 5.2 Post-pilot scope

After the pilot is evaluated: - Ingredient photo recognition. - Improved
meal planner and calendar. - More advanced pantry and expiry tracking. -
Expanded video discovery and creator curation. - Chef partnerships,
subject to product traction and a zero-cost or mutually agreed
partnership model. - Additional languages if justified by usage. -
Further platform expansion, such as iOS, only if it can be done within
the \$0 rule.

## 6. Main User Experience

### 6.1 Home / discovery

The home screen should offer two clear paths: - **Find a meal using my
ingredients** - **Explore recipes**

Suggested discovery categories: - Quick meals (for example, 10--20
minutes; exact ranges configurable). - Snacks and small meals. -
Budget-friendly. - Tunisian traditional food. - Mediterranean and
international. - Healthy choices. - Desserts and baking. - Surprise me.

The app should also provide an **"I have almost nothing"** path. It can
prioritize recipes using the available ingredients and show options
requiring one inexpensive extra ingredient. It must not assume an item
is inexpensive without a price basis.

### 6.2 Ingredient input

#### A. Manual selection

-   Searchable ingredient catalogue.
-   Categories such as vegetables, fruit, meat, fish, dairy, grains,
    legumes, spices, sauces, and pantry staples.
-   Support Arabic and French labels.
-   Support Tunisian Arabic aliases and common spelling variants.
-   Optional quantity and unit fields; users should not be forced to
    enter quantities for basic matching.
-   Selected ingredients can be edited or removed.

#### B. Natural-language description

Examples: - "عندي شوية بطاطا وعظم وطماطم" - "عندي خضرة ودجاج شوية" -
"عندي مقرونة وتن وهريسة" - "J'ai quelques légumes, des œufs et un peu de
fromage." - "Il me reste du poulet et des pâtes."

Expected flow: 1. User enters a description. 2. Backend parsing
identifies ingredient candidates and possible quantities. 3. The app
shows a confirmation screen. 4. User corrects, adds, or removes
ingredients. 5. Confirmed items are normalized to canonical ingredient
IDs. 6. The matching service searches the recipe database.

If no affordable, reliable language model is available, begin with
dictionary matching, aliases, rules, and fuzzy matching. Do not make the
pilot depend on a paid AI API.

#### C. Future photo recognition (post-pilot only)

This is intentionally excluded from pilot acceptance criteria.

After the pilot: 1. User takes or selects a photo. 2. Image is
compressed and handled securely. 3. Recognition service returns
candidate ingredients and confidence values. 4. User confirms or
corrects candidates. 5. Confirmed ingredients enter the same canonical
ingredient format used by manual and text input. 6. Existing recipe
matching runs unchanged.

Start with a limited evaluation set of common ingredients. Measure
recognition accuracy, correction effort, and performance on real
household photos before expanding. Do not infer hidden ingredients,
exact quantities, freshness, or expiry from a photo.

### 6.3 Recipe result groups

Display two primary groups:

**You can cook now** - Recipes whose required ingredients are available,
allowing for clearly marked optional ingredients.

**Almost ready** - Recipes missing only a small number of ingredients. -
Show exactly what is missing. - Allow sorting by fewest missing
ingredients or estimated additional cost.

Ranking can consider: - Ingredient coverage. - Number and importance of
missing ingredients. - Preparation time. - User-selected budget. -
Difficulty. - Dietary constraints. - User preferences and prior
feedback.

Allergy exclusions must be applied before ranking and must not be
treated as a soft preference.

### 6.4 Recipe details

Each recipe should include: - Title and description in Arabic and
French. - Main image and image attribution/licensing metadata. -
Cuisine/category tags. - Preparation time and cooking time. -
Difficulty. - Servings. - Ingredients with quantities and units. -
Optional ingredients clearly marked. - Step-by-step instructions. -
Relevant tips and substitutions where verified. - Estimated cost and
calculation basis, where available. - Allergen information. - Diet
labels, only when verified. - Missing ingredients based on the user's
current selection. - YouTube cooking video(s), where a relevant and
permitted video is available. - Source, author, or editorial
attribution.

### 6.5 Cooking mode

-   One step at a time or a readable full-step list.
-   Clear ingredient quantities.
-   Optional timers may be added if achievable without paid services.
-   Screen should remain easy to read while cooking.
-   Video should be accessible without interrupting the written
    instructions.
-   Do not require the user to watch a video to understand the recipe.

## 7. YouTube Video Integration

### 7.1 Product requirement

A user should be able to watch a video that teaches the preparation of
the recipe directly from the app.

### 7.2 Initial implementation

-   Store video metadata with the recipe: YouTube video ID or canonical
    URL, title, channel/creator name, language, and relevance notes.
-   Display a video preview or clearly labelled "Watch video" section.
-   Open or embed the video using YouTube's supported player and
    platform mechanisms.
-   Prefer videos that match the recipe, language, and preparation
    method.
-   Allow more than one video where useful, but avoid clutter.
-   Do not upload or rehost YouTube videos on the app's own storage.
-   Do not download videos, remove advertisements, or bypass YouTube
    restrictions.
-   Respect YouTube branding, player requirements, terms, and API
    policies.
-   If embedding is unavailable or the user has restricted connectivity,
    provide a normal YouTube link where permitted.

### 7.3 Video selection and moderation

For the pilot, videos can be curated manually by the project team. A
video must be checked for: - Recipe relevance. - Language and clarity. -
Whether it teaches the actual recipe or a sufficiently close
variation. - Availability and suitability for embedding. - Creator
attribution.

Do not imply that a creator officially endorses the app merely because
their public video is linked.

### 7.4 Future chef partnerships

If the app succeeds, the product may establish partnerships with
Tunisian and international chefs and cooking creators.

Possible future partnership features: - Verified chef/creator
profiles. - Official recipe collections. - Chef-produced videos. -
Featured cooking lessons. - Clearly labelled sponsored recipes or
collections. - Creator attribution and links to their channels. -
Permission-based use of exclusive content.

Partnerships are a future business-development opportunity, not a pilot
dependency. Do not budget for paid creator deals under the current \$0
constraint. Start with permission-based collaboration, public links, and
voluntary participation. Any future paid partnership would require the
owner to explicitly revise the \$0 rule.

## 8. Meal Planning and Shopping

### 8.1 Meal planner

Provide a weekly and monthly calendar for: - Breakfast. - Lunch. -
Dinner. - Optional snacks.

The planner should support: - Individual, couple, and family household
sizes. - Servings per meal. - Budget target. - Time available for
cooking. - Dietary preferences and strict allergy exclusions. - Existing
pantry ingredients. - Replacing a meal without discarding the entire
plan.

### 8.2 Cost estimates

-   Estimate ingredient cost based on available price records and recipe
    quantities.
-   Make price date, region, source, and assumptions visible where
    possible.
-   Let users edit local ingredient prices.
-   Clearly mark missing or stale price data.
-   Never present estimates as guaranteed shop prices.
-   Do not make live supermarket integration a pilot requirement.

### 8.3 Shopping list

-   Aggregate ingredients across the selected meal plan.
-   Subtract pantry quantities where known.
-   Merge duplicate ingredients and compatible units carefully.
-   Allow manual additions, edits, and completion.
-   Show estimated total only when the underlying price data is
    sufficient.
-   Allow the user to share or copy the list using native device
    capabilities where feasible.

## 9. Dietary Preferences, Allergens, and Safety

Possible preference tags: - Vegetarian. - Vegan. - Gluten-free. -
Lactose-free. - Reduced sugar / no added sugar. - Weight-management
preference. - Other user-defined preferences.

Requirements: - Separate lifestyle preferences from allergies and
medical restrictions. - Allergens must be represented as structured
data, not only free-text tags. - Apply strict exclusion when the user
configures an allergy. - Include cross-contamination warnings where
relevant and known. - Do not claim a recipe is medically safe without
adequate verification. - Avoid medical diagnosis, treatment claims, or
personalized clinical nutrition advice. - Let users inspect ingredient
lists and recipe sources.

## 10. Localization and Accessibility

### 10.1 Languages

Launch: - Arabic. - French.

Later: - English, if demand supports it.

### 10.2 Arabic support

-   Full RTL layout.
-   Correct text alignment and navigation direction.
-   Proper handling of mixed Arabic/French text, numerals, and
    measurements.
-   Tunisian dialect aliases for ingredient search and text input.
-   Avoid assuming that one dialect spelling is universal.

### 10.3 French support

-   Full LTR layout.
-   Consistent ingredient and cooking terminology.
-   Correct accents and search normalization.

### 10.4 Accessibility

-   Readable text sizes and contrast.
-   Large touch targets.
-   Text instructions as an alternative to video.
-   Avoid relying on colour alone to convey status.
-   Optimize images and screens for modest Android devices and slower
    connections.

## 11. Technical Architecture

The architecture must be selected and verified against the \$0 rule
before implementation. The following is a proposed direction, not
permission to adopt a service with a paid requirement.

### 11.1 Proposed stack

  -----------------------------------------------------------------------
  Layer                   Proposed technology     Cost approach
  ----------------------- ----------------------- -----------------------
  Android app             React Native + Expo +   Open-source tooling;
                          TypeScript              local development

  Backend API             Python + FastAPI        Open-source; local
                                                  development

  Data preparation        Python scripts          Local execution

  Local database          PostgreSQL              Self-hosted locally

  Production database     Supabase PostgreSQL,    Free tier only; verify
                          only if current free    before use
                          limits and billing      
                          controls are acceptable 

  Media storage           Local storage during    No paid storage
                          development; production 
                          option only after       
                          free-tier review        

  Version control         Git + GitHub            Free plan, subject to
                                                  current limits

  Testing                 Pytest, type checking,  Free/open-source
                          Expo tooling            

  Video                   YouTube links/official  Do not download or
                          embed                   rehost
  -----------------------------------------------------------------------

A fully local development and pilot demonstration environment must exist
even if a cloud free tier becomes unavailable.

### 11.2 Architecture overview

``` text
Android App (React Native / Expo)
    |
    | HTTPS API
    v
Backend API (Python / FastAPI)
    |
    +--> Recipe and ingredient services
    +--> Ingredient text parser
    +--> Recipe matching and ranking
    +--> Meal planning and cost estimation
    +--> Shopping-list service
    +--> YouTube video metadata
    |
    v
PostgreSQL Database
    |
    +--> Recipes
    +--> Ingredients and aliases
    +--> Recipe ingredients and steps
    +--> Allergens and diet tags
    +--> Video references
    +--> User preferences and saved data
    +--> Meal plans and shopping lists
```

For the pilot, the app should not require photo-recognition
infrastructure. The future recognition service will be an independent
input adapter that outputs canonical ingredient IDs.

### 11.3 Backend responsibilities

-   Serve recipe and ingredient content.
-   Normalize ingredient search terms.
-   Parse supported free-text descriptions.
-   Return candidate ingredients for user confirmation.
-   Match recipes and rank results.
-   Enforce allergy exclusions.
-   Manage favorites, pantry, meal plans, and shopping lists where
    included.
-   Calculate cost estimates from stored price observations.
-   Return YouTube video references associated with recipes.
-   Validate all inputs and enforce authorization.

### 11.4 Client responsibilities

-   Present Arabic/French interfaces.
-   Handle RTL/LTR layout.
-   Provide ingredient selection and text entry.
-   Let users confirm parsed ingredients.
-   Display recipes, instructions, and video links/players.
-   Manage local cache and offline-friendly reading where practical.
-   Present clear loading, empty, and error states.

## 12. Data Model

The initial schema should be relational and normalized. The final schema
should be reviewed before migrations are created.

### 12.1 Core tables

**recipes** - id - slug - title_ar - title_fr - description_ar -
description_fr - cuisine - difficulty - prep_minutes - cook_minutes -
default_servings - image_reference - image_source - image_license -
source_name - source_url - review_status - created_at - updated_at

**ingredients** - id - canonical_name - name_ar - name_fr - category -
default_unit - is_pantry_staple - created_at - updated_at

**ingredient_aliases** - id - ingredient_id - alias - language -
dialect_or_region - normalized_alias

**recipe_ingredients** - id - recipe_id - ingredient_id - quantity -
unit - is_optional - preparation_note - sort_order

**recipe_steps** - id - recipe_id - step_number - instruction_ar -
instruction_fr - duration_minutes - image_reference (optional)

**recipe_videos** - id - recipe_id - platform - external_video_id -
canonical_url - title - channel_name - language - embed_allowed_status -
reviewed_at - is_active

**recipe_categories** - id - name_ar - name_fr - slug

**recipe_category_links** - recipe_id - category_id

**allergens** - id - name_ar - name_fr - canonical_code

**ingredient_allergens** - ingredient_id - allergen_id

**recipe_diet_tags** - recipe_id - tag - verification_status

**ingredient_price_observations** - id - ingredient_id - region -
price - currency - unit - source - observed_at

### 12.2 User and planning tables

Add only when the associated feature is scheduled: - user_profiles -
user_preferences - user_allergens - user_diet_preferences -
pantry_items - favorites - meal_plans - meal_plan_items -
shopping_lists - shopping_list_items - recipe_feedback

Guest functionality should be supported without forcing a profile. If
data is stored locally for guests, define how it can be migrated if they
later create an account.

### 12.3 Data quality requirements

-   Stable canonical ingredient IDs.
-   Unique normalized aliases within an appropriate language/dialect
    scope.
-   Valid units and quantities.
-   Recipe steps in a sensible order.
-   Required ingredients distinguishable from optional ingredients.
-   Explicit allergen metadata.
-   Source and licensing/permission metadata for recipe text and images.
-   Video references must point to real, reviewed YouTube content.
-   No duplicate recipes without an intentional variation relationship.
-   Every published recipe must pass validation.

## 13. Recipe Data Factory

A local Python toolkit will prepare and validate recipe content before
publication.

Suggested structure:

``` text
kitchen-data-factory/
  data/
    raw/
    normalized/
    recipes/
    ingredients/
    images/
  database/
    migrations/
    seed/
  scripts/
    collect_sources.py
    extract_recipes.py
    normalize_ingredients.py
    prepare_translations.py
    validate_recipes.py
    check_duplicates.py
    import_local.py
    publish_approved.py
  reports/
  config/
  tests/
  README.md
```

Workflow: 1. Collect content from original, licensed, or
permission-based sources. 2. Record provenance and usage rights. 3.
Normalize ingredients and aliases. 4. Prepare Arabic and French content.
5. Validate recipe quantities, units, steps, tags, allergens, and video
references. 6. Detect duplicates. 7. Import into local PostgreSQL. 8.
Generate quality reports. 9. Review and approve. 10. Publish only
approved records to production.

Do not scrape and republish copyrighted recipe text, photographs, or
video files without permission. A recipe's factual ingredient list may
be represented in the app, but expressive text, photos, and videos still
require appropriate rights and attribution.

## 14. API Design --- Initial Proposal

Version the API, for example `/api/v1`.

Possible endpoints:

  ---------------------------------------------------------------------------
  Method                  Endpoint                    Purpose
  ----------------------- --------------------------- -----------------------
  GET                     `/ingredients`              Search/list ingredients

  GET                     `/ingredients/categories`   Ingredient categories

  POST                    `/ingredients/parse-text`   Return ingredient
                                                      candidates from text

  POST                    `/recipes/match`            Match confirmed
                                                      ingredients to recipes

  GET                     `/recipes`                  Browse/search recipes

  GET                     `/recipes/{id}`             Recipe details

  GET                     `/recipes/{id}/videos`      Associated video
                                                      references

  GET                     `/categories`               Discovery categories

  POST                    `/favorites`                Save a recipe, when
                                                      account/local sync is
                                                      implemented

  GET                     `/meal-plans`               Retrieve meal plans

  POST                    `/meal-plans`               Create a meal plan

  GET                     `/shopping-lists/{id}`      Retrieve shopping list

  POST                    `/shopping-lists`           Create shopping list
  ---------------------------------------------------------------------------

API requirements: - Validate request and response schemas. - Use
pagination for catalogues. - Add rate limits if exposed publicly, using
a free/self-hosted approach. - Return structured error codes. - Never
expose database credentials to the mobile app. - Use secure
authentication if account-backed data is enabled. - Do not rely on
undocumented third-party endpoints.

## 15. Recipe Matching Logic

### 15.1 Matching

Input: - Confirmed ingredient IDs. - Optional quantities. - Servings. -
Time limit. - Budget limit. - Difficulty. - Dietary preferences. -
Allergy exclusions.

For each recipe: 1. Load required and optional ingredients. 2. Exclude
any recipe conflicting with strict allergy restrictions. 3. Calculate
required-ingredient coverage. 4. Identify missing ingredients. 5.
Determine whether the recipe qualifies for "You can cook now" or "Almost
ready". 6. Estimate cost only if price data is adequate. 7. Rank by user
preferences and constraints. 8. Return an explanation of why the recipe
was recommended.

### 15.2 Explainability

Show simple reasons such as: - "You have all required ingredients." -
"You are missing only onions." - "Ready in approximately 20 minutes." -
"Fits your selected budget estimate."

Do not claim a recipe fits the budget if price coverage is incomplete.

## 16. Privacy, Security, and Reliability

-   Do not put secrets or database credentials in the mobile app or Git
    repository.
-   Use environment variables for local secrets.
-   Use least-privilege database access.
-   Apply row-level security if using Supabase user data.
-   Validate and sanitize user input.
-   Use HTTPS for production API traffic.
-   Collect only necessary analytics.
-   Provide a clear privacy notice before collecting personal data.
-   Avoid collecting precise location unless a feature genuinely
    requires it.
-   Define deletion and retention rules for account data.
-   Keep recipe catalogue access separate from private user data.
-   Back up the database using a method that does not introduce a paid
    dependency.
-   Provide graceful error handling when the network is unavailable.
-   Cache previously viewed recipes and essential catalogue data where
    feasible.

## 17. Offline and Performance Requirements

-   Previously opened recipes should remain readable offline where
    feasible.
-   Ingredient catalogue should be cached for basic browsing.
-   Show clear network status and retry options.
-   Compress recipe images and use appropriate image sizes.
-   Avoid large startup downloads.
-   Target usable performance on modest Android devices.
-   Do not promise full offline synchronization until it is implemented
    and tested.

## 18. \$0 Financial and Infrastructure Policy

This section overrides convenience or technology preference.

### 18.1 Prohibited without explicit owner approval

-   Paid API usage.
-   Paid AI inference.
-   Paid hosting or server rental.
-   Paid database plans.
-   Paid storage or bandwidth plans.
-   Paid domains and certificates.
-   Paid software subscriptions.
-   Paid developer accounts or store fees.
-   Paid datasets, stock photos, or recipe libraries.
-   Paid advertising campaigns.
-   Paid creator or chef contracts.

### 18.2 Required checks before using any external service

Record: - Is a payment card required? - Does the service automatically
upgrade or charge after a limit? - What are the exact free-tier
quotas? - What happens when quotas are exceeded? - Can usage be capped
or disabled? - Is the service usable without purchasing anything? - Is
there a local/open-source alternative?

If the cost risk cannot be controlled, do not use the service.

### 18.3 Google Play publication caveat

The project must investigate current Google Play developer registration
and publication requirements before choosing the release path. If
publication requires a fee or purchase, it conflicts with the \$0 rule.
Do not spend money or assume the fee can be waived. A free pilot can
instead be distributed through an allowed no-cost testing method while
the owner evaluates the options.

### 18.4 Cost ledger

Maintain a simple `COST_POLICY.md` or section in the project README
recording: - Service/tool. - Purpose. - Free-tier limits. - Payment-card
requirement. - Billing/overage risk. - Date checked. - Approved/rejected
status. - Local alternative.

## 19. Testing and Acceptance Criteria

### 19.1 Functional tests

-   Manual ingredient selection works in Arabic and French.
-   Ingredient aliases resolve to the correct canonical ingredient.
-   Text parsing produces reviewable candidates.
-   Users can correct parsed ingredients before matching.
-   Recipe matching returns accurate required/missing ingredient lists.
-   Allergy exclusions are enforced.
-   Filters behave predictably.
-   Recipe instructions and quantities are consistent.
-   YouTube links/embeds open the correct video and respect platform
    restrictions.
-   Shopping-list aggregation does not silently discard quantities.
-   Meal plan costs show assumptions and do not imply false precision.

### 19.2 Localization tests

-   Arabic screens use correct RTL direction.
-   French screens use correct LTR direction.
-   Mixed-language ingredient names display correctly.
-   Search handles common spelling variants and accents.

### 19.3 Pilot quality metrics

Track: - Percentage of users who complete ingredient input. - Percentage
who open a recommended recipe. - Percentage who rate a top-three result
as useful. - Ingredient parsing correction rate. - Search failures and
empty-result rate. - Recipe error reports. - Return usage / retention
over a defined period. - Video open rate and broken-video reports. -
Performance on lower-end devices.

Suggested initial internal targets (to be revised after baseline
testing): - At least 70% complete the main ingredient-input flow. - At
least 60% open a recommended recipe. - At least 60% of surveyed users
find one of the top three results useful. - No known critical
allergy-filtering failures. - All core Arabic and French journeys pass
acceptance testing.

These are project targets, not external benchmarks.

### 19.4 Photo recognition acceptance (post-pilot)

Photo recognition can begin only after pilot review and owner approval.
It must have: - A representative test dataset of real kitchen photos. -
Per-ingredient precision/recall or equivalent evaluation. - A visible
correction/confirmation flow. - Measured performance on modest devices
and network conditions. - No dependency on a paid API. - A fallback to
manual and text input. - Explicit approval under the \$0 policy.

## 20. Risks and Mitigations

  -----------------------------------------------------------------------
  Risk                                Mitigation
  ----------------------------------- -----------------------------------
  Free-tier service changes or        Keep local/self-hosted development;
  becomes paid                        review terms and limits regularly

  Unexpected cloud charges            Avoid billing-enabled services
                                      where possible; enforce quotas and
                                      alerts where available

  Inaccurate recipe data              Editorial review, validation
                                      scripts, user reports

  Arabic dialect variation            Alias dictionary, user correction,
                                      iterative vocabulary expansion

  Poor text parsing                   Confirmation screen; manual
                                      selection fallback

  Copyright problems                  Use original, licensed, or
                                      permission-based content; track
                                      provenance

  Broken or irrelevant YouTube videos Curate and periodically validate
                                      references

  Inaccurate food prices              Show estimates and dates; allow
                                      user edits

  Allergy risk                        Structured allergen model, strict
                                      exclusions, explicit warnings and
                                      testing

  Feature creep                       Protect pilot scope; defer photo
                                      recognition and partnerships

  Insufficient user demand            Conduct interviews and pilot tests
                                      before major expansion

  Chef partnership expectations       Keep partnerships post-pilot and
                                      permission-based initially
  -----------------------------------------------------------------------

## 21. Open Decisions

These must be resolved during discovery or implementation planning: -
Final product name and visual identity. - Whether account creation is
needed for any pilot feature. - Exact recipe catalogue size for the
pilot. - Recipe sourcing and content licensing strategy. - Whether meal
planner is in the pilot or first post-pilot update. - Which YouTube
embedding approach is permitted and technically appropriate for the
chosen client. - Which free backend deployment option, if any, is safe
under the \$0 rule. - Pilot distribution method if Google Play
registration has a cost. - Exact price-data collection method. - Data
backup and privacy policy details.

## 22. Definition of a Successful Pilot

The pilot is successful when: - Users can discover useful recipes using
manual ingredients and text descriptions. - Core Arabic and French
journeys work reliably. - Recipe information is trustworthy and properly
sourced. - Users understand missing ingredients, time, servings, and
estimated costs. - Relevant YouTube cooking videos work from recipe
pages. - The product receives enough feedback to prioritize the next
release. - No paid dependency or unexpected spending has been
introduced.

Only after the pilot results are reviewed should the team authorize
photo recognition and other advanced features.

------------------------------------------------------------------------

**End of SDD --- Draft v1.0**


## 23. Archive Ingredient Resolution and Data Quality Milestone

The data factory may process large external recipe archives for research, catalogue development, and controlled staging. Archive ingestion is not equivalent to approval for product publication.

- Preserve original ingredient text, source quantities, source identifiers, and provenance.
- Resolve ingredients through validated aliases and explicit phrase parsing; do not rely on exact-name lookup alone.
- Represent compounds, alternatives, purpose/preparation phrases, generic categories, and prepared components distinctly.
- Use fuzzy matching and recipe context to propose candidates, not to silently force ambiguous matches.
- Keep human-review candidates separate from approved canonical mappings.
- Keep raw archive data, normalized staging data, reviewed content, and production/approved data separate.
- Never auto-merge recipes or publish unreviewed archive recipes.
- Measure mapping coverage and precision separately. A high mapping percentage is not an acceptance criterion if it is achieved through false mappings.

The active DQ1 scope, baseline, confidence policy, implementation phases, and acceptance metrics are defined in docs/MILESTONE_DQ1_INGREDIENT_RESOLUTION.md.

 
## 24. Open Recipe Archive ingestion boundary (2026-12-11)

The full v3 staging run processed 54,843 archive recipes and 391,269 ingredient rows, mapping 274,533 rows (70.16%) and leaving 116,736 unmatched. The authoritative report is C:\Users\awich\ntaybo_reports\open_recipe_archive_v3\archive_import_summary_v3.json. This is a data-resolution metric, not an approval to publish.

### 24.1 Separate archive staging from public recipes

The current public recipes schema requires Arabic and French title, description, and step fields. The archive is English-first. Do not insert archive records into the public table with fabricated translations, empty placeholders, or unreviewed copy.

A future archive staging model should preserve:
- stable archive record ID and original source ID;
- source collection, source name/URL, provenance, and rights-review status;
- original title, description, instructions, and source language;
- original ingredient-line text, quantity/unit text, preparation note, and source order;
- nullable canonical ingredient ID, mapping method, mapping confidence/status, and mapping note;
- recipe quality-review status, allergen-review status, localization status, and publication status.

Default archive status must be unpublished/pending review. Public recipe endpoints must query only approved/published records; archive staging data must not leak into public discovery or matching endpoints.

### 24.2 Mapping is not approval

The measured 70.16% includes exact alias, normalized variant, first-alternative, and compound-part mapping. 188 of 208 ingredient catalogue entries remain draft_unreviewed. Compound splitting clears quantity/unit on generated component rows, and alternatives keep only the first option. These limitations must remain visible in review tooling.

Public ingredient search and parser suggestions must exclude draft catalogue entries until those records pass review.

### 24.3 D1 capacity and operations

Free-tier limits recorded on 2026-12-11: 500 MB per database, 5 GB account-wide storage, 100,000 rows written/day, and 5 million rows read/day. The archive represents at least 446,112 recipe + ingredient rows before steps, metadata, and relation rows. A resumable multi-day import may be required. Final database size is unknown and must be measured from a local SQLite build; compressed ZIP size (~80 MB) is not a reliable storage estimate.

No archive-specific migration has been applied to live D1. No archive rows have been imported. A remote import requires explicit owner approval and a verified backup. The strict $0 spending rule remains in force.


## 25. Visual Recipe Media (2026-12-14)

### 25.1 Product direction

The selected visual direction is mixed:
- Real food photography for finished dishes and ingredient recognition.
- A small reusable illustration set for common cooking actions.
- Localized written instructions remain available alongside visuals; imagery must not become the only instruction channel.

The first implementation scope is recipe discovery cards and recipe detail pages. Begin with a five-approved-Tunisian-recipe pilot, including Brik au thon.

### 25.2 Existing schema and API reuse

The initial D1 schema already defines:
- `recipes.image_reference`
- `recipes.image_source`
- `recipes.image_license`
- `recipe_steps.image_reference`

The current Worker match/detail projections and frontend types/components do not yet expose/render all these fields. The recipe detail currently displays raw ingredient IDs instead of localized ingredient names. Ingredient rows do not currently define an image field.

Implementation should first inventory existing references and rights metadata, then expose existing recipe/step media fields through Worker responses and frontend types. Resolve ingredient names through the existing ingredient catalogue using the active language. A static local ingredient-image manifest keyed by canonical ingredient ID is acceptable for the initial pilot. Do not add a database table, column, or migration unless the audit proves a concrete requirement.

### 25.3 Asset and rights requirements

- Use real internet-sourced photographs in accordance with §25.4; do not use AI-generated dish photography.
- Record image source and license; do not assume archive image rights or scrape arbitrary search results.
- Initially evaluate optimized static assets under `apps/web/public/images/` using the existing Vite/Worker static asset delivery path. Confirm deployment asset limits before scaling.
- Use responsive dimensions, lazy loading where appropriate, meaningful French/Arabic alt text, and graceful placeholders/fallbacks.
- Missing images must never block recipe browsing, publication, or cooking.
- Images do not establish culinary authenticity, nutrition, food safety, or allergen status.
- No paid image APIs, storage, subscriptions, or other paid dependencies under the current $0 policy.

#### 25.4 Online photo sourcing policy

The owner prefers real photographs sourced from the internet for current and future dishes. AI-generated food images and arbitrary search-result downloads are not substitutes.

- Search openly licensed repositories, initially Wikimedia Commons; each image is reviewed individually.
- Accept only verified public-domain/CC0 or attribution-compatible CC BY / CC BY-SA licenses that permit the intended use and local optimization. Reject non-commercial, no-derivatives, unclear, missing, or unsupported terms.
- Verify the exact file page, depicted subject, license name and URL, author/credit, and source URL before selection. A search-result label alone is insufficient.
- Download a local copy, validate the image bytes, optimize responsive WebP variants, and do not hotlink remote thumbnails.
- Preserve the Commons file title, exact source page, author/credit, license and license URL, and transformation note in a version-controlled attribution manifest.
- Keep sourcing free; no paid stock sites, APIs, subscriptions, or storage. If no suitable verified image exists, retain the fallback.
- The sourcing utility is `kitchen-data-factory/scripts/source_recipe_photos.py`. Its search output is a review queue, not automatic approval; its SQL output is print-only and must not be executed against production without separate approval.
- Apply the same per-file verification to future recipes. Ingredient photography must have its own canonical-ID mapping and attribution record.

## 25.5 Acceptance criteria

- Recipe cards and detail pages render valid images when available and a deliberate fallback when absent.
- French LTR and Arabic RTL layouts remain correct.
- Ingredient names are localized; raw internal ingredient IDs are not shown to users.
- Image source/license metadata remains traceable.
- Image assets are optimized and do not cause large startup downloads.
- Written ingredients and instructions remain complete and usable without images.
- The five-recipe pilot passes local build and manual bilingual QA before any production release.
## 26. Admin Recipe Image Review Dashboard

### 26.1 Purpose

After recipe records are imported into D1, an authorized administrator can run a resumable workflow to find, review, and attach real photographs to recipes. The administrator—not the search system—makes every image decision.

### 26.2 Workflow

1. Query recipes that have no approved image, with filters/batches and coverage totals.
2. Start or resume a candidate-search job.
3. Present one candidate at a time with preview, recipe context, exact source/file page, author/credit, license name and URL, and file metadata.
4. On rejection, persist the rejection and request another eligible candidate for that same recipe.
5. On acceptance, bind approval to the exact candidate revision/file, download it, validate bytes/type/dimensions/size, optimize local delivery variants, record full attribution, and link the resulting asset to the recipe.
6. Preserve job state and decision history across sessions. Allow pause/resume and safe retry after failures.
7. If no acceptable candidate remains, leave the recipe without an image and show that state; do not substitute an unrelated image.

### 26.3 Rights and content policy

- Search Wikimedia Commons initially; other sources require separate evaluation.
- Allow only individually verified public-domain/CC0, CC BY, or CC BY-SA licenses compatible with the intended use and transformations.
- Reject NC, ND, missing/unclear rights, unsupported licenses, missing required author attribution, and images that do not actually depict the relevant recipe.
- Search-result snippets and filenames are not proof of rights or subject accuracy.
- Store the exact source page, file title, author/credit, license name and URL, and transformation record.
- Use local optimized copies; never hotlink source thumbnails. No AI-generated food photographs.
- Image absence must not block recipe browsing, publication, or cooking.

### 26.4 Security, storage, and architecture

- Retain React + TypeScript + Vite, Cloudflare Worker, and D1 unless the audit demonstrates a need to change.
- Admin dashboard and all administrative endpoints require real authentication and authorization. The current decorative Sign in button does not provide security.
- Restrict remote source hosts; validate URL, redirects, content type, file signature, dimensions, and size. Prevent SSRF and arbitrary remote fetches. Treat external metadata as untrusted content.
- Do not store image binaries in D1. Evaluate existing static asset delivery for the pilot and a genuinely no-cost object-storage option for scale; do not enable billing or accept unbounded overage exposure.
- Reuse `recipes.image_reference`, `recipes.image_source`, and `recipes.image_license` where possible. Add minimal queue metadata only after schema and workflow audit.
- Strict $0 policy applies. No paid API, storage, subscription, domain, or billing activation.

### 26.5 Acceptance criteria

- No candidate is linked or made public before explicit owner acceptance.
- Rejecting a candidate persists the decision and presents a different eligible candidate for the same recipe.
- Accepting applies only to the exact reviewed candidate and only after download validation succeeds.
- Jobs are resumable; repeated actions do not duplicate assets or lose decisions.
- Complete rights metadata is retained and inspectable.
- Invalid, unsafe, oversized, unsupported, or irrelevant images are rejected safely.
- Arabic RTL and French LTR work throughout the admin experience.
- Recipes without accepted images continue to work normally.

### 26.6 Delivery phases

Implementation begins with a read-only audit of recipe coverage, existing image fields, Worker routing, admin-authentication options, asset limits, and no-cost storage. Findings must be reviewed before coding. No production D1 writes or deployment are implied by this specification.
