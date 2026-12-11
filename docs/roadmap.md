# Ntaybo --- Development Roadmap

**Version:** 1.1\
**Status:** Active roadmap — web pilot and data-quality workstreams\
**Initial market:** Tunisia\
**Platforms:** Web pilot first; Android later\
**Languages:** Arabic + French\
**Financial rule:** **\$0 spending, without exception unless the owner
explicitly changes this rule**\
**Photo recognition:** Post-pilot only; excluded from DQ1

------------------------------------------------------------------------

## 1. Roadmap Principles

1.  Build a useful product before adding advanced AI.
2.  Keep all development and launch decisions compatible with the \$0
    rule.
3.  Use local development and open-source tools wherever possible.
4.  Validate the recipe database before expanding the catalogue.
5.  Deliver manual and text ingredient input before the pilot.
6.  Include YouTube video references in recipe pages from the pilot
    where suitable videos can be curated.
7.  Do not start photo recognition until the pilot has been evaluated.
8.  Chef partnerships are a future opportunity, not a pilot dependency.
9.  Every phase must have a testable output and a clear exit condition.

## 2. Release Overview

  -----------------------------------------------------------------------
  Release                 Main outcome            Photo recognition
  ----------------------- ----------------------- -----------------------
  R0 --- Discovery        Validated product scope Not started
                          and \$0 architecture    

  R1 --- Foundation       Local development       Not started
                          environment and data    
                          factory                 

  R2 --- Recipe platform  Database, ingredient    Not started
                          catalogue, recipe API   

  R3 --- Core app         Arabic/French app and   Not started
                          recipe discovery        

  R4 --- Pilot candidate  Manual/text matching,   Not started
                          recipe details, videos, 
                          testing                 

  R5 --- Pilot            Real-user validation    Not started
                          and fixes               

  R6 --- Post-pilot       Prioritized             Begins only after pilot
                          improvements and photo  approval
                          recognition             

  R7 --- Growth           Chef/creator            Optional future phase
                          partnerships and        
                          broader content         
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 3. Detailed Phases

### R0 --- Discovery and Project Setup

**Objective:** Turn the product idea into an agreed implementation brief
and confirm that the proposed tools do not violate the \$0 rule.

Tasks: - \[ \] Confirm working project name or keep a neutral repository
name. - \[ \] Review and approve the SDD. - \[ \] Create a Git
repository. - \[ \] Define repository structure. - \[ \] Create
`README.md`. - \[ \] Create `COST_POLICY.md`. - \[ \] Create
`DECISIONS.md` for decisions and unresolved questions. - \[ \] Verify
every proposed tool's current free limits and billing requirements. - \[
\] Identify a no-cost pilot distribution approach. - \[ \] Define pilot
user groups and interview questions. - \[ \] Draft initial user flows
for ingredient input, recipe discovery, recipe details, and video
viewing.

Deliverables: - Approved SDD. - Repository initialized. - Cost policy. -
Decision register. - Initial wireframes or flow diagrams. - Tool and
service cost audit.

Exit criteria: - No essential dependency requires payment. - Pilot scope
is agreed. - Manual and text input are confirmed as the initial
ingredient paths.

### R1 --- Local Development Foundation

**Objective:** Make the project build and run locally without paid
infrastructure.

Tasks: - \[ \] Set up Python environment. - \[ \] Set up React Native +
Expo + TypeScript environment. - \[ \] Set up local PostgreSQL. - \[ \]
Set up FastAPI backend. - \[ \] Add environment-variable templates
without committing secrets. - \[ \] Configure formatting, linting, and
tests. - \[ \] Add database migration tooling. - \[ \] Create
health-check endpoint. - \[ \] Add a simple app-to-backend connectivity
test. - \[ \] Document Windows setup and common commands. - \[ \] Add
local seed-data loading.

Deliverables: - Running local database. - Running local API. - Running
Android development build. - Basic automated test setup. - Developer
setup guide.

Exit criteria: - A developer can clone the repository, follow the
README, and run the app/API/database locally without purchasing a
service.

### R2 --- Ingredient and Recipe Data Platform

**Objective:** Build a reliable Tunisian-focused recipe and ingredient
catalogue.

Tasks: - \[ \] Design PostgreSQL schema. - \[ \] Add migrations for
recipes, ingredients, aliases, recipe ingredients, recipe steps,
categories, allergens, and video references. - \[ \] Define canonical
ingredient IDs. - \[ \] Create Arabic and French ingredient names. - \[
\] Add Tunisian dialect aliases and spelling variants. - \[ \] Define
measurement units and normalization rules. - \[ \] Build recipe import
format (JSON or another documented structured format). - \[ \] Build
recipe validation script. - \[ \] Build duplicate detection. - \[ \]
Track recipe, image, and video provenance. - \[ \] Define content review
status: draft, reviewed, approved, rejected. - \[ \] Add initial recipe
records using original, licensed, or permission-based content. - \[ \]
Add appropriate YouTube video references to selected recipes. - \[ \]
Test database search and filtering.

Suggested initial content target (adjust after testing): - 150 recipes
as an initial planning target. - A useful ingredient dictionary covering
common Tunisian household ingredients. - Prioritize quality and coverage
over raw recipe count.

Deliverables: - Database schema and migrations. - Ingredient
catalogue. - Recipe import pipeline. - Data validation reports. -
Initial reviewed recipe catalogue. - Recipe/video attribution records.

Exit criteria: - Recipes can be imported, validated, reviewed, and
queried locally. - No published recipe has missing required fields or
untracked content provenance.

### R3 --- Backend API and Recommendation Engine

**Objective:** Return useful, explainable recipe recommendations from
confirmed ingredients.

Tasks: - \[ \] Implement ingredient search endpoint. - \[ \] Implement
category endpoint. - \[ \] Implement recipe browsing and detail
endpoints. - \[ \] Implement ingredient normalization. - \[ \] Implement
rule-based text ingredient parsing for Arabic/French aliases. - \[ \]
Return confidence or ambiguity information for text parsing where
useful. - \[ \] Implement ingredient confirmation payload. - \[ \]
Implement recipe matching. - \[ \] Separate "You can cook now" from
"Almost ready". - \[ \] Return missing ingredients explicitly. - \[ \]
Implement ranking based on coverage, missing ingredients, time,
difficulty, and preferences. - \[ \] Enforce allergy exclusions before
ranking. - \[ \] Add clear explanation fields for recommendations. - \[
\] Add structured error responses and input validation. - \[ \] Add API
tests and matching test fixtures.

Deliverables: - Documented `/api/v1` endpoints. - Working ingredient
parser. - Working matching engine. - Automated test suite.

Exit criteria: - Known ingredient test cases return expected recipes and
missing ingredients. - Allergy exclusion tests pass. - No paid AI
service is required for text parsing or matching.

### R4 --- Android App: Core Experience

**Objective:** Build the end-to-end user journey.

Tasks: - \[ \] Create navigation and app structure. - \[ \] Add language
selection or device-language default. - \[ \] Implement Arabic RTL and
French LTR. - \[ \] Build home/discovery screen. - \[ \] Build manual
ingredient selector. - \[ \] Build ingredient search and categories. -
\[ \] Build natural-language ingredient input. - \[ \] Build
parsed-ingredient confirmation and correction screen. - \[ \] Connect
app to backend. - \[ \] Build recipe results. - \[ \] Build "You can
cook now" and "Almost ready" sections. - \[ \] Add filters: time,
budget, difficulty, servings, and preferences. - \[ \] Build recipe
detail page. - \[ \] Build readable step-by-step cooking mode. - \[ \]
Add recipe images with correct rights and attribution. - \[ \] Add
YouTube video section using supported links/embedding. - \[ \] Add
loading, empty, offline, and error states. - \[ \] Add local caching for
recently viewed recipes where feasible. - \[ \] Test on modest Android
hardware or representative emulators.

Deliverables: - End-to-end Android app connected to local backend. -
Arabic and French core journeys. - Recipe detail and video experience.

Exit criteria: - A user can open the app, select ingredients or describe
them, confirm the ingredients, receive recommendations, open a recipe,
and follow its instructions. - A relevant YouTube video can be opened or
played through the supported YouTube experience. - No photo-recognition
interface or dependency is present in the pilot build.

### R5 --- Supporting Features and Pilot Preparation

**Objective:** Make the pilot useful and safe enough for real users.

Priority order: 1. Recipe quality and matching correctness. 2.
Localization and usability. 3. Favorites and saved recipes. 4. Basic
shopping list. 5. Dietary preferences and allergen handling. 6. Basic
meal planner, only if core scope is stable. 7. Feedback and issue
reporting.

Tasks: - \[ \] Implement favorites if included in pilot. - \[ \]
Implement basic shopping list if included in pilot. - \[ \] Implement
structured allergen metadata and strict filtering. - \[ \] Add dietary
preference filters with verified labels. - \[ \] Add clear
price-estimate assumptions. - \[ \] Add recipe feedback and error
reporting. - \[ \] Add privacy notice and data handling documentation. -
\[ \] Test guest use without mandatory registration. - \[ \] Run Arabic
RTL and French LTR QA. - \[ \] Run accessibility and usability checks. -
\[ \] Test low-connectivity and offline reading behavior. - \[ \] Audit
all dependencies for payment or billing risk. - \[ \] Prepare pilot
onboarding instructions.

Deliverables: - Pilot candidate build. - Test report. - Privacy and
content-source documentation. - Known-issues list.

Exit criteria: - No known critical defects in core recipe discovery. -
Allergy exclusions are tested and reliable for the supported allergen
data. - Core journeys pass on supported Android test devices. - Cost
policy audit passes.

### R6 --- Pilot Launch and Evaluation

**Objective:** Test the real product with a small group before
expanding.

Tasks: - \[ \] Recruit a small, diverse group of testers: students,
individuals, couples, and families. - \[ \] Include Arabic- and
French-preferring users. - \[ \] Provide a simple feedback channel. - \[
\] Observe users completing the ingredient-to-recipe flow. - \[ \]
Record failed searches and ingredient alias gaps. - \[ \] Review recipe
relevance ratings. - \[ \] Review video relevance and broken links. - \[
\] Collect feature requests without promising all requests. - \[ \] Fix
critical defects. - \[ \] Reassess pilot scope and roadmap. - \[ \]
Decide whether the product is ready for a broader release.

Suggested internal pilot targets (not industry benchmarks): - 70% or
more complete the main ingredient-input flow. - 60% or more open at
least one recommended recipe. - 60% or more find one of the top three
recommendations useful. - No known critical allergy-filtering
failures. - All core Arabic and French journeys pass. - Track 7-day
return usage to establish an initial retention baseline.

Deliverables: - Pilot feedback report. - Prioritized bug list. - Updated
recipe/alias catalogue. - Revised roadmap. - Explicit post-pilot
decision.

Exit criteria: - Pilot feedback has been reviewed. - Core problems have
been prioritized and addressed. - Owner explicitly approves moving to
post-pilot development.

### R7 --- Post-Pilot: Ingredient Photo Recognition

**This phase must not begin before R6 is evaluated and approved.**

Objective: Add photo recognition as a new input path without changing
the existing recommendation engine.

Tasks: - \[ \] Review pilot evidence and confirm photo recognition
solves a real user problem. - \[ \] Re-audit free/open-source
recognition options and hardware requirements. - \[ \] Build a
representative dataset of common Tunisian kitchen ingredients. - \[ \]
Start with approximately 30--50 common ingredients as an evaluation
scope, not a guaranteed final model size. - \[ \] Capture varied
real-world conditions: lighting, backgrounds, containers, partial
visibility, and overlapping ingredients. - \[ \] Establish
train/validation/test splits. - \[ \] Evaluate per-ingredient precision
and recall. - \[ \] Build image capture and compression flow. - \[ \]
Build candidate ingredient review/correction screen. - \[ \] Normalize
confirmed predictions to canonical ingredient IDs. - \[ \] Connect to
existing recipe matching endpoint. - \[ \] Keep manual and text input as
fallbacks. - \[ \] Measure correction burden and latency. - \[ \] Verify
no paid API, model, dataset, or hosting dependency has been introduced.

Deliverables: - Tested photo-recognition prototype. - Accuracy and
limitations report. - Integrated optional photo input, if it passes
acceptance criteria.

Exit criteria: - Recognition is sufficiently useful on the tested
ingredient set. - Users can correct all predictions before matching. -
Manual and text input remain fully functional. - Total project spending
remains \$0.

### R8 --- Growth and Chef/Creator Partnerships

Objective: Expand recipe quality, video content, and trust if the app
demonstrates traction.

Possible initiatives: - \[ \] Identify Tunisian chefs and cooking
creators whose content fits the product. - \[ \] Contact creators with a
clear, respectful partnership proposal. - \[ \] Start with voluntary,
permission-based collaboration. - \[ \] Create verified creator profiles
only when there is a real verification process. - \[ \] Add chef-curated
collections. - \[ \] Add creator-authored recipes with permission and
attribution. - \[ \] Add chef-produced instructional videos. - \[ \]
Clearly label sponsored content if sponsorships are ever introduced. -
\[ \] Track creator links and video engagement without excessive user
tracking. - \[ \] Review any proposed partnership cost against the \$0
rule.

Important: - Public YouTube videos can be linked or embedded according
to YouTube's rules; that does not mean the creator is a partner. - Do
not claim endorsement without explicit permission. - Paid partnerships
are not allowed under the current \$0 rule unless the owner explicitly
changes it.

Deliverables: - Creator outreach plan. - Permission and attribution
workflow. - First voluntary collaborations, if available. - Curated
chef/creator collections.

------------------------------------------------------------------------

## 4. Suggested Repository Structure

``` text
cooking-assistant/
  apps/
    mobile/
  services/
    api/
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
    reports/
    tests/
  docs/
    SDD.md
    roadmap.md
    COST_POLICY.md
    DECISIONS.md
    API.md
    DATA_MODEL.md
    PRIVACY.md
  infra/
    local/
  tests/
  .env.example
  .gitignore
  README.md
```

Do not commit: - API keys, passwords, or private credentials. - User
personal data. - Large generated datasets unless intentionally
versioned. - Copyrighted recipe or image content without permission. -
Downloaded YouTube video files.

## 5. Priority Matrix

  -----------------------------------------------------------------------
  Feature                 Pilot priority          Notes
  ----------------------- ----------------------- -----------------------
  Arabic/French UI and    Must have               Core launch requirement
  RTL/LTR                                         

  Manual ingredient       Must have               Primary input
  selection                                       

  Text ingredient         Must have               Dictionary/rule-based
  description                                     first

  Ingredient confirmation Must have               Prevent parser mistakes

  Recipe database and     Must have               Core product value
  matching                                        

  Recipe instructions     Must have               Core cooking experience

  YouTube recipe videos   Should have             Curated links/official
                                                  embed

  Quick meals, snacks,    Must have               Discovery categories
  budget-friendly                                 

  Traditional and         Should have             Content coverage
  international recipes                           

  Favorites               Should have             Add if stable

  Shopping list           Should have             Basic version if time
                                                  permits

  Meal planner/calendar   Could have              Do not delay core pilot

  Cost estimates          Should have             Clearly labelled
                                                  estimates

  Dietary preferences     Should have             Only verified tags

  Allergy exclusions      Must have if allergy    Strict and tested
                          filters are exposed     

  Photo recognition       Not in pilot            Post-pilot only

  Chef partnerships       Future                  Depends on traction and
                                                  permission
  -----------------------------------------------------------------------

## 6. Project Management Rules

-   Every task should have an owner, status, and acceptance condition.
-   Keep `DECISIONS.md` updated when a product or technical decision
    changes.
-   Keep `COST_POLICY.md` updated whenever a service or tool is
    introduced.
-   No developer or AI coding agent may add a paid dependency without
    explicit owner approval.
-   No agent may silently enable billing or purchase a service.
-   Prefer small pull requests and testable milestones.
-   Keep source data separate from normalized data and production data.
-   Never publish unreviewed recipes.
-   Never make photo recognition a pilot blocker or sneak it into pilot
    scope.
-   Record deferred ideas rather than expanding the current milestone.

## 7. Immediate Next Actions

1.  [ ] Create the repository and documentation structure.
2.  [ ] Save the SDD as `docs/SDD.md`.
3.  [ ] Save this roadmap as `docs/roadmap.md`.
4.  [ ] Create `docs/COST_POLICY.md`.
5.  [ ] Create `docs/DECISIONS.md`.
6.  [ ] Verify the local development stack on the target Windows PC.
7.  [ ] Draft database schema and ingredient/recipe import format.
8.  [ ] Prepare initial Tunisian ingredient dictionary.
9.  [ ] Create a small set of fully reviewed sample recipes.
10. [ ] Build and test the first manual ingredient-to-recipe vertical
    slice.

------------------------------------------------------------------------

**Roadmap rule:** Ship a reliable, useful pilot first. Photo recognition
comes after the pilot. Chef partnerships come after the product
demonstrates value. The \$0 rule applies to every phase.


## 8. Active Parallel Milestone — DQ1 Ingredient Resolution & Archive Data Quality

The data-factory workstream is tracked separately from the web pilot milestones. See [MILESTONE_DQ1_INGREDIENT_RESOLUTION.md](MILESTONE_DQ1_INGREDIENT_RESOLUTION.md) for the complete specification.

**Baseline:** 229,535 / 387,178 ingredient rows mapped (59.28%); 157,643 unmatched. A read-only exact-alias audit found no exact matches for the unmatched rows in either current catalogue. This is not evidence against fuzzy, compound, alternative, or context-aware resolution.

**Current status:** Discovery complete; implementation not started. The next task is DQ1.1 baseline and regression fixtures. All work must remain staging-only, preserve v1/v2/v3 outputs, and keep pending suggestions separate from validated mapping coverage.

 
## 2026-12-11 — Archive pipeline status

- [x] Run the full Open Recipe Archive v3 staging pass.
- [x] Preserve the authoritative report filename: C:\Users\awich\ntaybo_reports\open_recipe_archive_v3\archive_import_summary_v3.json.
- [x] Record the 54,843-recipe / 391,269-ingredient-row result: 274,533 mapped (70.16%), 116,736 unmatched, 0 parse errors across 31/31 collections.
- [ ] Audit mapped ingredient IDs against review status; 188/208 catalogue entries are draft_unreviewed.
- [ ] Review unmatched ingredient tail and mapping-note cases; do not force generic/non-food terms into canonical ingredients.
- [ ] Measure local SQLite/D1-compatible storage size and row counts.
- [ ] Design archive-specific staging tables for English-first source content and provenance.
- [ ] Build a resumable/idempotent batch importer and validate locally.
- [ ] Confirm owner decision: retain all archive records in unpublished staging, or select a curated subset.
- [ ] Only after explicit approval, plan remote D1 import within current Free quotas.
- [ ] Add rights, quality, allergen, localization, and publication gates.

Production boundary: live D1 still contains 5 recipes; the archive has not been imported. Mapping coverage is not publication readiness.


## R9 — Local recipe translation research (parallel, non-production)

**Status:** In progress — environment and model inventory verified; model download and benchmark pending.

**Objective:** Evaluate a free, local/offline translation workflow for English recipe content into French and Arabic before considering any larger localization effort.

Tasks:
- [x] Create an isolated Windows research workspace and Python 3.11 virtual environment.
- [x] Install and verify Argos Translate 1.11.0 and CTranslate2 4.9.2.
- [x] Inspect the official Argos package index for direct English → French and English → Arabic packages.
- [x] Confirm CPU-only execution for the current NVIDIA 820M hardware.
- [ ] Download and install `translate-en_fr` 1.9 and `translate-en_ar` 1.0 in the isolated lab.
- [ ] Build a fixed, representative recipe benchmark set.
- [ ] Run French and Arabic tests sequentially and record runtime/memory.
- [ ] Manually review terminology, quantities, units, negation, cooking actions, temperatures, and completeness.
- [ ] Decide whether to continue with Argos or compare a second local model/tool.
- [ ] Approve or reject a larger offline batch experiment based on measured quality.

Acceptance conditions:
- No spending or hosted translation API.
- Source English and provenance remain unchanged.
- Outputs are stored as drafts, not published translations.
- Results include reproducible package versions, source/output pairs, timing, errors, and review notes.
- No claim of allergen safety or recipe quality is inferred from translation.

This workstream is research-only and does not authorize app integration, production database changes, Cloudflare writes, deployment, or full-archive translation.


### R9 benchmark update — 2026-12-11

- [x] Run first 18-segment English → French Argos benchmark.
- [x] Run first 18-segment English → Arabic Argos benchmark.
- [x] Review outputs and reject the Argos Arabic package for recipe translation.
- [x] Retain Argos French as a research baseline, not publication-ready.
- [ ] Test `ahmadsy/en-ar-distil-opus-mt` (CTranslate2 INT8) on the same 18 segments.
- [ ] Separate model-load time, first-call latency, and warm inference time; record memory snapshots and failures.
- [ ] Compare semantic fidelity for chickpeas, spices, quantities, units, negation, timings, and cooking actions.
- [ ] Expand the sample only if the Arabic candidate passes manual review.

## R9 — Local recipe translation research: benchmark gate update (2026-12-11)

**Status:** Arabic candidates rejected; evaluation-tool implementation next.

- [x] Argos English → French benchmark; retain as research baseline only.
- [x] Argos English → Arabic benchmark; reject.
- [x] Distilled OPUS English → Arabic benchmark (`ahmadsy/en-ar-distil-opus-mt`, CTranslate2 INT8); reject.
- [ ] Implement offline translation evaluation harness with deterministic structural checks and regression fixtures.
- [ ] Run the harness against both existing Arabic reports (from the local lab) and confirm critical patterns are flagged.
- [ ] Evaluate a genuinely different Arabic candidate only after the evaluator exists; use the same fixed sample and human review.
- [ ] Consider a larger sample only after all critical errors are absent in the benchmark and reviewers accept quality.

Second Arabic result: 18 segments, 2.944 seconds total, 0.49 seconds model load, 0.123 seconds first call; output has critical chickpea identity, quantity/unit, spice, ingredient, and cooking-action errors. Report is at `D:\\NtayboTranslationLab\\reports\\benchmark_en_ar_distilled.json`.

No full archive translation, app integration, public-data changes, schema changes, D1 writes, deployment, or paid services are authorized.

